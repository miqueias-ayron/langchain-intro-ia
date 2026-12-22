"""O tabuleiro, as duas operações do agente e o MinMax das pretas."""
import json

import chess
from aigyminsper.search.search_algorithms import MinMax

POSICOES = {
    "A": "6k1/8/5p2/2p1r3/1b6/2B5/3Q4/6K1 w - - 0 1",
    "B": "6k1/4b3/5p2/2p1r3/8/2B5/3Q4/6K1 w - - 0 1",
    "classico": chess.STARTING_FEN,
}
NOMES = {chess.PAWN: "peão", chess.KNIGHT: "cavalo", chess.BISHOP: "bispo",
         chess.ROOK: "torre", chess.QUEEN: "dama", chess.KING: "rei"}
VALORES = {chess.PAWN: 1, chess.KNIGHT: 3, chess.BISHOP: 3, chess.ROOK: 5, chess.QUEEN: 9}


class Estado:
    """Um estado da busca, no formato que o MinMax da biblioteca aigyminsper espera."""

    def __init__(self, board, contador):
        self.board = board
        self.contador = contador

    def successors(self):
        sucessores = []
        for lance in sorted(self.board.legal_moves, key=str):
            copia = self.board.copy()
            copia.push(lance)
            sucessores.append(Estado(copia, self.contador))
        self.contador["estados"] += len(sucessores)
        return sucessores

    def is_goal(self):
        return self.board.is_game_over()

    def cost(self):
        """Saldo de material: positivo é bom para as brancas."""
        resultado = self.board.outcome()
        if resultado is not None:
            if resultado.winner == chess.WHITE:
                return 10000
            if resultado.winner == chess.BLACK:
                return -10000
            return 0
        saldo = 0
        for peca, valor in VALORES.items():
            saldo += valor * len(self.board.pieces(peca, chess.WHITE))
            saldo -= valor * len(self.board.pieces(peca, chess.BLACK))
        return saldo


def buscar_com_minmax(board, profundidade=2):
    """Escolhe um lance para o lado que tem a vez."""
    contador = {"estados": 0}
    quem_comeca = 0 if board.turn == chess.WHITE else 1
    no = MinMax().search(Estado(board, contador), start=quem_comeca, m=profundidade)
    saldo = no.state.cost()
    # A busca devolve o fim do melhor caminho. Volte até o primeiro lance dele.
    while no.depth > 1:
        no = no.father_node
    lance = no.state.board.peek().uci()
    return {"lance": lance, "profundidade": profundidade, "estados": contador["estados"], "saldo": saldo}


def descrever_busca(busca):
    return (f"{busca['lance']} · {busca['estados']} estados gerados · profundidade {busca['profundidade']} "
            f"· saldo previsto das brancas {busca['saldo']:+d}")


def descrever_fim(board):
    """Diz como a partida terminou, ou devolve None se ela continua."""
    if not board.is_game_over():
        return None
    if board.is_checkmate():
        vencedor = "pretas" if board.turn == chess.WHITE else "brancas"
        return f"Xeque-mate: vitória das {vencedor}."
    if board.is_stalemate():
        return "Empate por afogamento: quem joga não está em xeque e não tem lance legal."
    if board.is_insufficient_material():
        return "Empate por falta de peças para dar mate."
    return "Empate por repetição ou por excesso de lances sem captura."


class Interrompido(Exception):
    """O olheiro mandou parar enquanto o agente trabalhava."""


