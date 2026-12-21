# Agente de xadrez com LangChain

Seu bispo pode capturar uma torre, mas a dama talvez fique exposta. Nesta atividade individual, você programa um agente ReAct que testa o lance antes de jogar e compara o jeito dele de decidir com o do MinMax.

**[Abrir o guia da atividade](https://miqueias-ayron.github.io/langchain-intro-ia/)**: a página traz todos os passos, com exemplos, imagens e links.

## Começar

Use **uv** e **Python 3.11 ou superior**. O uv instala as dependências do `pyproject.toml` nas versões do `uv.lock`.

```sh
uv sync
```

Se ainda não houver um `.env`, copie `.env.example` para `.env` e preencha `OPENAI_KEY`. Depois, veja a solução funcionando:

```sh
uv run --locked prototipo.py --posicao A
```

Para usar o tabuleiro gráfico com chat, acrescente `--janela`. As mensagens e a posição são enviadas à OpenAI, com custo por uso.

## Fazer a atividade

Siga o [guia](https://miqueias-ayron.github.io/langchain-intro-ia/) ou o [roteiro em texto](oficina/roteiro.md): cerca de 120 minutos. Você completa sete passos em [prototipo_aluno.py](prototipo_aluno.py) e confere uma de cada vez, sem chave nem internet:

```sh
uv run --locked prototipo.py --modo aluno --verificar modelo
```

Os passos são `modelo`, `mensagens`, `simular`, `jogar`, `ligar`, `observar` e `ciclo`. Com `tudo`, o comando confere os sete. O [guia do monitor](oficina/guia_monitor.md) traz os resultados esperados e a avaliação.

## Comparar ReAct e MinMax

```sh
uv run --locked prototipo.py --comparar
uv run --locked prototipo.py --comparar --pedido "Quero proteger a dama, mesmo ganhando menos."
```

A parte do MinMax aparece mesmo sem chave.

## Versão anterior, em janela

`chat.py` abre um tabuleiro gráfico com chat e usa um modelo local no **Ollama**. Ela não faz parte do roteiro atual. Foi testada no Windows com WebView2.

```sh
ollama pull ollama.com/library/qwen2.5:1.5b
uv run --locked chat.py --posicao A
```

No Windows, `Xadrez.vbs` abre uma partida do zero. As peças brancas podem ser movidas pelo chat, com o mouse ou com Tab e Enter. “Desfaz a última jogada” volta uma rodada.

## Testar

```sh
uv run python -m unittest discover -s tests
uv run python tests/rodada_chat.py
```

O primeiro comando não usa modelo nem navegador. O segundo testa a versão em janela com Ollama e Edge reais; com `--parte`, roda só um trecho.
