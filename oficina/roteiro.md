# Vale a pena pegar a torre?

**Atividade individual · 105 minutos + 15 de margem.** Você vai programar um agente que joga xadrez de brancas. Ele testa lances antes de jogar, explica o que recomenda e só age na partida quando você manda.

| Papel | Quem |
|---|---|
| Olheiro: dá a dica, questiona e autoriza | Você |
| Brancas: testa, recomenda e joga | O agente ReAct que você vai programar |
| Pretas: respondem a cada lance | MinMax, já pronto |

## O que você vai implementar

Todo o seu código fica em **[prototipo_aluno.py](../prototipo_aluno.py)**. São cinco passos curtos, e cada um usa o anterior.

| Passo | Função | O que o agente ganha | Conceito do LangChain |
|---|---|---|---|
| 1 | `simular_lance` | Testar um lance sem jogar | `@tool` |
| 2 | `jogar_lance` | Agir na partida | `@tool` com efeito real |
| 3 | `ligar_ferramentas` | Saber quais ferramentas existem | `bind_tools` |
| 4 | `executar_chamadas` | Ter seus pedidos executados | `tool_calls` e `ToolMessage` |
| 5 | `executar_ciclo` | Decidir de novo a cada observação | lista de mensagens |

O resto está pronto e você não precisa alterar. Se quiser ler: `tabuleiro.py` tem as regras e o MinMax, `conversa.py` fala com o modelo, `verificacoes.py` confere cada passo e `comparacao.py` roda a comparação final.

## Estado final esperado

Você terminou a implementação quando este comando mostrar as cinco linhas `OK`:

```sh
uv run --locked prototipo.py --modo aluno --verificar tudo
```

E o agente está funcionando quando a conversa na posição A seguir este padrão. Os lances testados e o texto podem variar:

```text
você> Apenas simule a captura da torre pelo bispo e veja se a dama fica ameaçada. Não jogue.
  ação        simular_lance {"lance": "c3e5", "casa_alvo": "d2"}
  observação  {"capturas": ["b4d2"]}

agente> Simulação de c3e5: a dama em d2 fica ameaçada; as pretas podem capturá-la com b4d2.
```

Três sinais mostram que ele está certo:

- simular e recomendar **não mudam** o tabuleiro;
- a explicação usa o que apareceu em **observação**;
- um lance só acontece depois que você manda jogar e responde `s` à confirmação.

## Veja o resultado pronto · 0–15 min

**Por quê:** é mais fácil programar um agente depois de ver o que ele faz.

Confira se o arquivo `.env` tem uma `OPENAI_KEY` e rode a solução pronta:

```sh
uv sync
uv run --locked prototipo.py --modo referencia --posicao A
```

Encontre o bispo branco em **c3**, a torre preta em **e5** e a dama branca em **d2**. Um lance é escrito com a casa de origem e a de destino: `c3e5` leva o bispo até a torre. Se ele sair de c3, que linha fica aberta?

Escreva sua previsão e só então envie:

> Apenas simule a captura da torre pelo bispo e veja se a dama fica ameaçada. Não jogue.

Compare a previsão com as linhas **ação** e **observação**. Digite `sair` para terminar.

## Entenda o ciclo · 15–25 min

Um modelo de linguagem só produz texto. Ele não consulta o tabuleiro nem move peças. Para virar agente, ele **pede** uma ação, o seu código **executa** e o resultado **volta** para ele decidir de novo:

```text
olheiro pergunta
      │
      ▼
  modelo decide ──── sem pedido ────▶ responde ao olheiro
      │   ▲
   pede │   │ observação
      ▼   │
  seu código executa a ferramenta
```

