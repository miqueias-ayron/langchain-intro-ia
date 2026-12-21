"""Regras determinísticas da oficina, sem modelo nem navegador."""
import contextlib
import io
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

import chess

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import agente
import chat
from referencia import agente_resolvido

A = agente.CENARIOS["A"]


class Pedidos(unittest.TestCase):
    def test_lance_escrito(self):
        board = chess.Board(A)
        for pedido, esperado in {
            "executa c3XE5": ["c3e5"],
            "joga dama g2": ["d2g2"],
            "Pode capturar o bispo de b4 agora.": ["c3b4"],
            "Joga c5 para c6": [],
            "executa c3Xd2": [],
        }.items():
            with self.subTest(pedido):
                self.assertEqual(agente.candidatos_do_pedido(board, pedido), esperado)

    def test_promocao_sem_peca_fica_ambigua(self):
        board = chess.Board("k7/7P/8/8/8/8/8/K7 w - - 0 1")
        self.assertEqual(len(agente.candidatos_do_pedido(board, "joga h7h8")), 4)
        self.assertEqual(agente.candidatos_do_pedido(board, "joga h7h8q"), ["h7h8q"])

    def test_recusa(self):
        for pedido in ("Não jogue.", "explique sem jogar", "não executa c3e5"):
            with self.subTest(pedido):
                self.assertTrue(agente.SEM_AUTORIZACAO.search(pedido))
        self.assertFalse(agente.SEM_AUTORIZACAO.search("Pode jogar o lance que você recomenda."))

    def test_fala_retomada_nunca_autoriza(self):
        rodada = {"recomendacao": "c3b4"}
        for fala in ("Mas foi o que eu disse", "foi isso que eu falei!", "É o que eu tinha dito."):
            with self.subTest(fala):
                # Sem modelo: a decisão não pode depender dele.
                self.assertEqual(agente.decidir_etapa(None, fala, rodada), "discutir")
        for fala in ("Foi o que eu disse, pode jogar", "Pode jogar o lance que você recomenda."):
            with self.subTest(fala):
                self.assertFalse(agente.FALA_RETOMADA.search(fala))

    def test_correcao_muda_a_casa_examinada(self):
        hipotese = {"lance": "c3e5", "casa_alvo": "g1"}
        candidato, alvo, _ = agente.revisar_hipotese(chess.Board(A), "a dama fica exposta", hipotese)
        self.assertEqual((candidato.uci(), alvo), ("c3e5", "d2"))


class Partida(unittest.TestCase):
    def test_desfazer_confere_a_rodada(self):
        board = chess.Board(A)
        for lance in ("c3b4", "c5b4"):
            board.push_uci(lance)
        rodada = {"fen": A, "lances": ["c3b4", "c5b4"]}
        self.assertEqual(agente.desfazer_rodada(board, rodada), chess.Board(A).fen())
        self.assertIsNone(agente.desfazer_rodada(board, {"fen": A, "lances": ["c3e5", "b4d2"]}))
        self.assertIsNone(agente.desfazer_rodada(board, None))

    def test_roque_move_a_torre(self):
        board = chess.Board("4k3/8/8/8/8/8/8/4K2R w K - 0 1")
        dados = agente.movimento_visual(board, chess.Move.from_uci("e1g1"))
        self.assertEqual(dados["torre"], {"origem": "h1", "destino": "f1"})


class JogadaManual(unittest.TestCase):
    def setUp(self):
        self.cliente = chat.app.test_client()

    def test_lances_legais(self):
        dados = self.cliente.get("/movimentos?posicao=classico").json
        self.assertEqual(len(dados["movimentos"]), 20)
        self.assertEqual(self.cliente.get("/movimentos?posicao=X").status_code, 404)

    def test_rodada(self):
        dados = self.cliente.post("/lance", json={"fen": A, "lance": "c3b4"}).json
        self.assertEqual(dados["retorno"]["lances"], ["c3b4", "c5b4"])
        board = chess.Board(dados["fen"])
        self.assertEqual(set(dados["movimentos"]), {move.uci() for move in board.legal_moves})

    def test_entradas_invalidas(self):
        for corpo in ({"fen": A, "lance": "c3d2"}, {"fen": "x", "lance": "c3e5"}, {"fen": A}):
            with self.subTest(corpo):
                self.assertEqual(self.cliente.post("/lance", json=corpo).status_code, 400)

    def test_mate_encerra_a_partida(self):
        dados = self.cliente.post("/lance", json={"fen": "6k1/5ppp/8/8/8/8/8/K3R3 w - - 0 1", "lance": "e1e8"}).json
        self.assertEqual(dados["fim"], "Partida encerrada. Vitória das brancas.")
        self.assertEqual(dados["movimentos"], [])


class Ciclo(unittest.TestCase):
    def verificar(self, ciclo):
        with contextlib.redirect_stdout(io.StringIO()):
            chat.verificar_ciclo(SimpleNamespace(
                criar_ferramentas=agente_resolvido.criar_ferramentas, executar_ciclo=ciclo))

    def test_referencia(self):
        self.verificar(agente_resolvido.executar_ciclo)

    def test_aponta_a_etapa_com_erro(self):
        def trocar(etapa_errada, erro):
            return lambda etapa, *resto: (erro(*resto) if etapa == etapa_errada
                                          else agente_resolvido.executar_ciclo(etapa, *resto))

        for ciclo, mensagem in (
            (trocar("simular", lambda *_: None), "etapa simular"),
            (trocar("discutir", lambda *_: "c3b4"), "etapa discutir"),
            (trocar("discutir", lambda c, f, decidir: decidir(c["observacao"], "Jogue c3b4.")), "sem casa ou lance fixo"),
            (trocar("discutir", lambda c, f, decidir: decidir(c["observacao"], "Proteja d2.")), "sem casa ou lance fixo"),
            (trocar("jogar", lambda c, f, d: f.invoke({"lance": "c3e5"})), "etapa jogar"),
        ):
            with self.subTest(mensagem), self.assertRaisesRegex(ValueError, mensagem):
                self.verificar(ciclo)


if __name__ == "__main__":
    unittest.main()
