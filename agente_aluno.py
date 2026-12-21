"""Complete os três TODOs. Comece por oficina/roteiro.md."""
from langchain.tools import tool


def criar_ferramentas(simular, jogar):
    # TODO 1: exponha a simulação com @tool. Descreva seu contrato na docstring
    # e devolva o resultado da operação simular(lance, casa_alvo).
    def simular_lance(lance: str, casa_alvo: str) -> dict:
        raise NotImplementedError("TODO 1: complete a ferramenta simular_lance em agente_aluno.py.")

    # TODO 2: exponha a jogada real com @tool. Descreva o efeito no turno
    # e delegue a operação a jogar(lance).
    def jogar_lance(lance: str) -> list[str]:
        raise NotImplementedError("TODO 2: complete a ferramenta jogar_lance em agente_aluno.py.")

    return simular_lance, jogar_lance


def executar_ciclo(etapa, contexto, ferramenta, decidir):
    # TODO 3: implemente as etapas "simular", "discutir" e "jogar".
    # Discuta com decidir(observacao, criterio) e use .invoke() nas outras duas etapas.
    # As chaves de contexto e o retorno de cada etapa estão no roteiro.
    raise NotImplementedError("TODO 3: complete o ciclo da rodada em agente_aluno.py.")
