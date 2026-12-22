"""Testes da atividade com modelo falso: sem chave e sem internet."""
import contextlib
import io
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import chess
from langchain_core.messages import AIMessage, SystemMessage, ToolMessage

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from apoio import comparacao
from visualizacao import janela
from visualizacao.arvore import criar_app_da_arvore
import prototipo_aluno
from apoio.conversa import responder
from referencia import prototipo_resolvido as referencia
from apoio.tabuleiro import POSICOES, Partida, buscar_com_minmax, descrever_fim
from apoio.verificacoes import TESTAR_TORRE, ModeloFalso, pedido, verificar


def pedir(*chamadas):
    return AIMessage("", tool_calls=list(chamadas))


class Conversa(unittest.TestCase):
    def setUp(self):
        self.partida = Partida("A")
        self.inicio = self.partida.board.fen()
        self.historico = []

    def enviar(self, *respostas):
        modelo = ModeloFalso(list(respostas))
        texto, self.historico = responder(referencia, modelo, self.partida, self.historico, "mensagem")
        return modelo.consultas

    def ultima_observacao(self):
        return [m.content for m in self.historico if isinstance(m, ToolMessage)][-1]

    def test_simular_preserva_a_partida_e_jogar_muda(self):
        self.enviar(pedir(pedido("simular_lance", TESTAR_TORRE, "1")), AIMessage("Melhor c3b4."))
        self.assertEqual(self.partida.board.fen(), self.inicio)
        consultas = self.enviar(pedir(pedido("jogar_lance", {"lance": "c3b4"}, "2")), AIMessage("Joguei."))
        self.assertEqual([m.uci() for m in self.partida.board.move_stack], ["c3b4", "c5b4"])
        self.assertIn("Melhor c3b4.", [m.content for m in consultas[0]])

    def test_posicao_enviada_acompanha_a_partida(self):
        self.enviar(pedir(pedido("jogar_lance", {"lance": "c3b4"}, "1")), AIMessage("Joguei."))
        primeira = self.enviar(AIMessage("Sua vez."))[0]
        self.assertIn(self.partida.board.fen(), primeira[0].content)
        self.assertEqual(sum(isinstance(m, SystemMessage) for m in primeira), 1)

    def test_erros_viram_observacao(self):
        casos = [
            (pedido("jogar_lance", {"lance": "c3d2"}, "1"), "não é um lance legal"),
            (pedido("simular_lance", {"lance": "c3d2", "casa_alvo": "d2"}, "1"), "não é um lance legal"),
            (pedido("simular_lance", {"lance": "c3e5", "casa_alvo": "z9"}, "1"), "não é uma casa"),
            (pedido("simular_lance", {"lance": "c3e5"}, "1"), "validation error"),
        ]
        for chamada, trecho in casos:
            with self.subTest(trecho):
                self.enviar(pedir(chamada), AIMessage("Entendi."))
                self.assertIn(trecho, self.ultima_observacao())
                self.assertEqual(self.partida.board.fen(), self.inicio)

    def test_varios_lances_em_uma_mensagem(self):
        consultas = self.enviar(pedir(pedido("jogar_lance", {"lance": "c3b4"}, "1")),
                                pedir(pedido("jogar_lance", {"lance": "d2d8"}, "2")), AIMessage("Joguei dois."))
        self.assertEqual(len(self.partida.board.move_stack), 4)
        self.assertIn("depois destes lances: c3b4, c5b4.", consultas[1][-1].content)
        self.assertIn("Lances legais das brancas", self.ultima_observacao())
        self.assertIn("ela fica antiga", consultas[1][0].content)  # A mensagem de sistema ainda traz a posição inicial.

    def test_interromper_para_antes_do_proximo_lance(self):
        class ModeloInterrompido(ModeloFalso):
            def invoke(modelo, mensagens):
                self.partida.interrompida = len(modelo.consultas) == 1  # O olheiro para na segunda consulta.
                return super().invoke(mensagens)

            def bind_tools(modelo, ferramentas):
                modelo.ferramentas = ferramentas
                return modelo

        modelo = ModeloInterrompido([pedir(pedido("jogar_lance", {"lance": "c3b4"}, "1")),
                                     pedir(pedido("jogar_lance", {"lance": "d2d8"}, "2"))])
        texto, self.historico = responder(referencia, modelo, self.partida, [], "Siga até o final.")
        self.assertIn("interrompeu", texto)
        self.assertEqual(len(self.partida.board.move_stack), 2)
        self.assertEqual([m.content for m in self.historico], ["Siga até o final.", texto])
        self.enviar(pedir(pedido("jogar_lance", {"lance": "d2d8"}, "3")), AIMessage("Joguei."))
        self.assertEqual(len(self.partida.board.move_stack), 4)

    def test_falha_do_modelo_preserva_o_historico(self):
        self.enviar(AIMessage("Olá."))
        antes = list(self.historico)
        with self.assertRaises(ValueError):
            self.enviar(pedir(pedido("simular_lance", TESTAR_TORRE, "1")))
        self.assertEqual(self.historico, antes)


