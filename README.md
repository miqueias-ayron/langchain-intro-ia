# Agente de Xadrez com LangChain: Material do Professor

> [!IMPORTANT]
> **Esta é a página da atividade: [miqueias-ayron.github.io/langchain-intro-ia](https://miqueias-ayron.github.io/langchain-intro-ia/)**
>
> É o que o aluno vai ler, do primeiro passo à entrega. Não precisa instalar nada.

[![Tabuleiro à esquerda e chat à direita. O agente testou o bispo capturando a torre e avisou que a dama ficaria exposta.](docs/imagens/simulacao-a.png)](https://miqueias-ayron.github.io/langchain-intro-ia/)

Atividade individual em que o aluno programa um agente ReAct com LangChain. O agente joga de brancas, testa lances antes de jogar e só age quando o aluno manda. O aluno é o olheiro: orienta e manda jogar um lance ou a partida inteira, mas também pode interromper e mover as brancas no tabuleiro. O agente percebe a mudança e recomenda a partir da nova posição, mesmo sem ter participado dela. As pretas usam o MinMax da `aigyminsper`, e no fim o aluno compara as duas formas de decidir.

## Sumário

| Se você quer | Vá para |
| --- | --- |
| Ver a atividade como o aluno vê | [Página da atividade](https://miqueias-ayron.github.io/langchain-intro-ia/) |
| Rodar o agente pronto com a sua chave | [Rode em poucos minutos](#rode-em-poucos-minutos) |
| Ver o código de cada passo e o conceito do LangChain | [O que o aluno implementa](#o-que-o-aluno-implementa) |
| Ver a relação com os agentes da disciplina | [Onde o ReAct entra no que você já viu](https://miqueias-ayron.github.io/langchain-intro-ia/#disciplina) |
| Ver a comparação com o MinMax | [Compare com a busca](https://miqueias-ayron.github.io/langchain-intro-ia/#busca) |
| Aplicar em aula, com os tempos | [Roteiro](oficina/ROTEIRO.md) e [guia do monitor](oficina/GUIA_MONITOR.md) |
| Ver o repositório que o aluno copia | [langchain-intro-ia-aluno](https://github.com/miqueias-ayron/langchain-intro-ia-aluno) |
| Mexer no projeto | [Arquivos](#arquivos), [alterar a página](#alterar-a-página) e [testar](#testar) |

## Rode em poucos minutos

Você precisa do [Git](https://git-scm.com/downloads), do [uv](https://docs.astral.sh/uv/getting-started/installation/) e de uma [chave da OpenAI](https://platform.openai.com/api-keys). O uv baixa o Python, se faltar.

**1. Baixe e instale.** Se ainda não tiver o uv, instale antes e abra um terminal novo:

```sh
# Windows, no PowerShell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"

# macOS ou Linux
curl -LsSf https://astral.sh/uv/install.sh | sh
```

```sh
git clone https://github.com/miqueias-ayron/langchain-intro-ia.git
cd langchain-intro-ia
uv sync
```

**2. Confira sem gastar nada.** Este comando não usa a chave e deve mostrar sete linhas `OK`:

```sh
uv run --locked solucao.py --verificar tudo
```

**3. Coloque a sua chave.** Crie o `.env`, que o Git ignora, e cole a chave depois de `OPENAI_KEY=`:

```sh
cp .env.example .env
```

**4. Abra o tabuleiro com chat.** As mensagens vão para a OpenAI, com custo por uso:

```sh
uv run --locked solucao.py --posicao A --janela
```

Se a janela não abrir, tire `--janela` e converse pelo terminal.

**5. Envie estas mensagens, uma de cada vez:**

1. `Apenas simule a captura da torre pelo bispo e veja se a dama fica ameaçada. Não jogue.`
2. `Qual lance você recomenda, considerando o risco para a dama? Só explique, ainda não jogue.`
3. `Pode jogar o lance que você recomenda.`

O agente deve perceber que `c3e5` ganha a torre e perde a dama, recomendar outro lance e só jogar na terceira mensagem. O texto e o lance podem variar.

**6. Intervenha na partida.** Clique em uma peça branca e depois na casa de destino. O MinMax responde. Então pergunte:

`O que mudou na partida desde a sua última recomendação? Qual lance você recomenda agora? Não jogue.`

O agente deve contar os lances que você fez e recomendar a partir da posição atual.

**7. Peça para voltar.** Escreva `Volte esse lance e recomende outro. Não jogue.` O agente decide usar a ferramenta `voltar_lance`, que é o desafio opcional dos alunos.

**8. Deixe o agente seguir sozinho.** Escreva `Siga até o final da partida.` Leva alguns minutos e muitas consultas. Para interromper, clique em **Parar** ou escreva outra mensagem.

Repita com `--posicao B`. Nela o bispo preto está em outra casa, a dama não corre risco e pegar a torre é o melhor lance.

### Outros comandos

| Comando | O que mostra | Usa a chave? |
|---|---|---|
| `uv run --locked solucao.py --comparar` | MinMax e ReAct no lugar das brancas, em A e B | Só na parte do ReAct |
| `uv run --locked solucao.py --arvore --posicao A` | A árvore do MinMax em uma janela: cada lance das brancas, as respostas das pretas e o saldo | Não |
| `uv run --locked solucao.py --perguntar "A dama está segura?"` | O modelo puro, sem tabuleiro nem ferramentas | Sim |
| `uv run --locked prototipo.py --verificar tudo` | O ponto de partida do aluno: para no TODO 1 | Não |

## O que o aluno implementa

São sete funções curtas em `prototipo_aluno.py`, que chega só com os TODOs. Abaixo está a [solução](referencia/prototipo_resolvido.py) de cada uma e o conceito que ela trabalha.

| Passo | Função | Conceito do LangChain |
|---|---|---|
| 1 | `criar_modelo` | `ChatOpenAI` e `invoke` |
| 2 | `montar_mensagens` | `SystemMessage`, `HumanMessage` e histórico |
| 3 | `simular_lance` | `@tool`: nome, tipos e docstring |
| 4 | `jogar_lance` | `@tool` com efeito real |
| 5 | `ligar_ferramentas` | `bind_tools` |
| 6 | `executar_chamadas` | `tool_calls` e `ToolMessage` |
| 7 | `executar_ciclo` | O ciclo ReAct |

### 1. Criar o modelo

```python
def criar_modelo(nome, chave):
    return ChatOpenAI(model=nome, api_key=chave)
```

**Por quê:** o modelo é quem decide. O aluno conversa com ele antes de lhe dar ferramentas e vê que, sozinho, ele não conhece a partida. [Modelos](https://docs.langchain.com/oss/python/langchain/models)

### 2. Montar o que o modelo lê

```python
def montar_mensagens(posicao, historico, mensagem):
    sistema = SystemMessage(f"{INSTRUCOES}\n\nPosição atual:\n{posicao}")
    return [sistema] + historico + [HumanMessage(mensagem)]
```

**Por quê:** o modelo não guarda nada entre consultas. Papel, posição e memória chegam a ele como uma lista de mensagens. O aluno também escreve as `INSTRUCOES` e mede o efeito delas no experimento. [Mensagens](https://docs.langchain.com/oss/python/langchain/messages)

### 3. Testar um lance sem jogar

```python
    @tool
    def simular_lance(lance: str, casa_alvo: str) -> dict:
        """Testa um lance UCI das brancas em uma cópia do tabuleiro, sem mudar a partida.

        Devolve as capturas que as pretas teriam sobre casa_alvo logo depois do lance.
        casa_alvo é a casa da peça que você quer proteger, como a dama, e não
        necessariamente a casa de destino do lance.
        """
        return simular(lance, casa_alvo)
```

**Por quê:** `@tool` transforma uma função em ferramenta. O modelo não vê o código dela, só o nome, os argumentos e a docstring. Escrever a docstring é parte de programar o agente. [Ferramentas](https://docs.langchain.com/oss/python/langchain/tools)

### 4. Jogar de verdade

```python
    @tool
    def jogar_lance(lance: str) -> dict:
        """Joga um lance UCI das brancas na partida real. As pretas respondem em seguida.

        Devolve os lances feitos e a posição que passa a valer.
        Use somente quando o olheiro mandar jogar. Para jogar vários lances, use uma vez para cada um.
        """
        return jogar(lance)
```

**Por quê:** separa observar de agir. O agente decide quando jogar, orientado pela docstring, que é uma instrução e não uma garantia. Em um sistema com mais risco, o programa pediria confirmação. [Aprovação humana](https://docs.langchain.com/oss/python/langchain/human-in-the-loop)

### 5. Apresentar as ferramentas ao modelo

```python
def ligar_ferramentas(modelo, ferramentas):
    return modelo.bind_tools(ferramentas)
```

**Por quê:** criar uma ferramenta não faz o modelo saber que ela existe. `bind_tools` devolve outro modelo, que envia a lista de ferramentas em cada consulta. Nada é executado aqui. [Chamada de ferramentas](https://docs.langchain.com/oss/python/langchain/models)

### 6. Executar o que o modelo pediu

```python
def executar_chamadas(resposta, ferramentas):
    ferramentas_por_nome = {ferramenta.name: ferramenta for ferramenta in ferramentas}
    return [ferramentas_por_nome[chamada["name"]].invoke(chamada) for chamada in resposta.tool_calls]
```

**Por quê:** o modelo só pede; quem executa é o código. Cada resultado volta como `ToolMessage`, com o `tool_call_id` que liga a resposta ao pedido. [Mensagens de ferramenta](https://docs.langchain.com/oss/python/langchain/messages)

### 7. Fechar o ciclo

```python
def executar_ciclo(modelo, mensagens, ferramentas, max_passos=100):
    modelo_com_ferramentas = ligar_ferramentas(modelo, ferramentas)
    for _ in range(max_passos):
        resposta = modelo_com_ferramentas.invoke(mensagens)
        mensagens.append(resposta)
        if not resposta.tool_calls:
            return resposta.text
        observacoes = executar_chamadas(resposta, ferramentas)
        mensagens.extend(observacoes)
    return "Parei no limite de passos sem chegar a uma resposta."
```

**Por quê:** é aqui que o programa vira agente. O modelo lê cada observação e decide de novo, até responder ou chegar ao limite. É o que os [agentes prontos do LangChain](https://docs.langchain.com/oss/python/langchain/agents) fazem por dentro, segundo o [artigo do ReAct](https://arxiv.org/abs/2210.03629).

### Desafio opcional: voltar um lance

```python
    @tool
    def voltar_lance() -> dict:
        """Desfaz o último lance das brancas na partida real e a resposta das pretas.

        Devolve os lances desfeitos e a posição que passa a valer.
        Use somente quando o olheiro pedir para voltar ou desfazer. Cada uso volta uma jogada.
        """
        return voltar()
```

**Por quê:** com mais uma ferramenta na lista, o agente ganha uma ação nova, e os passos 5, 6 e 7 não mudam. O agente decide se usa, orientado pela docstring. Confira com `uv run --locked solucao.py --verificar voltar`.

## Materiais

| Para | Onde |
|---|---|
| Alunos: guia passo a passo | [Página da atividade](https://miqueias-ayron.github.io/langchain-intro-ia/) |
| Alunos: código inicial para fork, sem a solução | [langchain-intro-ia-aluno](https://github.com/miqueias-ayron/langchain-intro-ia-aluno) |
| Professor: roteiro com tempos | [oficina/ROTEIRO.md](oficina/ROTEIRO.md) |
| Professor: resultados esperados e avaliação | [oficina/GUIA_MONITOR.md](oficina/GUIA_MONITOR.md) |

## Arquivos

| Arquivo | Papel |
|---|---|
| `prototipo_aluno.py` | O único arquivo que o aluno edita |
| `prototipo.py` | Comandos do terminal, com o código do aluno |
| `solucao.py` | Os mesmos comandos, com a solução |
| `apoio/tabuleiro.py` | Regras, operações do agente e MinMax |
| `apoio/conversa.py` | Chave, histórico e conversa no terminal |
| `apoio/verificacoes.py` | Confere cada passo sem usar a OpenAI |
| `apoio/comparacao.py` | MinMax e ReAct lado a lado |
| `visualizacao/` | Tabuleiro com chat, árvore do MinMax e imagens das peças |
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
