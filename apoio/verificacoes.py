"""Confere cada passo do roteiro sem chave e sem internet."""
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage
from langchain_core.tools import BaseTool
from langchain_openai import ChatOpenAI

from apoio.conversa import montar_ferramentas
from apoio.tabuleiro import Partida

TESTAR_TORRE = {"lance": "c3e5", "casa_alvo": "d2"}
TESTAR_BISPO = {"lance": "c3b4", "casa_alvo": "d2"}


class ModeloFalso:
    """Faz o papel do modelo: devolve respostas prontas, na ordem, e guarda o que recebeu."""

    def __init__(self, respostas):
        self.respostas = respostas
        self.consultas = []
        self.ferramentas = []

    def bind_tools(self, ferramentas):
        ligado = ModeloFalso(self.respostas)
        ligado.consultas = self.consultas
        ligado.ferramentas = ferramentas
        return ligado

    def invoke(self, mensagens):
        if not self.ferramentas:
            raise ValueError("Revise o TODO 7: invoque o modelo devolvido por ligar_ferramentas.")
        if len(self.consultas) == len(self.respostas):
            raise ValueError("Revise o TODO 7: pare quando não houver tool_calls ou no limite de passos.")
        resposta = self.respostas[len(self.consultas)]
        self.consultas.append(list(mensagens))
        return resposta


def pedido(nome, argumentos, identificador):
    """Uma chamada de ferramenta, no formato que o LangChain entrega em tool_calls."""
    return {"name": nome, "args": argumentos, "id": identificador}


def sempre_autorizar(lance):
    return True


def conferir(condicao, orientacao):
    if not condicao:
        raise ValueError(f"Revise o {orientacao}")


def observacoes(mensagens):
    """Junta o conteúdo de cada ToolMessage pelo id do pedido."""
    encontradas = {}
    for mensagem in mensagens:
        if isinstance(mensagem, ToolMessage):
            encontradas[mensagem.tool_call_id] = mensagem.content
    return encontradas


def mostrar_ferramenta(ferramenta):
    print(f"  Nome: {ferramenta.name}")
    print(f"  Argumentos: {', '.join(ferramenta.args)}")
    print(f"  Descrição que o modelo vai ler:\n{ferramenta.description}")


def verificar_modelo(agente):
    modelo = agente.criar_modelo("modelo-de-teste", "chave-de-teste")
    conferir(isinstance(modelo, ChatOpenAI), "TODO 1: devolva um ChatOpenAI.")
    conferir(modelo.model_name == "modelo-de-teste", "TODO 1: use model=nome.")
    conferir(modelo.openai_api_key.get_secret_value() == "chave-de-teste", "TODO 1: use api_key=chave.")
    print("  ChatOpenAI criado com o nome e a chave recebidos. Nada foi enviado à OpenAI.")


def verificar_mensagens(agente):
    historico = [HumanMessage("Oi."), AIMessage("Olá! Vamos jogar?")]
    mensagens = agente.montar_mensagens("Dama em d2.", historico, "Vale pegar a torre?")
    conferir(agente.INSTRUCOES.strip() != "", "TODO 2: escreva o texto de INSTRUCOES.")
    conferir(isinstance(mensagens, list) and len(mensagens) == 4,
             "TODO 2: devolva uma lista com a SystemMessage, o histórico e a HumanMessage.")
    sistema = mensagens[0]
    conferir(isinstance(sistema, SystemMessage), "TODO 2: a primeira mensagem é a SystemMessage.")
    conferir(agente.INSTRUCOES.strip() in sistema.content and "Dama em d2." in sistema.content,
             "TODO 2: a SystemMessage precisa ter INSTRUCOES e a posição.")
    conferir(mensagens[1:3] == historico, "TODO 2: mantenha o histórico inteiro, na ordem, depois da SystemMessage.")
    conferir(isinstance(mensagens[3], HumanMessage) and mensagens[3].content == "Vale pegar a torre?",
             "TODO 2: a última mensagem é a HumanMessage do olheiro.")
    conferir(len(historico) == 2, "TODO 2: crie uma lista nova em vez de mudar historico.")
    for mensagem in mensagens:
        print(f"  {type(mensagem).__name__}: {len(mensagem.content)} caracteres")


def verificar_simular(agente):
    partida = Partida("A", sempre_autorizar)
    inicio = partida.board.fen()
    simular_lance = agente.criar_ferramentas(partida.simular, partida.jogar, partida.voltar)[0]
    conferir(isinstance(simular_lance, BaseTool), "TODO 3: ponha @tool e uma docstring em simular_lance.")
    resultado = simular_lance.invoke(TESTAR_TORRE)
    conferir(resultado == {"capturas": ["b4d2"]}, "TODO 3: devolva o resultado de simular(lance, casa_alvo).")
    conferir(partida.board.fen() == inicio, "TODO 3: a simulação não pode mudar a partida.")
    mostrar_ferramenta(simular_lance)


def verificar_jogar(agente):
    partida = Partida("A", sempre_autorizar)
    jogar_lance = agente.criar_ferramentas(partida.simular, partida.jogar, partida.voltar)[1]
    conferir(isinstance(jogar_lance, BaseTool), "TODO 4: ponha @tool e uma docstring em jogar_lance.")
    resultado = jogar_lance.invoke({"lance": "c3b4"})
    conferir(resultado == {"lances": ["c3b4", "c5b4"], "fen": partida.board.fen()},
             "TODO 4: devolva o resultado de jogar(lance).")
    mostrar_ferramenta(jogar_lance)


