"""Exercício da versão anterior, em janela. A atividade atual está em oficina/roteiro.md e usa prototipo_aluno.py."""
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
    # As entradas são contexto["hipotese"], contexto["observacao"] e contexto["lance_autorizado"].
    raise NotImplementedError("TODO 3: complete o ciclo da rodada em agente_aluno.py.")
