"""Ciclo ReAct das brancas: formular um teste, observar e decidir."""
import json
import re

import chess

CENARIOS = {
    "A": "6k1/8/5p2/2p1r3/1b6/2B5/3Q4/6K1 w - - 0 1",
    "B": "6k1/4b3/5p2/2p1r3/8/2B5/3Q4/6K1 w - - 0 1",
    "classico": chess.STARTING_FEN,
}

NOMES = {chess.PAWN: "peão", chess.KNIGHT: "cavalo", chess.BISHOP: "bispo",
         chess.ROOK: "torre", chess.QUEEN: "dama", chess.KING: "rei"}
LANCE_ESCRITO = re.compile(
    r"\b([a-h][1-8])(?:\s*(?:x|×|→|->|-)\s*|\s+(?:toma|captura)\s+(?:[\w]+\s+){0,4}|(?=[a-h][1-8]))"
    r"([a-h][1-8])\b"
)
AMEACA_MENCIONADA = re.compile(
    r"\b(" + "|".join(NOMES.values()) + r")\b[^,.!?;]{0,48}"
    r"\b(?:expost[ao]|ameaçad[ao]|capturad[ao]|tomad[ao]|pendurad[ao])\b"
)
COORDENADAS_DO_LANCE = re.compile(
    r"\b(?P<origem>[a-h][1-8])\s*(?P<conector>x|×|→|->|-|para|pra|até)?\s*"
    r"(?P<destino>[a-h][1-8])(?:=?(?P<promocao>[qrbn]))?\b"
)
CASA_ESCRITA = re.compile(r"\b[a-h][1-8]\b")
TIPOS_DAS_PECAS = {**{nome: tipo for tipo, nome in NOMES.items()}, "rainha": chess.QUEEN, "peao": chess.PAWN}
PECA_ESCRITA = re.compile(r"\b(?:" + "|".join(TIPOS_DAS_PECAS) + r")\b")
PEDIDO_RELATADO = re.compile(r"^\s*(?:mas\s+)?(?:eu\s+)?(?:(?:te\s+)?pedi|tinha pedido|havia pedido)\b",
                            re.IGNORECASE)
# A mensagem inteira só retoma o que foi dito. "Foi o que eu disse, pode jogar" ainda é uma ordem.
FALA_RETOMADA = re.compile(
    r"^\s*(?:(?:mas|e|sim|então)[\s,]+)*(?:isso\s+)?(?:foi|é|era)\s+(?:isso|exatamente|justamente)?\s*(?:o\s+)?que\s+"
    r"(?:eu\s+)?(?:(?:te|já|tinha|havia)\s+)*(?:disse|falei|dizia|dito|falado)[\s.!?…]*$", re.IGNORECASE
)
SEM_AUTORIZACAO = re.compile(
    r"^\s*(?:(?:mas|e)\s+)?se\s+"
    r"|\b(?:n[aã]o\s+(?:jogu[ea]|joga(?:r)?|execut[ea](?:r)?|mov[ae](?:r)?)"
    r"|sem\s+(?:execu[cç][aã]o|executar|jogar|mover))\b", re.IGNORECASE
)
SEM_REINICIAR = re.compile(r"\bn[aã]o\s+(?:reinici(?:e|a|ar)|desfaz(?:er)?|desfaça|volt(?:e|a|ar))\b", re.IGNORECASE)
POSICAO_INICIAL = re.compile(r"\b(?:posi[cç][aã]o inicial|tabuleiro inicial|in[ií]cio da partida)\b", re.IGNORECASE)
POSICAO_CLASSICA = re.compile(r"\b(?:todas as pe[cç]as|32 pe[cç]as|tabuleiro completo|xadrez cl[aá]ssico)\b", re.IGNORECASE)