def verificar_ligar(agente):
    partida = Partida("A", sempre_autorizar)
    ferramentas = montar_ferramentas(agente, partida)
    modelo = ModeloFalso([AIMessage("", tool_calls=[pedido("simular_lance", TESTAR_TORRE, "id-1")])])
    ligado = agente.ligar_ferramentas(modelo, ferramentas)
    conferir(isinstance(ligado, ModeloFalso) and ligado.ferramentas == ferramentas,
             "TODO 5: devolva o resultado de modelo.bind_tools(ferramentas).")
    resposta = ligado.invoke([HumanMessage("Vale pegar a torre?")])
    print(f"  O modelo pediu, e nada foi executado ainda:\n  {resposta.tool_calls}")


def verificar_observar(agente):
    partida = Partida("A", sempre_autorizar)
    ferramentas = montar_ferramentas(agente, partida)
    resposta = AIMessage("", tool_calls=[
        pedido("simular_lance", TESTAR_TORRE, "id-1"),
        pedido("simular_lance", TESTAR_BISPO, "id-2"),
    ])
    resultado = agente.executar_chamadas(resposta, ferramentas)
    conferir(isinstance(resultado, list) and len(resultado) == 2,
             "TODO 6: devolva uma lista com um resultado para cada item de resposta.tool_calls.")
    for item in resultado:
        conferir(isinstance(item, ToolMessage),
                 "TODO 6: passe a chamada inteira, invoke(chamada), para receber uma ToolMessage.")
    esperado = {"id-1": '{"capturas": ["b4d2"]}', "id-2": '{"capturas": []}'}
    conferir(observacoes(resultado) == esperado, "TODO 6: execute cada chamada com os argumentos dela.")
    for item in resultado:
        print(f"  ToolMessage: tool_call_id={item.tool_call_id}, content={item.content}")


def rodar_ciclo(agente, respostas, max_passos=8):
    partida = Partida("A", sempre_autorizar)
    ferramentas = montar_ferramentas(agente, partida)
    modelo = ModeloFalso(respostas)
    mensagens = [SystemMessage("Teste."), HumanMessage("Teste.")]
    texto = agente.executar_ciclo(modelo, mensagens, ferramentas, max_passos)
    return texto, mensagens, modelo.consultas


def verificar_ciclo(agente):
    pedir_teste = AIMessage("", tool_calls=[pedido("simular_lance", TESTAR_TORRE, "id-1")])
    pedir_lance = AIMessage("", tool_calls=[pedido("jogar_lance", {"lance": "c3b4"}, "id-2")])

    # Sem pedido de ferramenta: responde direto.
    texto, mensagens, consultas = rodar_ciclo(agente, [AIMessage("Olá!")])
    conferir(texto == "Olá!", "TODO 7: sem tool_calls, devolva resposta.text.")
    conferir(isinstance(mensagens[-1], AIMessage), "TODO 7: acrescente a resposta do modelo a mensagens.")

    # Testa, joga e responde: cada observação precisa chegar à consulta seguinte.
    texto, mensagens, consultas = rodar_ciclo(agente, [pedir_teste, pedir_lance, AIMessage("Joguei c3b4.")])
    conferir(len(consultas) == 3, "TODO 7: depois das observações, consulte o modelo de novo.")
    conferir(pedir_teste in consultas[1], "TODO 7: acrescente a resposta a mensagens antes das observações.")
    conferir("b4d2" in observacoes(consultas[1]).get("id-1", ""), "TODO 7: acrescente as observações a mensagens.")
    conferir("c5b4" in observacoes(consultas[2]).get("id-2", ""), "TODO 7: acrescente as observações a mensagens.")
    conferir(texto == "Joguei c3b4.", "TODO 7: devolva o texto da última resposta.")

    # O modelo nunca para de pedir: o limite precisa encerrar.
    texto, mensagens, consultas = rodar_ciclo(agente, [pedir_teste, pedir_teste, pedir_teste], max_passos=3)
    conferir(len(consultas) == 3, "TODO 7: consulte o modelo até max_passos vezes.")
    conferir(isinstance(texto, str) and texto != "", "TODO 7: no limite de passos, devolva um aviso em texto.")
    print("  Respondeu direto, usou ferramentas e parou no limite.")


def verificar_voltar(agente):
    partida = Partida("A", sempre_autorizar)
    inicio = partida.board.fen()
    ferramentas = montar_ferramentas(agente, partida)
    conferir(len(ferramentas) == 3, "desafio: crie voltar_lance e inclua no return de criar_ferramentas.")
    voltar_lance = ferramentas[2]
    conferir(voltar_lance.name == "voltar_lance", "desafio: dê à função o nome voltar_lance.")
    partida.jogar("c3b4")
    resultado = voltar_lance.invoke({})
    conferir(isinstance(resultado, dict) and "desfeitos" in resultado, "desafio: devolva o resultado de voltar().")
    conferir(partida.board.fen() == inicio, "desafio: chame voltar() uma vez só.")
    mostrar_ferramenta(voltar_lance)


VERIFICACOES = {
    "modelo": verificar_modelo,
    "mensagens": verificar_mensagens,
    "simular": verificar_simular,
    "jogar": verificar_jogar,
    "ligar": verificar_ligar,
    "observar": verificar_observar,
    "ciclo": verificar_ciclo,
    "voltar": verificar_voltar,
}


def verificar(agente, passo):
    if passo == "tudo":
        for nome in VERIFICACOES:
            if nome != "voltar":  # O desafio é opcional.
                verificar(agente, nome)
        print("Agente completo. Agora converse com ele: uv run --locked prototipo.py --posicao A")
    else:
        VERIFICACOES[passo](agente)
        print(f"OK: {passo}")
