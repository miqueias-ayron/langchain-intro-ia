"""Ponto de partida da atividade: conversa, verificações e comparação."""
import argparse

from openai import OpenAIError

from comparacao import comparar
from conversa import carregar_modelo, confirmar_no_terminal, conversar
from janela import abrir_janela
from tabuleiro import POSICOES, Partida
from verificacoes import VERIFICACOES, verificar


def ler_opcoes():
    parser = argparse.ArgumentParser(description="Agente ReAct que joga xadrez de brancas.")
    parser.add_argument("--modo", choices=["referencia", "aluno"], default="referencia")
    parser.add_argument("--posicao", choices=list(POSICOES), default="A")
    parser.add_argument("--janela", action="store_true", help="conversa em uma janela com tabuleiro, em vez do terminal")
    parser.add_argument("--verificar", choices=list(VERIFICACOES) + ["tudo"], help="confere um passo do roteiro")
    parser.add_argument("--perguntar", metavar="TEXTO", help="fala com o modelo puro, sem tabuleiro e sem ferramentas")
    parser.add_argument("--comparar", action="store_true", help="compara MinMax e ReAct em A e B")
    parser.add_argument("--pedido", default="Quero o melhor lance para as brancas.", help="pedido usado em --comparar")
    parser.add_argument("--repeticoes", type=int, default=3, help="execuções do ReAct por posição em --comparar")
    return parser.parse_args()


def main():
    opcoes = ler_opcoes()
    if opcoes.modo == "aluno":
        import prototipo_aluno as agente
    else:
        from referencia import prototipo_resolvido as agente

    try:
        if opcoes.verificar:
            verificar(agente, opcoes.verificar)
        elif opcoes.perguntar:
            modelo = carregar_modelo(agente)
            print(modelo.invoke(opcoes.perguntar).text)
        elif opcoes.comparar:
            comparar(agente, opcoes.pedido, opcoes.repeticoes)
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
    main()