def escolher(modelo, mensagens, tarefa, campos):
    """Ollama restringe a geração às opções. A aplicação também valida o retorno."""
    esquema = {
        "type": "object",
        "properties": {nome: {"type": "string", "enum": opcoes} for nome, opcoes in campos.items()},
        "required": list(campos),
        "additionalProperties": False,
    }
    pedido = {"role": "user", "content": tarefa + "\nOpções: " + json.dumps(campos, ensure_ascii=False)}
    resposta = modelo.bind(format=esquema).invoke([*mensagens, pedido])
    escolha = json.loads(resposta.text)
    if any(escolha.get(nome) not in opcoes for nome, opcoes in campos.items()):
        raise ValueError("O modelo devolveu uma opção inválida.")
    return escolha


def descrever_lance(board, move):
    peca = NOMES[board.piece_type_at(move.from_square)]
    alvo = board.piece_type_at(move.to_square)
    efeito = f"captura {NOMES[alvo]}" if alvo else "move"
    return f"{move.uci()} ({peca} {efeito})"


def descrever_tabuleiro(board, pergunta=""):
    casas = sorted(set(CASA_ESCRITA.findall(pergunta.casefold())))
    if casas:
        linhas = []
        for casa in casas:
            peca = board.piece_at(chess.parse_square(casa))
            if peca:
                cor = "das brancas" if peca.color == chess.WHITE else "das pretas"
                linhas.append(f"Em {casa}: {NOMES[peca.piece_type]} {cor}.")
            else:
                linhas.append(f"A casa {casa} está vazia.")
        return " ".join(linhas)
    linhas = []
    for cor, nome in ((chess.WHITE, "Brancas"), (chess.BLACK, "Pretas")):
        pecas = [f"{NOMES[peca.piece_type]} em {chess.square_name(casa)}"
                 for casa, peca in sorted(board.piece_map().items()) if peca.color == cor]
        linhas.append(f"{nome}: {', '.join(pecas)}.")
    lado = "brancas" if board.turn == chess.WHITE else "pretas"
    if board.is_game_over():
        linhas.append(f"Partida encerrada. Resultado: {board.result()}.")
    else:
        linhas.append(f"Vez das {lado}." + (" O rei está em xeque." if board.is_check() else ""))
    return "\n".join(linhas)