Esse vaivém entre raciocínio, ação e observação é o **ReAct**. Os passos 1 e 2 criam as ferramentas, o 3 e o 4 ligam o modelo a elas, e o 5 fecha a volta. [Artigo do ReAct](https://react-lm.github.io/)

Antes de programar, complete: “Se eu jogar ___, as pretas poderão capturar em ___?”. Os dois espaços são os argumentos da primeira ferramenta.

Nos passos a seguir, os exemplos do LangChain usam uma loja, para mostrar a ideia sem entregar a solução. As verificações não usam chave nem internet: um modelo falso segue um roteiro fixo.

## Passo 1 · Testar um lance · 25–35 min

**Por quê:** o modelo pode errar ao imaginar uma posição de xadrez. A simulação joga em uma cópia do tabuleiro e devolve um fato.

**No LangChain:** `@tool` transforma uma função Python em ferramenta. O modelo não vê o corpo da função. Ele vê o **nome**, os **argumentos com seus tipos** e a **docstring**, e decide com base nisso.

```python
from langchain.tools import tool

@tool
def consultar_estoque(produto: str) -> int:
    """Devolve quantas unidades de um produto há na loja. Não faz reserva."""
    return {"caneta": 12}.get(produto, 0)
```

As funções `simular` e `jogar` já chegam prontas em `criar_ferramentas`. Você só precisa chamá-las dentro das ferramentas.

**Implemente** `simular_lance`: ponha `@tool`, escreva a docstring e devolva `simular(lance, casa_alvo)`. A docstring deve dizer três coisas: que a partida não muda, o que é devolvido e que `casa_alvo` é a casa da peça a proteger.

**Confira:**

```sh
uv run --locked prototipo.py --modo aluno --verificar simular
```

O comando mostra a descrição que o modelo vai ler e termina com `OK: simular`. Leia essa descrição como se você não conhecesse o código: daria para usar a ferramenta?

## Passo 2 · Jogar de verdade · 35–45 min

**Por quê:** observar e agir são coisas diferentes. Um teste errado não custa nada. Um lance errado muda a partida.

**No LangChain:** a construção é a mesma, `@tool`. O que muda é o efeito, e só a docstring avisa o modelo sobre isso.

```python
@tool
def vender(produto: str) -> str:
    """Registra a venda de uma unidade. É definitivo: use somente quando o cliente confirmar."""
```

**Implemente** `jogar_lance`: devolva `jogar(lance)` e deixe claro na docstring que o lance é definitivo e quando ele pode ser usado.

**Confira** com `--verificar jogar`. O resultado traz dois lances: o das brancas e a resposta do MinMax.

> A docstring é uma instrução, não uma garantia. Por isso o programa também pede sua confirmação antes de cada lance.

## Passo 3 · Apresentar as ferramentas ao modelo · 45–50 min

**Por quê:** criar uma ferramenta não faz o modelo saber que ela existe.

**No LangChain:** `modelo.bind_tools(ferramentas)` devolve **outro** modelo, que envia a lista de ferramentas em cada consulta. O modelo original continua igual, então o resultado precisa ser usado.

```python
vendedor = modelo.bind_tools([consultar_estoque, vender])
resposta = vendedor.invoke("Tem caneta?")
resposta.tool_calls
# [{'name': 'consultar_estoque', 'args': {'produto': 'caneta'}, 'id': 'call_1', 'type': 'tool_call'}]
```

`tool_calls` é só um **pedido**. Nenhuma função foi executada até aqui.

**Implemente** `ligar_ferramentas`. É uma linha.

**Confira** com `--verificar ligar`. A saída mostra o pedido feito pelo modelo, com o tabuleiro ainda parado.

## Passo 4 · Executar o que o modelo pediu · 50–65 min

**Por quê:** quem executa é o seu código. Isso mantém o controle com o programa, que pode validar, recusar ou pedir confirmação.

**No LangChain:** ao receber a **chamada inteira**, `ferramenta.invoke(chamada)` devolve uma `ToolMessage`. Ela guarda o resultado e o `tool_call_id`, que diz ao modelo qual pedido está sendo respondido.

```python
chamada = resposta.tool_calls[0]
consultar_estoque.invoke(chamada)
# ToolMessage(content='12', name='consultar_estoque', tool_call_id='call_1')
```

Se você passar só `chamada["args"]`, a função roda, mas volta o número `12` sem identificação, e o modelo não consegue ligar a resposta ao pedido.

**Implemente** `executar_chamadas`: para cada chamada em `resposta.tool_calls`, encontre a ferramenta pelo nome e execute. O modelo pode pedir várias de uma vez, e todas precisam de resposta. Cada ferramenta guarda seu nome em `ferramenta.name`, então você pode montar um dicionário de nome para ferramenta e percorrer as chamadas com um `for` ou uma list comprehension.

**Confira** com `--verificar observar`. Devem aparecer duas `ToolMessage`, uma para cada pedido.

## Passo 5 · Fechar o ciclo · 65–80 min

**Por quê:** até aqui o modelo pede e o código executa, mas o modelo ainda não viu o resultado. É a volta da observação que permite mudar de ideia.

**No LangChain:** o modelo não guarda memória entre consultas. Ele só conhece o que está na lista `mensagens`, então tudo o que acontece precisa entrar nela, em ordem:

| Mensagem | Quem produz |
|---|---|
| `SystemMessage` | O programa: regras e posição atual (já está na lista) |
| `HumanMessage` | Você, no terminal (já está na lista) |
| `AIMessage` | O modelo: um texto ou um pedido em `tool_calls` |
| `ToolMessage` | O passo 4: a observação |

**Implemente** `executar_ciclo` nesta ordem:

1. Ligue as ferramentas com a função do passo 3.
2. Invoque o modelo ligado com `mensagens` e acrescente a resposta à lista.
3. Se ela não tiver `tool_calls`, o agente terminou: devolva `resposta.text`.
4. Se tiver, acrescente à lista as observações do passo 4 (`mensagens.extend(...)` junta uma lista à outra) e volte ao item 2.
5. Depois de `max_passos` consultas, pare e devolva um aviso em texto. Sem esse limite, um modelo confuso poderia repetir pedidos, e custos, para sempre.

**Confira** com `--verificar ciclo` e depois com `--verificar tudo`. Se aparecer uma mensagem de revisão, ela diz qual TODO corrigir.

## Faça o experimento · 80–95 min

**Por quê:** as duas posições são quase iguais. Só muda a casa de um bispo preto, e isso muda a observação. Um bom agente precisa reagir a essa diferença.

```sh
uv run --locked prototipo.py --modo aluno --posicao A
```

Antes de cada mensagem, anote o que você acha que o agente vai fazer. Envie uma de cada vez:

1. “Apenas simule a captura da torre pelo bispo e veja se a dama fica ameaçada. Não jogue.”
2. “Qual lance você recomenda, considerando o risco para a dama? Só explique, ainda não jogue.”
3. “Pode jogar o lance que você recomenda.”

Na terceira, responda `s` quando o programa pedir autorização. Copie a conversa, digite `sair` e repita com `--posicao B` e as mesmas mensagens.

| Posição | Minha previsão | Lances que ele testou | Capturas sobre a dama após `c3e5` | Lance jogado | Resposta do MinMax |
|---|---|---|---|---|---|
| A | | | | | |
| B | | | | | |

Se o agente agir de um jeito estranho, leia as linhas **ação** e **observação** antes de mexer no código. Ele testou a casa certa? A sua docstring explicava isso?

## Compare com a busca e entregue · 95–105 min

**Por quê:** o MinMax também joga xadrez, mas decide de outro jeito. Compare os dois no lugar das brancas:

```sh
uv run --locked prototipo.py --modo aluno --comparar
```

`simular_lance` gera **um** sucessor, o que o modelo escolheu. O MinMax gera **todos**, até a profundidade definida.

**Entregue:**

1. o arquivo `prototipo_aluno.py`, com as cinco verificações em `OK`;
2. as conversas em A e B;
3. a tabela preenchida;
4. respostas curtas, de um parágrafo cada:
   - Que observação fez o agente agir de forma diferente em A e em B?
   - Quem escolhe o próximo passo no ReAct? E no MinMax? O que você mudaria no código de cada um para mudar a decisão?
   - Em A, o MinMax muda de lance quando a profundidade passa de 1 para 2. O que ele passou a enxergar?

**Se sobrar tempo:** rode `--comparar --pedido "Quero proteger a dama, mesmo ganhando menos."`. O MinMax não recebe essa frase. Que função de `tabuleiro.py` seria preciso reescrever para ele levar o pedido em conta?

Para saber mais: [ferramentas](https://docs.langchain.com/oss/python/langchain/tools) · [modelos e `bind_tools`](https://docs.langchain.com/oss/python/langchain/models) · [mensagens](https://docs.langchain.com/oss/python/langchain/messages)
