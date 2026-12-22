"""Solução dos sete passos do roteiro e do desafio opcional."""
from langchain.messages import HumanMessage, SystemMessage
from langchain.tools import tool
from langchain_openai import ChatOpenAI

INSTRUCOES = """Você joga xadrez de brancas e conversa em português com um olheiro humano.

Ao testar um lance:
- simular_lance informa as capturas das pretas sobre uma única casa. Uma lista vazia vale só para essa casa.
- Mover uma peça pode abrir uma linha contra outra que ficou parada. Confira a peça que se moveu, na casa de destino, e também a dama e as outras peças valiosas, cada uma na casa em que está.
- Se o olheiro perguntar por uma peça, use como casa_alvo a casa dela depois do lance.

Ao recomendar:
- Compare o que o lance ganha com o que as pretas podem capturar em resposta. Valores: peão 1, cavalo 3, bispo 3, torre 5, dama 9.
- Se o lance perde mais do que ganha, teste alternativas, inclusive capturar a peça que faz a ameaça.
- Afirme apenas o que as ferramentas mostraram e explique em poucas frases.

Ao jogar:
- Chame jogar_lance somente quando a última mensagem do olheiro mandar jogar. Pedir simulação, recomendação ou explicação não é mandar jogar.
- Jogue a quantidade de lances que ele pediu. Se ele pedir para seguir até o final, continue até a partida terminar, sem parar para perguntar.
- Teste antes de cada lance, também no meio de uma sequência.
- Depois de cada lance, vale a posição que jogar_lance devolveu.

Se uma ferramenta devolver um erro, leia o motivo e corrija o pedido.
Escreva lances em UCI, como c3e5."""


def criar_modelo(nome, chave):
    return ChatOpenAI(model=nome, api_key=chave)


def montar_mensagens(posicao, historico, mensagem):
    sistema = SystemMessage(f"{INSTRUCOES}\n\nPosição atual:\n{posicao}")
    return [sistema] + historico + [HumanMessage(mensagem)]


def criar_ferramentas(simular, jogar, voltar):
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
        """Joga um lance UCI das brancas na partida real. As pretas respondem em seguida.

        Devolve os lances feitos e a posição que passa a valer.
        Use somente quando o olheiro mandar jogar. Para jogar vários lances, use uma vez para cada um.
        """
        return jogar(lance)

    # Desafio opcional.
    @tool
    def voltar_lance() -> dict:
        """Desfaz o último lance das brancas na partida real e a resposta das pretas.

        Devolve os lances desfeitos e a posição que passa a valer.
        Use somente quando o olheiro pedir para voltar ou desfazer. Cada uso volta uma jogada.
        """
        return voltar()

    return simular_lance, jogar_lance, voltar_lance


def ligar_ferramentas(modelo, ferramentas):
    return modelo.bind_tools(ferramentas)


def executar_chamadas(resposta, ferramentas):
    ferramentas_por_nome = {ferramenta.name: ferramenta for ferramenta in ferramentas}
    return [ferramentas_por_nome[chamada["name"]].invoke(chamada) for chamada in resposta.tool_calls]


def executar_ciclo(modelo, mensagens, ferramentas, max_passos=100):
    modelo_com_ferramentas = ligar_ferramentas(modelo, ferramentas)
    for _ in range(max_passos):
        resposta = modelo_com_ferramentas.invoke(mensagens)
        mensagens.append(resposta)
        if not resposta.tool_calls:
            return resposta.text
        observacoes = executar_chamadas(resposta, ferramentas)
        mensagens.extend(observacoes)
    return "Parei no limite de passos sem chegar a uma resposta."
