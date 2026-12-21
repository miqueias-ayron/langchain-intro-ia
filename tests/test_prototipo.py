"""Ciclo ReAct do protótipo com modelo falso: sem chave e sem rede."""
import contextlib
import io
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

import chess
from langchain_core.messages import AIMessage, ToolMessage

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import prototipo
from referencia import prototipo_resolvido as referencia

TESTE = {"lance": "c3e5", "casa_alvo": "d2"}


class Conversa(unittest.TestCase):
    def setUp(self):
        self.board = chess.Board(prototipo.CENARIOS["A"])
        self.inicio = self.board.fen()
        self.historico = []

    def enviar(self, *roteiro, autoriza=True):
        modelo = prototipo.ModeloFalso(roteiro=roteiro, vistas=[])
        resposta = prototipo.responder(referencia, modelo, self.board, self.historico, "mensagem", lambda _: autoriza)
        return resposta, modelo.vistas

    def observacao(self):
        return [m.content for m in self.historico if isinstance(m, ToolMessage)][-1]

    def test_simular_preserva_a_partida_e_jogar_muda(self):
        self.enviar(prototipo.pedir(("simular_lance", TESTE, "1")), AIMessage("Melhor c3b4."))
        self.assertEqual(self.board.fen(), self.inicio)
        _, vistas = self.enviar(prototipo.pedir(("jogar_lance", {"lance": "c3b4"}, "2")), AIMessage("Joguei."))
        self.assertEqual([m.uci() for m in self.board.move_stack], ["c3b4", "c5b4"])
        self.assertIn("Melhor c3b4.", [m.content for m in vistas[0]])

    def test_posicao_do_sistema_acompanha_a_partida(self):
        self.enviar(prototipo.pedir(("jogar_lance", {"lance": "c3b4"}, "1")), AIMessage("Joguei."))
        _, vistas = self.enviar(AIMessage("Sua vez."))
        self.assertIn(self.board.fen(), vistas[0][0].content)
        self.assertEqual(sum(m.type == "system" for m in vistas[0]), 1)

    def test_recusa_e_erros_viram_observacao(self):
        for chamada, autoriza, trecho in (
            (("jogar_lance", {"lance": "c3b4"}, "1"), False, "não autorizou"),
            (("jogar_lance", {"lance": "c3d2"}, "1"), True, "não é um lance legal"),
            (("simular_lance", {"lance": "c3e5", "casa_alvo": "z9"}, "1"), True, "não é uma casa"),
            (("simular_lance", {"lance": "c3e5"}, "1"), True, "validation error"),
        ):
            with self.subTest(trecho):
                self.enviar(prototipo.pedir(chamada), AIMessage("Entendi."), autoriza=autoriza)
                self.assertIn(trecho, self.observacao())
                self.assertEqual(self.board.fen(), self.inicio)

    def test_um_lance_por_mensagem(self):
        self.enviar(prototipo.pedir(("jogar_lance", {"lance": "c3b4"}, "1"), ("jogar_lance", {"lance": "d2d8"}, "2")),
                    AIMessage("Joguei."))
        self.assertEqual(len(self.board.move_stack), 2)
        self.assertIn("Já houve um lance", self.observacao())

    def test_falha_do_modelo_preserva_o_historico(self):
        self.enviar(AIMessage("Olá."))
        antes = list(self.historico)
        with self.assertRaises(ValueError):
            self.enviar(prototipo.pedir(("simular_lance", TESTE, "1")))
        self.assertEqual(self.historico, antes)


class Comparacao(unittest.TestCase):
    def test_horizonte_muda_o_lance_em_a(self):
        lances = {(posicao, profundidade): prototipo.buscar(chess.Board(prototipo.CENARIOS[posicao]), profundidade)["lance"]
                  for posicao in "AB" for profundidade in (1, 2)}
        self.assertEqual(lances, {("A", 1): "c3e5", ("A", 2): "c3b4", ("B", 1): "c3e5", ("B", 2): "c3e5"})

    def test_estados_gerados_no_primeiro_nivel(self):
        board = chess.Board(prototipo.CENARIOS["A"])
        self.assertEqual(prototipo.buscar(board, 1)["estados"], board.legal_moves.count())
        self.assertEqual(board.fen(), chess.Board(prototipo.CENARIOS["A"]).fen())

    def test_react_registra_testes_consultas_e_pedido(self):
        modelo = prototipo.ModeloFalso(vistas=[], roteiro=[
            prototipo.pedir(("simular_lance", TESTE, "1")), prototipo.pedir(("jogar_lance", {"lance": "c3b4"}, "2")),
            AIMessage("Joguei.")])
        decisao = prototipo.decidir_com_react(referencia, modelo, "A", "Proteja a dama.")
        self.assertEqual(decisao, {"lance": "c3b4", "testados": ["c3e5"], "consultas": 3})
        self.assertIn("Proteja a dama.", modelo.vistas[0][-1].content)
        self.assertNotIn("estados", str(modelo.vistas[2]))

    def test_react_pode_nao_jogar(self):
        modelo = prototipo.ModeloFalso(vistas=[], roteiro=[AIMessage("Não sei.")])
        self.assertIsNone(prototipo.decidir_com_react(referencia, modelo, "A", "Jogue.")["lance"])

    def test_tabela_completa(self):
        saida = io.StringIO()
        with contextlib.redirect_stdout(saida):
            prototipo.comparar(referencia, lambda: prototipo.ModeloFalso(
                vistas=[], roteiro=[AIMessage("Não sei.")], repetir=True), "Proteja a dama.", 2)
        self.assertEqual(saida.getvalue().count("não jogou"), 4)
        self.assertIn("Proteja a dama.", saida.getvalue())


