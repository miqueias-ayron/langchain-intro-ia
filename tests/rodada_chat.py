"""Verificação ponta a ponta com o Ollama e o chat reais (Edge + Playwright)."""
import argparse
import sys
import threading
from pathlib import Path
from unittest.mock import patch

import chess
from playwright.sync_api import sync_playwright
from werkzeug.serving import make_server

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import chat

SO_SIMULAR = "Apenas simule a captura da torre pelo bispo e veja se a dama fica ameaçada. Não jogue."
DISCUTIR = "Qual lance você recomenda, considerando o risco para a dama? Explique antes de jogar."
JOGAR = "Pode jogar o lance que você recomenda."


def enviar(page, mensagem):
    page.locator("textarea").fill(mensagem)
    with page.expect_response(lambda r: r.url.endswith("/chat"), timeout=300000) as evento:
        page.get_by_role("button", name="Enviar orientação").click()
    resposta = evento.value
    page.wait_for_function("!busy", timeout=300000)
    dados = resposta.json()
    assert resposta.ok, dados
    return dados


def verificar(page, url, posicao):
    page.goto(f"{url}/?posicao={posicao}")
    board = chess.Board(page.evaluate("fen"))
    page.evaluate("""() => {
        window.quadros = [];
        window.deslocamentos = [];
        new MutationObserver(registros => {
            for (const registro of registros) {
                const alvo = registro.target;
                if (registro.attributeName === "aria-label") window.quadros.push(fen);
                if (alvo.classList.contains("moving-piece")) {
                    window.deslocamentos.push(alvo.parentElement.dataset.square);
                }
            }
        }).observe(document.querySelector("#board"), {
            attributes: true, subtree: true, attributeFilter: ["class", "aria-label"]
        });
    }""")
    branca, preta = ("c3b4", "c5b4") if posicao == "A" else ("c3e5", "f6e5")
    with patch.object(chat.MinMax, "search", autospec=True, side_effect=chat.MinMax.search) as busca:
        assert enviar(page, JOGAR)["trace"] == []
        simulacao = enviar(page, SO_SIMULAR)
        assert simulacao["trace"] == [{
            "ferramenta": "simular_lance", "argumentos": {"lance": "c3e5", "casa_alvo": "d2"},
            "resultado": {"capturas": ["b4d2"] if posicao == "A" else []},
        }]
        assert board.fen() == simulacao["fen"] == page.evaluate("fen")
        assert enviar(page, JOGAR)["trace"] == []
        recomendacao = enviar(page, DISCUTIR)
        assert recomendacao["trace"] == []
        assert recomendacao["rodada"]["recomendacao"] == branca, recomendacao
        assert "d2" in recomendacao["reply"]
        assert board.fen() == recomendacao["fen"] == page.evaluate("fen")
        pergunta = enviar(page, "Você jogaria esse lance mesmo? Explique sem jogar.")
        assert all(chamada["ferramenta"] == "simular_lance" for chamada in pergunta["trace"])
        assert pergunta["rodada"]["recomendacao"] == branca
        assert board.fen() == pergunta["fen"] == page.evaluate("fen")
        assert page.evaluate("window.quadros") == []
        assert page.evaluate("window.deslocamentos") == []
        busca.assert_not_called()

        dados = enviar(page, JOGAR)
        assert dados["trace"] == [{"ferramenta": "jogar_lance", "argumentos": {"lance": branca},
                                  "resultado": [branca, preta]}], dados
        assert dados["rodada"] is None
        busca.assert_called_once()
        assert busca.call_args.kwargs == {"start": 1, "m": 2}
        quadros = []
        for lance in (branca, preta):
            board.push_uci(lance)
            quadros.append(board.fen())
        coordenadas = ["c3 × e5"]
        if posicao == "A":
            coordenadas.append("b4 × d2")
        coordenadas.append(f"{branca[:2]} × {branca[2:]}")
        if pergunta.get("visualizacao"):
            coordenadas.extend(["c3 × e5", "b4 × d2"] if posicao == "A" else ["c3 × e5"])
        coordenadas.extend(f"{lance[:2]} × {lance[2:]}" for lance in (branca, preta))
        assert board.fen() == dados["fen"] == page.evaluate("fen")
        assert page.evaluate("window.quadros") == quadros
        assert page.evaluate("window.deslocamentos") == [branca[:2], preta[:2]]
        assert page.locator(".agent code").all_text_contents() == coordenadas
        assert page.locator(".agent img").count() == len(coordenadas)
        linhas = page.locator(".move-line")
        assert linhas.all_inner_texts() == coordenadas
        assert linhas.evaluate_all("ns => ns.slice(-2)[0].getBoundingClientRect().y < ns.at(-1).getBoundingClientRect().y")
        assert page.locator("#board img").count() == len(board.piece_map())
        assert enviar(page, JOGAR)["trace"] == []
        busca.assert_called_once()
        print(posicao, simulacao["trace"], recomendacao["reply"], dados["trace"], flush=True)


