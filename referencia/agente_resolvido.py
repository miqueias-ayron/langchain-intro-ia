"""Implementação completa para a demonstração e para a discussão após a oficina."""
from langchain.tools import tool


def criar_ferramentas(simular, jogar):
    @tool
    def simular_lance(lance: str, casa_alvo: str) -> dict:
        """Testa um lance UCI das brancas em uma cópia e lista capturas pretas sobre casa_alvo."""
        return simular(lance, casa_alvo)

    @tool
    def jogar_lance(lance: str) -> list[str]:
        """Executa um lance UCI legal das brancas e a resposta das pretas quando o olheiro pede para jogar."""
        return jogar(lance)

    return simular_lance, jogar_lance


def executar_ciclo(etapa, contexto, ferramenta, decidir):
    if etapa == "simular":
        return ferramenta.invoke(contexto["hipotese"])
    if etapa == "discutir":
        criterio = ("Se as pretas podem capturar a peça protegida, o lance testado é ruim: proteja o alvo capturando "
                    "o agressor. Se não há captura, efetue o lance testado e ganhe o material.")
        return decidir(contexto["observacao"], criterio)
    return ferramenta.invoke({"lance": contexto["lance_autorizado"]})
