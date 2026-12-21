"""A conversa entre o olheiro e o agente."""
import os
from pathlib import Path

from dotenv import load_dotenv
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.tools import BaseTool
from langchain_openai import ChatOpenAI
from openai import OpenAIError

INSTRUCOES = """Você joga xadrez de brancas e conversa em português com um olheiro humano.

Ao testar um lance:
- simular_lance informa as capturas das pretas sobre uma única casa. Uma lista vazia vale só para essa casa.
- Mover uma peça pode abrir uma linha contra outra que ficou parada. Confira a peça que se moveu, na casa de destino, e também a dama e as outras peças valiosas, cada uma na casa em que está.
- Se o olheiro perguntar por uma peça, use como casa_alvo a casa dela depois do lance.

Ao recomendar:
- Compare o que o lance ganha com o que as pretas podem capturar em resposta. Valores: peão 1, cavalo 3, bispo 3, torre 5, dama 9.
- Se o lance perde mais do que ganha, teste alternativas, inclusive capturar a peça que faz a ameaça.
- Afirme apenas o que as ferramentas mostraram e explique em poucas frases.

Chame jogar_lance somente quando a última mensagem do olheiro mandar jogar. Pedir simulação, recomendação ou explicação não autoriza o lance.
Se uma ferramenta devolver um erro, leia o motivo e corrija o pedido.
Escreva lances em UCI, como c3e5."""


def criar_modelo():
    load_dotenv(Path(__file__).parent / ".env")
    chave = os.getenv("OPENAI_KEY") or os.getenv("OPENAI_API_KEY")
    if not chave:
        raise SystemExit("Falta a chave. Preencha OPENAI_KEY no arquivo .env (modelo em .env.example).")
    nome = os.getenv("OPENAI_MODEL") or "gpt-6-luna"
    # Os modelos GPT-6 usam ferramentas pela Responses API da OpenAI.
    return ChatOpenAI(model=nome, api_key=chave, use_responses_api=True, timeout=60)


def montar_ferramentas(agente, partida):
    """Cria as ferramentas do aluno e confere se elas usam @tool."""
    simular_lance, jogar_lance = agente.criar_ferramentas(partida.simular, partida.jogar)
    if not isinstance(simular_lance, BaseTool):
        raise NotImplementedError("TODO 1: ponha @tool em simular_lance, em prototipo_aluno.py.")
    if not isinstance(jogar_lance, BaseTool):
        raise NotImplementedError("TODO 2: ponha @tool em jogar_lance, em prototipo_aluno.py.")
    # Se o modelo esquecer um argumento, ele recebe o erro como observação e pode corrigir.
    simular_lance.handle_validation_error = True
    jogar_lance.handle_validation_error = True
    return [simular_lance, jogar_lance]


def responder(agente, modelo, partida, historico, mensagem):
    """Passa uma mensagem do olheiro pelo ciclo do agente. Devolve a resposta e o novo histórico."""
    partida.ja_jogou = False
    ferramentas = montar_ferramentas(agente, partida)
    sistema = SystemMessage(f"{INSTRUCOES}\n\nPosição atual:\n{partida.descrever()}")
    mensagens = [sistema] + historico + [HumanMessage(mensagem)]
    resposta = agente.executar_ciclo(modelo, mensagens, ferramentas)
    # A mensagem de sistema fica fora do histórico porque a posição muda a cada lance.
    return resposta, mensagens[1:]


def confirmar_no_terminal(lance):
    resposta = input(f"  O agente quer jogar {lance}. Autoriza? [s/N] ")
    return resposta.strip().lower() in ["s", "sim"]


def conversar(agente, modelo, partida):
    historico = []
    partida.desenhar()
    print("Escreva ao agente. Maiúsculas são as brancas. Para sair, digite sair.")
    while not partida.board.is_game_over():
        mensagem = input("\nvocê> ").strip()
        if mensagem.lower() == "sair":
            return
        if not mensagem:
            continue
        posicao_anterior = partida.board.fen()
        try:
            resposta, historico = responder(agente, modelo, partida, historico, mensagem)
            print(f"\nagente> {resposta}")
        except OpenAIError as erro:
            print(f"\nA OpenAI não concluiu a resposta ({type(erro).__name__}). Confira a chave, o limite e a internet.")
        if partida.board.fen() != posicao_anterior:
            partida.desenhar()
    print(f"Partida encerrada: {partida.board.result()}.")
