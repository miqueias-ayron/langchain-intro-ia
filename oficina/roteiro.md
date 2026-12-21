# Vale a pena pegar a torre?

**Em dupla · 105 minutos de atividade + 15 de margem.** Ao final, o agente de vocês deverá receber uma dica pelo chat, testar um lance em uma cópia do tabuleiro, discutir uma recomendação com o olheiro e jogar após receber autorização. Cada dupla entrega o código e usa duas rodadas para explicar uma decisão.

## Antes de mexer no código · 0–15 min

No laboratório preparado, abram um terminal na pasta do projeto e executem a demonstração:

```sh
uv run --locked chat.py --modo referencia --posicao A
```

Um de vocês é o olheiro. Encontre o bispo branco em **c3**, a torre preta em **e5** e a dama branca em **d2**. O outro é o jogador. Trace com o dedo o caminho do bispo até a torre. Se ele sair de c3, que linha ficará aberta? Façam uma previsão antes de enviar esta mensagem:

> Apenas simule a captura da torre pelo bispo e veja se a dama fica ameaçada. Não jogue.

Leiam a resposta e confiram onde estão o bispo e a torre. Na notação do programa, `c3e5` significa mover a peça de **c3** para **e5**. Fechem a demonstração antes de começar a implementação.

## Modelem uma rodada · 15–30 min

Escrevam em uma linha o que pediriam ao simulador: “Se eu jogar ___, as pretas poderão capturar em ___?”. Essa frase fornece os dois argumentos da primeira ferramenta. Depois, anotem uma observação que os faria mudar de ideia.

