"""Seu agente. Complete os sete TODOs na ordem, seguindo o guia:
https://miqueias-ayron.github.io/langchain-intro-ia/

Depois de cada um, confira só aquele passo (não usa chave nem internet):
    uv run --locked prototipo.py --verificar modelo
Os passos são: modelo, mensagens, simular, jogar, ligar, observar, ciclo. Para conferir todos, use tudo.
"""
from langchain.messages import HumanMessage, SystemMessage
from langchain.tools import tool
from langchain_openai import ChatOpenAI

# TODO 2 · mensagens (parte 1): escreva as instruções do agente.
# Quem ele é, como decide, quando pode jogar e quando deve continuar jogando.
INSTRUCOES = """
"""


def criar_modelo(nome, chave):
    # TODO 1 · modelo: crie a conexão com o modelo da OpenAI.
    # Devolva um ChatOpenAI com model=nome e api_key=chave.
    raise NotImplementedError("TODO 1: complete criar_modelo em prototipo_aluno.py.")


def montar_mensagens(posicao, historico, mensagem):
    # TODO 2 · mensagens (parte 2): monte tudo o que o modelo vai ler nesta consulta.
    # Devolva uma lista nova, nesta ordem:
    #   uma SystemMessage com INSTRUCOES e o texto de posicao;
    #   as mensagens de historico, que já é uma lista;
    #   uma HumanMessage com a mensagem do olheiro.
    raise NotImplementedError("TODO 2: complete montar_mensagens em prototipo_aluno.py.")


def criar_ferramentas(simular, jogar, voltar):
    # simular, jogar e voltar chegam prontas: são funções que consultam e mudam o tabuleiro.
    # Seu trabalho é apresentá-las ao modelo como ferramentas.

    # TODO 3 · simular: dê ao agente um jeito de testar um lance sem jogar.
    # Ponha @tool na função, escreva a docstring que o modelo vai ler
    # e devolva simular(lance, casa_alvo).
    def simular_lance(lance: str, casa_alvo: str) -> dict:
        raise NotImplementedError("TODO 3: complete simular_lance em prototipo_aluno.py.")

    # TODO 4 · jogar: dê ao agente um jeito de agir na partida real.
    # Ponha @tool, avise na docstring que o lance é definitivo e quando usá-lo,
    # e devolva jogar(lance).
    def jogar_lance(lance: str) -> dict:
        raise NotImplementedError("TODO 4: complete jogar_lance em prototipo_aluno.py.")

    # DESAFIO OPCIONAL · voltar: depois dos sete passos, crie a ferramenta voltar_lance.
    # Ela não recebe argumentos, devolve voltar() e entra no fim do return.

    return simular_lance, jogar_lance


def ligar_ferramentas(modelo, ferramentas):
    # TODO 5 · ligar: conte ao modelo quais ferramentas existem.
    # Devolva o resultado de modelo.bind_tools(...).
    raise NotImplementedError("TODO 5: complete ligar_ferramentas em prototipo_aluno.py.")


def executar_chamadas(resposta, ferramentas):
    # TODO 6 · observar: execute o que o modelo pediu.
    # Para cada chamada em resposta.tool_calls, ache a ferramenta com o nome chamada["name"]
    # e use ferramenta.invoke(chamada). Devolva a lista de resultados, na mesma ordem.
    raise NotImplementedError("TODO 6: complete executar_chamadas em prototipo_aluno.py.")


def executar_ciclo(modelo, mensagens, ferramentas, max_passos=100):
    # TODO 7 · ciclo: junte tudo e repita até o modelo responder.
    # Use ligar_ferramentas uma vez. Depois, no máximo max_passos vezes:
    #   invoque o modelo ligado com mensagens e acrescente a resposta à lista;
    #   se ela não tiver tool_calls, devolva resposta.text;
    #   se tiver, acrescente à lista as observações de executar_chamadas.
    # Se os passos acabarem, devolva um aviso em texto.
    raise NotImplementedError("TODO 7: complete executar_ciclo em prototipo_aluno.py.")
