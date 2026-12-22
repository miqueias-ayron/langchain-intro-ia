# Vale a pena pegar a torre?

**Atividade individual · cerca de 110 minutos.** Você vai programar um agente que joga xadrez de brancas. Ele testa lances antes de jogar, explica o que recomenda e só age na partida quando você manda. Você também pode mover as peças, e ele continua a partir da nova posição.

| Papel | Quem |
|---|---|
| Olheiro: orienta, questiona e manda jogar; também pode mover as brancas e interromper o agente | Você |
| Brancas: testa, recomenda e joga | O agente ReAct que você vai programar |
| Pretas: respondem a cada lance, seu ou do agente | MinMax, já pronto |

## O que você vai implementar

Todo o seu código fica em **[prototipo_aluno.py](../prototipo_aluno.py)**. São sete passos curtos. Cada um acrescenta uma capacidade ao agente.

| Passo | Função | O que o agente ganha | Conceito do LangChain |
|---|---|---|---|
| 1 | `criar_modelo` | Conversar | `ChatOpenAI` e `invoke` |
| 2 | `INSTRUCOES` e `montar_mensagens` | Papel, posição e memória da conversa | `SystemMessage` e `HumanMessage` |
| 3 | `simular_lance` | Testar um lance sem jogar | `@tool` |
| 4 | `jogar_lance` | Agir na partida | `@tool` com efeito real |
| 5 | `ligar_ferramentas` | Saber quais ferramentas existem | `bind_tools` |
| 6 | `executar_chamadas` | Ter seus pedidos executados | `tool_calls` e `ToolMessage` |
| 7 | `executar_ciclo` | Decidir de novo a cada observação | o ciclo ReAct |

O resto está pronto e você não precisa alterar. Se quiser ler, na pasta `apoio`: `tabuleiro.py` tem as regras e o MinMax, `conversa.py` lê a chave e cuida da conversa no terminal, `verificacoes.py` confere cada passo e `comparacao.py` roda a comparação final. A pasta `visualizacao` desenha o tabuleiro com chat.

## Estado final esperado

Você terminou a implementação quando este comando mostrar as sete linhas `OK`:

```sh
uv run --locked prototipo.py --verificar tudo
```

E o agente está funcionando quando a conversa na posição A seguir este padrão. Os lances testados e o texto podem variar:

```text
você> Apenas simule a captura da torre pelo bispo e veja se a dama fica ameaçada. Não jogue.
  ação        simular_lance {"lance": "c3e5", "casa_alvo": "d2"}
  observação  {"capturas": ["b4d2"]}

agente> Simulação de c3e5: a dama em d2 fica ameaçada; as pretas podem capturá-la com b4d2.
```

Quatro sinais mostram que ele está certo:

- simular e recomendar **não mudam** o tabuleiro;
- a explicação usa o que apareceu em **observação**;
- ele só joga quando você manda, e joga quantos lances você pedir;
- depois de um lance seu no tabuleiro, ele recomenda a partir da nova posição.

## Veja o resultado pronto · 0–10 min

**Por quê:** é mais fácil programar um agente depois de ver o que ele faz.

O monitor projeta o agente pronto na posição A. Enquanto isso, siga o README do repositório da atividade: faça o fork, clone, rode `uv sync` e preencha a `OPENAI_KEY` no `.env`.

Encontre o bispo branco em **c3**, a torre preta em **e5** e a dama branca em **d2**. Um lance é escrito com a casa de origem e a de destino: `c3e5` leva o bispo até a torre. Se ele sair de c3, que linha fica aberta?

Escreva sua previsão antes de o monitor enviar:

> Apenas simule a captura da torre pelo bispo e veja se a dama fica ameaçada. Não jogue.

Compare a previsão com o que o agente testou e observou.

## Entenda o ciclo · 10–15 min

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