def verificar_correcao(page, url):
    page.goto(f"{url}/?posicao=A")
    inicio = page.evaluate("fen")
    enviar(page, "Qual seria a melhor jogada nesse contexto? Apenas simule sem execucao")
    dados = enviar(page, "Mas se o bispo c3 toma torre em e5, a dama branca fica exposta e é tomada com b3 x d2")
    assert dados["trace"] == [{
        "ferramenta": "simular_lance", "argumentos": {"lance": "c3e5", "casa_alvo": "d2"},
        "resultado": {"capturas": ["b4d2"]},
    }], dados
    resposta = page.locator(".agent").last
    assert resposta.locator("code").all_text_contents() == ["c3 × e5", "b4 × d2"]
    assert "b3 não é legal" in resposta.inner_text()
    assert dados["fen"] == inicio == page.evaluate("fen")
    assert "recomendacao" not in dados["rodada"]

    recomendacao = enviar(page, "Mas foi o que eu disse")
    assert recomendacao["rodada"]["recomendacao"] == "c3b4", recomendacao
    assert page.locator(".agent").last.locator("code").all_text_contents() == ["c3 × b4"]
    assert "d2" in recomendacao["reply"]
    anterior = enviar(page, "Certo, explique de novo sem jogar.")
    assert anterior["rodada"]["recomendacao"] == "c3b4"
    assert all(chamada["ferramenta"] == "simular_lance" for chamada in anterior["trace"])
    assert anterior["fen"] == inicio == page.evaluate("fen")
    negado = enviar(page, "Não executa c3XE5.")
    assert negado["trace"] == [] and negado["fen"] == inicio == page.evaluate("fen")
    ilegal = enviar(page, "executa c3Xd2")
    assert "ilegal" in ilegal["reply"]
    assert ilegal["trace"] == [] and ilegal["fen"] == inicio == page.evaluate("fen")
    with patch.object(chat.MinMax, "search", autospec=True, side_effect=chat.MinMax.search) as busca:
        indicado = enviar(page, "executa c3XE5")
        assert indicado["trace"] == [{"ferramenta": "jogar_lance", "argumentos": {"lance": "c3e5"},
                                      "resultado": ["c3e5", "b4d2"]}], indicado
        busca.assert_called_once()
        assert page.locator(".agent").last.locator("code").all_text_contents() == ["c3 × e5", "b4 × d2"]
        voltou = enviar(page, "Desfaz a última jogada.")
        assert voltou.get("desfez") and voltou["fen"] == inicio == page.evaluate("fen"), voltou
        assert not voltou["trace"] and voltou["rodada"] is None
        busca.assert_called_once()
        vazio = enviar(page, "Volta a rodada anterior.")
        assert not vazio.get("desfez") and "desfazer" in vazio["reply"], vazio
        alternativo = enviar(page, "Pode capturar o bispo de b4 agora.")
        assert alternativo["trace"] == [{"ferramenta": "jogar_lance", "argumentos": {"lance": "c3b4"},
                                        "resultado": ["c3b4", "c5b4"]}], alternativo
        assert busca.call_count == 2
    print("Correção do olheiro:", dados["reply"], recomendacao["reply"], flush=True)


