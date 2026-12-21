"""Solução do protótipo com ChatOpenAI e bind_tools."""
from langchain.tools import tool


def criar_ferramentas(simular, jogar):
    @tool
    def simular_lance(lance: str, casa_alvo: str) -> dict:
        """Testa um lance UCI das brancas em uma cópia do tabuleiro, sem mudar a partida.

        Devolve as capturas que as pretas teriam sobre casa_alvo logo depois. Para conferir
        uma peça que se move, use a casa de destino dela como casa_alvo.
        """
        return simular(lance, casa_alvo)

    @tool
    def jogar_lance(lance: str) -> dict:
        """Joga um lance UCI das brancas na partida real e devolve também a resposta das pretas.

        Use somente quando o olheiro pedir para jogar.
        """
        return jogar(lance)

    return simular_lance, jogar_lance


def executar_ciclo(modelo, mensagens, ferramentas, max_passos=8):
    agente = modelo.bind_tools(ferramentas)
    por_nome = {ferramenta.name: ferramenta for ferramenta in ferramentas}
    for _ in range(max_passos):
        resposta = agente.invoke(mensagens)
        mensagens.append(resposta)
        if not resposta.tool_calls:
            return resposta.text
        for chamada in resposta.tool_calls:
            mensagens.append(por_nome[chamada["name"]].invoke(chamada))
    return "Parei no limite de passos sem chegar a uma resposta."
