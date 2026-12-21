# Guia do monitor

**Antes da aula.** Na máquina do laboratório, prepare Python 3.11 ou superior, uv, Ollama em execução e o modelo usado na referência. No Windows, a janela usa WebView2. Reserve o download inicial para antes da oficina. O nome padrão do modelo é `ollama.com/library/qwen2.5:1.5b`; `OLLAMA_MODEL` permite usar outro modelo local compatível com saída estruturada. Teste novamente A e B se mudar de modelo.

```sh
ollama pull ollama.com/library/qwen2.5:1.5b
uv run --locked chat.py --modo referencia --posicao A
```

O atalho `Xadrez.vbs` abre o tabuleiro clássico com as 32 peças. Para demonstrar A ou B, use `--posicao A` ou `--posicao B`. Para trabalhar com a versão da dupla, use `--modo aluno`. O arquivo de partida contém TODOs intencionais, e o primeiro TODO pendente de ferramenta pode ser identificado com os comandos do [roteiro](roteiro.md). Para o TODO 3, `--verificar ciclo` confere as três etapas em A e B sem consultar o modelo. A qualidade do critério só aparece no experimento com o chat.

As peças brancas também podem ser movidas com o mouse ou o teclado. No experimento A/B, peça que as duplas joguem pelo chat: o lance manual vai direto ao tabuleiro, sem passar pelas ferramentas da dupla.

**O que está em jogo.** A primeira ferramenta testa uma hipótese em uma cópia. A segunda age sobre o tabuleiro real depois de uma ordem explícita. Entre as duas, o modelo recebe a evidência da simulação e recomenda um lance para o olheiro discutir. A oficina usa um ciclo ReAct de etapas explícitas com ferramentas LangChain e um modelo Ollama com saída estruturada. O roteiro concentra a implementação dos alunos nas ferramentas e na passagem da observação ao modelo.

### Linhas de referência

As posições diferem apenas na casa do bispo preto. Use as mesmas três mensagens do roteiro em ambas. Abra este quadro na discussão final, depois que as duplas tiverem comparado suas execuções.

| | Posição A · bispo preto em b4 | Posição B · bispo preto em e7 |
|---|---|---|
| Teste das brancas | `c3e5`, examinar d2 | `c3e5`, examinar d2 |
| Observação | O bispo preto poderia percorrer b4–c3–d2 e capturar a dama. | As pretas não teriam captura legal em d2. |
| Decisão da referência | `c3b4`, capturar o agressor | `c3e5`, capturar a torre |
| Resposta das pretas | `c5b4`, recaptura pelo peão | `f6e5`, recaptura pelo peão |

**Ponte com busca competitiva.** Peça que os alunos localizem o momento em que o MinMax recebe o tabuleiro: logo após o lance real das brancas. A implementação do Insper compara sucessores por dois meios-lances, com avaliação de material e tratamento de mate e empate. As brancas testam uma hipótese escolhida a partir da dica e usam o resultado no contexto do modelo. As duas abordagens podem ser identificadas na mesma rodada. [Busca competitiva na disciplina](https://insper.github.io/ia_bcc/aulas/13_jogos/) · [MinMax da biblioteca](https://insper.github.io/ai_gym/user_guide/#minmax)

### Comparação com a busca

Projete `uv run --locked prototipo.py --comparar` na discussão final. A parte do ReAct precisa de `OPENAI_KEY` no `.env`; a do MinMax funciona sem chave. Com três repetições, são seis decisões do ReAct, cada uma com algumas consultas pagas ao modelo.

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

Em A, a profundidade 1 vê o ganho da torre e não vê a resposta `b4d2`. É a mesma informação que `simular_lance` traz ao ReAct quando ele pergunta por d2. Para o MinMax atender a “proteger a dama, mesmo ganhando menos”, alguém precisa reescrever a avaliação em `cost()`.

Evite a conclusão de que o ReAct é a versão moderna da busca. Em xadrez, com regras e objetivo formais, a busca é a escolha natural. O ReAct ajuda quando o pedido vem em linguagem natural, o objetivo é vago ou as ferramentas são variadas. Pergunta para encerrar: o que mudaria se o MinMax fosse uma **ferramenta** do agente ReAct?

**Avaliação.** Procure três evidências: a simulação e a discussão preservaram o tabuleiro, a observação sustenta a recomendação e só a ordem de jogar produziu um lance das brancas e a resposta das pretas. Se a dupla acertou o lance mas consultou a casa errada, peça que mostre o retorno da ferramenta e revise a explicação. A [solução de referência](../referencia/agente_resolvido.py) tem a mesma interface do arquivo dos alunos.

**Critério de decisão.** Com o modelo padrão, critérios vagos como “pondere o risco” muitas vezes levam a `c3e5` em A, mesmo com a captura listada. Funciona melhor dizer o que fazer quando há captura e o que fazer quando não há. Se a recomendação contrariar a observação, peça que a dupla reescreva o critério e repita A e B.

**Variação do modelo.** A referência usa temperatura baixa (0,15) e deixa a semente ao Ollama. O modelo interpreta a mensagem em contexto e escolhe entre simular, discutir, jogar e conversar. Peça à dupla que distinga o efeito de reescrever a dica da variação entre execuções da mesma entrada. A amostragem pode gerar respostas iguais. Para comparar os resultados do simulador, mantenha posição e argumentos iguais. O modelo escolhe sempre entre opções montadas pelo código: intenções, lances legais e casas a examinar. Expressões regulares tratam coordenadas escritas, recusas e correções, e os textos das justificativas são montados a partir da posição. Use a discussão para identificar onde o modelo tem margem de escolha e onde o código confere a legalidade.
