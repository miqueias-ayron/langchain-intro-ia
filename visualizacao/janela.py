"""Abre o tabuleiro com chat em uma janela e liga o agente a ela."""
from pathlib import Path

import chess
from flask import Flask, jsonify, request, send_from_directory
from langchain.messages import HumanMessage
from openai import OpenAIError

from apoio.conversa import responder
from apoio.tabuleiro import Partida, descrever_fim

PASTA = Path(__file__).resolve().parent
ARQUIVOS = ["tabuleiro.js", "visualizacao.css", "visualizacao.js", "arvore.css", "arvore.js"]


def descrever_movimento(board, movimento):
    """Dados que a página usa para desenhar um lance."""
    dados = {
        "origem": chess.square_name(movimento.from_square),
        "destino": chess.square_name(movimento.to_square),
        "peca": board.piece_at(movimento.from_square).symbol(),
        "captura": board.is_capture(movimento),
    }
    if board.is_castling(movimento):
        fileira = dados["origem"][1]
        if board.is_kingside_castling(movimento):
            dados["torre"] = {"origem": "h" + fileira, "destino": "f" + fileira}
        else:
            dados["torre"] = {"origem": "a" + fileira, "destino": "d" + fileira}
    return dados


def descrever_jogadas(board, lances):
    """Joga os lances em board e devolve a posição depois de cada um."""
    jogadas = []
    for lance in lances:
        jogada = descrever_movimento(board, chess.Move.from_uci(lance))
        board.push_uci(lance)
        jogada["fen"] = board.fen()
        jogada["tipo"] = "lance"
        jogadas.append(jogada)
    return jogadas


def descrever_teste(board, passo):
    """Um lance simulado e as capturas que ele permitiria."""
    lance = chess.Move.from_uci(passo["argumentos"]["lance"])
    copia = board.copy()
    copia.push(lance)
    capturas = [descrever_movimento(copia, chess.Move.from_uci(captura)) for captura in passo["resultado"]["capturas"]]
    return {"lance": descrever_movimento(board, lance), "alvo": passo["argumentos"]["casa_alvo"], "capturas": capturas}


def descrever_acoes(inicio, passos):
    """Refaz os passos do agente a partir de inicio e descreve cada um para a página."""
    board = inicio.copy()
    acoes = []
    for passo in list(passos):
        if "erro" in passo["resultado"]:
            continue
        if passo["ferramenta"] == "simular_lance":
            acoes.append({"tipo": "teste", **descrever_teste(board, passo)})
        elif passo["ferramenta"] == "jogar_lance":
            acoes += descrever_jogadas(board, passo["resultado"]["lances"])
        else:
            desfeitos = passo["resultado"]["desfeitos"]
            for _ in desfeitos:
                board.pop()
            acoes.append({"tipo": "volta", "desfeitos": desfeitos, "fen": board.fen()})
    return acoes


def relatar_lance_manual(lances):
    """Conta ao agente um lance feito no tabuleiro. Sem isso, ele só conheceria os lances que ele mesmo jogou."""
    texto = f"Joguei {lances[0]} pelas brancas, direto no tabuleiro."
    if len(lances) == 2:
        texto += f" As pretas responderam {lances[1]}."
    return HumanMessage(texto + " A posição mudou: o que foi dito antes valia para a posição anterior.")


def servir_arquivos(app):
    """Entrega o estilo, os scripts e as peças às páginas."""
    @app.get("/<nome>")
    def arquivo(nome):
        if nome not in ARQUIVOS:
            return "", 404
        return send_from_directory(PASTA, nome)

    @app.get("/pecas/<nome>")
    def peca(nome):
        return send_from_directory(PASTA / "pecas", nome)


def criar_app(agente, modelo, posicao):
    app = Flask(__name__, static_folder=None)
    estado = {}

    def comecar():
        if "partida" in estado:
            estado["partida"].interrompida = True  # Se o agente ainda joga a partida antiga, pare.
        estado["partida"] = Partida(posicao)
        estado["historico"] = []
        estado["inicio"] = estado["partida"].board.copy()  # Posição em que a mensagem atual chegou.

    comecar()

    def montar_resposta(acoes, texto):
        """acoes traz testes, lances e voltas na ordem em que aconteceram."""
        board = estado["partida"].board
        return jsonify(
            fen=board.fen(),
            movimentos=[movimento.uci() for movimento in board.legal_moves],
            texto=texto,
            acoes=acoes,
            fim=descrever_fim(board),
        )

    @app.get("/")
    def pagina():
        comecar()
        return send_from_directory(PASTA, "index.html")

    servir_arquivos(app)

    @app.get("/movimentos")
    def movimentos():
        board = estado["partida"].board
        return jsonify(fen=board.fen(), movimentos=[movimento.uci() for movimento in board.legal_moves])

    @app.post("/chat")
    def chat():
        partida = estado["partida"]
        estado["inicio"] = partida.board.copy()
        partida.passos = []
        try:
            texto, estado["historico"] = responder(
                agente, modelo, partida, estado["historico"], request.json["mensagem"])
        except OpenAIError as erro:
            return jsonify(detail=f"A OpenAI não respondeu ({type(erro).__name__}). Confira a chave e a internet."), 503
        except Exception as erro:
            app.logger.exception("Erro no agente")
            return jsonify(detail=f"Erro no agente: {type(erro).__name__}: {erro}"), 500

        return montar_resposta(descrever_acoes(estado["inicio"], partida.passos), texto.replace("**", ""))

    @app.get("/andamento")
    def andamento():
        """O que o agente já fez na mensagem atual. A página consulta enquanto espera a resposta."""
        return jsonify(acoes=descrever_acoes(estado["inicio"], estado["partida"].passos))

    @app.post("/parar")
    def parar():
        estado["partida"].interrompida = True
        return jsonify(ok=True)

    @app.post("/lance")
    def lance():
        partida = estado["partida"]
        movimento = partida.procurar_lance(request.json["lance"])
        if movimento is None:
            return jsonify(detail="Jogue um lance legal das brancas."), 400
        board = partida.board.copy()
        lances, _ = partida.mover(movimento)
        estado["historico"] = estado["historico"] + [relatar_lance_manual(lances)]
        return montar_resposta(descrever_jogadas(board, lances), f"Você jogou {lances[0]}.")

    return app


def mostrar(app, titulo):
    import webview

    webview.create_window(titulo, app, width=1100, height=720, min_size=(420, 520), background_color="#171717")
    webview.start(icon=str(PASTA / "pecas" / "tabuleiro.ico"))


def abrir_janela(agente, modelo, posicao):
    app = criar_app(agente, modelo, posicao)
    mostrar(app, "Xadrez")
    app.test_client().post("/parar")  # Sem isso, o agente continuaria a partida com a janela fechada.