class Verificador(unittest.TestCase):
    def verificar(self, ciclo):
        with contextlib.redirect_stdout(io.StringIO()):
            prototipo.verificar_ciclo(SimpleNamespace(
                criar_ferramentas=referencia.criar_ferramentas, executar_ciclo=ciclo))

    def test_referencia(self):
        with contextlib.redirect_stdout(io.StringIO()) as saida:
            prototipo.verificar(referencia, "tudo")
        self.assertEqual(saida.getvalue().count("OK: "), 5)

    def test_passos_anteriores_apontam_o_todo(self):
        def com(**trocas):
            return SimpleNamespace(**{**vars(referencia), **trocas})

        def executar_com_args(resposta, ferramentas):
            por_nome = {f.name: f for f in ferramentas}
            return [por_nome[c["name"]].invoke(c["args"]) for c in resposta.tool_calls]

        for passo, implementacao, trecho in (
            ("simular", com(criar_ferramentas=lambda s, j: referencia.criar_ferramentas(lambda *_: None, j)), "TODO 1"),
            ("simular", com(criar_ferramentas=lambda s, j: referencia.criar_ferramentas(j, s)[::-1]), "TODO 1"),
            ("jogar", com(criar_ferramentas=lambda s, j: referencia.criar_ferramentas(s, lambda _: {})), "TODO 2"),
            ("ligar", com(ligar_ferramentas=lambda modelo, f: modelo), "TODO 3"),
            ("ligar", com(ligar_ferramentas=lambda modelo, f: modelo.bind_tools(f) and None), "TODO 3"),
            ("observar", com(executar_chamadas=executar_com_args), "chamada inteira"),
            ("observar", com(executar_chamadas=lambda r, f: referencia.executar_chamadas(r, f)[:1]), "TODO 4"),
        ):
            with self.subTest(passo=passo, trecho=trecho), contextlib.redirect_stdout(io.StringIO()), \
                    self.assertRaisesRegex((ValueError, NotImplementedError), trecho):
                prototipo.verificar(implementacao, passo)

    def test_arquivo_do_aluno_comeca_no_todo_1(self):
        import prototipo_aluno
        with self.assertRaisesRegex(NotImplementedError, "TODO 1"):
            prototipo.verificar(prototipo_aluno, "tudo")

    def test_aponta_erros_comuns(self):
        def variante(ligar=True, guardar=True, observar=True, primeira=False, limite=True):
            def ciclo(modelo, mensagens, ferramentas, max_passos=8):
                agente = modelo.bind_tools(ferramentas)
                if not ligar:
                    agente = modelo
                por_nome = {f.name: f for f in ferramentas}
                for _ in range(max_passos if limite else 1000):
                    resposta = agente.invoke(mensagens)
                    if guardar or not resposta.tool_calls:
                        mensagens.append(resposta)
                    if not resposta.tool_calls:
                        return resposta.text
                    for chamada in resposta.tool_calls[:1] if primeira else resposta.tool_calls:
                        observacao = por_nome[chamada["name"]].invoke(chamada)
                        if observar:
                            mensagens.append(observacao)
                return "Limite."
            return ciclo

        self.verificar(variante())
        for opcoes, trecho in (
            ({"ligar": False}, "bind_tools"),
            ({"guardar": False}, "antes das observações"),
            ({"observar": False}, "devolva a observação"),
            ({"primeira": True}, "todas as tool_calls"),
            ({"limite": False}, "limite de passos"),
        ):
            with self.subTest(trecho), self.assertRaisesRegex(ValueError, trecho):
                self.verificar(variante(**opcoes))


if __name__ == "__main__":
    unittest.main()