class Janela(unittest.TestCase):
    def abrir(self, *respostas):
        modelo = ModeloFalso(list(respostas))
        return janela.criar_app(referencia, modelo, "A").test_client()

    def test_testes_e_jogada_chegam_a_pagina(self):
        cliente = self.abrir(pedir(pedido("simular_lance", TESTAR_TORRE, "1")),
                             pedir(pedido("jogar_lance", {"lance": "c3b4"}, "2")), AIMessage("**Joguei** c3b4."))
        dados = cliente.post("/chat", json={"mensagem": "Jogue."}).json
        teste, *jogadas = dados["acoes"]
        self.assertEqual((teste["alvo"], teste["capturas"][0]["origem"]), ("d2", "b4"))
        self.assertEqual([j["destino"] for j in jogadas], ["b4", "b4"])
        self.assertEqual(jogadas[-1]["fen"], dados["fen"])
        self.assertEqual(dados["texto"], "Joguei c3b4.")

    def test_andamento_mostra_o_que_o_agente_ja_fez(self):
        cliente = self.abrir(pedir(pedido("jogar_lance", {"lance": "c3b4"}, "1")))  # A consulta seguinte falha.
        with self.assertLogs("visualizacao.janela", level="ERROR"):
            self.assertEqual(cliente.post("/chat", json={"mensagem": "Jogue."}).status_code, 500)
        acoes = cliente.get("/andamento").json["acoes"]
        self.assertEqual([a["destino"] for a in acoes], ["b4", "b4"])
        self.assertEqual(acoes[-1]["fen"], cliente.get("/movimentos").json["fen"])

    def test_lance_manual_e_recomeco(self):
        cliente = self.abrir()
        inicio = cliente.get("/movimentos").json["fen"]
        self.assertEqual(cliente.post("/lance", json={"lance": "c3d2"}).status_code, 400)
        self.assertNotEqual(cliente.post("/lance", json={"lance": "c3b4"}).json["fen"], inicio)
        cliente.get("/").close()
        self.assertEqual(cliente.get("/movimentos").json["fen"], inicio)

    def test_agente_fica_sabendo_do_lance_manual(self):
        modelo = ModeloFalso([AIMessage("Recomendo d2d8."), AIMessage("A posição mudou.")])
        cliente = janela.criar_app(referencia, modelo, "A").test_client()
        cliente.post("/chat", json={"mensagem": "O que recomenda?"})
        fen = cliente.post("/lance", json={"lance": "c3b4"}).json["fen"]
        cliente.post("/chat", json={"mensagem": "E agora?"})
        sistema, _, recomendacao, aviso, pergunta = modelo.consultas[1]
        self.assertIn(fen, sistema.content)
        self.assertIn("depois destes lances: c3b4, c5b4.", sistema.content)
        self.assertEqual((recomendacao.content, pergunta.content), ("Recomendo d2d8.", "E agora?"))
        self.assertIn("Joguei c3b4", aviso.content)
        self.assertIn("c5b4", aviso.content)

    def test_agente_volta_o_lance_e_joga_outro(self):
        cliente = self.abrir(pedir(pedido("jogar_lance", {"lance": "c3b4"}, "1")), AIMessage("Joguei."),
                             pedir(pedido("voltar_lance", {}, "2"), pedido("simular_lance", TESTAR_TORRE, "3"), pedido("jogar_lance", {"lance": "d2d8"}, "4")), AIMessage("Troquei."))
        inicio = cliente.get("/movimentos").json["fen"]
        cliente.post("/chat", json={"mensagem": "Jogue."})
        dados = cliente.post("/chat", json={"mensagem": "Volte e jogue d2d8."}).json
        volta, teste, lance, resposta = dados["acoes"]
        self.assertEqual(volta, {"tipo": "volta", "desfeitos": ["c5b4", "c3b4"], "fen": inicio})
        self.assertEqual((teste["tipo"], teste["capturas"][0]["origem"]), ("teste", "b4"))
        self.assertEqual((lance["destino"], resposta["fen"]), ("d8", dados["fen"]))

    def test_voltar_nos_limites_da_partida(self):
        self.assertIn("erro", Partida("A").voltar())
        inicio = "1Q6/8/k7/8/8/2K5/8/8 w - - 0 1"
        with patch.dict(POSICOES, {"A": inicio}):
            partida = Partida("A")
        partida.jogar("c3b4")  # Afogamento: as pretas não respondem.
        self.assertEqual((partida.voltar()["desfeitos"], partida.board.fen()), (["c3b4"], inicio))

    def test_desafio_e_opcional(self):
        sem_voltar = SimpleNamespace(**{**vars(referencia), "criar_ferramentas": lambda s, j, v: referencia.criar_ferramentas(s, j, v)[:2]})
        with contextlib.redirect_stdout(io.StringIO()):
            verificar(sem_voltar, "tudo")
            verificar(referencia, "voltar")
            with self.assertRaisesRegex(ValueError, "desafio"):
                verificar(sem_voltar, "voltar")

    def test_fim_da_partida_chega_a_pagina_e_ao_agente(self):
        modelo = ModeloFalso([AIMessage("Empatou.")])
        with patch.dict(POSICOES, {"A": "1Q6/8/k7/8/8/2K5/8/8 w - - 0 1"}):
            cliente = janela.criar_app(referencia, modelo, "A").test_client()
        dados = cliente.post("/lance", json={"lance": "c3b4"}).json
        self.assertIn("afogamento", dados["fim"])
        self.assertEqual(dados["movimentos"], [])
        cliente.post("/chat", json={"mensagem": "E agora?"})
        self.assertIn("A partida terminou. Empate por afogamento", modelo.consultas[0][0].content)

    def test_descreve_cada_fim(self):
        casos = [("7k/6Q1/6K1/8/8/8/8/8 b - - 0 1", "vitória das brancas"), ("8/8/8/8/8/6k1/6q1/7K w - - 0 1", "vitória das pretas"),
                 ("8/8/k7/8/8/2K5/8/8 w - - 0 1", "falta de peças")]
        for fen, esperado in casos:
            with self.subTest(fen=fen):
                self.assertIn(esperado, descrever_fim(chess.Board(fen)))
        self.assertIsNone(descrever_fim(chess.Board()))

    def test_erro_do_aluno_aparece_no_chat(self):
        cliente = janela.criar_app(prototipo_aluno, None, "A").test_client()
        with self.assertLogs("visualizacao.janela", level="ERROR"):
            resposta = cliente.post("/chat", json={"mensagem": "Oi"})
        self.assertEqual(resposta.status_code, 500)
        self.assertIn("TODO", resposta.json["detail"])


