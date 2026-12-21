"""Abre o tabuleiro com chat em uma janela e liga o agente a ela."""
from pathlib import Path

import chess
from flask import Flask, jsonify, request, send_from_directory
from langchain.messages import HumanMessage
from openai import OpenAIError

from apoio.conversa import responder
from apoio.tabuleiro import Partida, descrever_fim

PASTA = Path(__file__).resolve().parent
ARQUIVOS = ["visualizacao.css", "visualizacao.js"]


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
        jogadas.append(jogada)
    return jogadas


def descrever_teste(board, passo):
    """Um lance simulado e as capturas que ele permitiria."""
    lance = chess.Move.from_uci(passo["argumentos"]["lance"])
    copia = board.copy()
    copia.push(lance)
    capturas = [descrever_movimento(copia, chess.Move.from_uci(captura)) for captura in passo["resultado"]["capturas"]]
    return {"lance": descrever_movimento(board, lance), "alvo": passo["argumentos"]["casa_alvo"], "capturas": capturas}


def relatar_lance_manual(lances):
    """Conta ao agente um lance feito no tabuleiro. Sem isso, ele só conheceria os lances que ele mesmo jogou."""
    texto = f"Joguei {lances[0]} pelas brancas, direto no tabuleiro."
    if len(lances) == 2:
        texto += f" As pretas responderam {lances[1]}."
    return HumanMessage(texto + " A posição mudou: o que foi dito antes valia para a posição anterior.")


def relatar_volta(desfeitos):
    """Conta ao agente que o olheiro desfez lances que podem aparecer no histórico."""
    return HumanMessage(
        f"Voltei o último lance no tabuleiro. Foram desfeitos: {', '.join(desfeitos)}. "
        "Esses lances não valem mais, e a partida está de novo na posição anterior a eles.")


def criar_app(agente, modelo, posicao, confirmar):
    app = Flask(__name__, static_folder=None)
    estado = {}

    def comecar():
        estado["partida"] = Partida(posicao, confirmar)
        estado["historico"] = []

    comecar()

    def montar_resposta(testes, jogadas, texto):
        board = estado["partida"].board
        return jsonify(
            fen=board.fen(),
            movimentos=[movimento.uci() for movimento in board.legal_moves],
            texto=texto,
            testes=testes,
            jogadas=jogadas,
            fim=descrever_fim(board),
            pode_voltar=bool(board.move_stack),
        )

    @app.get("/")
    def pagina():
        comecar()
        return send_from_directory(PASTA, "index.html")

    @app.get("/<nome>")
    def arquivo(nome):
        if nome not in ARQUIVOS:
            return "", 404
        return send_from_directory(PASTA, nome)

    @app.get("/pecas/<nome>")
    def peca(nome):
        return send_from_directory(PASTA / "pecas", nome)

    @app.get("/movimentos")
    def movimentos():
        board = estado["partida"].board
        return jsonify(fen=board.fen(), movimentos=[movimento.uci() for movimento in board.legal_moves])

    @app.post("/chat")
    def chat():
        partida = estado["partida"]
        board = partida.board.copy()
        partida.passos = []
        try:
            texto, estado["historico"] = responder(
                agente, modelo, partida, estado["historico"], request.json["mensagem"])
        except OpenAIError as erro:
            return jsonify(detail=f"A OpenAI não respondeu ({type(erro).__name__}). Confira a chave e a internet."), 503
        except Exception as erro:
            app.logger.exception("Erro no agente")
            return jsonify(detail=f"Erro no agente: {type(erro).__name__}: {erro}"), 500

        testes = []
        jogadas = []
        for passo in partida.passos:
            if "erro" in passo["resultado"]:
                continue
            if passo["ferramenta"] == "simular_lance":
                testes.append(descrever_teste(board, passo))
            else:
                jogadas += descrever_jogadas(board, passo["resultado"]["lances"])
        return montar_resposta(testes, jogadas, texto.replace("**", ""))

    @app.post("/lance")
    def lance():
        partida = estado["partida"]
        movimento = partida.procurar_lance(request.json["lance"])
        if movimento is None:
            return jsonify(detail="Jogue um lance legal das brancas."), 400
        board = partida.board.copy()
        lances, _ = partida.mover(movimento)
        estado["historico"] = estado["historico"] + [relatar_lance_manual(lances)]
        return montar_resposta([], descrever_jogadas(board, lances), f"Você jogou {lances[0]}.")

    @app.post("/voltar")
    def voltar():
        desfeitos = estado["partida"].voltar()
        if not desfeitos:
            return jsonify(detail="Ainda não há lance para voltar."), 400
        estado["historico"] = estado["historico"] + [relatar_volta(desfeitos)]
        return montar_resposta([], [], f"Você voltou: {', '.join(desfeitos)}.")

    return app


def abrir_janela(agente, modelo, posicao):
    import webview

    def confirmar(lance):
        return webview.windows[0].create_confirmation_dialog("Autorizar o lance", f"O agente quer jogar {lance}. Autoriza?")

    app = criar_app(agente, modelo, posicao, confirmar)
    webview.create_window("Xadrez", app, width=1100, height=720, min_size=(420, 520), background_color="#171717")
    webview.start(icon=str(PASTA / "pecas" / "tabuleiro.ico"))
