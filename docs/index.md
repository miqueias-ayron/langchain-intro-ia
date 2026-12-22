# Agentes ReAct com LangChain

<nav aria-label="Passos da atividade" class="coluna">
<ol class="casas">
<li><a aria-label="Passo 1: criar o modelo" href="#passo-1" title="Criar o modelo">1</a></li>
<li><a aria-label="Passo 2: montar o que o modelo lê" href="#passo-2" title="Montar o que o modelo lê">2</a></li>
<li><a aria-label="Passo 3: testar um lance" href="#passo-3" title="Testar um lance">3</a></li>
<li><a aria-label="Passo 4: jogar de verdade" href="#passo-4" title="Jogar de verdade">4</a></li>
<li><a aria-label="Passo 5: apresentar as ferramentas" href="#passo-5" title="Apresentar as ferramentas">5</a></li>
<li><a aria-label="Passo 6: executar os pedidos" href="#passo-6" title="Executar os pedidos">6</a></li>
<li><a aria-label="Passo 7: fechar o ciclo" href="#passo-7" title="Fechar o ciclo">7</a></li>
<li><a aria-label="Final: experimentar e melhorar" href="#experimento" title="Experimentar e melhorar">8</a></li>
</ol>
<img alt="" class="peao" src="imagens/peao.svg"/>
</nav>

Seu bispo pode capturar uma torre. Parece ótimo, mas a dama talvez fique exposta. Nesta atividade individual, você programa um agente com LangChain que testa o lance antes de jogar, explica o que recomenda e só age quando você manda. Você também pode mover as peças, e ele continua a partir da nova posição.

<figure>
<img alt="Tabuleiro à esquerda e chat à direita. O agente testou o bispo de c3 capturando em e5, olhou a casa d2 e avisou que o bispo preto de b4 pode capturar a dama." height="1020" src="imagens/simulacao-a.png" width="1650"/>
<figcaption>O agente pronto, na janela do projeto. Ele testou o lance em uma cópia do tabuleiro e descobriu que a dama cairia.</figcaption>
</figure>

São sete passos curtos e um experimento final. Três participantes dividem o tabuleiro:

| Quem | O que faz |
| --- | --- |
| **Olheiro**: você | Orienta, questiona e manda jogar. Também pode mover as peças brancas e interromper o agente |
| **Agente**: o que você vai programar | Testa, recomenda e joga de brancas quando você manda |
| **MinMax**: já pronto | Responde pelas pretas a cada lance, seu ou do agente |

## Objetivos desta aula {#objetivos}

Ao final desta aula, você deverá saber responder às seguintes perguntas:

1. O que falta a um modelo de linguagem para ele ser um agente?
2. Como o LangChain liga um modelo a funções em Python?
3. O que o ciclo ReAct acrescenta a uma única consulta ao modelo?
4. Quem escolhe o próximo passo no ReAct? E nos agentes que você já fez na disciplina?

E realizar as seguintes atividades:

* implementar, em sete passos, um agente que testa lances de xadrez antes de jogar;
* comparar o comportamento dele em duas posições quase iguais;
* intervir na partida e ver o agente raciocinar sobre uma posição que ele não construiu, e;
* melhorar as instruções do agente a partir do que ele observou.

## Contexto {#contexto}

Na busca, você descreve os estados, as ações e o objetivo, e um algoritmo encontra o caminho. Na busca competitiva, o MinMax faz o mesmo olhando também as respostas do adversário. Nos dois casos, alguém precisa escrever o problema em termos formais antes de o agente começar.

Muitos pedidos não chegam assim. “Quero atacar, mas sem arriscar a dama” é claro para uma pessoa e não diz nada ao MinMax. Um modelo de linguagem entende a frase, só que não enxerga o tabuleiro e pode inventar uma resposta.