def decidir_etapa(modelo, message, rodada):
    if FALA_RETOMADA.search(message):
        return "discutir"
    recomendacao = (rodada or {}).get("recomendacao")
    contexto = f"Lance em aberto: {recomendacao or 'nenhum'}."
    instrucoes = (
        "Classify the Portuguese chess coaching message by what the user actually asks. "
        "Advice means a recommendation, the best move, a reason, a comparison, or a hypothetical question. "
        "Board means reporting the current position or contents of squares, without analyzing a future move. "
        "Test means the user asks to inspect a hypothetical move without playing. "
        "Move means current affirmative permission to make a real move, including informal approval. "
        "Undo means taking back the last turn. Reset means returning to the start of a scenario "
        "or setting up a regular chess game with all pieces. "
        "Talk is a greeting or chat unrelated to this position.\n"
        "'Qual seria a melhor opção?' = advice; 'por enquanto só teste o avanço' = test; "
        "'Você jogaria mesmo?' = advice; 'manda ver com a que você escolheu' = move; "
        "'não faça esse lance' = advice; 'executa a jogada que sugeriu' = move; "
        "'pode jogar o lance da sua recomendação' = move; 'joga cavalo f3' = move; 'volta a última jogada' = undo; "
        "'retoma a posição inicial' = reset; 'quero começar com todas as peças no tabuleiro' = reset; "
        "'que peça está em c4?' = board; 'como está o tabuleiro agora?' = board. "
        "References to prior advice inside a permission do not turn it into a request for advice."
    )
    mensagem = {"role": "user", "content": f"{contexto}\nMensagem do olheiro: {message}"}
    instrucoes_modelo = [{"role": "system", "content": instrucoes},
                       mensagem]
    acao = escolher(modelo, instrucoes_modelo, "Classify the intent.",
                    {"action": ["advice", "test", "move", "talk", "undo", "reset", "board"]})["action"]
    destino_explicito = ("classico" if POSICAO_CLASSICA.search(message)
                         else "reiniciar" if POSICAO_INICIAL.search(message) else None)
    if acao in ("undo", "reset") or destino_explicito and acao == "advice":
        if SEM_AUTORIZACAO.search(message) or SEM_REINICIAR.search(message):
            return "discutir"
        if destino_explicito:
            verificacao = [{"role": "system", "content": "Decide whether the Portuguese user is asking "
                            "to set up the named board now. 'Retoma a posição inicial' and 'quero a posição "
                            "inicial com todas as peças' are requests. A hypothetical, refusal or question "
                            "about the layout is not a request to change the board."}, mensagem]
            confirma = escolher(modelo, verificacao, "Does the user want to set up this position now?",
                                 {"authorized": ["no", "yes"]})["authorized"]
            return destino_explicito if confirma == "yes" else "discutir"
        verificacao = [{"role": "system", "content": "Where does the user want the chessboard now? "
                        "Previous: undo the last turn ('desfaz a última', 'volta uma rodada'). "
                        "Start: restart the current scenario ('retoma a posição inicial', 'do começo'). "
                        "Standard: all 32 pieces in standard chess setup ('com todas as peças', 'xadrez clássico'). "
                        "A and B: restart the classroom scenario explicitly named A or B. "
                        "Classify a hypothetical or a refusal as none."}, mensagem]
        destino = escolher(modelo, verificacao, "Select the requested board position.",
                           {"layout": ["previous", "start", "standard", "A", "B", "none"]})["layout"]
        return {"previous": "desfazer", "start": "reiniciar", "standard": "classico",
                "A": "A", "B": "B", "none": "discutir"}[destino]
    if acao == "move":
        if SEM_AUTORIZACAO.search(message):
            return "discutir"
        verificacao = [{"role": "system", "content": "Check permission to make a real chess move now. "
                        "Answer yes for clear affirmative approval or orders, including colloquial Portuguese. "
                        "Answer no for hypotheticals, requests for advice or explanations, and any refusal. "
                        "'O que você jogaria?' = no. 'Pode fazer sua jogada' = yes. "
                        "'Pode jogar a que você recomendou' = yes. 'joga cavalo f3' = yes."}, mensagem]
        confirma = escolher(modelo, verificacao, "Did the user authorize playing now?",
                             {"authorized": ["no", "yes"]})["authorized"]
        return "jogar" if confirma == "yes" else "discutir"
    if acao == "test" and rodada:
        contexto_do_teste = [{"role": "system", "content": "An inspection already exists. "
                             "Use previous for explanations, clarifications, questions about what the "
                             "previous test showed, or a request to wait. Use new only for a new or "
                             "explicitly repeated hypothetical inspection. Examples: 'explique sem jogar' "
                             "= previous; 'quem pode capturar depois do que você testou?' = previous; "
                             "'agora teste o outro bispo' = new."}, mensagem]
        tipo = escolher(modelo, contexto_do_teste, "Does the user want a new test or to discuss the existing result?",
                         {"inspection": ["previous", "new"]})["inspection"]
        return "simular" if tipo == "new" else "discutir"
    return {"advice": "discutir", "test": "simular", "talk": "conversar", "board": "observar"}[acao]


def revisar_hipotese(board, message, hipotese):
    texto = message.casefold()
    candidato = board.parse_uci(hipotese["lance"])
    alvo = hipotese["casa_alvo"]
    lance_indicado = None
    resposta_indicada = None
    for origem, destino in LANCE_ESCRITO.findall(texto):
        if origem == destino:
            continue
        move = chess.Move(chess.parse_square(origem), chess.parse_square(destino))
        if move in board.legal_moves:
            lance_indicado = move
        elif board.color_at(move.from_square) != chess.WHITE:
            resposta_indicada = move
    candidato = lance_indicado or candidato
    if resposta_indicada:
        return candidato, chess.square_name(resposta_indicada.to_square), resposta_indicada
    for nome in AMEACA_MENCIONADA.findall(texto):
        casas = [casa for casa, peca in board.piece_map().items()
                 if peca.color == chess.WHITE and NOMES[peca.piece_type] == nome]
        if len(casas) == 1:
            casa = candidato.to_square if casas[0] == candidato.from_square else casas[0]
            alvo = chess.square_name(casa)
    if candidato.uci() != hipotese["lance"] or alvo != hipotese["casa_alvo"]:
        return candidato, alvo, None
    return None