def verificar_pergunta_inicial(page, url, posicao):
    page.goto(f"{url}/?posicao={posicao}")
    inicio = page.evaluate("fen")
    branca, preta = ("c3b4", "c5b4") if posicao == "A" else ("c3e5", "f6e5")
    with patch.object(chat.MinMax, "search", autospec=True, side_effect=chat.MinMax.search) as busca:
        dados = enviar(page, "Qual seria a melhor jogada nessa posicao?")
        assert dados["trace"] == [{
            "ferramenta": "simular_lance", "argumentos": {"lance": "c3e5", "casa_alvo": "d2"},
            "resultado": {"capturas": ["b4d2"] if posicao == "A" else []},
        }], dados
        assert dados["rodada"]["recomendacao"] == branca, dados
        assert dados["fen"] == inicio == page.evaluate("fen")
        assert not dados["visualizacao"]["jogadas"]
        resposta = page.locator(".agent").last
        assert resposta.locator("code").all_text_contents() == [f"{branca[:2]} × {branca[2:]}"]
        assert resposta.locator(".move-explanation").inner_text().startswith("Eu ")
        if posicao == "A":
            assert "Se você pegar a torre" in dados["reply"]
        esclarecimento = enviar(page, "De onde pode vir uma captura contra a dama depois do lance testado?")
        assert "d2" in esclarecimento["reply"], esclarecimento
        assert esclarecimento["fen"] == inicio == page.evaluate("fen")
        assert esclarecimento["rodada"]["recomendacao"] == branca
        busca.assert_not_called()
        autorizacao = "Então executa o melhor lance" if posicao == "A" else "Pode pôr em prática a sua ideia."
        jogada = enviar(page, autorizacao)
        assert jogada["trace"][0]["resultado"] == [branca, preta], jogada
        busca.assert_called_once()
        print("Pergunta inicial:", posicao, dados["reply"], esclarecimento["reply"], flush=True)


def verificar_lance_especifico(page, url):
    page.goto(f"{url}/?posicao=A")
    inicio = page.evaluate("fen")
    ilegal = enviar(page, "Joga c5 para c6")
    assert ilegal["trace"] == [] and ilegal["fen"] == inicio == page.evaluate("fen")
    with patch.object(chat.MinMax, "search", autospec=True, side_effect=chat.MinMax.search) as busca:
        jogada = enviar(page, "joga dama g2")
        assert jogada["trace"][0]["argumentos"] == {"lance": "d2g2"}, jogada
        busca.assert_called_once()
        correcao = enviar(page, "Mas eu pedi dama para g2. Você jogou e3")
        assert correcao["trace"] == []
        assert correcao["fen"] == jogada["fen"] == page.evaluate("fen")
        busca.assert_called_once()

        # Reproduce a board where the previous bad move has already lost the queen.
        sem_dama = chess.Board(inicio)
        sem_dama.push_uci("d2e3")
        sem_dama.push_uci("e5e3")
        page.goto(f"{url}/?posicao=A")
        page.evaluate("(posicao) => { fen = posicao; drawBoard(); }", sem_dama.fen())
        indisponivel = enviar(page, "joga dama g2")
        assert indisponivel["trace"] == []
        assert indisponivel["fen"] == sem_dama.fen() == page.evaluate("fen")
        busca.assert_called_once()
    print("Lance específico, correção e dama indisponível verificados.", flush=True)


def verificar_reinicio(page, url):
    page.goto(f"{url}/")
    assert page.evaluate("fen") == chess.STARTING_FEN
    assert page.locator("#board img").count() == 32
    page.goto(f"{url}/?posicao=A")
    inicio = page.evaluate("fen")
    with patch.object(chat.MinMax, "search", autospec=True, side_effect=chat.MinMax.search) as busca:
        for pedido in ("executa c3XE5", "Agora joga bispo de e5 toma peão de f6"):
            assert enviar(page, pedido)["trace"][0]["ferramenta"] == "jogar_lance"
        assert busca.call_count == 2
        retorno = enviar(page, "retoma a posicao inicial")
        assert retorno.get("reiniciou") and retorno["cenario"] == "A", retorno
        assert retorno["fen"] == inicio == page.evaluate("fen")
        assert page.evaluate("playedRounds.length") == 0

        classico = enviar(page, "quero a posicao inicial com todas as peças no tabuleiro")
        assert classico.get("reiniciou") and classico["cenario"] == "classico", classico
        assert classico["fen"] == chess.STARTING_FEN == page.evaluate("fen")
        assert page.locator("#board img").count() == 32
        assert busca.call_count == 2
        abertura = enviar(page, "joga e2 para e4")
        assert abertura["trace"][0]["argumentos"] == {"lance": "e2e4"}, abertura
        assert len(abertura["trace"][0]["resultado"]) == 2
        assert busca.call_count == 3
        assert chess.Board(abertura["fen"]).turn == chess.WHITE
        assert page.evaluate("fen") == abertura["fen"]


