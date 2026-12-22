# Guia do Monitor

- A atividade é **individual**. 
- O aluno é o olheiro: orienta, questiona e manda jogar. Também pode mover as brancas na janela e interromper o agente. Ele programa o agente das brancas em [prototipo_aluno.py](../prototipo_aluno.py), seguindo o [roteiro](ROTEIRO.md).
- As pretas usam MinMax. A [solução](../referencia/prototipo_resolvido.py) tem as mesmas sete partes.

## Requisitos

Cada máquina precisa de Python 3.11 ou superior, uv e internet. Crie o `.env` a partir de `.env.example` e preencha `OPENAI_KEY`. Defina um limite de gasto para a chave usada na aula. `OPENAI_MODEL` troca o modelo; se mudar, repita A e B.

```sh
uv sync
uv run --locked solucao.py --verificar tudo
uv run --locked solucao.py --posicao A --janela
```

- Os alunos fazem fork de [langchain-intro-ia-aluno](https://github.com/miqueias-ayron/langchain-intro-ia-aluno), que não tem a solução nem este guia. 
- `solucao.py` existe só neste repositório e aceita os mesmos comandos de `prototipo.py`.

O primeiro teste não usa chave. As verificações dos sete passos também não: a chave só é necessária na demonstração, no `--perguntar` do passo 1, no experimento e na comparação. Se a internet falhar, a implementação pode continuar.

## Por que sete passos

| Passo | Ideia que o aluno precisa levar | Erro comum e o que perguntar |
|---|---|---|
| 1 · `modelo` | O modelo sozinho conversa, mas não conhece a partida | Escrever a chave no código. “O que acontece se este arquivo for publicado?” |
| 2 · `mensagens` | O modelo só sabe o que está na lista, a cada consulta | Esquecer o histórico. “Como ele vai saber o que é ‘o lance que você recomenda’?” |
| 3 · `simular` | O modelo só conhece a ferramenta pelo nome, argumentos e docstring | Docstring vaga. “Só com esse texto, você saberia que casa informar?” |
| 4 · `jogar` | Observar é diferente de agir | Não avisar que é definitivo. “O que impede o modelo de jogar cedo demais?” |
| 5 · `ligar` | `bind_tools` devolve outro modelo e não executa nada | Ignorar o retorno. “Qual variável conhece as ferramentas?” |
| 6 · `observar` | O modelo pede e o código executa | Usar `chamada["args"]`. “Como o modelo sabe qual pedido foi respondido?” |
| 7 · `ciclo` | O modelo só sabe o que está em `mensagens` | Não guardar a resposta ou a observação. “O que o modelo leu na segunda consulta?” |

Cada `--verificar` testa um passo, mostra o que o LangChain produziu e aponta o TODO a revisar.

## O que esperar em A e B

As posições diferem apenas na casa do bispo preto.

| | Posição A · bispo preto em b4 | Posição B · bispo preto em e7 |
|---|---|---|
| Observação de `c3e5` sobre d2 | `b4d2`: a dama pode ser capturada | Lista vazia |
| Pegar a torre já, `c3e5` | Erro: perde a dama | Melhor lance |
| Boas decisões | `d2d8` ou `c3b4` | `c3e5` |

Em A há mais de uma resposta boa. `c3b4` captura o bispo que ameaça. `d2d8` dá xeque, tira a dama da linha e deixa a torre para o lance seguinte. Uma busca mais funda, seguindo as capturas até o fim, dá a `d2d8` um ponto a mais que a `c3b4`. O critério é evitar `c3e5` e justificar a escolha com as observações.

O modelo varia. Em testes de 21/12/2026 com `gpt-6-luna`, ele evitou `c3e5` em quase todas as execuções em A e o escolheu em todas em B. Se um aluno receber `c3e5` em A, peça que ele procure a causa: a casa testada, a docstring ou uma observação ignorada.

### Instruções do aluno

No passo 2, cada aluno escreve suas `INSTRUCOES`. A verificação confere só a estrutura, então instruções vagas passam e o problema aparece no experimento. Isso é proposital. Em um teste com instruções curtas, sem dizer que peças conferir, o agente jogou `c3e5` em A em 5 de 6 conversas sem dica. Com as três mensagens do olheiro, evitou o erro nas 6. Com as instruções da solução, evitou nas duas situações. Por isso o experimento tem uma conversa sem dica: ela mostra o que depende só do agente.

Não entregue o texto da solução. Pergunte: “O que ele observou? Que regra geral teria feito ele olhar para a dama?”. Se o aluno escrever um lance ou uma casa fixa, peça que rode a outra posição.

Mesmo com boas instruções, o agente pode jogar antes da hora. Não há botão de autorizar, de propósito: quem decide é o agente. Isso rende uma boa discussão sobre instrução e garantia: “Em que sistema vocês exigiriam uma confirmação no código?”.

### Vários lances em uma mensagem

O agente joga quantos lances o olheiro pedir, inclusive a partida inteira. Cada `jogar_lance` devolve a posição nova, e o ciclo do passo 7 faz o resto. O limite é `max_passos=100`.

Em testes de 21/12/2026 com a solução e `gpt-6-luna`, “Jogue três lances” fez três em A e em B. “Siga até o final da partida” terminou em A por afogamento, depois de 40 consultas e cerca de 2 minutos e meio. Em B, em uma versão anterior das instruções, levou mate do MinMax. Avise os alunos: a partida inteira gasta centenas de milhares de tokens de entrada, e jogar mais lances não faz o agente jogar melhor.

O aluno interrompe com o botão **Parar**, com uma nova mensagem ou com Ctrl+C no terminal. O agente para antes da próxima ferramenta, então nenhum lance fica pela metade.

### Lances manuais do olheiro

Na janela, o aluno pode mover as brancas sem passar pelo agente. O programa conta isso ao modelo de duas formas: a posição enviada em cada consulta traz os lances já feitos, e cada lance manual entra no histórico como `HumanMessage`.

Isso rende uma boa discussão sobre memória. Em um teste em que os lances manuais não entravam no histórico, o agente recebia a posição nova e mesmo assim respondeu “nada mudou” nas 4 conversas. Com os lances nas mensagens, descreveu as mudanças e recomendou a partir da posição certa nas 8. Pergunte: “O modelo se lembrou ou leu?”.

### Desafio opcional: `voltar_lance`

É para quem terminar antes. O aluno cria uma terceira ferramenta, e o resto do código dele não muda: `bind_tools`, a execução e o ciclo aceitam qualquer lista. Sem o desafio, o agente explica que não consegue voltar lances, e isso está certo.

Quem decide é o agente, orientado pela docstring. Em um teste com a solução, ele usou a ferramenta nos 6 pedidos para voltar, inclusive “me arrependi do último lance”, e não a usou em 2 perguntas comuns.

Cada uso desfaz uma jogada: o lance das brancas e a resposta das pretas. Para voltar mais, o agente repete a ferramenta, e ninguém programou essa repetição. É um bom exemplo do ciclo ReAct. Com três jogadas feitas, ele voltou duas nos 6 pedidos de “duas jogadas” ou “dois lances” e chegou ao início nos 2 pedidos de “volte ao início da partida”.

Dois cuidados:

- “Dois lances” é ambíguo no xadrez: pode ser um de cada lado. “Duas jogadas” evita a dúvida.
- Cada volta é uma consulta. Em uma partida longa, voltar ao início demora.

## Comparação com a busca

`uv run --locked solucao.py --comparar` põe os dois no lugar das brancas. A parte do MinMax funciona sem chave. Com três repetições, são seis decisões do ReAct, cada uma com algumas consultas pagas.

O aluno roda a versão com `--repeticoes 0`, que mostra só o MinMax e não faz consultas. Primeiro ele prevê os lances, depois os coloca em uma tabela ao lado dos lances do próprio agente. Cobre a previsão antes do resultado: a surpresa de ver o MinMax cair na armadilha em A, com profundidade 1, é o melhor momento da comparação. Se o agente do aluno também jogou `c3e5` em A, pergunte: “Os dois erraram pelo mesmo motivo?”.

A árvore é opcional e pode ficar para casa. O aluno a abre com `uv run --locked prototipo.py --arvore --posicao A`. Ela lista os lances das brancas e as respostas das pretas, e mostra a posição de cada um. Em A, `c3e5` lidera com +7 na profundidade 1 e cai para −2 na profundidade 2, por causa de `b4d2`. Peça que o aluno encontre essa resposta sozinho. No topo, cada quadradinho é uma posição gerada, e clicar nele mostra a posição no tabuleiro. São 30 na profundidade 1 e 562 na 2: é o tamanho da busca para escolher um único lance. A árvore usa os mesmos estados da busca, e um teste confere que a contagem, o saldo e o lance escolhido são os da biblioteca. Quando há empate no saldo, vale a escolha da biblioteca.

Se quiser mostrar como o ReAct varia, projete o comando completo.

| | MinMax | ReAct |
|---|---|---|
| Quem define o próximo passo | O algoritmo, sempre na mesma ordem | O modelo, a cada observação |
| O que se programa | Estado, sucessores, fim e avaliação | Ferramentas, instruções e ciclo |
| O que explora | Todos os sucessores até a profundidade | Os lances que decidir testar |
| O que recebe | O estado formal | O estado e um pedido em português |
| Garantia | O melhor lance dentro da profundidade e da avaliação | Nenhuma: pode não testar ou ignorar a observação |
| Mesma entrada | Mesmo lance | Pode variar |

Resultados do MinMax para as brancas:

| Posição | Profundidade 1 | Profundidade 2 |
|---|---|---|
| A | `c3e5`, 30 estados | `c3b4`, 562 estados |
| B | `c3e5`, 31 estados | `c3e5`, 538 estados |

Em A, a profundidade 1 vê o ganho da torre e não vê a resposta `b4d2`. É a mesma informação que `simular_lance` traz ao ReAct quando ele pergunta por d2. Para o MinMax atender a “proteger a dama, mesmo ganhando menos”, alguém precisa reescrever a avaliação em `cost()`, no arquivo `apoio/tabuleiro.py`.

As profundidades 1 e 2 não chegam a ver a torre cair depois de `d2d8`: o horizonte termina antes. Se o ReAct escolher esse lance, compare as razões de cada um.

Evite a conclusão de que o ReAct é a versão moderna da busca. Em xadrez, com regras e objetivo formais, a busca é a escolha natural. O ReAct ajuda quando o pedido vem em linguagem natural, o objetivo é vago ou as ferramentas são variadas. Pergunta para encerrar: o que mudaria se o MinMax fosse uma **ferramenta** do agente ReAct?

[Busca competitiva na disciplina](https://insper.github.io/ia_bcc/aulas/13_jogos/) · [MinMax da biblioteca](https://insper.github.io/ai_gym/user_guide/#minmax)

## Relação com os agentes da disciplina

Reserve os últimos minutos para a tabela “Onde o ReAct entra no que você já viu”, do [roteiro](ROTEIRO.md). É a ligação com o semestre, então não a corte se a aula atrasar. Antes de mostrá-la, pergunte: “Em cada agente que vocês fizeram, quem escolhia a próxima ação?”.

A ideia central: estado, ação e resultado continuam lá. Na busca, a escolha vem de um algoritmo. No Q-Learning, de uma tabela aprendida com recompensas. No ReAct, de um modelo de linguagem que lê as observações.

Um engano comum é dizer que o agente ReAct aprendeu durante a partida. Ele só leu mais mensagens: feche e abra a janela, e nada ficou. No Q-Learning, a Q-table muda e continua valendo.

## Avaliação

- **Código:** `--verificar tudo` mostra sete linhas `OK`.
- **Controle:** nas duas primeiras mensagens, o tabuleiro não mudou.
- **Evidência:** a justificativa do aluno cita uma observação que aparece na conversa.
- **Intervenção:** depois de um lance manual, o agente recomenda a partir da nova posição, e o aluno explica como ele soube.
- **Melhoria:** ele liga uma mudança nas instruções ou docstrings ao efeito visto em A e B.
- **Conceito:** ele compara o ReAct com um agente da disciplina e diz, em cada um, quem escolhe a próxima ação.

Um lance bom com explicação errada mostra menos domínio do que um lance ruim bem diagnosticado.

O roteiro soma cerca de 110 minutos e deixa uma folga para o limite de 2 horas, mas o tempo ainda não foi medido com alunos. Se alguém travar, priorize os sete passos, uma rodada em A e B e a relação com a disciplina. A melhoria das instruções pode ficar para casa.