def desfazer_rodada(board, anterior):
    if anterior:
        try:
            restaurada = chess.Board(anterior["fen"])
            lances = anterior["lances"]
            if restaurada.is_valid() and restaurada.turn == chess.WHITE and len(lances) in (1, 2):
                conferencia = restaurada.copy()
                for lance in lances:
                    move = conferencia.parse_uci(lance)
                    if not move or conferencia.is_game_over():
                        break
                    conferencia.push(move)
                else:
                    if conferencia.fen() == board.fen():
                        return restaurada.fen()
        except (TypeError, KeyError, ValueError):
            pass
    return None


def candidatos_do_pedido(board, message):
    texto = message.casefold()
    captura = re.search(
        r"\b(?:captur(?:a|e|ar)|tom(?:a|e|ar)|peg(?:a|ue|ar))\s+(?:a |o )?("
        + "|".join(TIPOS_DAS_PECAS) + r")(?:\s+(?:de|em)\s+([a-h][1-8]))?\b", texto
    )
    texto_da_peca = texto if not captura else texto[:captura.start()] + " " + texto[captura.end():]
    pecas = {TIPOS_DAS_PECAS[nome] for nome in PECA_ESCRITA.findall(texto_da_peca)}
    coordenadas = COORDENADAS_DO_LANCE.search(texto)
    if coordenadas:
        origem = coordenadas["origem"]
        destino = coordenadas["destino"]
        promocao = coordenadas["promocao"]
        exige_captura = coordenadas["conector"] in ("x", "×")
    else:
        origem_explicita = re.search(r"\bde\s+([a-h][1-8])\b", texto_da_peca)
        origem = origem_explicita[1] if origem_explicita else None
        casas = set(CASA_ESCRITA.findall(texto_da_peca)) - {origem}
        if len(casas) > 1:
            return None
        destino = captura[2] if captura and captura[2] else next(iter(casas), None)
        promocao = None
        exige_captura = False
    if len(pecas) > 1 or (origem and not destino and not captura):
        return None

    candidatos = []
    for move in board.legal_moves:
        if origem and chess.square_name(move.from_square) != origem:
            continue
        if destino and chess.square_name(move.to_square) != destino:
            continue
        if pecas and board.piece_type_at(move.from_square) not in pecas:
            continue
        if promocao and chess.piece_symbol(move.promotion or chess.PAWN) != promocao:
            continue
        if exige_captura and not board.is_capture(move):
            continue
        capturada = chess.PAWN if board.is_en_passant(move) else board.piece_type_at(move.to_square)
        if captura and (not board.is_capture(move) or capturada != TIPOS_DAS_PECAS[captura[1]]):
            continue
        candidatos.append(move.uci())
    return candidatos


