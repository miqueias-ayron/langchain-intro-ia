"""Protótipo no terminal: o modelo escolhe as ferramentas e o aluno escreve o ciclo ReAct."""
import argparse
import json
import os
from concurrent.futures import ThreadPoolExecutor
from importlib import import_module
from pathlib import Path
from typing import Any

import chess
from aigyminsper.search.search_algorithms import MinMax
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from langchain_core.tools import BaseTool

ROOT = Path(__file__).resolve().parent
IMPLEMENTACOES = {"referencia": "referencia.prototipo_resolvido", "aluno": "prototipo_aluno"}
MODELO_PADRAO = "gpt-6-luna"
PEDIDO_PADRAO = "Quero o melhor lance para as brancas."
CENARIOS = {
    "A": "6k1/8/5p2/2p1r3/1b6/2B5/3Q4/6K1 w - - 0 1",
    "B": "6k1/4b3/5p2/2p1r3/8/2B5/3Q4/6K1 w - - 0 1",
    "classico": chess.STARTING_FEN,
}
NOMES = {chess.PAWN: "peão", chess.KNIGHT: "cavalo", chess.BISHOP: "bispo",
         chess.ROOK: "torre", chess.QUEEN: "dama", chess.KING: "rei"}
VALORES = {chess.PAWN: 1, chess.KNIGHT: 3, chess.BISHOP: 3, chess.ROOK: 5, chess.QUEEN: 9}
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


class Posicao:
    """Estado da busca, avaliado por material. gerados conta os estados criados na árvore."""

    def __init__(self, board, gerados=None):
        self.board = board
        self.gerados = [0] if gerados is None else gerados

    def successors(self):
        for move in sorted(self.board.legal_moves, key=lambda item: item.uci()):
            filho = self.board.copy()
            filho.push(move)
            self.gerados[0] += 1
            yield Posicao(filho, self.gerados)

    def is_goal(self):
        return self.board.is_game_over()

    def cost(self):
        fim = self.board.outcome()
        if fim:
            return {None: 0, True: 10000, False: -10000}[fim.winner]
        return sum(valor * (len(self.board.pieces(peca, True)) - len(self.board.pieces(peca, False)))
                   for peca, valor in VALORES.items())


def buscar(board, profundidade=2):
    """MinMax para o lado da vez. O saldo é sempre das brancas, em pontos de material."""
    raiz = Posicao(board)
    folha = MinMax().search(raiz, start=0 if board.turn == chess.WHITE else 1, m=profundidade)
    saldo = folha.state.cost()
    while folha.depth > 1:
        folha = folha.father_node
    return {"lance": folha.state.board.peek().uci(), "profundidade": profundidade,
            "estados": raiz.gerados[0], "saldo": saldo}


def operacoes_da_mensagem(board, confirmar, mostrar=lambda *_: None):
    """Operações para uma mensagem do olheiro. Erros voltam como observação para o modelo."""
    jogou = False

    def ler_lance(lance):
        move = next((m for m in board.legal_moves if m.uci() == lance), None)
        if move is None:
            raise ValueError(f"{lance} não é um lance legal das brancas nesta posição.")
        return move

    def simular(lance, casa_alvo):
        try:
            if board.turn != chess.WHITE:
                raise ValueError("Não é a vez das brancas.")
            if casa_alvo not in chess.SQUARE_NAMES:
                raise ValueError(f"{casa_alvo} não é uma casa do tabuleiro.")
            copia = board.copy()
            copia.push(ler_lance(lance))
            alvo = chess.parse_square(casa_alvo)
            resultado = {"capturas": [m.uci() for m in copia.legal_moves
                                      if m.to_square == alvo and copia.is_capture(m)]}
        except ValueError as erro:
            resultado = {"erro": str(erro)}
        mostrar("simular_lance", {"lance": lance, "casa_alvo": casa_alvo}, resultado)
        return resultado

    def jogar(lance):
        nonlocal jogou
        busca = None
        try:
            if jogou:
                raise ValueError("Já houve um lance nesta mensagem. Espere o olheiro.")
            move = ler_lance(lance)
            if not confirmar(lance):
                raise ValueError("O olheiro não autorizou o lance.")
            jogou = True
            board.push(move)
            lances = [lance]
            if not board.is_game_over():
                busca = buscar(board)
                board.push_uci(busca["lance"])
                lances.append(busca["lance"])
            resultado = {"lances": lances, "fen": board.fen()}
        except ValueError as erro:
            resultado = {"erro": str(erro)}
        mostrar("jogar_lance", {"lance": lance}, resultado)
        if busca:
            mostrar("MinMax", {}, busca)  # Só para quem assiste: o modelo não recebe esses números.
        return resultado

    return simular, jogar


