"""Abre o tabuleiro e o chat em uma janela do sistema. Execute com uv run chat.py."""
import argparse
import os
import re
from importlib import import_module
from pathlib import Path

import chess
from aigyminsper.search.search_algorithms import MinMax
from flask import Flask, abort, jsonify, redirect, request, send_from_directory
from langchain_core.tools import BaseTool
from langchain_ollama import ChatOllama
from agente import CASA_ESCRITA, CENARIOS, executar_turno, resultado_da_jogada

LANCE_UCI = re.compile(r"\b[a-h][1-8][a-h][1-8][qrbn]?\b")
ROOT = Path(__file__).resolve().parent
app = Flask(__name__, static_folder=None)
app.config["MAX_CONTENT_LENGTH"] = 64_000
app.config.update(MODO="referencia", POSICAO="classico")
IMPLEMENTACOES = {"referencia": "referencia.agente_resolvido", "aluno": "agente_aluno"}
model = ChatOllama(model=os.getenv("OLLAMA_MODEL", "ollama.com/library/qwen2.5:1.5b"), temperature=0.15,
                   client_kwargs={"timeout": 90}, num_predict=256)
VALUES = {chess.PAWN: 1, chess.KNIGHT: 3, chess.BISHOP: 3, chess.ROOK: 5, chess.QUEEN: 9}


class Position:
    def __init__(self, board):
        self.board = board

    def successors(self):
        for move in sorted(self.board.legal_moves, key=lambda item: item.uci()):
            child = self.board.copy()
            child.push(move)
            yield Position(child)

    def is_goal(self):
        return self.board.is_game_over()

    def cost(self):
        outcome = self.board.outcome()
        if outcome:
            return {None: 0, True: 10000, False: -10000}[outcome.winner]
        return sum(value * (len(self.board.pieces(piece, True)) - len(self.board.pieces(piece, False)))
                   for piece, value in VALUES.items())


@app.get("/")
def index():
    if "posicao" not in request.args and app.config["POSICAO"] != "classico":
        return redirect(f"/?posicao={app.config['POSICAO']}")
    return send_from_directory(ROOT, "index.html")


@app.get("/<name>")
def asset(name):
    if name not in {"visualizacao.css", "visualizacao.js"}:
        abort(404)
    return send_from_directory(ROOT, name)


@app.get("/pecas/<name>")
def piece(name):
    return send_from_directory(ROOT / "pecas", name)


def movimentos_das_brancas(board):
    if board.turn != chess.WHITE or board.is_game_over():
        return []
    return [move.uci() for move in board.legal_moves]


@app.get("/movimentos")
def movimentos():
    cenario = request.args.get("posicao", app.config["POSICAO"])
    if cenario not in CENARIOS:
        abort(404)
    board = chess.Board(CENARIOS[cenario])
    return jsonify(fen=board.fen(), movimentos=movimentos_das_brancas(board))


@app.post("/lance")
def lance_manual():
    data = request.get_json()
    try:
        board = chess.Board(data["fen"])
        lance = data["lance"]
        if not board.is_valid() or lance not in movimentos_das_brancas(board):
            raise ValueError()
    except (KeyError, TypeError, ValueError):
        return jsonify(detail="Jogue um lance legal das brancas."), 400
    inicio = board.fen()
    _, jogar = operacoes_do_tabuleiro(board)
    try:
        lances = jogar(lance)
    except Exception:
        app.logger.exception("Erro durante a rodada manual")
        return jsonify(detail="A rodada não foi concluída. Tente novamente."), 503
    resultado = resultado_da_jogada(inicio, board, lances, [], manual=True)
    return jsonify(**resultado, movimentos=movimentos_das_brancas(board))