class Partida:
    """Guarda a partida real. simular, jogar e voltar são as operações que viram ferramentas."""

    def __init__(self, posicao, mostrar_passos=False):
        self.board = chess.Board(POSICOES[posicao])
        self.mostrar_passos = mostrar_passos
        self.passos = []
        self.interrompida = False

    def simular(self, lance, casa_alvo):
        """Testa um lance em uma cópia e lista as capturas das pretas em casa_alvo."""
        self.conferir_interrupcao()
        movimento = self.procurar_lance(lance)
        if movimento is None:
            resultado = {"erro": f"{lance} não é um lance legal das brancas nesta posição."}
        elif casa_alvo not in chess.SQUARE_NAMES:
            resultado = {"erro": f"{casa_alvo} não é uma casa do tabuleiro."}
        else:
            copia = self.board.copy()
            copia.push(movimento)
            alvo = chess.parse_square(casa_alvo)
            capturas = [resposta.uci() for resposta in copia.legal_moves
                        if resposta.to_square == alvo and copia.is_capture(resposta)]
            resultado = {"capturas": capturas}
        self.registrar("simular_lance", {"lance": lance, "casa_alvo": casa_alvo}, resultado)
        return resultado

    def jogar(self, lance):
        """Joga na partida real e deixa as pretas responderem. Devolve a posição que passa a valer."""
        self.conferir_interrupcao()
        movimento = self.procurar_lance(lance)
        busca = None
        if movimento is None:
            resultado = {"erro": f"{lance} não é um lance legal das brancas nesta posição."}
        else:
            lances, busca = self.mover(movimento)
            resultado = {"lances": lances, "posicao": self.descrever()}
        self.registrar("jogar_lance", {"lance": lance}, resultado)
        if busca is not None and self.mostrar_passos:
            print(f"  MinMax      pretas: {descrever_busca(busca)}")
        return resultado

    def mover(self, movimento):
        """Aplica um lance das brancas e a resposta das pretas, se a partida continuar."""
        # A busca usa uma cópia: se for interrompida, a partida não fica no meio da jogada.
        copia = self.board.copy()
        copia.push(movimento)
        lances = [movimento.uci()]
        busca = None
        if not copia.is_game_over():
            busca = buscar_com_minmax(copia)
            lances.append(busca["lance"])
        for lance in lances:
            self.board.push_uci(lance)
        return lances, busca

    def voltar(self):
        """Desfaz o último lance das brancas e a resposta das pretas, se houve."""
        self.conferir_interrupcao()
        if self.board.move_stack:
            desfeitos = [self.board.pop().uci()]
            if self.board.turn == chess.BLACK:  # Saiu a resposta das pretas. Falta o lance das brancas.
                desfeitos.append(self.board.pop().uci())
            resultado = {"desfeitos": desfeitos, "posicao": self.descrever()}
        else:
            resultado = {"erro": "Ainda não há lance para voltar."}
        self.registrar("voltar_lance", {}, resultado)
        return resultado

    def conferir_interrupcao(self):
        if self.interrompida:
            raise Interrompido

    def procurar_lance(self, lance):
        for movimento in self.board.legal_moves:
            if movimento.uci() == lance:
                return movimento
        return None

    def registrar(self, ferramenta, argumentos, resultado):
        self.passos.append({"ferramenta": ferramenta, "argumentos": argumentos, "resultado": resultado})
        if self.mostrar_passos:
            print(f"  ação        {ferramenta} {json.dumps(argumentos)}")
            print(f"  observação  {json.dumps(resultado, ensure_ascii=False)}")

    def descrever(self):
        """Texto da posição que vai para o modelo."""
        brancas = []
        pretas = []
        for casa, peca in self.board.piece_map().items():
            texto = f"{NOMES[peca.piece_type]} em {chess.square_name(casa)}"
            if peca.color == chess.WHITE:
                brancas.append(texto)
            else:
                pretas.append(texto)
        fim = descrever_fim(self.board)
        if fim:
            opcoes = f"A partida terminou. {fim} Não há mais lances."
        else:
            lances = [movimento.uci() for movimento in self.board.legal_moves]
            opcoes = f"Lances legais das brancas: {', '.join(lances)}."
        feitos = [movimento.uci() for movimento in self.board.move_stack]
        if feitos:
            situacao = f"Tabuleiro depois destes lances: {', '.join(feitos)}."
        else:
            situacao = "Tabuleiro no início da partida. Nenhum lance foi feito ainda."
        return (f"{situacao}\n"
                f"Brancas: {', '.join(brancas)}.\n"
                f"Pretas: {', '.join(pretas)}.\n"
                f"{opcoes}\n"
                f"FEN: {self.board.fen()}")

    def desenhar(self):
        print()
        numero = 8
        for linha in str(self.board).splitlines():
            print(f"{numero}  {linha}")
            numero -= 1
        print("\n   a b c d e f g h\n")