def montar_ferramentas(implementacao, operacoes):
    ferramentas = list(implementacao.criar_ferramentas(*operacoes))
    for etapa, nome in enumerate(("simular_lance", "jogar_lance"), start=1):
        ferramenta = ferramentas[etapa - 1]
        if not isinstance(ferramenta, BaseTool) or ferramenta.name != nome:
            raise NotImplementedError(f"TODO {etapa}: exponha {nome} com @tool e uma docstring em prototipo_aluno.py.")
        ferramenta.handle_validation_error = True  # Argumento malformado também vira observação.
    return ferramentas


def descrever(board):
    linhas = []
    for cor, nome in ((chess.WHITE, "Brancas"), (chess.BLACK, "Pretas")):
        linhas.append(f"{nome}: " + ", ".join(
            f"{NOMES[peca.piece_type]} em {chess.square_name(casa)}"
            for casa, peca in sorted(board.piece_map().items()) if peca.color == cor) + ".")
    linhas.append("Lances legais das brancas: " + ", ".join(m.uci() for m in board.legal_moves) + ".")
    return "\n".join(linhas)


def responder(implementacao, modelo, board, historico, mensagem, confirmar, mostrar=lambda *_: None):
    """Entrega uma mensagem ao ciclo do aluno. Se ele falhar, o histórico volta ao que era."""
    sistema = SystemMessage(f"{INSTRUCOES}\n\nPosição atual:\n{descrever(board)}\nFEN: {board.fen()}")
    ferramentas = montar_ferramentas(implementacao, operacoes_da_mensagem(board, confirmar, mostrar))
    mensagens = [sistema, *historico, HumanMessage(mensagem)]
    resposta = implementacao.executar_ciclo(modelo, mensagens, ferramentas)
    historico[:] = mensagens[1:]
    return resposta


class ModeloFalso(BaseChatModel):
    """Segue um roteiro de respostas e registra o que recebeu. Não acessa a rede."""
    roteiro: Any
    vistas: Any
    ligadas: Any = None
    repetir: bool = False

    @property
    def _llm_type(self):
        return "falso"

    def bind_tools(self, tools, **kwargs):
        return self.model_copy(update={"ligadas": [ferramenta.name for ferramenta in tools]})

    def _generate(self, messages, stop=None, run_manager=None, **kwargs):
        if self.ligadas != ["simular_lance", "jogar_lance"]:
            raise ValueError("Revise o TODO 5: invoque o modelo devolvido por ligar_ferramentas, que usa bind_tools.")
        passo = len(self.vistas)
        if passo >= len(self.roteiro) and not self.repetir or passo > 50:
            raise ValueError("Revise o TODO 5: pare quando a resposta não tiver tool_calls ou no limite de passos.")
        self.vistas.append(list(messages))
        resposta = self.roteiro[min(passo, len(self.roteiro) - 1)].model_copy(deep=True)
        return ChatResult(generations=[ChatGeneration(message=resposta)])


def pedir(*chamadas):
    return AIMessage("", tool_calls=[{"name": nome, "args": args, "id": id_} for nome, args, id_ in chamadas])


def ferramentas_de_teste(implementacao):
    board = chess.Board(CENARIOS["A"])
    return board, montar_ferramentas(implementacao, operacoes_da_mensagem(board, lambda _: True))


def conferir(condicao, texto):
    if not condicao:
        raise ValueError(f"Revise o {texto}")