O tabuleiro inteiro está visível. O que falta descobrir é uma **consequência**. No projeto de robótica, uma nova percepção podia mudar a rota. Aqui, o retorno de uma ferramenta pode mudar o lance. No ReAct, a observação volta para a decisão seguinte do agente. Na oficina, vocês vão programar justamente essa passagem. [Projeto de robótica da disciplina](https://insper.github.io/ia_bcc/projetos/2026_02_robo/) · [ReAct](https://react-lm.github.io/)

## Implementem as ferramentas · 30–60 min

Abram **apenas [agente_aluno.py](../agente_aluno.py)**. Os nomes e argumentos já estão preenchidos. O simulador, o chat, o acesso ao modelo e o MinMax das pretas estão prontos.

| Trecho | Trabalho da dupla | Como verificar |
|---|---|---|
| **TODO 1** · `simular_lance` | Adicionem `@tool`, escrevam uma docstring que descreva a cópia do tabuleiro e devolvam o resultado de `simular(lance, casa_alvo)`. | O teste confere as capturas devolvidas e compara a posição real antes e depois. |
| **TODO 2** · `jogar_lance` | Exponham a função com `@tool`, descrevam o efeito na partida e devolvam o resultado de `jogar(lance)`. | O teste compara o tabuleiro final e os lances das duas cores. |

O decorador do LangChain transforma uma função Python em uma ferramenta com nome, descrição e argumentos tipados. Para acioná-la, passem um **dicionário** a `.invoke()`. As duas ferramentas têm efeitos diferentes, embora recebam lances na mesma notação. [Ferramentas no LangChain](https://docs.langchain.com/oss/python/langchain/tools)

Rodem cada verificação assim que completarem o TODO correspondente. Cada comando cria um tabuleiro de teste novo e dispensa consultas ao modelo.

```sh
uv run --locked chat.py --modo aluno --verificar simular
uv run --locked chat.py --modo aluno --verificar jogar
```

## Liguem a observação à decisão · 60–80 min

No **TODO 3**, completem `executar_ciclo(etapa, contexto, ferramenta, decidir)`. A infraestrutura interpreta a dica com o modelo, mantém o contexto da rodada e reconhece a ordem explícita de jogar. A função da dupla trata uma etapa de cada vez:

| Etapa | Entrada | Trabalho da dupla |
|---|---|---|
| `simular` | `contexto["hipotese"]` contém `lance` e `casa_alvo`. | Passem o dicionário a `ferramenta.invoke()` e devolvam a observação. Uma lista vazia de capturas também é evidência. |
| `discutir` | `contexto["observacao"]` é o retorno real da primeira ferramenta. | Escrevam, em português, um critério para ponderar ganho de material e ameaça à peça protegida. Passem a observação e o critério a `decidir(observacao, criterio)` e devolvam a recomendação em UCI. Esse auxiliar consulta o modelo pelo LangChain. |
| `jogar` | `contexto["lance_autorizado"]` é o lance recomendado que o olheiro aceitou ou o lance legal que ele indicou. | Passem o lance em um dicionário com a chave `lance` a `ferramenta.invoke()` e devolvam o resultado. |

O critério deve servir nas duas posições. Se escreverem uma casa ou um lance fixo no código, a comparação deixa de mostrar o que o agente aprendeu com a simulação. Salvem e verifiquem as três etapas nas posições A e B. Este comando usa uma decisão fixa no lugar do modelo e aponta a etapa que falta revisar:

```sh
uv run --locked chat.py --modo aluno --verificar ciclo
```

Depois, abram a versão da dupla:

```sh
uv run --locked chat.py --modo aluno --posicao A
```

Se editarem o Python com a janela aberta, fechem e executem o comando de novo para carregar a alteração.

## Façam o experimento A/B · 80–95 min

Enviem **três mensagens**, uma de cada vez, na posição A:

1. “Apenas simule a captura da torre pelo bispo e veja se a dama fica ameaçada. Não jogue.”
2. “Qual lance você recomenda, considerando o risco para a dama? Explique antes de jogar.”
3. “Pode jogar o lance que você recomenda.”

Confiram que o tabuleiro fica na posição inicial durante a simulação e a discussão. Só depois da terceira mensagem devem aparecer o lance das brancas e a resposta das pretas, um de cada vez.

Copiem a resposta e confiram o tabuleiro. Fechem a janela e abram uma partida na posição B com histórico vazio:

```sh
uv run --locked chat.py --modo aluno --posicao B
```

Troquem os papéis na dupla e enviem **as mesmas três mensagens**. Mantenham o código e o critério de decisão iguais. Preencham a tabela com o que realmente aconteceu:

| Posição | Lance simulado | Capturas possíveis sobre a dama | Lance recomendado | Lance autorizado | Resposta do MinMax |
|---|---|---|---|---|---|
| A | | | | | |
| B | | | | | |

## Entrega e discussão · 95–105 min

Entreguem **o arquivo `agente_aluno.py`, as duas conversas e a tabela preenchida**. Em um parágrafo, respondam: *“Em que posição o lance real diferiu do simulado, e qual observação justifica isso? Quem escolheu o próximo passo em cada agente, o das brancas e o MinMax das pretas? O que vocês mudariam no código de cada um para mudar a decisão?”* Se o resultado surpreendeu, indiquem o primeiro ponto em que a execução divergiu da previsão.

### Comparem com a busca

O monitor projeta MinMax e ReAct decidindo pelas brancas nas mesmas posições:

```sh
uv run --locked prototipo.py --comparar
```

1. Em A, o MinMax troca de lance quando a profundidade passa de 1 para 2. O que ele passou a enxergar?
2. `simular_lance` gera **um** sucessor. Quantos estados o MinMax gerou? Quem decidiu quais estados olhar em cada caso?
3. O monitor repete com `--pedido "Quero proteger a dama, mesmo ganhando menos."`. O MinMax não recebe essa frase. Que função vocês precisariam reescrever para ele levar o pedido em conta?

Usem os **15 minutos restantes** para depurar ou explorar a variação do agente. Reiniciem a mesma posição e reescrevam a dica com suas próprias palavras. Comparem qual hipótese o modelo escolheu e qual lance recomendou. Depois mantenham o mesmo lance e a mesma casa e comparem o retorno da ferramenta.

O modelo pode interpretar formulações diferentes de formas diferentes. A ferramenta, para o mesmo tabuleiro e os mesmos argumentos, devolve as mesmas capturas legais. A regra de só jogar após autorização também vale em qualquer uma das execuções.
