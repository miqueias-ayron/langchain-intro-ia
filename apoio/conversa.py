"""A conversa entre o olheiro e o agente."""
import os
from pathlib import Path

from dotenv import load_dotenv
from langchain_core.messages import AIMessage, HumanMessage
from langchain_core.tools import BaseTool
from openai import OpenAIError

from apoio.tabuleiro import Interrompido, descrever_fim

MODELO_PADRAO = "gpt-6-luna"

# A mensagem de sistema não muda enquanto o agente joga vários lances. Sem este aviso, ele pode confundir as posições.
AVISO_DA_POSICAO = (
    "Esta é a posição de quando o olheiro enviou a última mensagem. "
    "Se você jogar ou voltar lances agora, ela fica antiga: vale a última posição que uma ferramenta devolveu.\n"
)


def carregar_modelo(agente):
    """Lê a chave no .env e pede ao código do aluno que crie o modelo."""
    load_dotenv(Path(__file__).parents[1] / ".env")
    chave = os.getenv("OPENAI_KEY") or os.getenv("OPENAI_API_KEY")
    if not chave:
        raise SystemExit("Falta a chave. Preencha OPENAI_KEY no arquivo .env (modelo em .env.example).")
    nome = os.getenv("OPENAI_MODEL") or MODELO_PADRAO
    return agente.criar_modelo(nome, chave)


def montar_ferramentas(agente, partida):
    """Cria as ferramentas do aluno e confere se elas usam @tool."""
    ferramentas = agente.criar_ferramentas(partida.simular, partida.jogar, partida.voltar)
    simular_lance, jogar_lance = ferramentas[:2]
    if not isinstance(simular_lance, BaseTool):
        raise NotImplementedError("TODO 3: ponha @tool em simular_lance, em prototipo_aluno.py.")
    if not isinstance(jogar_lance, BaseTool):
        raise NotImplementedError("TODO 4: ponha @tool em jogar_lance, em prototipo_aluno.py.")
    if len(ferramentas) == 3 and not isinstance(ferramentas[2], BaseTool):
        raise NotImplementedError("Desafio: ponha @tool em voltar_lance, em prototipo_aluno.py.")
    # Se o modelo esquecer um argumento, ele recebe o erro como observação e pode corrigir.
    for ferramenta in ferramentas:
        ferramenta.handle_validation_error = True
    return list(ferramentas)


def responder(agente, modelo, partida, historico, mensagem):
    """Passa uma mensagem do olheiro pelo ciclo do agente. Devolve a resposta e o novo histórico."""
    partida.interrompida = False
    ferramentas = montar_ferramentas(agente, partida)
    mensagens = agente.montar_mensagens(AVISO_DA_POSICAO + partida.descrever(), historico, mensagem)
    try:
        resposta = agente.executar_ciclo(modelo, mensagens, ferramentas)
    except (Interrompido, KeyboardInterrupt):
        # O modelo pode ter feito um pedido que ficou sem observação. Guarde só um resumo do que houve.
        resposta = "Parei porque você interrompeu. A partida continua da posição atual."
        return resposta, historico + [HumanMessage(mensagem), AIMessage(resposta)]
    # A mensagem de sistema fica fora do histórico porque a posição muda a cada lance.
    return resposta, mensagens[1:]


def conversar(agente, modelo, partida):
    historico = []
    partida.desenhar()
    print("Escreva ao agente. Maiúsculas são as brancas. Ctrl+C interrompe o agente. Para sair, digite sair.")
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
    print(f"Partida encerrada. {descrever_fim(partida.board)}")