@app.post("/chat")
def chat():
    data = request.get_json()
    try:
        message = data["message"].strip()
        board = chess.Board(data["fen"])
        history = data.get("history", [])
        cenario = data.get("cenario", app.config["POSICAO"])
        if cenario not in CENARIOS:
            raise ValueError()
        if not message or len(message) > 3000 or not board.is_valid() or (board.turn != chess.WHITE and not board.is_game_over()):
            raise ValueError()
        if not isinstance(history, list) or len(history) > 12 or any(
            item["role"] not in ("user", "assistant") or not isinstance(item["content"], str)
            for item in history
        ):
            raise ValueError()
        rodada = data.get("rodada")
        if rodada is not None:
            if rodada["fen"] != board.fen():
                rodada = None
            else:
                hipotese = rodada["hipotese"]
                if not board.parse_uci(hipotese["lance"]):
                    raise ValueError()
                chess.parse_square(hipotese["casa_alvo"])
                capturas = rodada["observacao"]["capturas"]
                if not isinstance(capturas, list) or not all(chess.Move.from_uci(uci) for uci in capturas):
                    raise ValueError()
                if "recomendacao" in rodada and not board.parse_uci(rodada["recomendacao"]):
                    raise ValueError()
    except (AttributeError, KeyError, TypeError, ValueError):
        return jsonify(detail="Mensagem ou posição inválida."), 400

    try:
        implementacao = import_module(IMPLEMENTACOES[app.config["MODO"]])
        ferramentas = implementacao.criar_ferramentas(*operacoes_do_tabuleiro(board))
        for nome, ferramenta in zip(("simular_lance", "jogar_lance"), ferramentas, strict=True):
            validar_ferramenta(nome, ferramenta)
        resultado = executar_turno(model, board, history, message, rodada, data.get("anterior"),
                                   cenario, ferramentas, implementacao.executar_ciclo)
        return jsonify(**resultado, movimentos=movimentos_das_brancas(chess.Board(resultado["fen"])))
    except NotImplementedError as erro:
        return jsonify(detail=str(erro)), 422
    except Exception:
        app.logger.exception("Erro ao consultar o agente")
        return jsonify(detail="O agente não concluiu a resposta. Confira o terminal e tente novamente."), 503


def operacoes_do_tabuleiro(board):
    def simular(lance, casa_alvo):
        trial = board.copy()
        target = chess.parse_square(casa_alvo)
        trial.push(trial.parse_uci(lance))
        captures = [move.uci() for move in trial.legal_moves
                    if move.to_square == target and trial.is_capture(move)]
        return {"capturas": captures}

    def jogar(lance):
        if board.move_stack or lance not in movimentos_das_brancas(board):
            raise ValueError("Execute um único lance legal das brancas por rodada.")
        move = board.parse_uci(lance)
        board.push(move)
        played = [lance]
        if not board.is_game_over():
            leaf = MinMax().search(Position(board), start=1, m=2)
            while leaf.depth > 1:
                leaf = leaf.father_node
            reply = leaf.state.board.peek()
            board.push(reply)
            played.append(reply.uci())
        return played

    return simular, jogar


def validar_ferramenta(nome, ferramenta):
    if not isinstance(ferramenta, BaseTool) or ferramenta.name != nome:
        etapa = 1 if nome == "simular_lance" else 2
        raise NotImplementedError(f"TODO {etapa}: exponha {nome} com @tool e uma docstring em agente_aluno.py.")


def verificar_ferramenta(implementacao, etapa):
    board = chess.Board(CENARIOS["A"])
    inicial = board.copy()
    simulacao, jogada = implementacao.criar_ferramentas(*operacoes_do_tabuleiro(board))
    if etapa == "simular":
        validar_ferramenta("simular_lance", simulacao)
        resultado = simulacao.invoke({"lance": "c3e5", "casa_alvo": "d2"})
        if board != inicial or resultado != {"capturas": ["b4d2"]}:
            raise ValueError("Revise o TODO 1: a simulação deve devolver as capturas e preservar a posição.")
    else:
        validar_ferramenta("jogar_lance", jogada)
        resultado = jogada.invoke({"lance": "c3b4"})
        for movimento in ("c3b4", "c5b4"):
            inicial.push_uci(movimento)
        if board != inicial or resultado != ["c3b4", "c5b4"]:
            raise ValueError("Revise o TODO 2: a partida deve registrar o lance e a resposta das pretas.")
    print(f"OK: {etapa} em um tabuleiro de teste.")