def executar_turno(modelo, board, history, message, rodada, rodada_anterior, cenario, ferramentas, executar_ciclo):
    inicio = board.fen()
    if PEDIDO_RELATADO.search(message):
        resposta = "Entendi a correção. O tabuleiro continua na mesma posição."
        if rodada_anterior and desfazer_rodada(board, rodada_anterior):
            jogado = chess.Move.from_uci(rodada_anterior["lances"][0])
            resposta = (f"Entendi a correção. O último lance das brancas foi de "
                        f"{chess.square_name(jogado.from_square)} para {chess.square_name(jogado.to_square)}. "
                        "Posso desfazer a rodada se você quiser.")
        return {"fen": inicio, "reply": resposta, "trace": [], "rodada": rodada}
    mensagens = [
        {"role": "system", "content": "Você joga de brancas. A última orientação do olheiro tem prioridade. "
         f"Tabuleiro atual, verificado:\n{descrever_tabuleiro(board)}\nFEN: {inicio}."},
        *history, {"role": "user", "content": message},
    ]
    modo = decidir_etapa(modelo, message, rodada)
    if modo == "reiniciar" or modo in CENARIOS:
        novo_cenario = cenario if modo == "reiniciar" else modo
        resposta = ("Montei a posição inicial do xadrez com as 32 peças. As brancas começam."
                    if novo_cenario == "classico" else f"Voltei ao início da posição {novo_cenario}.")
        return {"fen": CENARIOS[novo_cenario], "reply": resposta, "trace": [],
                "rodada": None, "reiniciou": True, "cenario": novo_cenario}
    if modo == "desfazer":
        restaurada = desfazer_rodada(board, rodada_anterior)
        if restaurada is None:
            return {"fen": inicio, "reply": "Ainda não há uma rodada jogada para desfazer.", "trace": [], "rodada": rodada}
        return {"fen": restaurada, "reply": "Voltei à posição anterior à última rodada.",
                "trace": [], "rodada": None, "desfez": True}
    if modo == "observar":
        return {"fen": inicio, "reply": descrever_tabuleiro(board, message), "trace": [], "rodada": rodada}
    if board.is_game_over():
        return {"fen": inicio, "reply": "A partida já terminou.", "trace": [], "rodada": None}
    analise_inicial = modo == "discutir" and not rodada
    if modo == "conversar":
        instrucao = {"role": "system", "content": "Converse brevemente com o olheiro em português. "
                     "Neste turno nenhuma ferramenta foi chamada. Evite afirmar lances ou resultados."}
        resposta = modelo.invoke([instrucao, *mensagens[1:]]).text.strip()
        return {"fen": inicio, "reply": resposta, "trace": [], "rodada": rodada}
    if modo == "jogar":
        indicado = None
        if menciona_tabuleiro(message):
            legais = candidatos_do_pedido(board, message)
            if legais == []:
                return {"fen": inicio, "reply": "O lance indicado é ilegal na posição atual.",
                        "trace": [], "rodada": rodada}
            if legais is None or len(legais) != 1:
                return {"fen": inicio, "reply": "Qual é a casa de origem e a de destino?", "trace": [], "rodada": rodada}
            indicado = legais[0]
        autorizado = indicado or (rodada or {}).get("recomendacao")
        if not autorizado:
            return {"fen": inicio, "reply": "Ainda não há um lance recomendado. Peça uma recomendação ou indique o lance.",
                    "trace": [], "rodada": rodada}
        try:
            board.parse_uci(autorizado)
        except ValueError:
            return {"fen": inicio, "reply": "O lance indicado é ilegal na posição atual.",
                    "trace": [], "rodada": rodada}

    legais = sorted(board.legal_moves, key=lambda m: not board.is_capture(m))
    lances = {descrever_lance(board, m): m for m in legais}
    registro = []
    visual = {"jogadas": []}

    def registrar(chamada):
        registro.append({"ferramenta": chamada.name, "argumentos": chamada.inputs,
                         "resultado": chamada.outputs["output"]})

    simular, jogar = ferramentas
    revisao = revisar_hipotese(board, message, rodada["hipotese"]) if rodada and modo != "jogar" else None
    if modo == "simular" or revisao or analise_inicial:
        if revisao:
            candidato, alvo, resposta_indicada = revisao
        elif rodada and not menciona_tabuleiro(message):
            candidato = board.parse_uci(rodada["hipotese"]["lance"])
            alvo = rodada["hipotese"]["casa_alvo"]
            resposta_indicada = None
        else:
            candidato, alvo = formular_hipotese(modelo, mensagens, board, lances, analise_inicial)
            resposta_indicada = None
        hipotese = {"lance": candidato.uci(), "casa_alvo": alvo}
        observacao = executar_ciclo("simular", {"hipotese": hipotese}, simular.with_listeners(on_end=registrar), None)
        if len(registro) != 1 or registro[0]["argumentos"] != hipotese or observacao != registro[0]["resultado"]:
            raise ValueError("Devolva o resultado da simulação da hipótese.")
        if revisao or not rodada or rodada["hipotese"] != hipotese or rodada["observacao"] != observacao:
            rodada = {"fen": inicio, "hipotese": hipotese, "observacao": observacao}
        visual["simulacao"] = visualizacao_da_simulacao(board, candidato, alvo, observacao["capturas"])
        resumo = descrever_observacao(candidato, alvo, observacao)
        if revisao:
            capturas = observacao["capturas"]
            correcao = (f"A captura indicada a partir de {chess.square_name(resposta_indicada.from_square)} "
                        "não é legal nessa hipótese. ") if resposta_indicada and resposta_indicada.uci() not in capturas else ""
            evidencia = (f"A ferramenta confirmou a ameaça em {alvo}. "
                         if capturas else f"A ferramenta não encontrou captura legal em {alvo}. ")
            resumo = correcao + evidencia + "A partida continua na mesma posição."
        if not analise_inicial:
            visual["explicar"] = bool(revisao)
            return {"fen": inicio, "reply": resumo, "trace": registro, "rodada": rodada, "visualizacao": visual}

    if modo == "discutir":
        candidato = board.parse_uci(rodada["hipotese"]["lance"])
        alvo = rodada["hipotese"]["casa_alvo"]
        observacao = rodada["observacao"]

        def decidir(evidencia, criterio):
            return escolher_lance_real(modelo, mensagens, board, lances, candidato, alvo, evidencia, criterio)

        anterior = rodada.get("recomendacao")
        uci = anterior or executar_ciclo(modo, {"observacao": observacao}, None, decidir)
        recomendado = board.parse_uci(uci)
        rodada = {**rodada, "recomendacao": uci}
        resposta = justificar_recomendacao(board, recomendado, candidato, alvo, observacao["capturas"])
        if anterior:
            resposta, mostrar_simulacao = responder_duvida(modelo, mensagens, board, candidato, alvo,
                                                          observacao["capturas"], recomendado, resposta)
            resultado = {"fen": inicio, "reply": resposta, "trace": [], "rodada": rodada}
            if mostrar_simulacao:
                visual["simulacao"] = visualizacao_da_simulacao(board, candidato, alvo, observacao["capturas"])
                visual["explicar"] = True
                resultado["visualizacao"] = visual
            return resultado
        visual["recomendacao"] = movimento_visual(board, recomendado)
        return {"fen": inicio, "reply": resposta, "trace": registro, "rodada": rodada, "visualizacao": visual}

    contexto = {"lance_autorizado": autorizado}
    lances_jogados = executar_ciclo(modo, contexto, jogar.with_listeners(on_end=registrar), None)
    if len(registro) != 1 or registro[0]["argumentos"] != {"lance": autorizado}:
        raise ValueError("Jogue o lance autorizado.")
    return resultado_da_jogada(inicio, board, lances_jogados, registro)