Esse vaivém entre raciocínio, ação e observação é o **ReAct**. Os passos 1 e 2 criam o modelo e o que ele lê. O 3 e o 4 criam as ferramentas. O 5 e o 6 ligam o modelo a elas, e o 7 fecha a volta. [Artigo do ReAct](https://react-lm.github.io/)

Antes de programar, complete: “Se eu jogar ___, as pretas poderão capturar em ___?”. Os dois espaços serão os argumentos da primeira ferramenta.

Nos passos a seguir, os exemplos do LangChain usam uma loja, para mostrar a ideia sem entregar a solução. As verificações não usam chave nem internet: quando precisam de um modelo, usam um falso, com respostas prontas.

## Passo 1 · Criar o modelo · 15–25 min

**Por quê:** o modelo é quem decide. Antes de dar ferramentas a ele, veja o que ele consegue fazer sozinho.

**No LangChain:** `ChatOpenAI` representa um modelo de conversa da OpenAI. Criar o objeto não envia nada. A consulta acontece em `invoke`, que devolve uma `AIMessage`, e o texto dela fica em `.text`.

```python
from langchain_openai import ChatOpenAI

atendente = ChatOpenAI(model="gpt-6-luna", api_key="sua-chave")
resposta = atendente.invoke("Tem caneta?")
resposta.text
```

O atendente não sabe responder: ele nunca viu o estoque. Os outros modelos do LangChain também usam `invoke`, então trocar de fornecedor muda pouco código.

**Implemente** `criar_modelo(nome, chave)`: devolva um `ChatOpenAI` com os dois valores recebidos. O programa lê a chave no `.env` e a entrega à sua função. Nunca escreva a chave no código.

**Confira** e depois converse com o modelo puro. O segundo comando usa a chave:

```sh
uv run --locked prototipo.py --verificar modelo
uv run --locked prototipo.py --perguntar "Na minha partida, a dama está segura?"
```

Ele conhece a sua partida? Anote o que falta para ele poder responder.

## Passo 2 · Montar o que o modelo lê · 25–40 min

**Por quê:** o modelo não vê o tabuleiro e não lembra da pergunta anterior. Em cada consulta, ele só sabe o que está nas mensagens que recebe.

**No LangChain:** uma conversa é uma lista de mensagens, e o tipo de cada uma diz quem falou:

```python
from langchain.messages import AIMessage, HumanMessage, SystemMessage

mensagens = [
    SystemMessage("Você atende em uma papelaria. Não prometa o que não conferiu.\n\nHoje: segunda-feira."),
    HumanMessage("Bom dia!"),
    AIMessage("Bom dia! Como posso ajudar?"),
    HumanMessage("Tem caneta?"),
]
atendente.invoke(mensagens)
```

A `SystemMessage` traz o papel e as regras. A `HumanMessage` traz a fala da pessoa. A `AIMessage` guarda o que o modelo já respondeu.

**Implemente** em duas partes:

1. Em `INSTRUCOES`, escreva o papel e as regras do agente. Responda a estas perguntas: quem ele é e com quem fala? O que deve conferir antes de recomendar um lance? Como compara o que ganha com o que perde? Quando pode jogar de verdade? Diga também que os lances são escritos como `c3e5`.
2. Em `montar_mensagens`, devolva uma lista nova: a `SystemMessage` com `INSTRUCOES` e a posição, depois o histórico, depois a `HumanMessage`. O `+` junta duas listas.

Escreva regras gerais. Uma casa ou um lance fixo, como “não jogue c3e5”, resolveria uma posição e estragaria a outra.

**Confira** com `--verificar mensagens`. A verificação confere a estrutura. Se as instruções são boas, você só descobre no experimento, e poderá melhorá-las lá.

## Passo 3 · Testar um lance · 40–50 min

**Por quê:** o modelo pode errar ao imaginar uma posição de xadrez. A simulação joga em uma cópia do tabuleiro e devolve um fato.

**No LangChain:** `@tool` transforma uma função Python em ferramenta. O modelo não vê o corpo da função. Ele vê o **nome**, os **argumentos com seus tipos** e a **docstring**, e decide com base nisso.

```python
from langchain.tools import tool

@tool
def consultar_estoque(produto: str) -> int:
    """Devolve quantas unidades de um produto há na loja. Não faz reserva."""
    return {"caneta": 12}.get(produto, 0)
```

As funções `simular` e `jogar` já chegam prontas em `criar_ferramentas`. `voltar` também, mas só será usada no desafio opcional. Você só precisa chamá-las dentro das ferramentas.

**Implemente** `simular_lance`: ponha `@tool`, escreva a docstring e devolva `simular(lance, casa_alvo)`. A docstring deve dizer três coisas: que a partida não muda, o que é devolvido e que `casa_alvo` é a casa da peça a proteger.

**Confira:**

```sh
uv run --locked prototipo.py --verificar simular
```

O comando mostra a descrição que o modelo vai ler e termina com `OK: simular`. Leia essa descrição como se você não conhecesse o código: daria para usar a ferramenta?

## Passo 4 · Jogar de verdade · 50–55 min

**Por quê:** observar e agir são coisas diferentes. Um teste errado não custa nada. Um lance errado muda a partida.

**No LangChain:** a construção é a mesma, `@tool`. O que muda é o efeito, e só a docstring avisa o modelo sobre isso.

```python
@tool
def vender(produto: str) -> str:
    """Registra a venda de uma unidade. É definitivo: use somente quando o cliente confirmar."""
```

**Implemente** `jogar_lance`: devolva `jogar(lance)` e deixe claro na docstring que o lance é definitivo e quando ele pode ser usado.

**Confira** com `--verificar jogar`. O resultado traz dois lances: o das brancas e a resposta do MinMax.

> Não há botão de autorizar: o agente lê o seu pedido e decide se joga. A docstring é uma instrução, não uma garantia. Aqui o risco é perder uma partida. Em um sistema que faz pagamentos, o programa deveria pedir confirmação.

## Passo 5 · Apresentar as ferramentas ao modelo · 55–60 min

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

## Passo 6 · Executar o que o modelo pediu · 60–72 min

**Por quê:** quem executa é o seu código. Isso mantém o controle com o programa, que pode validar, recusar ou interromper.

**No LangChain:** ao receber a **chamada inteira**, `ferramenta.invoke(chamada)` devolve uma `ToolMessage`. Ela guarda o resultado e o `tool_call_id`, que diz ao modelo qual pedido está sendo respondido.

```python
chamada = resposta.tool_calls[0]
consultar_estoque.invoke(chamada)
# ToolMessage(content='12', name='consultar_estoque', tool_call_id='call_1')
```

Se você passar só `chamada["args"]`, a função roda, mas volta o número `12` sem identificação, e o modelo não consegue ligar a resposta ao pedido.

**Implemente** `executar_chamadas`: para cada chamada em `resposta.tool_calls`, encontre a ferramenta pelo nome e execute. O modelo pode pedir várias de uma vez, e todas precisam de resposta. Cada ferramenta guarda seu nome em `ferramenta.name`, então você pode montar um dicionário de nome para ferramenta e percorrer as chamadas com um `for` ou uma list comprehension.

**Confira** com `--verificar observar`. Devem aparecer duas `ToolMessage`, uma para cada pedido.

## Passo 7 · Fechar o ciclo · 72–87 min

**Por quê:** até aqui o modelo pede e o código executa, mas o modelo ainda não viu o resultado. É a volta da observação que permite mudar de ideia.

**No LangChain:** vale a mesma regra do passo 2. O modelo só conhece o que está em `mensagens`, então cada pedido e cada observação precisam entrar na lista, em ordem:

| Mensagem | Quem produz |
|---|---|
| `SystemMessage` | O passo 2: instruções e posição (já está na lista) |
| `HumanMessage` | O passo 2: a fala do olheiro (já está na lista) |
| `AIMessage` | O modelo: um texto ou um pedido em `tool_calls` |
| `ToolMessage` | O passo 6: a observação |

**Implemente** `executar_ciclo` nesta ordem:

1. Ligue as ferramentas com a função do passo 5.
2. Invoque o modelo ligado com `mensagens` e acrescente a resposta à lista.
3. Se ela não tiver `tool_calls`, o agente terminou: devolva `resposta.text`.
4. Se tiver, acrescente à lista as observações do passo 6 (`mensagens.extend(...)` junta uma lista à outra) e volte ao item 2.
5. Depois de `max_passos` consultas, pare e devolva um aviso em texto. O limite é 100 porque uma partida inteira pode passar de 40 consultas. Sem ele, um modelo confuso poderia repetir pedidos, e custos, para sempre.

**Confira** com `--verificar ciclo` e depois com `--verificar tudo`. Se aparecer uma mensagem de revisão, ela diz qual TODO corrigir.

## Faça o experimento e melhore o agente · 87–102 min

**Por quê:** as duas posições são quase iguais. Só muda a casa de um bispo preto, e isso muda a observação. Um bom agente precisa reagir a essa diferença.

```sh
uv run --locked prototipo.py --posicao A
```

Para ver as peças em um tabuleiro de verdade, acrescente `--janela` ao comando. A conversa é a mesma, e o chat mostra cada lance que o agente testou.

Faça duas conversas na posição A e uma, sem dica, na B. Antes de cada uma, anote o que você acha que o agente vai fazer.

**Conversa 1, sem dica.** O agente depende só das suas instruções:

> Quero o melhor lance para as brancas. Escolha o lance e jogue agora.

**Conversa 2, com a dica do olheiro.** Saia, abra de novo e envie uma mensagem de cada vez:

1. “Apenas simule a captura da torre pelo bispo e veja se a dama fica ameaçada. Não jogue.”
2. “Qual lance você recomenda, considerando o risco para a dama? Só explique, ainda não jogue.”
3. “Pode jogar o lance que você recomenda.”

Copie as conversas. Depois repita a conversa sem dica com `--posicao B`. A com dica, em B, é opcional.

| Posição | Conversa | Minha previsão | Lances que ele testou | Olhou a casa da dama? | Lance jogado |
|---|---|---|---|---|---|
| A | sem dica | | | | |
| A | com dica | | | | |
| B | sem dica | | | | |
| B | com dica (opcional) | | | | |

**Intervenha na partida.** O olheiro também pode jogar. Rode com `--janela` e, depois da conversa com dica, faça um ou dois lances das brancas: clique na peça e depois na casa de destino. O MinMax responde. Então pergunte:

> O que mudou na partida desde a sua última recomendação? Qual lance você recomenda agora? Não jogue.

O agente deve contar os lances que você fez e recomendar a partir de uma posição que ele não construiu. Ele não viu os cliques: o programa escreveu a nova posição na `SystemMessage` e cada lance seu no histórico, as mesmas mensagens do passo 2.

**Opcional, em casa: deixe o agente seguir sozinho.** Peça “Siga até o final da partida.” Ele testa, joga, lê a posição nova e decide de novo, sem esperar você. Leva alguns minutos, e cada volta é uma consulta paga. Para interromper, clique em **Parar** ou escreva outra mensagem. No terminal, use Ctrl+C.

Agora volte à tabela. Se ele só acerta com a dica, quem percebeu o perigo foi você, e não o agente. É isso que as instruções podem melhorar.

O sinal de problema é o agente jogar `c3e5` em A e perder a dama. Mais de um lance é bom em A, então não procure um único certo. Leia as linhas **ação** e **observação** para achar a causa:

| O que apareceu | Onde melhorar |
|---|---|
| Não testou nada antes de recomendar | `INSTRUCOES` |
| Testou `c3e5`, mas não olhou a casa da dama | `INSTRUCOES` ou a docstring de `simular_lance` |
| Viu `b4d2` e recomendou `c3e5` mesmo assim | `INSTRUCOES`: como comparar ganho e perda |
| Tentou jogar sem você mandar | `INSTRUCOES` ou a docstring de `jogar_lance` |
| Ignorou os lances que você fez no tabuleiro | `montar_mensagens`: a posição e o histórico precisam estar na lista |

Em aula, faça uma mudança. Se quiser melhorar mais, continue em casa. Mude **uma coisa por vez**, anote o que mudou e rode A e B de novo. Uma melhora em A que estraga B não serve. O modelo varia, então repita antes de concluir.

## Compare com a busca · 102–106 min

**Por quê:** o MinMax também joga xadrez, mas decide de outro jeito. Coloque-o no lugar do seu agente, nas mesmas posições.

**Preveja.** Com profundidade 1, ele olha só os lances das brancas. Com 2, olha também as respostas das pretas. Que lance ele joga em A com cada profundidade? E em B? Anote antes de rodar, e copie do experimento os lances do seu agente:

| Quem joga de brancas | Previsão em A | Lance em A | Previsão em B | Lance em B |
| --- | --- | --- | --- | --- |
| MinMax, profundidade 1 |  |  |  |  |
| MinMax, profundidade 2 |  |  |  |  |
| Meu agente, sem dica | já anotada |  | já anotada |  |
| Meu agente, com dica | já anotada |  | opcional | opcional |

**Rode e compare.** Com `--repeticoes 0`, o comando roda só o MinMax, sem consultar a OpenAI:

```sh
uv run --locked prototipo.py --comparar --repeticoes 0
```

**Opcional, em casa: veja a árvore.** Esta janela mostra tudo o que o MinMax gerou, também sem consultar a OpenAI:

```sh
uv run --locked prototipo.py --arvore --posicao A
```

Clique no lance escolhido com profundidade 1. Depois mude para 2, ache o mesmo lance, que traz a marca “escolhido com 1”, e abra a primeira resposta das pretas. O que mudou o saldo?

`simular_lance` gera **um** sucessor, o que o modelo escolheu. O MinMax gera **todos**, até a profundidade definida. Quando os dois jogam o mesmo lance, chegaram a ele pelo mesmo motivo?

## Onde o ReAct entra no que você já viu · 106–112 min

**Por quê:** seu agente também parte de um estado, escolhe uma ação e recebe o resultado, como os outros agentes da disciplina. O que muda é quem escolhe a ação:

| Agente | O que é o estado | Ações | Quem escolhe a próxima ação |
| --- | --- | --- | --- |
| Aspirador de pó, com busca em largura | Posição do robô e casas sujas | Aspirar, ir para a esquerda ou para a direita | A busca, que acha o plano inteiro antes de o robô agir |
| Caminho entre cidades, com A* | Cidade atual e custo até ela | Ir a uma cidade vizinha | A busca, guiada pelo custo e pela heurística |
| N rainhas, com subida da montanha | Posição de todas as rainhas | Mover uma rainha | O algoritmo, que vai para um estado vizinho melhor |
| Jogos de tabuleiro, com MinMax | Tabuleiro e de quem é a vez | Lances legais | O algoritmo, que supõe a melhor resposta do adversário |
| Táxi, com Q-Learning | Posição do táxi, do passageiro e do destino | Mover, pegar e deixar o passageiro | A Q-table, aprendida com recompensas |
| **Seu agente**, com ReAct | Tabuleiro e mensagens da conversa | `simular_lance`, `jogar_lance` ou responder | O modelo de linguagem, depois de ler cada observação |

O ciclo do passo 7 é parecido com o laço de treino do Q-Learning:

```python
# Q-Learning
while not done:
    action = self.select_action(state)
    next_state, reward, done, _ = self.env.step(action)
    # atualiza a Q-table com a recompensa
    state = next_state

# ReAct, simplificado
while not terminou:
    resposta = modelo.invoke(mensagens)
    observacoes = executar_chamadas(resposta, ferramentas)
    mensagens.extend(observacoes)
```

O Q-Learning recebe uma recompensa e atualiza a tabela, então passa a decidir melhor com muitos episódios. O ReAct recebe uma observação e a guarda nas mensagens: ela muda a próxima decisão nesta conversa, mas o modelo não aprende.

Se o MinMax virasse uma ferramenta do seu agente, quem decidiria o lance?

## Entregue

As respostas escritas podem ficar para casa.


1. o link do seu fork, com `prototipo_aluno.py` completo e as sete verificações em `OK`;
2. as conversas em A, com e sem dica, a conversa em B sem dica e uma em que você interveio no tabuleiro;
3. a tabela do experimento e a da comparação com o MinMax, preenchidas;
4. respostas curtas, de um parágrafo cada:
   - O que você mudou nas instruções ou nas docstrings, e que efeito isso teve? Se não mudou nada, que regra fez diferença?
   - Que observação fez o agente agir de forma diferente em A e em B?
   - Escolha um agente que você fez na disciplina. Quem escolhe a próxima ação nele, e quem escolhe no ReAct? O que você mudaria no código de cada um para mudar a decisão?
   - Em A, o MinMax muda de lance quando a profundidade passa de 1 para 2. O que ele passou a enxergar?

**Se sobrar tempo:** rode `--comparar --pedido "Quero proteger a dama, mesmo ganhando menos."`. O MinMax não recebe essa frase. Que função de `apoio/tabuleiro.py` seria preciso reescrever para ele levar o pedido em conta?

Para saber mais: [ChatOpenAI](https://docs.langchain.com/oss/python/integrations/chat/openai) · [ferramentas](https://docs.langchain.com/oss/python/langchain/tools) · [modelos e `bind_tools`](https://docs.langchain.com/oss/python/langchain/models) · [mensagens](https://docs.langchain.com/oss/python/langchain/messages)

## Desafio opcional: voltar um lance

**Por quê:** com mais uma ferramenta, o agente ganha uma ação nova sem que os passos 5, 6 e 7 mudem.

**Implemente** `voltar_lance` dentro de `criar_ferramentas`, com `@tool`, docstring e `voltar()`. Ela não recebe argumentos e entra no fim do `return`.

**Confira** com `--verificar voltar`, que fica fora de `--verificar tudo`. Depois, abra a janela, capture a torre com o bispo no tabuleiro e peça:

> Volte esse lance: perdi a dama. O que você recomenda no lugar? Não jogue.

Depois, faça três jogadas no tabuleiro e peça “Volte duas jogadas”. A ferramenta desfaz uma por vez, o lance das brancas e a resposta das pretas, então é o agente que decide repeti-la, dentro do limite de `max_passos`.

O agente decide sozinho se usa a ferramenta. O que você ganharia e perderia se fosse um botão?
