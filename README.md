# Agente de xadrez com LangChain: material do professor

Atividade individual em que o aluno programa um agente ReAct com LangChain. O agente testa lances de xadrez antes de jogar, e o aluno compara o jeito dele de decidir com o do MinMax.

Este repositório tem a solução e o guia do monitor. Os alunos usam outro:

| Para | Onde |
|---|---|
| Alunos: guia passo a passo | [Página da atividade](https://miqueias-ayron.github.io/langchain-intro-ia/) |
| Alunos: código inicial para fork | [langchain-intro-ia-aluno](https://github.com/miqueias-ayron/langchain-intro-ia-aluno) |
| Professor: roteiro com tempos | [oficina/roteiro.md](oficina/roteiro.md) |
| Professor: resultados esperados e avaliação | [oficina/guia_monitor.md](oficina/guia_monitor.md) |
| Professor: solução | [referencia/prototipo_resolvido.py](referencia/prototipo_resolvido.py) |

## Rodar a solução

Instale o [uv](https://docs.astral.sh/uv/getting-started/installation/). Ele cuida do Python e das bibliotecas.

```sh
uv sync
cp .env.example .env
```

Preencha `OPENAI_KEY` no `.env` e abra o tabuleiro com chat:

```sh
uv run --locked solucao.py --posicao A --janela
```

Sem `--janela`, a conversa acontece no terminal. As mensagens e a posição são enviadas à OpenAI, com custo por uso.

| Comando | O que faz | Usa a chave? |
|---|---|---|
| `solucao.py --verificar tudo` | Confere os sete passos | Não |
| `solucao.py --comparar` | Põe MinMax e ReAct no lugar das brancas | Só na parte do ReAct |
| `prototipo.py` | Aceita os mesmos comandos, com o arquivo do aluno | Depende do comando |

## Arquivos

| Arquivo | Papel |
|---|---|
| `prototipo_aluno.py` | O único arquivo que o aluno edita |
| `prototipo.py` | Comandos do terminal |
| `tabuleiro.py` | Regras, operações do agente e MinMax |
| `conversa.py` | Chave, histórico e conversa no terminal |
| `janela.py`, `index.html`, `visualizacao.*`, `pecas/` | Tabuleiro com chat |
| `verificacoes.py` | Confere cada passo sem usar a OpenAI |
| `comparacao.py` | MinMax e ReAct lado a lado |
| `docs/` | Página da atividade |

Esses arquivos de código são iguais nos dois repositórios. Ao corrigir um deles aqui, copie a mudança para o repositório dos alunos.

## Testar

```sh
uv run python -m unittest discover -s tests
```