def resultado_da_jogada(inicio, board, lances_jogados, registro, manual=False):
    jogadas = visualizacao_das_jogadas(inicio, lances_jogados)
    resposta = f"{'Você jogou' if manual else 'Joguei'} {lances_jogados[0]}."
    if len(lances_jogados) == 2:
        resposta += f" O MinMax respondeu {lances_jogados[1]}."
    resultado = {"fen": board.fen(), "reply": resposta, "trace": registro,
                 "rodada": None, "retorno": {"fen": inicio, "lances": lances_jogados},
                 "visualizacao": {"jogadas": jogadas}}
    if board.is_game_over():
        vencedor = board.outcome().winner
        desfecho = "Empate" if vencedor is None else f"Vitória das {'brancas' if vencedor else 'pretas'}"
        resultado["fim"] = f"Partida encerrada. {desfecho}."
        resultado["reply"] += f" {resultado['fim']}"
    return resultado


def menciona_tabuleiro(message):
    texto = message.casefold()
    palavras = set(re.findall(r"\w+", texto))
    return bool(palavras.intersection(TIPOS_DAS_PECAS) or palavras.intersection(chess.SQUARE_NAMES)
                or COORDENADAS_DO_LANCE.search(texto) or LANCE_ESCRITO.search(texto))


def formular_hipotese(modelo, mensagens, board, lances, analise_inicial=False):
    message = mensagens[-1]["content"]
    pede_posicao_geral = analise_inicial and not menciona_tabuleiro(message)
    if pede_posicao_geral:
        # Comece pela captura de maior valor disponível e teste o risco para a peça mais valiosa das brancas.
        capturas = {descricao: board.piece_type_at(move.to_square) or chess.PAWN
                    for descricao, move in lances.items() if board.is_capture(move)}
        maior_valor = max(capturas.values(), default=0)
        melhores = [descricao for descricao, valor in capturas.items() if valor == maior_valor]
        teste = escolher(modelo, mensagens, "Escolha um lance promissor para testar primeiro.",
                         {"lance": melhores or list(lances)})
        candidato = lances[teste["lance"]]
        alvo = max((casa for casa, peca in board.piece_map().items() if peca.color == chess.WHITE
                    and peca.piece_type != chess.KING), key=board.piece_type_at, default=candidato.from_square)
        return candidato, chess.square_name(candidato.to_square if alvo == candidato.from_square else alvo)
    teste = escolher(modelo, mensagens, "Selecione o lance que o olheiro deseja TESTAR no tabuleiro.",
                     {"lance": list(lances)})
    candidato = lances[teste["lance"]]
    casas = {}
    for casa, peca in board.piece_map().items():
        if peca.color == chess.WHITE:
            destino = candidato.to_square if casa == candidato.from_square else casa
            casas[f"{NOMES[peca.piece_type]} em {chess.square_name(destino)}"] = chess.square_name(destino)
    # Se a dica distingue o lance e o que conferir, procure o alvo na pergunta.
    trecho_alvo = re.split(r"\b(?:veja|confira|verifique|observe)\s+se\b", message.casefold())[-1]
    palavras = set(re.findall(r"\w+", trecho_alvo))
    citadas = {opcao: casa for opcao, casa in casas.items() if opcao.split()[0] in palavras}
    casas = citadas or casas
    for casa in re.findall(r"\b[a-h][1-8]\b", message.lower()):
        if casa not in casas.values():
            casas[f"casa {casa}"] = casa
    referencia = [{"role": "system", "content": "Identifique na fala do olheiro a peça ou a casa em questão."},
                  *mensagens[1:]]
    foco = escolher(modelo, referencia,
        f"O lance em teste já foi escolhido: {teste['lance']}. Identifique a peça que o olheiro "
        "quer PROTEGER ou a casa que ele quer examinar. Responda com o alvo do teste.",
        {"proteger": list(casas)})
    return candidato, casas[foco["proteger"]]


