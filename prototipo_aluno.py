"""Complete os três TODOs. Verifique cada um com uv run --locked prototipo.py --modo aluno --verificar ..."""
from langchain.tools import tool


def criar_ferramentas(simular, jogar):
    # TODO 1: exponha a simulação com @tool. O modelo lê a docstring para decidir
    # quando usá-la. Devolva o resultado de simular(lance, casa_alvo).
    def simular_lance(lance: str, casa_alvo: str) -> dict:
        raise NotImplementedError("TODO 1: complete simular_lance em prototipo_aluno.py.")

    # TODO 2: exponha a jogada real com @tool. Descreva o efeito na partida
    # e devolva o resultado de jogar(lance).
    def jogar_lance(lance: str) -> dict:
        raise NotImplementedError("TODO 2: complete jogar_lance em prototipo_aluno.py.")

    return simular_lance, jogar_lance


def executar_ciclo(modelo, mensagens, ferramentas, max_passos=8):
    # TODO 3: escreva o ciclo ReAct.
    # 1. Ligue as ferramentas com modelo.bind_tools(ferramentas), que devolve outro modelo.
    # 2. Repita até max_passos vezes: invoque esse modelo com mensagens e acrescente a resposta à lista.
    # 3. Se resposta.tool_calls estiver vazia, devolva resposta.text.
    # 4. Senão, para cada chamada, ache a ferramenta por chamada["name"], execute
    #    ferramenta.invoke(chamada) e acrescente a observação (uma ToolMessage) à lista.
    # 5. Se os passos acabarem, devolva um aviso em texto.
    raise NotImplementedError("TODO 3: complete executar_ciclo em prototipo_aluno.py.")
