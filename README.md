# Xadrez em duplas

Seu bispo pode capturar uma torre. O olheiro avisa que a dama pode ficar exposta. Onde vale a pena olhar antes de jogar?

## Rodar a demonstração

Na pasta do projeto, use **uv**, **Python 3.11 ou superior** e **Ollama em execução**. A janela foi testada no Windows com WebView2. O **uv** instala as dependências do `pyproject.toml` nas versões do `uv.lock`. Prepare tudo antes da aula:

```sh
uv sync
ollama pull ollama.com/library/qwen2.5:1.5b
uv run --locked chat.py --modo referencia --posicao A
```

Na janela, envie as mensagens nesta ordem:

1. “Apenas simule a captura da torre pelo bispo e veja se a dama fica ameaçada. Não jogue.”
2. “Qual lance você recomenda, considerando o risco para a dama? Explique antes de jogar.”
3. “Pode jogar o lance que você recomenda.”

O tabuleiro fica parado durante as duas primeiras mensagens. Após a autorização, a janela anima o lance das brancas e a resposta do MinMax. Feche a janela, repita o comando com `--posicao B` e envie as mesmas mensagens.

No Windows, `Xadrez.vbs` abre uma partida do zero, com as 32 peças. Você também pode pedir **“Quero a posição inicial com todas as peças”** pelo chat. **“Desfaz a última jogada”** volta uma rodada, incluindo a resposta das pretas.

Para mover uma peça branca sem o chat, clique nela e depois em uma das casas destacadas. Pelo teclado, use Tab e Enter. As pretas respondem em seguida.

## Protótipo com OpenAI

Versão no terminal em que o modelo escolhe as ferramentas e a dupla escreve o ciclo ReAct. Preencha `OPENAI_KEY` no `.env` (copie de `.env.example`, se ele não existir) e execute:

```sh
uv run --locked prototipo.py --posicao A
```

Para ver MinMax e ReAct decidindo pelas brancas nas posições A e B:

```sh
uv run --locked prototipo.py --comparar
uv run --locked prototipo.py --comparar --pedido "Quero proteger a dama, mesmo ganhando menos."
```

A parte do MinMax aparece mesmo sem chave. As mensagens e a posição são enviadas à OpenAI, com custo por uso. Para verificar os TODOs de `prototipo_aluno.py` sem chave, use `--modo aluno --verificar simular`, `jogar` ou `ciclo`. Os testes ficam em `tests/test_prototipo.py`:

```sh
uv run python -m unittest tests/test_prototipo.py
```

## Testar

```sh
uv run python -m unittest discover -s tests
uv run python tests/rodada_chat.py
```

O primeiro comando confere as regras sem modelo nem navegador. O segundo usa Ollama e Edge reais. Com `--parte`, ele roda só um trecho, e trechos diferentes podem rodar ao mesmo tempo.

## Fazer a oficina

O [roteiro da dupla](oficina/roteiro.md) prevê 105 minutos e 15 de margem. Os alunos completam as duas ferramentas e o ciclo ReAct em [agente_aluno.py](agente_aluno.py). O [guia do monitor](oficina/guia_monitor.md) explica como conduzir a comparação com os agentes da disciplina e avaliar as rodadas.