def movimento_visual(board, move):
    origem = chess.square_name(move.from_square)
    destino = chess.square_name(move.to_square)
    peca = board.piece_at(move.from_square)
    dados = {"origem": origem, "destino": destino, "peca": peca.symbol(),
             "captura": board.is_capture(move)}
    if board.is_castling(move):
        fileira = origem[1]
        lado_rei = board.is_kingside_castling(move)
        dados["torre"] = {
            "origem": ("h" if lado_rei else "a") + fileira,
            "destino": ("f" if lado_rei else "d") + fileira,
        }
    return dados


def visualizacao_da_simulacao(board, candidato, alvo, capturas):
    copia = board.copy()
    simulado = movimento_visual(copia, candidato)
    copia.push(candidato)
    return {"lance": simulado, "alvo": alvo,
            "capturas": [movimento_visual(copia, chess.Move.from_uci(uci)) for uci in capturas]}


def visualizacao_das_jogadas(inicio, lances_jogados):
    real = chess.Board(inicio)
    jogadas = []
    for uci in lances_jogados:
        move = real.parse_uci(uci)
        dados = movimento_visual(real, move)
        real.push(move)
        jogadas.append({**dados, "fen": real.fen()})
    return jogadas


def nome_da_peca(peca):
    if peca is None:
        return "a peça"
    artigo = "a" if peca in (chess.QUEEN, chess.ROOK) else "o"
    return f"{artigo} {NOMES[peca]}"