def verificar_ciclo(implementacao):
    """Confere as três etapas do TODO 3 em A e B, com uma decisão fixa no lugar do modelo."""
    for posicao, capturas, lance in (("A", ["b4d2"], "c3b4"), ("B", [], "c3e5")):
        board = chess.Board(CENARIOS[posicao])
        inicial = board.fen()
        ferramentas = implementacao.criar_ferramentas(*operacoes_do_tabuleiro(board))
        for nome, ferramenta in zip(("simular_lance", "jogar_lance"), ferramentas, strict=True):
            validar_ferramenta(nome, ferramenta)
        simulacao, jogada = ferramentas
        chamadas, consultas = [], []

        def observada(ferramenta):
            return ferramenta.with_listeners(on_end=lambda chamada: chamadas.append(chamada.inputs))

        def decidir(observacao, criterio):
            consultas.append((observacao, criterio))
            return lance

        hipotese = {"lance": "c3e5", "casa_alvo": "d2"}
        observacao = implementacao.executar_ciclo("simular", {"hipotese": hipotese}, observada(simulacao), None)
        if chamadas != [hipotese] or observacao != {"capturas": capturas} or board.fen() != inicial:
            raise ValueError(f"Revise a etapa simular do TODO 3 (posição {posicao}): "
                             "passe a hipótese a ferramenta.invoke() uma vez e devolva a observação.")

        recomendado = implementacao.executar_ciclo("discutir", {"observacao": observacao}, None, decidir)
        if len(consultas) != 1 or consultas[0][0] != observacao or recomendado != lance:
            raise ValueError(f"Revise a etapa discutir do TODO 3 (posição {posicao}): "
                             "passe a observação e o critério a decidir() uma vez e devolva a recomendação.")
        criterio = consultas[0][1]
        if not isinstance(criterio, str) or not criterio.strip():
            raise ValueError("Revise a etapa discutir do TODO 3: escreva o critério em português.")
        if CASA_ESCRITA.search(criterio.casefold()) or LANCE_UCI.search(criterio.casefold()):
            raise ValueError("Revise o critério do TODO 3: ele deve servir em A e B, sem casa ou lance fixo.")

        chamadas.clear()
        lances = implementacao.executar_ciclo("jogar", {"lance_autorizado": lance}, observada(jogada), None)
        if chamadas != [{"lance": lance}] or not board.move_stack or lances != [m.uci() for m in board.move_stack]:
            raise ValueError(f"Revise a etapa jogar do TODO 3 (posição {posicao}): "
                             "passe o lance autorizado a ferramenta.invoke() uma vez e devolva o resultado.")
    print("OK: ciclo nas posições A e B, sem consultar o modelo.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Xadrez em janela com um agente local (versão anterior da atividade)")
    parser.add_argument("--modo", choices=IMPLEMENTACOES, default="referencia")
    parser.add_argument("--posicao", choices=CENARIOS, default="classico")
    parser.add_argument("--verificar", choices=("simular", "jogar", "ciclo"),
                        help="Testa um TODO sem abrir a janela nem consultar o modelo.")
    args = parser.parse_args()
    if args.verificar:
        try:
            implementacao = import_module(IMPLEMENTACOES[args.modo])
            if args.verificar == "ciclo":
                verificar_ciclo(implementacao)
            else:
                verificar_ferramenta(implementacao, args.verificar)
        except (NotImplementedError, ValueError) as erro:
            parser.exit(1, f"{erro}\n")
        raise SystemExit(0)
    app.config.update(MODO=args.modo, POSICAO=args.posicao)
    import webview

    webview.create_window("", app, width=1100, height=720,
                          min_size=(420, 520), background_color="#171717")
    webview.start(icon=str(ROOT / "pecas" / "tabuleiro.ico"))