def verificar_ferramenta(implementacao, indice, argumentos, esperado):
    board = chess.Board(CENARIOS["A"])
    inicial = board.fen()
    nome = ("simular_lance", "jogar_lance")[indice]
    ferramenta = implementacao.criar_ferramentas(*operacoes_da_mensagem(board, lambda _: True))[indice]
    if not isinstance(ferramenta, BaseTool) or ferramenta.name != nome:
        raise NotImplementedError(f"TODO {indice + 1}: exponha {nome} com @tool e uma docstring em prototipo_aluno.py.")
    resultado = ferramenta.invoke(argumentos)
    conferir(isinstance(resultado, dict) and resultado.items() >= esperado.items(),
             f"TODO {indice + 1}: devolva o resultado da operação recebida por criar_ferramentas.")
    conferir((board.fen() == inicial) == (indice == 0),
             f"TODO {indice + 1}: simular preserva a partida e jogar muda a partida.")
    print(f"  O modelo vai ler: {ferramenta.name}({', '.join(ferramenta.args)})")
    print("    " + ferramenta.description.replace("\n", "\n    "))
    print(f"  Teste: {argumentos} devolveu {resultado}")


def verificar_simular(implementacao):
    verificar_ferramenta(implementacao, 0, {"lance": "c3e5", "casa_alvo": "d2"}, {"capturas": ["b4d2"]})


def verificar_jogar(implementacao):
    verificar_ferramenta(implementacao, 1, {"lance": "c3b4"}, {"lances": ["c3b4", "c5b4"]})


def verificar_ligar(implementacao):
    board, ferramentas = ferramentas_de_teste(implementacao)
    inicial = board.fen()
    modelo = ModeloFalso(vistas=[], roteiro=[pedir(("simular_lance", {"lance": "c3e5", "casa_alvo": "d2"}, "id-1"))])
    ligado = implementacao.ligar_ferramentas(modelo, ferramentas)
    conferir(isinstance(ligado, ModeloFalso) and ligado.ligadas == ["simular_lance", "jogar_lance"],
             "TODO 3: devolva o resultado de modelo.bind_tools(ferramentas). O modelo original não muda.")
    resposta = ligado.invoke([HumanMessage("Vale pegar a torre?")])
    conferir(board.fen() == inicial, "TODO 3: ligar as ferramentas não deve executá-las.")
    print(f"  O modelo pediu, e nada foi executado ainda: {resposta.tool_calls}")


def verificar_observar(implementacao):
    _, ferramentas = ferramentas_de_teste(implementacao)
    resposta = pedir(("simular_lance", {"lance": "c3e5", "casa_alvo": "d2"}, "id-1"),
                     ("simular_lance", {"lance": "c3b4", "casa_alvo": "d2"}, "id-2"))
    observacoes = implementacao.executar_chamadas(resposta, ferramentas)
    conferir(isinstance(observacoes, list) and len(observacoes) == 2,
             "TODO 4: devolva uma lista com um resultado para cada item de resposta.tool_calls.")
    conferir(all(isinstance(item, ToolMessage) for item in observacoes),
             'TODO 4: passe a chamada inteira a invoke(chamada). Com chamada["args"], não volta uma ToolMessage.')
    conferir([item.tool_call_id for item in observacoes] == ["id-1", "id-2"]
             and "b4d2" in observacoes[0].content and "b4d2" not in observacoes[1].content,
             "TODO 4: execute cada chamada com seus próprios argumentos, na ordem em que o modelo pediu.")
    for item in observacoes:
        print(f"  ToolMessage(tool_call_id={item.tool_call_id!r}, content={item.content!r})")


