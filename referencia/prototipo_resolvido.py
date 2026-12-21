"""Solução dos cinco passos do roteiro."""
from langchain.tools import tool


def criar_ferramentas(simular, jogar):
    @tool
    def simular_lance(lance: str, casa_alvo: str) -> dict:
        """Testa um lance UCI das brancas em uma cópia do tabuleiro, sem mudar a partida.

        Devolve as capturas que as pretas teriam sobre casa_alvo logo depois do lance.
        casa_alvo é a casa da peça que você quer proteger, como a dama, e não
        necessariamente a casa de destino do lance.
        """
        return simular(lance, casa_alvo)

    @tool
    def jogar_lance(lance: str) -> dict:
        """Joga um lance UCI das brancas na partida real e devolve também a resposta das pretas.

        Use somente quando o olheiro mandar jogar.
        """
        return jogar(lance)

    return simular_lance, jogar_lance


def ligar_ferramentas(modelo, ferramentas):
    return modelo.bind_tools(ferramentas)


def executar_chamadas(resposta, ferramentas):
    ferramentas_por_nome = {ferramenta.name: ferramenta for ferramenta in ferramentas}
    return [ferramentas_por_nome[chamada["name"]].invoke(chamada) for chamada in resposta.tool_calls]


def executar_ciclo(modelo, mensagens, ferramentas, max_passos=8):
    modelo_com_ferramentas = ligar_ferramentas(modelo, ferramentas)
    for _ in range(max_passos):
        resposta = modelo_com_ferramentas.invoke(mensagens)
        mensagens.append(resposta)
        if not resposta.tool_calls:
            return resposta.text
        observacoes = executar_chamadas(resposta, ferramentas)
        mensagens.extend(observacoes)
    return "Parei no limite de passos sem chegar a uma resposta."