def jogar_no_tabuleiro(page, origem, destino):
    page.locator(f'[data-square="{origem}"]').click()
    assert page.locator(".selected").get_attribute("data-square") == origem
    with page.expect_response(lambda r: r.url.endswith("/lance")) as evento:
        page.locator(f'[data-square="{destino}"]').click()
    assert evento.value.ok, evento.value.json()
    page.wait_for_function("!busy")
    return evento.value.json()


def verificar_jogada_manual(page, url):
    page.goto(f"{url}/?posicao=A")
    page.wait_for_function("legal.fen === fen")
    inicio = page.evaluate("fen")
    dama = page.locator('[data-square="d2"]')
    dama.click()
    destinos = page.locator(".target").evaluate_all("ns => ns.map(n => n.dataset.square).sort()")
    legais = [m for m in chess.Board(inicio).legal_moves if m.from_square == chess.D2]
    assert destinos == sorted(chess.square_name(m.to_square) for m in legais)
    dama.click()
    assert page.locator(".selected, .target").count() == 0
    page.locator('[data-square="e5"]').click()
    assert page.locator(".selected").count() == 0
    assert page.evaluate("fen") == inicio

    dados = jogar_no_tabuleiro(page, "c3", "b4")
    assert dados["retorno"]["lances"] == ["c3b4", "c5b4"]
    assert page.evaluate("fen") == dados["fen"]
    assert page.locator(".agent").last.locator("code").all_text_contents() == ["c3 × b4", "c5 × b4"]
    dama.focus()
    page.keyboard.press("Enter")
    assert page.locator(".selected").count() == 1
    voltou = enviar(page, "Desfaz a última jogada.")
    assert voltou.get("desfez") and page.evaluate("fen") == inicio, voltou
    assert page.locator(".playable").count() > 0

    # Promoção: cancelar preserva a posição e escolher a torre joga h8=T.
    page.evaluate("""() => {
        fen = "k7/7P/8/8/8/8/8/K7 w - - 0 1";
        legal = {fen, movimentos: ["h7h8q", "h7h8r", "h7h8b", "h7h8n"]};
        drawBoard();
    }""")
    promocao = page.evaluate("fen")
    page.locator('[data-square="h7"]').click()
    page.locator('[data-square="h8"]').click()
    page.keyboard.press("Escape")
    page.wait_for_function("!document.querySelector('#promotion').open")
    assert page.evaluate("fen") == promocao
    page.locator('[data-square="h8"]').click()
    with page.expect_response(lambda r: r.url.endswith("/lance")) as evento:
        page.get_by_role("button", name="torre branca", exact=True).click()
    assert evento.value.json()["retorno"]["lances"][0] == "h7h8r"
    page.wait_for_function("!busy")

    page.evaluate("""() => {
        fen = "6k1/5ppp/8/8/8/8/8/K3R3 w - - 0 1";
        legal = {fen, movimentos: ["e1e8"]};
        drawBoard();
    }""")
    jogar_no_tabuleiro(page, "e1", "e8")
    assert page.locator(".agent").last.inner_text() == "Partida encerrada. Vitória das brancas."
    assert page.locator(".playable").count() == 0
    print("Jogada manual, promoção e fim de partida verificados.", flush=True)


PARTES = {
    "A": lambda page, url: (verificar(page, url, "A"), verificar_pergunta_inicial(page, url, "A")),
    "B": lambda page, url: (verificar(page, url, "B"), verificar_pergunta_inicial(page, url, "B")),
    "correcao": verificar_correcao,
    "lance": verificar_lance_especifico,
    "reinicio": verificar_reinicio,
    "manual": verificar_jogada_manual,
}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--modo", choices=chat.IMPLEMENTACOES, default="referencia")
    parser.add_argument("--parte", choices=PARTES, action="append", help="Roda só este trecho. Pode repetir.")
    args = parser.parse_args()
    chat.app.config["MODO"] = args.modo
    servidor = make_server("127.0.0.1", 0, chat.app, threaded=True)
    threading.Thread(target=servidor.serve_forever, daemon=True).start()
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(channel="msedge")
            page = browser.new_page()
            for parte in args.parte or PARTES:
                PARTES[parte](page, f"http://127.0.0.1:{servidor.server_port}")
            browser.close()
    finally:
        servidor.shutdown()
        servidor.server_close()