def verificar_ciclo(implementacao):
    """Exercita o TODO 5 com um modelo falso, sem chave e sem rede."""
    def rodar(roteiro, repetir=False, **limite):
        board, ferramentas = ferramentas_de_teste(implementacao)
        modelo = ModeloFalso(roteiro=roteiro, vistas=[], repetir=repetir)
        mensagens = [SystemMessage("teste"), HumanMessage("teste")]
        resposta = implementacao.executar_ciclo(modelo, mensagens, ferramentas, **limite)
        return board, modelo.vistas, mensagens, resposta

    def observacoes(mensagens):
        return {m.tool_call_id: str(m.content) for m in mensagens if isinstance(m, ToolMessage)}

    teste = {"lance": "c3e5", "casa_alvo": "d2"}
    _, vistas, mensagens, resposta = rodar([AIMessage("Olá!")])
    conferir(len(vistas) == 1 and resposta == "Olá!", "TODO 5: sem tool_calls, devolva o texto da resposta.")
    conferir(isinstance(mensagens[-1], AIMessage), "TODO 5: acrescente cada resposta do modelo a mensagens.")

    board, vistas, _, resposta = rodar([
        pedir(("simular_lance", teste, "s1")), pedir(("jogar_lance", {"lance": "c3b4"}, "j1")), AIMessage("Joguei c3b4.")])
    conferir(len(vistas) == 3, "TODO 5: depois de executar as ferramentas, consulte o modelo de novo.")
    conferir(any(isinstance(m, AIMessage) and m.tool_calls for m in vistas[1]),
             "TODO 5: acrescente a resposta com tool_calls a mensagens antes das observações.")
    conferir("b4d2" in observacoes(vistas[1]).get("s1", ""), "TODO 5: devolva a observação da simulação ao modelo.")
    conferir("c5b4" in observacoes(vistas[2]).get("j1", ""), "TODO 5: devolva o resultado da jogada ao modelo.")
    conferir([m.uci() for m in board.move_stack] == ["c3b4", "c5b4"], "TODO 5: execute cada chamada uma única vez.")
    conferir(resposta == "Joguei c3b4.", "TODO 5: devolva o texto da última resposta.")

    _, vistas, _, _ = rodar([
        pedir(("simular_lance", teste, "s1"), ("simular_lance", {"lance": "c3b4", "casa_alvo": "d2"}, "s2")), AIMessage("Pronto.")])
    conferir(len(vistas) == 2 and set(observacoes(vistas[1])) == {"s1", "s2"},
             "TODO 5: execute todas as tool_calls da resposta antes de consultar o modelo.")

    _, vistas, _, resposta = rodar([pedir(("simular_lance", teste, "s1"))], repetir=True, max_passos=3)
    conferir(len(vistas) == 3 and isinstance(resposta, str) and resposta,
             "TODO 5: consulte o modelo no máximo max_passos vezes e devolva um aviso em texto.")
    print("  Resposta direta, uma ferramenta, duas ferramentas e limite de passos.")


VERIFICACOES = {"simular": verificar_simular, "jogar": verificar_jogar, "ligar": verificar_ligar,
                "observar": verificar_observar, "ciclo": verificar_ciclo}


def verificar(implementacao, passo):
    for nome in VERIFICACOES if passo == "tudo" else [passo]:
        VERIFICACOES[nome](implementacao)
        print(f"OK: {nome}")
    if passo == "tudo":
        print("Agente completo. Agora converse com ele: uv run --locked prototipo.py --modo aluno --posicao A")


def criar_modelo():
    from dotenv import load_dotenv
    from langchain_openai import ChatOpenAI

    load_dotenv(ROOT / ".env")
    chave = (os.getenv("OPENAI_KEY") or os.getenv("OPENAI_API_KEY") or "").strip()
    if not chave:
        raise SystemExit("Falta a chave. Preencha OPENAI_KEY no arquivo .env (modelo em .env.example).")
    # A família GPT-6 exige a Responses API para usar ferramentas com raciocínio.
    return ChatOpenAI(model=os.getenv("OPENAI_MODEL") or MODELO_PADRAO, api_key=chave, use_responses_api=True,
                      timeout=60, max_retries=2)


def mostrar_tabuleiro(board):
    print()
    for numero, linha in zip(range(8, 0, -1), str(board).splitlines()):
        print(f"{numero}  {linha}")
    print("\n   a b c d e f g h\n")


def descrever_busca(busca):
    return (f"{busca['lance']} · {busca['estados']} estados gerados · profundidade {busca['profundidade']} "
            f"· saldo previsto das brancas {busca['saldo']:+d}")


def mostrar_passo(nome, argumentos, resultado):
    if nome == "MinMax":
        print(f"  MinMax      pretas: {descrever_busca(resultado)}")
        return
    print(f"  ação        {nome}({', '.join(f'{k}={v}' for k, v in argumentos.items())})")
    print(f"  observação  {json.dumps(resultado, ensure_ascii=False)}")


def confirmar_no_terminal(lance):
    return input(f"  O agente quer jogar {lance}. Autoriza? [s/N] ").strip().casefold() in ("s", "sim")