O agente desta atividade junta as duas partes: o modelo interpreta o pedido e escolhe o que testar, e ferramentas em Python respondem com fatos. No fim, você vai compará-lo com os [outros agentes da disciplina](#disciplina), do aspirador de pó ao Q-Learning.

## Onde você vai chegar {#final}

Todo o seu código fica em um arquivo, `prototipo_aluno.py`. Cada passo acrescenta uma capacidade ao agente.

| Passo | O que você escreve | O que o agente ganha | Conceito do LangChain |
| --- | --- | --- | --- |
| 1 | `criar_modelo` | Conversar | `ChatOpenAI` e `invoke` |
| 2 | `INSTRUCOES` e `montar_mensagens` | Papel, posição e memória | Tipos de mensagem |
| 3 | `simular_lance` | Testar sem jogar | `@tool` |
| 4 | `jogar_lance` | Agir na partida | `@tool` com efeito real |
| 5 | `ligar_ferramentas` | Saber o que pode pedir | `bind_tools` |
| 6 | `executar_chamadas` | Ter pedidos atendidos | `tool_calls` e `ToolMessage` |
| 7 | `executar_ciclo` | Mudar de ideia | O ciclo ReAct |

Você terminou o código quando este comando mostrar sete linhas `OK`:

``` sh title="Terminal"
uv run --locked prototipo.py --verificar tudo
```

E o agente funciona bem quando:

* simular e recomendar não mudam o tabuleiro;
* a explicação usa o que a ferramenta mostrou;
* ele só joga quando você manda, e joga quantos lances você pedir;
* depois de um lance seu no tabuleiro, ele recomenda a partir da nova posição.

## Prepare o ambiente {#preparar}

O repositório da atividade já traz o projeto configurado. Você precisa de uma conta no GitHub, do [Git](https://git-scm.com/downloads), do uv e de uma chave da OpenAI.

### Faça o fork e clone

Abra o [repositório da atividade e crie um fork](https://github.com/miqueias-ayron/langchain-intro-ia-aluno/fork). Ele é a sua cópia. Depois, troque `SEU-USUARIO` pelo seu nome no GitHub:

``` sh title="Terminal"
git clone https://github.com/SEU-USUARIO/langchain-intro-ia-aluno.git
cd langchain-intro-ia-aluno
```

### Instale o uv e as dependências

O [uv](https://docs.astral.sh/uv/getting-started/installation/) cuida do Python e das bibliotecas. Use o comando do seu sistema e abra um terminal novo quando ele terminar.

``` sh title="Windows, no PowerShell"
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

``` sh title="macOS ou Linux"
curl -LsSf https://astral.sh/uv/install.sh | sh
```

De volta à pasta do projeto:

``` sh title="Terminal"
uv sync
cp .env.example .env
```

Abra o arquivo `.env` e cole a chave depois de `OPENAI_KEY=`. Use a chave que o monitor passar ou [crie a sua](https://platform.openai.com/api-keys). O uso é pago. O Git já ignora esse arquivo: seu fork é público, então a chave nunca deve ir para outro lugar.

### Confira se está tudo pronto

``` sh title="Terminal"
uv run --locked prototipo.py --verificar modelo
```

``` text title="Saída esperada"
TODO 1: complete criar_modelo em prototipo_aluno.py.
```

Essa mensagem é boa notícia: o projeto roda e está esperando o seu primeiro passo.

### Conheça a posição

<figure>
<img alt="Janela com a posição A: rei branco em g1, dama branca em d2, bispo branco em c3, bispo preto em b4, torre preta em e5, peões pretos em c5 e f6 e rei preto em g8." height="1020" loading="lazy" src="imagens/posicao-a.png" width="1650"/>
<figcaption>Posição A. Encontre o bispo branco em c3, a torre preta em e5 e a dama branca em d2.</figcaption>
</figure>

Um lance é escrito com a casa de origem e a de destino. `c3e5` leva o bispo de c3 até a torre em e5. Se ele sair de c3, que linha fica aberta?

## A ideia por trás do agente {#ideia}

Um modelo de linguagem só produz texto. Ele não consulta o tabuleiro nem move peças. Para virar agente, ele **pede** uma ação, o seu código **executa** e o resultado **volta** para ele decidir de novo. Esse vaivém é o [ReAct](https://react-lm.github.io/).

<figure>
<svg aria-label="O olheiro pergunta. O modelo decide. Se precisa de algo, pede uma ferramenta, seu código executa e a observação volta ao modelo. Se não precisa, responde ao olheiro." class="ciclo" role="img" viewbox="0 0 700 250">
<defs><marker id="seta" markerheight="7" markerwidth="7" orient="auto-start-reverse" refx="9" refy="5" viewbox="0 0 10 10"><path d="M0 0 10 5 0 10z" fill="#263238"></path></marker></defs>
<g fill="none" stroke="#263238" stroke-width="2">
<path d="M150 50H246" marker-end="url(#seta)"></path><path d="M450 50H546" marker-end="url(#seta)"></path>
<path d="M305 82V166" marker-end="url(#seta)"></path><path d="M395 168V84" marker-end="url(#seta)"></path>
</g>
<rect fill="#e8eaf6" height="60" width="140" x="10" y="20"></rect><rect fill="#c5cae9" height="60" width="200" x="250" y="20"></rect>
<rect fill="#e8eaf6" height="60" width="140" x="550" y="20"></rect><rect fill="#9fa8da" height="60" width="200" x="250" y="170"></rect>
<g fill="#263238" font-size="17" text-anchor="middle">
<text x="80" y="56">Você pergunta</text><text font-weight="700" x="350" y="56">O modelo decide</text>
<text x="620" y="56">Ele responde</text><text font-weight="700" x="350" y="206">Seu código executa</text>
</g>
<g fill="#263238" font-size="16"><text text-anchor="end" x="293" y="130">pede</text><text x="407" y="130">observação</text></g>
</svg>
</figure>

Os passos 1 e 2 criam o modelo e o que ele lê. O 3 e o 4 criam as ferramentas. O 5 e o 6 ligam uma coisa à outra, e o 7 fecha a volta.

Os exemplos do LangChain nesta página usam uma papelaria, para mostrar a ideia sem entregar a solução. As verificações não usam chave nem internet: quando precisam de um modelo, usam um falso, com respostas prontas.

Abra `prototipo_aluno.py` no editor e siga os TODOs na ordem.

## Passo 1: criar o modelo {#passo-1}

### Por que fazer isso

O modelo é quem decide. Antes de dar ferramentas a ele, vale descobrir o que ele consegue fazer sozinho.

### Como funciona no LangChain

`ChatOpenAI` representa um modelo de conversa da OpenAI. Criar o objeto não envia nada. A consulta acontece em `invoke`, que devolve uma `AIMessage`. O texto dela fica em `.text`.

``` python title="Exemplo da papelaria"
from langchain_openai import ChatOpenAI

atendente = ChatOpenAI(model="gpt-6-luna", api_key="sua-chave")
resposta = atendente.invoke("Tem caneta?")
print(resposta.text)
```

O atendente não tem como saber: ele nunca viu o estoque. Outros modelos do LangChain também usam `invoke`, então trocar de fornecedor muda pouco código.

!!! example "Sua vez"

    Complete `criar_modelo`: devolva um `ChatOpenAI` com o nome e a chave recebidos. O programa lê a chave no `.env` e a entrega à sua função. Nunca escreva a chave no código.

    ``` python title="prototipo_aluno.py"
    def criar_modelo(nome, chave):
        # TODO 1: devolva um ChatOpenAI com model=nome e api_key=chave.
        ...
    ```

### Confira

``` sh title="Terminal"
uv run --locked prototipo.py --verificar modelo
```

``` text title="Saída esperada"
  ChatOpenAI criado com o nome e a chave recebidos. Nada foi enviado à OpenAI.
OK: modelo
```

Agora fale com o modelo puro. Este comando usa a chave:

``` sh title="Terminal"
uv run --locked prototipo.py --perguntar "Na minha partida, a dama está segura?"
```

Ele conhece a sua partida? Anote o que falta para ele poder responder. É o assunto do próximo passo.

??? info "Para se aprofundar"

    * [Visão geral do LangChain](https://docs.langchain.com/oss/python/langchain/overview)
    * [ChatOpenAI: parâmetros e exemplos](https://docs.langchain.com/oss/python/integrations/chat/openai)
    * [Modelos no LangChain](https://docs.langchain.com/oss/python/langchain/models)

!!! question "Você sabe explicar?"

    Por que o modelo não sabe se a sua dama está segura, mesmo conhecendo as regras do xadrez?

<label class="concluir"><input type="checkbox" data-passo="passo-1" aria-label="OK, passo 1 concluído"> OK</label>

## Passo 2: montar o que o modelo lê {#passo-2}

### Por que fazer isso

O modelo não vê o tabuleiro e não lembra da pergunta anterior. Em cada consulta, ele só sabe o que está nas mensagens que recebe.

### Como funciona no LangChain

Uma conversa é uma lista de mensagens. O tipo de cada uma diz quem falou.

| Mensagem | O que traz |
| --- | --- |
| `SystemMessage` | O papel e as regras do agente |
| `HumanMessage` | A fala da pessoa |
| `AIMessage` | O que o modelo já respondeu |

``` python title="Exemplo da papelaria"
from langchain.messages import AIMessage, HumanMessage, SystemMessage

mensagens = [
    SystemMessage("Você atende em uma papelaria. Não prometa o que não conferiu.\n\nHoje: segunda-feira."),
    HumanMessage("Bom dia!"),
    AIMessage("Bom dia! Como posso ajudar?"),
    HumanMessage("Tem caneta?"),
]
resposta = atendente.invoke(mensagens)
```

!!! example "Sua vez"

    **Primeira parte.** Em `INSTRUCOES`, escreva o papel e as regras do agente. Responda a estas perguntas:

    * Quem ele é e com quem fala?
    * Quando ele joga um lance só, e quando continua até o final?
    * O que deve conferir antes de recomendar um lance?
    * Como compara o que ganha com o que perde?
    * Quando pode jogar de verdade?
    * Como escreve um lance? (Assim: `c3e5`.)

    **Segunda parte.** Em `montar_mensagens`, devolva uma lista nova com a mensagem de sistema, o histórico e a fala do olheiro.

    ``` python title="prototipo_aluno.py"
    INSTRUCOES = """
    """

    def montar_mensagens(posicao, historico, mensagem):
        # TODO 2: devolva uma lista nova, nesta ordem:
        #   uma SystemMessage com INSTRUCOES e o texto de posicao;
        #   as mensagens de historico, que já é uma lista;
        #   uma HumanMessage com a mensagem do olheiro.
        ...
    ```

Escreva regras gerais. Um lance fixo, como “não jogue c3e5”, resolveria uma posição e estragaria a outra.

??? tip "Travou? Veja uma pista"

    O sinal `+` junta listas: `[a] + [b, c] + [d]` dá `[a, b, c, d]`. Para juntar dois textos em um, use uma f-string: `f"{INSTRUCOES}\n\n{posicao}"`.

### Confira

``` sh title="Terminal"
uv run --locked prototipo.py --verificar mensagens
```

``` text title="Saída esperada (o tamanho da primeira depende do seu texto)"
  SystemMessage: 1083 caracteres
  HumanMessage: 3 caracteres
  AIMessage: 17 caracteres
  HumanMessage: 19 caracteres
OK: mensagens
```

A verificação confere só a estrutura. Se as suas instruções são boas, você descobre no experimento e pode melhorá-las lá.

??? info "Para se aprofundar"

    * [Mensagens no LangChain](https://docs.langchain.com/oss/python/langchain/messages)
    * [Memória de curto prazo](https://docs.langchain.com/oss/python/langchain/short-term-memory)
    * [Como escrever boas instruções](https://developers.openai.com/api/docs/guides/prompt-engineering)

!!! question "Você sabe explicar?"

    Se você esquecer o histórico, o que acontece quando o olheiro disser “pode jogar o lance que você recomenda”?

<label class="concluir"><input type="checkbox" data-passo="passo-2" aria-label="OK, passo 2 concluído"> OK</label>

## Passo 3: testar um lance {#passo-3}

### Por que fazer isso

O modelo pode errar ao imaginar uma posição de xadrez. A simulação joga em uma cópia do tabuleiro e devolve um fato.

Complete a frase antes de programar: “Se eu jogar \_\_\_, as pretas poderão capturar em \_\_\_?”. Os dois espaços são os argumentos da ferramenta.

### Como funciona no LangChain

`@tool` transforma uma função Python em ferramenta. O modelo não vê o corpo da função. Ele vê o **nome**, os **argumentos com seus tipos** e a **docstring**, e decide com base nisso.

``` python title="Exemplo da papelaria"
from langchain.tools import tool

@tool
def consultar_estoque(produto: str) -> int:
    """Devolve quantas unidades de um produto há na loja. Não faz reserva."""
    estoque = {"caneta": 12}
    return estoque.get(produto, 0)
```

!!! example "Sua vez"

    Complete `simular_lance`. A função `simular` já chega pronta: você só a apresenta ao modelo. Na docstring, diga três coisas:

    * a partida não muda;
    * o que é devolvido;
    * `casa_alvo` é a casa da peça que se quer proteger.

    ``` python title="prototipo_aluno.py"
    def criar_ferramentas(simular, jogar, voltar):
        # TODO 3: ponha @tool, escreva a docstring e devolva simular(lance, casa_alvo).
        def simular_lance(lance: str, casa_alvo: str) -> dict:
            ...
    ```

### Confira

``` sh title="Terminal"
uv run --locked prototipo.py --verificar simular
```

``` text title="Saída esperada"
  Nome: simular_lance
  Argumentos: lance, casa_alvo
  Descrição que o modelo vai ler:
(aqui aparece a sua docstring)
OK: simular
```

Leia a descrição como se você não conhecesse o código. Daria para usar a ferramenta só com esse texto?

??? info "Para se aprofundar"

    * [Ferramentas no LangChain](https://docs.langchain.com/oss/python/langchain/tools)
    * [python-chess, a biblioteca que guarda as regras do jogo](https://python-chess.readthedocs.io/en/latest/)

!!! question "Você sabe explicar?"

    O que aconteceria se a docstring dissesse apenas “simula um lance”?

<label class="concluir"><input type="checkbox" data-passo="passo-3" aria-label="OK, passo 3 concluído"> OK</label>

## Passo 4: jogar de verdade {#passo-4}

### Por que fazer isso

Observar e agir são coisas diferentes. Um teste errado não custa nada. Um lance errado muda a partida.

### Como funciona no LangChain

A construção é a mesma, `@tool`. O que muda é o efeito, e é a docstring que avisa o modelo.

``` python title="Exemplo da papelaria"
@tool
def vender(produto: str) -> str:
    """Registra a venda de uma unidade. É definitivo: use somente quando o cliente confirmar."""
    return f"Venda registrada: {produto}"
```

!!! example "Sua vez"

    Complete `jogar_lance`, logo abaixo da ferramenta anterior. Na docstring, deixe claro que o lance é definitivo e quando ele pode ser usado.

    ``` python title="prototipo_aluno.py"
        # TODO 4: ponha @tool, avise que é definitivo e devolva jogar(lance).
        def jogar_lance(lance: str) -> dict:
            ...

        return simular_lance, jogar_lance
    ```

### Confira

``` sh title="Terminal"
uv run --locked prototipo.py --verificar jogar
```

A última linha deve ser `OK: jogar`.

Não há botão de autorizar. O agente lê o seu pedido e decide se joga, e a sua docstring orienta essa decisão. Mas uma docstring é uma instrução, e o modelo pode não obedecer. Aqui o risco é perder uma partida. Em um sistema que faz pagamentos, o programa deveria pedir confirmação antes de agir.

??? info "Para se aprofundar"

    * [Pedir aprovação humana antes de agir](https://docs.langchain.com/oss/python/langchain/human-in-the-loop)

!!! question "Você sabe explicar?"

    As duas ferramentas recebem um lance. O que faz uma ser segura para testar e a outra não?

<label class="concluir"><input type="checkbox" data-passo="passo-4" aria-label="OK, passo 4 concluído"> OK</label>

## Passo 5: apresentar as ferramentas ao modelo {#passo-5}

### Por que fazer isso

Criar uma ferramenta não faz o modelo saber que ela existe.

### Como funciona no LangChain

`bind_tools` devolve **outro** modelo, que envia a lista de ferramentas em cada consulta. O modelo original continua igual, então guarde o resultado.

``` python title="Exemplo da papelaria"
vendedor = atendente.bind_tools([consultar_estoque, vender])
resposta = vendedor.invoke("Tem caneta?")
print(resposta.tool_calls)
# [{'name': 'consultar_estoque', 'args': {'produto': 'caneta'}, 'id': 'call_1', 'type': 'tool_call'}]
```

`tool_calls` é só um **pedido**. Nenhuma função foi executada até aqui.

!!! example "Sua vez"

    Complete `ligar_ferramentas`. É uma linha.

    ``` python title="prototipo_aluno.py"
    def ligar_ferramentas(modelo, ferramentas):
        # TODO 5: devolva o resultado de modelo.bind_tools(...).
        ...
    ```

### Confira

``` sh title="Terminal"
uv run --locked prototipo.py --verificar ligar
```

``` text title="Saída esperada"
  O modelo pediu, e nada foi executado ainda:
  [{'name': 'simular_lance', 'args': {'lance': 'c3e5', 'casa_alvo': 'd2'}, 'id': 'id-1', 'type': 'tool_call'}]
OK: ligar
```

??? info "Para se aprofundar"

    * [Modelos e chamadas de ferramenta](https://docs.langchain.com/oss/python/langchain/models)
    * [O mesmo conceito na documentação da OpenAI](https://developers.openai.com/api/docs/guides/function-calling)

!!! question "Você sabe explicar?"

    Depois do `bind_tools`, o modelo ganhou o poder de mover peças?

<label class="concluir"><input type="checkbox" data-passo="passo-5" aria-label="OK, passo 5 concluído"> OK</label>

## Passo 6: executar o que o modelo pediu {#passo-6}

### Por que fazer isso

Quem executa é o seu código. Assim o programa mantém o controle: pode validar, recusar ou interromper.

### Como funciona no LangChain

Quando recebe a **chamada inteira**, `invoke` devolve uma `ToolMessage`. Ela guarda o resultado e o `tool_call_id`, que diz ao modelo qual pedido está sendo respondido.

``` python title="Exemplo da papelaria"
chamada = resposta.tool_calls[0]

consultar_estoque.invoke(chamada)
# ToolMessage(content='12', name='consultar_estoque', tool_call_id='call_1')

consultar_estoque.invoke(chamada["args"])
# 12  (sem identificação: o modelo não sabe a que pedido isso responde)
```

!!! example "Sua vez"

    Complete `executar_chamadas`. O modelo pode pedir várias ferramentas de uma vez, e todas precisam de resposta.

    ``` python title="prototipo_aluno.py"
    def executar_chamadas(resposta, ferramentas):
        # TODO 6: para cada chamada em resposta.tool_calls, ache a ferramenta
        # com o nome chamada["name"] e use ferramenta.invoke(chamada).
        # Devolva a lista de resultados, na mesma ordem.
        ...
    ```

??? tip "Travou? Veja uma pista"

    Cada ferramenta guarda seu nome em `ferramenta.name`. Monte primeiro um dicionário que leva do nome à ferramenta. Depois percorra as chamadas com um `for` ou uma [list comprehension](https://docs.python.org/pt-br/3/tutorial/datastructures.html).

### Confira

``` sh title="Terminal"
uv run --locked prototipo.py --verificar observar
```

``` text title="Saída esperada"
  ToolMessage: tool_call_id=id-1, content={"capturas": ["b4d2"]}
  ToolMessage: tool_call_id=id-2, content={"capturas": []}
OK: observar
```

São as respostas a dois testes. No primeiro, o bispo preto de b4 captura a dama em d2. No segundo, ninguém captura nessa casa. A lista vazia também é informação.

??? info "Para se aprofundar"

    * [ToolMessage e os outros tipos de mensagem](https://docs.langchain.com/oss/python/langchain/messages)
    * [Como as ferramentas são executadas](https://docs.langchain.com/oss/python/langchain/tools)

!!! question "Você sabe explicar?"

    Quem moveu a peça: o modelo ou o seu código? Por que essa diferença importa?

<label class="concluir"><input type="checkbox" data-passo="passo-6" aria-label="OK, passo 6 concluído"> OK</label>

## Passo 7: fechar o ciclo {#passo-7}

### Por que fazer isso

O modelo já pede e o seu código já executa, mas o modelo ainda não viu o resultado. É a volta da observação que permite mudar de ideia.

### Como funciona no LangChain

Vale a regra do passo 2: o modelo só conhece o que está em `mensagens`. Cada pedido e cada observação entram na lista, em ordem. No xadrez, ela cresce assim:

| Mensagem | Conteúdo | De onde vem |
| --- | --- | --- |
| `SystemMessage` | Instruções e posição | Passo 2 |
| `HumanMessage` | “Veja se a dama fica ameaçada.” | Passo 2 |
| `AIMessage` | Pede `simular_lance` com c3e5 e d2 | Modelo |
| `ToolMessage` | Capturas: b4d2 | Passo 6 |
| `AIMessage` | “A dama pode ser capturada.” | Modelo, e o ciclo termina |

!!! example "Sua vez"

    Complete `executar_ciclo`:

    1. Ligue as ferramentas com a função do passo 5.
    2. Invoque o modelo ligado com `mensagens` e acrescente a resposta à lista.
    3. Se ela não tiver `tool_calls`, o agente terminou: devolva `resposta.text`.
    4. Se tiver, acrescente à lista as observações do passo 6 e volte ao item 2.
    5. Depois de `max_passos` consultas, pare e devolva um aviso em texto. O limite é alto porque uma partida inteira pode passar de 40 consultas. Sem ele, um modelo confuso repetiria pedidos, e custos, para sempre.

    ``` python title="prototipo_aluno.py"
    def executar_ciclo(modelo, mensagens, ferramentas, max_passos=100):
        # TODO 7: junte os passos anteriores e repita até o modelo responder.
        ...
    ```

??? tip "Travou? Veja uma pista"

    Um `for` com `range(max_passos)` cuida do limite, e o aviso fica depois dele. `mensagens.append(x)` acrescenta um item. `mensagens.extend(lista)` acrescenta todos os itens de uma lista.

### Confira

``` sh title="Terminal"
uv run --locked prototipo.py --verificar ciclo
uv run --locked prototipo.py --verificar tudo
```

O primeiro comando testa este passo. O segundo deve mostrar os sete `OK`. Se aparecer uma mensagem de revisão, ela diz qual TODO corrigir.

??? info "Para se aprofundar"

    * [ReAct, a página do artigo original](https://react-lm.github.io/), e o [texto completo](https://arxiv.org/abs/2210.03629)
    * [Agentes prontos do LangChain](https://docs.langchain.com/oss/python/langchain/agents), que fazem por dentro o ciclo que você acabou de escrever

!!! question "Você sabe explicar?"

    O que o modelo leu na segunda consulta que não estava na primeira?

<label class="concluir"><input type="checkbox" data-passo="passo-7" aria-label="OK, passo 7 concluído"> OK</label>

## Experimente e melhore o agente {#experimento}

As duas posições abaixo são quase iguais. Só muda a casa de um bispo preto, e isso muda a observação. Um bom agente precisa reagir a essa diferença.

<div class="lado-a-lado">
<figure><div class="recorte"><img alt="Posição A, com o bispo preto em b4." loading="lazy" src="imagens/posicao-a.png"/></div><figcaption>Posição A: bispo preto em b4.</figcaption></figure>
<figure><div class="recorte"><img alt="Posição B, com o bispo preto em e7." loading="lazy" src="imagens/posicao-b.png"/></div><figcaption>Posição B: bispo preto em e7.</figcaption></figure>
</div>

``` sh title="Terminal"
uv run --locked prototipo.py --posicao A --janela
```

Se a janela não abrir no seu computador, tire `--janela` e converse pelo terminal.

Faça duas conversas na posição A e uma na B. Feche a janela e abra de novo entre uma e outra. Antes de cada uma, anote o que você acha que o agente vai fazer.

### Conversa sem dica

Aqui o agente depende só das suas instruções.

> Quero o melhor lance para as brancas. Escolha o lance e jogue agora.

### Conversa com a dica do olheiro

Envie uma mensagem de cada vez:

1. Apenas simule a captura da torre pelo bispo e veja se a dama fica ameaçada. Não jogue.
2. Qual lance você recomenda, considerando o risco para a dama? Só explique, ainda não jogue.
3. Pode jogar o lance que você recomenda.

<figure>
<img alt="Posição A. O chat mostra os testes de c3 captura b4 e a recomendação do agente, com o tabuleiro ainda na posição inicial." height="1020" loading="lazy" src="imagens/recomendacao-a.png" width="1650"/>
<figcaption>Depois da segunda mensagem, em A. O tabuleiro continua parado, e a recomendação cita o que os testes mostraram.</figcaption>
</figure>

<figure>
<img alt="Posição A depois do pedido para jogar: o bispo branco capturou em b4 e o peão preto de c5 recapturou." height="1020" loading="lazy" src="imagens/lance-a.png" width="1650"/>
<figcaption>Só depois da terceira mensagem as brancas jogam e o MinMax responde. O seu agente pode escolher outro lance.</figcaption>
</figure>

Repita a conversa sem dica com `--posicao B` e preencha. A última linha é opcional:

| Posição | Conversa | Minha previsão | Lances testados | Olhou a casa da dama? | Lance jogado |
| --- | --- | --- | --- | --- | --- |
| A | sem dica |  |  |  |  |
| A | com dica |  |  |  |  |
| B | sem dica |  |  |  |  |
| B | com dica (opcional) |  |  |  |  |

### Intervenha na partida

O olheiro não só instrui: ele também pode jogar. Na janela, clique em uma peça branca e depois na casa de destino. O lance vale na hora, sem passar pelo agente, e o MinMax responde. A partida chega assim a uma posição que o agente não ajudou a construir.

Com a janela aberta depois da conversa com dica:

1. Faça um ou dois lances das brancas no tabuleiro.
2. Escreva no chat:

> O que mudou na partida desde a sua última recomendação? Qual lance você recomenda agora? Não jogue.

<figure>
<img alt="Tabuleiro depois dos lances do olheiro, com a dama branca em d3 e a torre preta em a5. No chat, o agente descreve o que mudou, testa cinco lances e recomenda d3d8." height="1020" loading="lazy" src="imagens/intervencao.png" width="1650"/>
<figcaption>O olheiro fez dois lances no tabuleiro. O agente contou o que mudou e recomendou a partir da nova posição.</figcaption>
</figure>

O modelo não viu os seus cliques. O programa contou a ele, pelas mensagens do passo 2: a `SystemMessage` leva a posição de agora com os lances já feitos, e o histórico ganha uma `HumanMessage` para cada lance seu.

!!! question "Você sabe explicar?"

    O agente se lembrou dos seus lances ou os leu? O que ele responderia se o programa não os escrevesse nas mensagens?

### Opcional: deixe o agente seguir sozinho

Peça uma sequência:

> Siga até o final da partida.

O agente testa, joga, lê a posição nova e decide de novo, sem esperar você. É o mesmo ciclo do passo 7, com mais voltas. Cada volta é uma consulta paga, e uma partida inteira pode levar alguns minutos.

Para interromper, clique em **Parar**, no lugar do botão de enviar, ou escreva outra mensagem: ele para e atende o novo pedido. No terminal, use Ctrl+C. A partida continua de onde parou.

Ele não vai necessariamente vencer. O MinMax confere todas as respostas a cada lance, e o seu agente só confere o que decide testar.

### Se o agente errar

O sinal de problema é jogar `c3e5` em A e perder a dama. Mais de um lance é bom em A, então não procure um único certo. Se ele só acerta com a dica, quem percebeu o perigo foi você. Procure a causa no chat:

| O que apareceu | Onde melhorar |
| --- | --- |
| Não testou nada antes de recomendar | `INSTRUCOES` |
| Testou `c3e5`, mas não olhou a casa da dama | `INSTRUCOES` ou a docstring de `simular_lance` |
| Viu a captura em d2 e recomendou `c3e5` mesmo assim | `INSTRUCOES`: como comparar ganho e perda |
| Tentou jogar sem você mandar | `INSTRUCOES` ou a docstring de `jogar_lance` |
| Ignorou os lances que você fez no tabuleiro | `montar_mensagens`: a posição e o histórico precisam estar na lista |

Mude **uma coisa por vez**, anote o que mudou e rode A e B de novo. Uma melhora em A que estraga B não serve. O modelo varia, então repita antes de concluir.

<label class="concluir"><input type="checkbox" data-passo="experimento" aria-label="OK, experimento concluído"> OK</label>

## Compare com a busca {#busca}

O MinMax também joga xadrez, mas decide de outro jeito. Coloque-o no lugar do seu agente, nas mesmas posições, e veja se os dois chegam aos mesmos lances.

### Preveja

Com profundidade 1, o MinMax olha só os lances das brancas. Com profundidade 2, olha também as respostas das pretas. Que lance ele joga em A com cada profundidade? E em B? Anote antes de rodar. Nas linhas do seu agente, copie os lances do experimento:

| Quem joga de brancas | Previsão em A | Lance em A | Previsão em B | Lance em B |
| --- | --- | --- | --- | --- |
| MinMax, profundidade 1 |  |  |  |  |
| MinMax, profundidade 2 |  |  |  |  |
| Meu agente, sem dica | já anotada |  | já anotada |  |
| Meu agente, com dica | já anotada |  | opcional | opcional |

### Rode e compare

Com `--repeticoes 0`, o comando roda só o MinMax, sem consultar a OpenAI:

``` sh title="Terminal"
uv run --locked prototipo.py --comparar --repeticoes 0
```

??? example "Veja o resultado, depois de prever"

    ``` text title="MinMax no lugar das brancas"
      A  c3e5 · 30 estados gerados · profundidade 1 · saldo previsto das brancas +7
      A  c3b4 · 562 estados gerados · profundidade 2 · saldo previsto das brancas +2
      B  c3e5 · 31 estados gerados · profundidade 1 · saldo previsto das brancas +7
      B  c3e5 · 538 estados gerados · profundidade 2 · saldo previsto das brancas +4
    ```

    Em A, com profundidade 1, o MinMax também cai na armadilha: vê a torre e não vê a resposta das pretas. Seu agente descobre a mesma coisa quando testa o lance e olha a casa da dama.

### Opcional: veja a árvore

Esta janela mostra tudo o que o MinMax gerou. Também não usa a OpenAI:

``` sh title="Terminal"
uv run --locked prototipo.py --arvore --posicao A
```

1. Com profundidade 1, clique no lance escolhido e veja a posição no tabuleiro.
2. Mude para profundidade 2 e procure o mesmo lance na lista. Ele traz a marca “escolhido com 1”.
3. Clique nele e depois na primeira resposta das pretas. O que mudou o saldo?

<figure>
<img alt="Janela da árvore do MinMax na posição A, com profundidade 2. O lance c3 captura e5 está aberto, com saldo que passa de mais 7 para menos 2, e o tabuleiro mostra a resposta b4 captura d2." height="1020" loading="lazy" src="imagens/arvore.png" width="1650"/>
<figcaption>Cada quadradinho é uma posição que o MinMax gerou: os beges vêm de lances das brancas e os cinzas, de respostas das pretas. Os amarelos são o lance aberto e as respostas a ele, e o branco é a posição que está no tabuleiro. Clique em qualquer um para vê-la.</figcaption>
</figure>

### Os dois lado a lado

O MinMax abriu todos os lances. Volte ao chat do seu agente: quantos ele testou, e como escolheu quais testar?

|  | MinMax | Agente ReAct |
| --- | --- | --- |
| Quem define o próximo passo | O algoritmo, sempre na mesma ordem | O modelo, a cada observação |
| O que explora | Todos os lances até a profundidade | Os lances que decidir testar |
| O que recebe | O tabuleiro | O tabuleiro e um pedido em português |
| Garantia | O melhor lance dentro da profundidade e da avaliação | Nenhuma: pode deixar de testar |

!!! question "Você sabe explicar?"

    Quando os dois jogam o mesmo lance, chegaram a ele pelo mesmo motivo?

Um não substitui o outro. Com regras e objetivo bem definidos, a busca é a escolha natural. O agente ajuda quando o pedido vem em linguagem comum ou o objetivo é vago.

??? info "Para se aprofundar"

    * [Aula de busca competitiva da disciplina](https://insper.github.io/ia_bcc/aulas/13_jogos/)
    * [Biblioteca que implementa o MinMax usado aqui](https://insper.github.io/ai_gym/user_guide/)
    * [Minimax na Wikipédia](https://pt.wikipedia.org/wiki/Minimax)

## Onde o ReAct entra no que você já viu {#disciplina}

O ReAct não troca a ideia de agente da disciplina. Seu agente também parte de um **estado**, escolhe uma **ação** e recebe o **resultado** dela. O que muda é quem escolhe a ação:

| Agente | O que é o estado | Ações | Quem escolhe a próxima ação |
| --- | --- | --- | --- |
| [Aspirador de pó](https://insper.github.io/ia_bcc/aulas/02_agentes_autonomos/), com busca em largura | Posição do robô e casas sujas | Aspirar, ir para a esquerda ou para a direita | A busca, que acha o plano inteiro antes de o robô agir |
| [Caminho entre cidades](https://insper.github.io/ia_bcc/aulas/08_heuristica/), com A* | Cidade atual e custo até ela | Ir a uma cidade vizinha | A busca, guiada pelo custo e pela heurística |
| [N rainhas](https://insper.github.io/ia_bcc/aulas/12_csp/), com subida da montanha | Posição de todas as rainhas | Mover uma rainha | O algoritmo, que vai para um estado vizinho melhor |
| [Jogos de tabuleiro](https://insper.github.io/ia_bcc/aulas/13_jogos/), com MinMax | Tabuleiro e de quem é a vez | Lances legais | O algoritmo, que supõe a melhor resposta do adversário |
| [Táxi](https://insper.github.io/ia_bcc/aulas/15_rl/), com Q-Learning | Posição do táxi, do passageiro e do destino | Mover, pegar e deixar o passageiro | A Q-table, aprendida com recompensas |
| **Seu agente**, com ReAct | Tabuleiro e mensagens da conversa | `simular_lance`, `jogar_lance` ou responder | O modelo de linguagem, depois de ler cada observação |

Nas cinco primeiras linhas, alguém descreveu o problema em termos formais: estados, ações e um objetivo, um custo ou uma recompensa. Na última, as ações continuam sendo código Python com regras fixas, mas o objetivo chega em português e a escolha é do modelo.

### O ciclo é parecido com o do Q-Learning

Compare o laço de treino do Q-Learning com o ciclo que você escreveu no passo 7:

``` python title="Os dois ciclos"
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

Os dois escolhem uma ação, executam e recebem o que aconteceu. A diferença está no que fica depois:

* o Q-Learning recebe uma **recompensa** e atualiza a tabela. Com muitos episódios, ele passa a decidir melhor;
* o ReAct recebe uma **observação** e a guarda nas mensagens. Ela muda a próxima decisão nesta conversa, mas o modelo não aprende. Ao abrir de novo, ele começa do zero.

### Qual usar?

* **Busca:** você consegue descrever estados, ações e objetivo, e quer garantia sobre a solução.
* **Q-Learning:** você não sabe qual ação é boa, mas pode simular muitas vezes e medir a recompensa.
* **ReAct:** o pedido chega em linguagem comum, e existem ferramentas confiáveis para consultar e agir.

Eles também se combinam. Nesta partida, seu agente ReAct já joga contra um MinMax. O MinMax poderia ser mais uma ferramenta dele.

!!! question "Você sabe explicar?"

    Se o MinMax virasse uma ferramenta do seu agente, quem decidiria o lance?

## Desafio opcional: voltar um lance {#desafio}

Peça ao agente para voltar um lance. Com as duas ferramentas de agora, ele só pode explicar que não consegue. Dê a ele essa capacidade.

O que muda no seu código é pouco: uma ferramenta nova em `criar_ferramentas`. `ligar_ferramentas`, `executar_chamadas` e `executar_ciclo` continuam iguais, porque trabalham com qualquer lista de ferramentas. Essa é a vantagem de separar os passos.

!!! example "Sua vez"

    A função `voltar` já chega pronta e não recebe argumentos. Ela desfaz o último lance das brancas e a resposta das pretas, e devolve a posição que passa a valer.

    1. Crie a ferramenta `voltar_lance`, com `@tool` e uma docstring que diga o que ela faz e quando usar.
    2. Acrescente a ferramenta no fim do `return`.

    ``` python title="prototipo_aluno.py"
        # DESAFIO OPCIONAL: crie voltar_lance aqui.
        ...

        return simular_lance, jogar_lance, voltar_lance
    ```

### Confira

``` sh title="Terminal"
uv run --locked prototipo.py --verificar voltar
```

A última linha deve ser `OK: voltar`. Esta verificação fica fora de `--verificar tudo`.

Depois, abra a janela na posição A, capture a torre com o bispo no tabuleiro e escreva:

> Volte esse lance: perdi a dama. O que você recomenda no lugar? Não jogue.

<figure>
<img alt="Tabuleiro de volta à posição A. No chat, o olheiro capturou a torre e perdeu a dama, pediu para voltar, e o agente desfez a jogada, testou alternativas e recomendou outro lance." height="1020" loading="lazy" src="imagens/voltar.png" width="1650"/>
<figcaption>Não há botão para voltar. O agente leu o pedido, decidiu usar a ferramenta e recomendou a partir da posição restaurada.</figcaption>
</figure>

Tente também pedidos menos diretos, como “me arrependi”, e perguntas que não pedem volta, como “esse lance foi bom?”. O agente decide sozinho se usa a ferramenta, e a sua docstring é o que orienta essa decisão.

Por fim, faça três jogadas no tabuleiro e peça:

> Volte duas jogadas.

A ferramenta só desfaz uma jogada por vez: o lance das brancas e a resposta das pretas. Para voltar duas, o agente precisa decidir usá-la de novo. É o ciclo do passo 7 em ação, e `max_passos` limita quantas consultas ele pode fazer em uma mensagem.

!!! question "Você sabe explicar?"

    Onde está escrito que a ferramenta deve ser usada duas vezes: no seu código, na docstring ou na decisão do modelo?

    Um botão voltaria o lance sempre que alguém clicasse. O que você ganha e o que perde ao deixar o agente decidir?

## O que entregar {#entrega}

1. O link do seu fork, com `prototipo_aluno.py` completo e as sete verificações em OK. Confira se a chave não está em nenhum arquivo enviado.
2. As conversas em A, com e sem dica, a conversa em B sem dica e uma em que você interveio no tabuleiro.
3. A tabela do experimento e a da comparação com o MinMax, preenchidas.
4. Um parágrafo para cada pergunta. Você pode escrever em casa:

    * O que você mudou nas instruções ou nas docstrings, e que efeito isso teve? Se não mudou nada, que regra fez diferença?
    * Que observação fez o agente agir de forma diferente em A e em B?
    * Escolha um agente que você fez na disciplina. Quem escolhe a próxima ação nele, e quem escolhe no ReAct? O que você mudaria no código de cada um para mudar a decisão?
    * Em A, o MinMax muda de lance quando a profundidade passa de 1 para 2. O que ele passou a enxergar?

Se fez o desafio, inclua a conversa em que o agente voltou um lance.

### Se sobrar tempo

Dê ao agente um pedido que o MinMax não recebe. Que função de `apoio/tabuleiro.py` seria preciso reescrever para ele levar a frase em conta?

``` sh title="Terminal"
uv run --locked prototipo.py --comparar --pedido "Quero proteger a dama, mesmo ganhando menos."
```

## Quando algo não funciona {#ajuda}

| O que apareceu | O que fazer |
| --- | --- |
| “Falta a chave” | Confira se existe um arquivo `.env` na pasta do projeto, com `OPENAI_KEY=` seguido da chave. |
| “AuthenticationError” | A chave está errada ou foi desativada. Copie de novo, sem espaços. |
| “RateLimitError” | A chave está sem crédito ou com muitos pedidos ao mesmo tempo. Espere um pouco e avise o monitor. |
| “uv” não é reconhecido | Feche o terminal e abra de novo depois de instalar o uv. |
| Mudei o código e nada mudou | Feche a janela ou digite `sair` e rode o comando de novo. |
| “Revise o TODO…” | A mensagem diz o que faltou. Volte ao passo com o mesmo número. |
