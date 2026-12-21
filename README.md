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
| `apoio/tabuleiro.py` | Regras, operações do agente e MinMax |
| `apoio/conversa.py` | Chave, histórico e conversa no terminal |
| `apoio/verificacoes.py` | Confere cada passo sem usar a OpenAI |
| `apoio/comparacao.py` | MinMax e ReAct lado a lado |
| `visualizacao/` | Tabuleiro com chat e imagens das peças |
| `docs/` e `mkdocs.yml` | Página da atividade |

`prototipo.py`, `prototipo_aluno.py`, `apoio/` e `visualizacao/` são iguais nos dois repositórios. Ao corrigir um deles aqui, copie a mudança para o repositório dos alunos.

## Alterar a página

A página usa MkDocs com o tema Material, como o [site da disciplina](https://github.com/Insper/ia_bcc). O texto fica em `docs/index.md`. Para ver as mudanças enquanto escreve:

```sh
uv run --group pagina mkdocs serve
```

Cada push na `main` publica a página. Para levar a atividade ao site da disciplina, copie `docs/index.md` e `docs/imagens/` para uma pasta de aula e acrescente os arquivos de `docs/css/` e `docs/js/` ao `mkdocs.yml` de lá.

## Testar

```sh
uv run python -m unittest discover -s tests
```