def decidir_com_react(implementacao, modelo, posicao, pedido):
    """O agente escolhe e joga em um tabuleiro próprio. O lance jogado é a decisão dele."""
    board = chess.Board(CENARIOS[posicao])
    testados, historico = [], []

    def anotar(nome, argumentos, resultado):
        if nome == "simular_lance" and "erro" not in resultado:
            testados.append(argumentos["lance"])

    responder(implementacao, modelo, board, historico, f"{pedido} Escolha o lance e jogue agora.", lambda _: True, anotar)
    return {"lance": board.move_stack[0].uci() if board.move_stack else None, "testados": testados,
            "consultas": sum(isinstance(mensagem, AIMessage) for mensagem in historico)}


def comparar(implementacao, criar, pedido, repeticoes):
    """MinMax e ReAct decidem pelas brancas em A e B. criar só é chamada depois da busca."""
    print("MinMax · recebe só o tabuleiro e gera todos os sucessores até a profundidade")
    for posicao in "AB":
        for profundidade in (1, 2):
            print(f"  {posicao}  {descrever_busca(buscar(chess.Board(CENARIOS[posicao]), profundidade))}")
    print(f"\nReAct · recebe também o pedido “{pedido}” e testa o que escolher")
    modelo = criar()
    with ThreadPoolExecutor(max_workers=3) as executor:
        tarefas = [(posicao, executor.submit(decidir_com_react, implementacao, modelo, posicao, pedido))
                   for posicao in "AB" for _ in range(repeticoes)]
        for posicao, tarefa in tarefas:
            decisao = tarefa.result()
            print(f"  {posicao}  {decisao['lance'] or 'não jogou'} · testou {', '.join(decisao['testados']) or 'nenhum lance'} "
                  f"· {decisao['consultas']} consultas ao modelo")


def conversar(implementacao, modelo, board):
    from openai import AuthenticationError, OpenAIError

    historico = []
    mostrar_tabuleiro(board)
    print("Escreva ao agente. Maiúsculas são as brancas. Para sair, digite sair.")
    while not board.is_game_over():
        try:
            mensagem = input("\nvocê> ").strip()
            if mensagem.casefold() == "sair":
                return
            if not mensagem:
                continue
            antes = board.fen()
            try:
                print(f"\nagente> {responder(implementacao, modelo, board, historico, mensagem, confirmar_no_terminal, mostrar_passo)}")
            except AuthenticationError:
                raise SystemExit("A OpenAI recusou a chave. Confira OPENAI_KEY no .env.") from None
            except OpenAIError as erro:
                print(f"\nA OpenAI não concluiu a resposta ({type(erro).__name__}): {erro}")
            if board.fen() != antes:
                mostrar_tabuleiro(board)
        except (EOFError, KeyboardInterrupt):
            print()
            return
    print(f"Partida encerrada: {board.result()}.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--modo", choices=IMPLEMENTACOES, default="referencia")
    parser.add_argument("--posicao", choices=CENARIOS, default="A")
    parser.add_argument("--verificar", choices=(*VERIFICACOES, "tudo"), help="Testa um passo do roteiro sem chave e sem rede.")
    parser.add_argument("--comparar", action="store_true", help="MinMax e ReAct decidem pelas brancas em A e B.")
    parser.add_argument("--pedido", default=PEDIDO_PADRAO, help="O que o olheiro pede ao ReAct em --comparar.")
    parser.add_argument("--repeticoes", type=int, choices=range(1, 11), default=3, metavar="1-10",
                        help="Execuções do ReAct por posição em --comparar.")
    args = parser.parse_args()
    implementacao = import_module(IMPLEMENTACOES[args.modo])
    try:
        if args.verificar:
            verificar(implementacao, args.verificar)
        elif args.comparar:
            from openai import OpenAIError
            try:
                comparar(implementacao, criar_modelo, args.pedido, args.repeticoes)
            except OpenAIError as erro:
                parser.exit(1, f"A OpenAI não concluiu a comparação ({type(erro).__name__}).\n")
        else:
            conversar(implementacao, criar_modelo(), chess.Board(CENARIOS[args.posicao]))
    except (NotImplementedError, ValueError) as erro:
        parser.exit(1, f"{erro}\n")
