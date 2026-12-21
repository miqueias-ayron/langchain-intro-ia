"""Coloca MinMax e ReAct no lugar das brancas, nas mesmas posições."""
import chess
from langchain_core.messages import AIMessage

from apoio.conversa import carregar_modelo, responder
from apoio.tabuleiro import POSICOES, Partida, buscar_com_minmax, descrever_busca


def sempre_autorizar(lance):
    return True


def decidir_com_react(agente, modelo, posicao, pedido):
    """O agente escolhe e joga em uma partida nova. O lance jogado é a decisão dele."""
    partida = Partida(posicao, sempre_autorizar)
    _, historico = responder(agente, modelo, partida, [], f"{pedido} Escolha o lance e jogue agora.")
    lance = None
    testados = []
    for passo in partida.passos:
        if "erro" in passo["resultado"]:
            continue
        if passo["ferramenta"] == "simular_lance":
            testados.append(passo["argumentos"]["lance"])
        elif passo["ferramenta"] == "jogar_lance":
            lance = passo["argumentos"]["lance"]
    consultas = [mensagem for mensagem in historico if isinstance(mensagem, AIMessage)]
    return {"lance": lance, "testados": testados, "consultas": len(consultas)}


def comparar(agente, pedido, repeticoes):
    print("MinMax · recebe só o tabuleiro e gera todos os sucessores até a profundidade")
    for posicao in ["A", "B"]:
        for profundidade in [1, 2]:
            busca = buscar_com_minmax(chess.Board(POSICOES[posicao]), profundidade)
            print(f"  {posicao}  {descrever_busca(busca)}")

    print(f"\nReAct · recebe também o pedido “{pedido}” e testa o que escolher")
    modelo = carregar_modelo(agente)
    for posicao in ["A", "B"]:
        for _ in range(repeticoes):
            decisao = decidir_com_react(agente, modelo, posicao, pedido)
            lance = decisao["lance"] or "não jogou"
            testados = ", ".join(decisao["testados"]) or "nenhum lance"
            print(f"  {posicao}  {lance} · testou {testados} · {decisao['consultas']} consultas ao modelo")