class Arvore(unittest.TestCase):
    def test_arvore_concorda_com_a_biblioteca(self):
        for posicao in POSICOES:
            with self.subTest(posicao=posicao):
                dados = criar_app_da_arvore(posicao).test_client().get("/dados").json
                lances = dados["lances"]
                rasa, funda = dados["buscas"]
                self.assertEqual(len(lances), rasa["estados"])
                self.assertEqual(len(lances) + sum(len(l["respostas"]) for l in lances), funda["estados"])
                self.assertEqual(max(l["saldo"] for l in lances), rasa["saldo"])
                self.assertEqual(max(l["saldo_com_resposta"] for l in lances), funda["saldo"])
                escolhido = [l for l in lances if l["origem"] + l["destino"] == funda["lance"]][0]
                self.assertEqual(escolhido["saldo_com_resposta"], funda["saldo"])


class Comparacao(unittest.TestCase):
    def test_minmax_em_a_e_b(self):
        esperado = {("A", 1): ("c3e5", 30), ("A", 2): ("c3b4", 562), ("B", 1): ("c3e5", 31), ("B", 2): ("c3e5", 538)}
        for (posicao, profundidade), resultado in esperado.items():
            with self.subTest(posicao=posicao, profundidade=profundidade):
                busca = buscar_com_minmax(chess.Board(POSICOES[posicao]), profundidade)
                self.assertEqual((busca["lance"], busca["estados"]), resultado)

    def test_react_registra_testes_consultas_e_pedido(self):
        modelo = ModeloFalso([pedir(pedido("simular_lance", TESTAR_TORRE, "1")),
                              pedir(pedido("jogar_lance", {"lance": "c3b4"}, "2")), AIMessage("Joguei.")])
        decisao = comparacao.decidir_com_react(referencia, modelo, "A", "Proteja a dama.")
        self.assertEqual(decisao, {"lance": "c3b4", "testados": ["c3e5"], "consultas": 3})
        self.assertIn("Proteja a dama.", modelo.consultas[0][-1].content)

    def test_saida_completa(self):
        modelo = ModeloFalso([AIMessage("Não sei.")] * 4)
        saida = io.StringIO()
        with patch.object(comparacao, "carregar_modelo", return_value=modelo), contextlib.redirect_stdout(saida):
            comparacao.comparar(referencia, "Proteja a dama.", 2)
        self.assertEqual(saida.getvalue().count("não jogou"), 4)


