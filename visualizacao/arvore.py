"""Mostra em uma janela tudo o que o MinMax gera antes de escolher um lance das brancas."""
import chess
from flask import Flask, jsonify, send_from_directory

from apoio.tabuleiro import POSICOES, Estado, buscar_com_minmax
from visualizacao.janela import PASTA, descrever_movimento, mostrar, servir_arquivos


def descrever_no(board, filho):
    """Um estado gerado a partir de board: o lance, a posição e o saldo de material."""
    dados = descrever_movimento(board, filho.board.peek())
    dados["fen"] = filho.board.fen()
    dados["saldo"] = filho.cost()
    return dados


def montar_arvore(board):
    """Gera os lances das brancas e as respostas das pretas, com os mesmos estados da busca."""
    lances = []
    for filho in Estado(board, {"estados": 0}).successors():
        lance = descrever_no(board, filho)
        lance["respostas"] = [descrever_no(filho.board, neto) for neto in filho.successors()]
        # As pretas respondem com o lance que deixa o menor saldo para as brancas.
        lance["saldo_com_resposta"] = min([resposta["saldo"] for resposta in lance["respostas"]], default=lance["saldo"])
        lances.append(lance)
    return lances


def criar_app_da_arvore(posicao):
    app = Flask(__name__, static_folder=None)
    servir_arquivos(app)

    @app.get("/")
    def pagina():
        return send_from_directory(PASTA, "arvore.html")

    @app.get("/dados")
    def dados():
        board = chess.Board(POSICOES[posicao])
        return jsonify(
            fen=board.fen(),
            saldo=Estado(board, {"estados": 0}).cost(),
            buscas=[buscar_com_minmax(board, 1), buscar_com_minmax(board, 2)],
            lances=montar_arvore(board),
        )

    return app


def abrir_arvore(posicao):
    mostrar(criar_app_da_arvore(posicao), "Árvore do MinMax")
