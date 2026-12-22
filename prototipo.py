"""Ponto de partida da atividade: conversa, verificações e comparação."""
import argparse

from openai import OpenAIError

import prototipo_aluno
from apoio.comparacao import comparar
from apoio.conversa import carregar_modelo, confirmar_no_terminal, conversar
from apoio.tabuleiro import POSICOES, Partida
from apoio.verificacoes import VERIFICACOES, verificar
from visualizacao.arvore import abrir_arvore
from visualizacao.janela import abrir_janela


def ler_opcoes():
    parser = argparse.ArgumentParser(description="Agente ReAct que joga xadrez de brancas.")
    parser.add_argument("--posicao", choices=list(POSICOES), default="A")
    parser.add_argument("--janela", action="store_true", help="conversa em uma janela com tabuleiro, em vez do terminal")
    parser.add_argument("--verificar", choices=list(VERIFICACOES) + ["tudo"], help="confere um passo do roteiro")
    parser.add_argument("--perguntar", metavar="TEXTO", help="fala com o modelo puro, sem tabuleiro e sem ferramentas")
    parser.add_argument("--comparar", action="store_true", help="compara MinMax e ReAct em A e B")
    parser.add_argument("--arvore", action="store_true", help="mostra em uma janela os lances que o MinMax gera")
    parser.add_argument("--pedido", default="Quero o melhor lance para as brancas.", help="pedido usado em --comparar")
    parser.add_argument("--repeticoes", type=int, default=3, help="execuções do ReAct por posição em --comparar")
    return parser.parse_args()


def main(agente):
    opcoes = ler_opcoes()
    try:
        if opcoes.verificar:
            verificar(agente, opcoes.verificar)
        elif opcoes.perguntar:
            modelo = carregar_modelo(agente)
            print(modelo.invoke(opcoes.perguntar).text)
        elif opcoes.comparar:
            comparar(agente, opcoes.pedido, opcoes.repeticoes)
        elif opcoes.arvore:
            abrir_arvore(opcoes.posicao)
        elif opcoes.janela:
            abrir_janela(agente, carregar_modelo(agente), opcoes.posicao)
        else:
            partida = Partida(opcoes.posicao, confirmar_no_terminal, mostrar_passos=True)
            conversar(agente, carregar_modelo(agente), partida)
    except (NotImplementedError, ValueError) as erro:
        raise SystemExit(str(erro))
    except OpenAIError as erro:
        raise SystemExit(f"A OpenAI não respondeu ({type(erro).__name__}). Confira a chave, o limite e a internet.")


if __name__ == "__main__":
    main(prototipo_aluno)