class Verificacoes(unittest.TestCase):
    def rodar(self, agente, passo):
        with contextlib.redirect_stdout(io.StringIO()) as saida:
            verificar(agente, passo)
        return saida.getvalue()

    def test_referencia_completa(self):
        self.assertEqual(self.rodar(referencia, "tudo").count("OK: "), 7)

    def test_arquivo_do_aluno_comeca_no_todo_1(self):
        with self.assertRaisesRegex(NotImplementedError, "TODO 1"):
            self.rodar(prototipo_aluno, "tudo")

    def test_erros_comuns_apontam_o_todo(self):
        def com(**trocas):
            return SimpleNamespace(**{**vars(referencia), **trocas})

        def so_argumentos(resposta, ferramentas):
            return [ferramentas[0].invoke(c["args"]) for c in resposta.tool_calls]

        def ciclo(ligar=True, guardar=True, observar=True, limite=True):
            def executar_ciclo(modelo, mensagens, ferramentas, max_passos=8):
                ligado = modelo.bind_tools(ferramentas) if ligar else modelo
                for _ in range(max_passos if limite else 100):
                    resposta = ligado.invoke(mensagens)
                    if guardar or not resposta.tool_calls:
                        mensagens.append(resposta)
                    if not resposta.tool_calls:
                        return resposta.text
                    observacoes = referencia.executar_chamadas(resposta, ferramentas)
                    if observar:
                        mensagens.extend(observacoes)
                return "Limite."
            return com(executar_ciclo=executar_ciclo)

        self.rodar(ciclo(), "ciclo")
        casos = [
            ("modelo", com(criar_modelo=lambda nome, chave: None), "devolva um ChatOpenAI"),
            ("modelo", com(criar_modelo=lambda nome, chave: referencia.criar_modelo("outro", chave)), "model=nome"),
            ("mensagens", com(INSTRUCOES="\n"), "escreva o texto"),
            ("mensagens", com(montar_mensagens=lambda p, h, m: referencia.montar_mensagens(p, [], m)), "TODO 2"),
            ("mensagens", com(montar_mensagens=lambda p, h, m: referencia.montar_mensagens("", h, m)), "a posição"),
            ("simular", com(criar_ferramentas=lambda s, j, v: referencia.criar_ferramentas(lambda *_: None, j, v)), "TODO 3"),
            ("jogar", com(criar_ferramentas=lambda s, j, v: referencia.criar_ferramentas(s, lambda _: {}, v)), "TODO 4"),
            ("ligar", com(ligar_ferramentas=lambda modelo, f: modelo), "TODO 5"),
            ("ligar", com(ligar_ferramentas=lambda modelo, f: None), "TODO 5"),
            ("observar", com(executar_chamadas=so_argumentos), "chamada inteira"),
            ("observar", com(executar_chamadas=lambda r, f: referencia.executar_chamadas(r, f)[:1]), "TODO 6"),
            ("ciclo", ciclo(ligar=False), "ligar_ferramentas"),
            ("ciclo", ciclo(guardar=False), "antes das observações"),
            ("ciclo", ciclo(observar=False), "acrescente as observações"),
            ("ciclo", ciclo(limite=False), "limite de passos"),
        ]
        for passo, agente, trecho in casos:
            with self.subTest(passo=passo, trecho=trecho), self.assertRaisesRegex(ValueError, trecho):
                self.rodar(agente, passo)


if __name__ == "__main__":
    unittest.main()