def justificar_recomendacao(board, recomendado, candidato, alvo, capturas):
    copia = board.copy(stack=False)
    copia.push(candidato)
    alvo_texto = f"{nome_da_peca(copia.piece_type_at(chess.parse_square(alvo)))} em {alvo}"
    capturada = board.piece_type_at(candidato.to_square)
    if not capturas:
        if recomendado == candidato and capturada:
            return (f"Eu pegaria {nome_da_peca(capturada)}. "
                    f"No teste, as pretas ficaram sem captura imediata em {alvo}.")
        return f"No teste, as pretas ficaram sem captura imediata em {alvo}."

    agressores = [chess.Move.from_uci(uci).from_square for uci in capturas]
    origem = recomendado.to_square if recomendado.to_square in agressores else agressores[0]
    agressor = nome_da_peca(copia.piece_type_at(origem))
    captura = (f"pegar {nome_da_peca(capturada)} em {chess.square_name(candidato.to_square)}"
               if capturada else "fizer o lance que testei")
    risco = f"Se você {captura}, {agressor} em {chess.square_name(origem)} pode capturar {alvo_texto}."
    if recomendado != candidato and recomendado.to_square in agressores and board.is_capture(recomendado):
        return f"Eu capturaria {agressor} em {chess.square_name(origem)}. {risco}"
    return risco


def responder_duvida(modelo, mensagens, board, candidato, alvo, capturas, recomendado, justificativa):
    """O modelo escolhe o foco da resposta. As afirmações vêm da posição e da observação."""
    pergunta = escolher(modelo, mensagens,
        "Classifique a última mensagem sobre a recomendação. 'Por quê?' ou 'você jogaria?' pedem o motivo. "
        "'Qual peça captura?', 'onde está a ameaça?' ou uma correção da leitura pedem o resultado da simulação. "
        "'Por que não o outro lance?' pede comparar. 'Você já jogou?' pergunta pelo estado da partida.",
        {"foco": ["motivo da recomendação", "resultado da simulação", "comparar os lances", "estado da partida"]})
    foco = pergunta["foco"]
    if foco == "estado da partida":
        return "A recomendação está em aberto e o tabuleiro continua na mesma posição.", False
    if foco == "resultado da simulação":
        if not capturas:
            return f"As pretas não têm captura legal em {alvo} após o lance testado.", True
        origens = ", ".join(chess.square_name(chess.Move.from_uci(uci).from_square) for uci in capturas)
        return f"Depois do lance testado, as pretas podem capturar em {alvo} a partir de {origens}.", True
    if foco == "comparar os lances":
        comparacao = ("Eu manteria o lance testado." if recomendado == candidato
                      else f"Eu escolheria o {NOMES[board.piece_type_at(recomendado.from_square)]} em "
                           f"{chess.square_name(recomendado.from_square)} para {chess.square_name(recomendado.to_square)}.")
        return f"{comparacao} {justificativa}", False
    return justificativa, False


def descrever_observacao(candidato, alvo, observacao):
    return f"Simulei {candidato.uci()}. Capturas das pretas sobre {alvo}: {', '.join(observacao['capturas']) or 'nenhuma'}."


def escolher_lance_real(modelo, mensagens, board, lances, candidato, alvo, observacao, criterio):
    # Descrevemos a relação entre cada lance legal e a observação. A escolha é do modelo.
    resumo = descrever_observacao(candidato, alvo, observacao)
    agressores = {chess.Move.from_uci(uci).from_square for uci in observacao["capturas"]}
    alternativas = {f"efetuar o lance testado {candidato.uci()}": candidato}
    for descricao, lance in lances.items():
        if lance != candidato and lance.to_square in agressores and board.is_capture(lance):
            alternativas[f"proteger o alvo capturando o agressor: {descricao}"] = lance
    outro = "escolher outro lance legal"
    decisao = escolher(modelo, mensagens,
        f"Resultado real da ferramenta: {resumo} {criterio}",
        {"jogar": [*alternativas, outro]})
    if decisao["jogar"] == outro:
        escolha = escolher(modelo, mensagens, resumo + " Selecione sua alternativa.", {"lance": list(lances)})
        lance_real = lances[escolha["lance"]]
    else:
        lance_real = alternativas[decisao["jogar"]]
    return lance_real.uci()
