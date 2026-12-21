"""Seu agente. Complete os cinco TODOs na ordem, seguindo oficina/roteiro.md.

Depois de cada um, confira só aquele passo (não usa chave nem internet):
    uv run --locked prototipo.py --modo aluno --verificar simular
Os passos são: simular, jogar, ligar, observar, ciclo. Para conferir todos, use tudo.
"""
from langchain.tools import tool


def criar_ferramentas(simular, jogar):
    # simular e jogar chegam prontas: são funções que consultam e mudam o tabuleiro.
    # Seu trabalho é apresentá-las ao modelo como ferramentas.

    # TODO 1 · simular: dê ao agente um jeito de testar um lance sem jogar.
    # Ponha @tool na função, escreva a docstring que o modelo vai ler
    # e devolva simular(lance, casa_alvo).
    def simular_lance(lance: str, casa_alvo: str) -> dict:
        raise NotImplementedError("TODO 1: complete simular_lance em prototipo_aluno.py.")

    # TODO 2 · jogar: dê ao agente um jeito de agir na partida real.
    # Ponha @tool, avise na docstring que o lance é definitivo e quando usá-lo,
    # e devolva jogar(lance).
    def jogar_lance(lance: str) -> dict:
        raise NotImplementedError("TODO 2: complete jogar_lance em prototipo_aluno.py.")

    return simular_lance, jogar_lance


def ligar_ferramentas(modelo, ferramentas):
    # TODO 3 · ligar: conte ao modelo quais ferramentas existem.
    # Devolva o resultado de modelo.bind_tools(...).
    raise NotImplementedError("TODO 3: complete ligar_ferramentas em prototipo_aluno.py.")


def executar_chamadas(resposta, ferramentas):
    # TODO 4 · observar: execute o que o modelo pediu.
    # Para cada chamada em resposta.tool_calls, ache a ferramenta com o nome chamada["name"]
    # e use ferramenta.invoke(chamada). Devolva a lista de resultados, na mesma ordem.
    raise NotImplementedError("TODO 4: complete executar_chamadas em prototipo_aluno.py.")


def executar_ciclo(modelo, mensagens, ferramentas, max_passos=8):
    # TODO 5 · ciclo: junte tudo e repita até o modelo responder.
    # Use ligar_ferramentas uma vez. Depois, no máximo max_passos vezes:
    #   invoque o modelo ligado com mensagens e acrescente a resposta à lista;
    #   se ela não tiver tool_calls, devolva resposta.text;
    #   se tiver, acrescente à lista as observações de executar_chamadas.
    # Se os passos acabarem, devolva um aviso em texto.
    raise NotImplementedError("TODO 5: complete executar_ciclo em prototipo_aluno.py.")
