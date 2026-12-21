"use strict";

// Peças de Colin M. L. Burnett, distribuídas com python-chess.
const pieces = {
  K:["white-king","rei branco"], Q:["white-queen","dama branca"], B:["white-bishop","bispo branco"],
  N:["white-knight","cavalo branco"], R:["white-rook","torre branca"], P:["white-pawn","peão branco"],
  q:["black-queen","dama preta"], n:["black-knight","cavalo preto"],
  k:["black-king","rei preto"], b:["black-bishop","bispo preto"], r:["black-rook","torre preta"], p:["black-pawn","peão preto"]
};
const startingPositions = {
  A:"6k1/8/5p2/2p1r3/1b6/2B5/3Q4/6K1 w - - 0 1",
  B:"6k1/4b3/5p2/2p1r3/8/2B5/3Q4/6K1 w - - 0 1",
  classico:"rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"
};
const selectedPosition = new URLSearchParams(location.search).get("posicao");
const position = Object.hasOwn(startingPositions, selectedPosition) ? selectedPosition : "classico";
const historyMessages = [];
const playedRounds = [];
let round = null;
let scenario = position;
let fen = startingPositions[position];
const field = document.querySelector("textarea");
const form = document.querySelector("form");
const button = form.querySelector("button");
let busy = false;
let legal = {fen:null, movimentos:[]};
let selected = null;

function drawBoard() {
  const board = document.querySelector("#board");
  const description = [];
  selected = null;
  board.replaceChildren();
  fen.split(" ")[0].split("/").forEach((row, y) => {
    const cells = row.replace(/[1-8]/g, digit => ".".repeat(Number(digit)));
    [...cells].forEach((symbol,x) => {
      const file = "abcdefgh"[x];
      const rank = 8-y;
      const square = document.createElement("div");
      square.className = (x+y)%2 ? "cell dark" : "cell";
      square.dataset.square = file + rank;
      for (const [show,kind,value] of [[rank===1,"file",file],[x===7,"rank",rank]]) {
        if (!show) continue;
        const label = document.createElement("span");
        label.className = "coord " + kind;
        label.textContent = value;
        square.append(label);
      }
      square.setAttribute("aria-label", (pieces[symbol]?.[1] ?? "casa vazia") + " em " + file + rank);
      if (pieces[symbol]) {
        const [asset,name] = pieces[symbol];
        const image = document.createElement("img");
        image.src = "pecas/" + asset + ".svg";
        image.alt = "";
        square.append(image);
        description.push(name + " em " + file + rank);
      }
      board.append(square);
    });
  });
  board.setAttribute("aria-label", description.join(", "));
  updateSquares();
}

function availableMoves() {
  return !busy && legal.fen === fen ? legal.movimentos : [];
}

function updateSquares() {
  const moves = availableMoves();
  const origins = new Set(moves.map(move => move.slice(0,2)));
  const targets = new Set(moves.filter(move => move.startsWith(selected)).map(move => move.slice(2,4)));
  for (const square of document.querySelectorAll(".cell")) {
    const name = square.dataset.square;
    const playable = origins.has(name) || targets.has(name);
    square.classList.toggle("playable", playable);
    square.classList.toggle("selected", name === selected);
    square.classList.toggle("target", targets.has(name));
    if (playable) {
      square.tabIndex = 0;
      square.setAttribute("role", "button");
      square.setAttribute("aria-pressed", String(name === selected));
    } else {
      for (const attribute of ["tabindex", "role", "aria-pressed"]) square.removeAttribute(attribute);
    }
  }
}

function choosePromotion(moves) {
  const dialog = document.querySelector("#promotion");
  dialog.returnValue = "";
  dialog.replaceChildren(...["q","r","b","n"].map(kind => {
    const [asset, name] = pieces[kind.toUpperCase()];
    const option = document.createElement("button");
    const icon = document.createElement("img");
    option.type = "button";
    option.setAttribute("aria-label", name);
    icon.src = "pecas/" + asset + ".svg";
    icon.alt = "";
    option.append(icon);
    option.addEventListener("click", () => dialog.close(kind));
    return option;
  }));
  return new Promise(resolve => {
    dialog.addEventListener("close",
      () => resolve(moves.find(move => move[4] === dialog.returnValue)), {once:true});
    dialog.showModal();
  });
}

async function chooseSquare(name) {
  const moves = availableMoves();
  const choices = selected ? moves.filter(move => move.startsWith(selected + name)) : [];
  if (!choices.length) {
    selected = name !== selected && moves.some(move => move.startsWith(name)) ? name : null;
    updateSquares();
    return;
  }
  const move = choices.length > 1 ? await choosePromotion(choices) : choices[0];
  if (!move) return;
  const data = await requestRound("Calculando a resposta das pretas…", "/lance", {fen, lance:move});
  if (data) historyMessages.push({role:"user",content:`Joguei ${move} no tabuleiro.`},{role:"assistant",content:data.reply});
}

function appendMessage(role, text) {
  const line = document.createElement("div");
  line.className = "message " + role;
  line.textContent = text;
  const log = document.querySelector("#messages");
  log.append(line);
  log.scrollTop = log.scrollHeight;
  return line;
}

function moveNotation(move) {
  const notation = document.createElement("span");
  notation.className = "move-notation";
  const [asset, name] = pieces[move.peca];
  const icon = document.createElement("img");
  icon.src = "pecas/" + asset + ".svg";
  icon.alt = name;
  const coordinates = document.createElement("code");
  coordinates.textContent = move.origem + (move.captura ? " × " : " → ") + move.destino;
  notation.append(icon, coordinates);
  return notation;
}

function moveLine(message, move, description) {
  const line = document.createElement("div");
  line.className = "move-line";
  line.setAttribute("role", "group");
  line.setAttribute("aria-label", description);
  line.append(moveNotation(move));
  message.append(line);
  message.parentElement.scrollTop = message.parentElement.scrollHeight;
}

function showSimulation(message, simulation) {
  moveLine(message, simulation.lance, "Lance simulado");
  for (const capture of simulation.capturas) {
    moveLine(message, capture, "Captura possível na simulação");
  }
}

function showTest(message, test) {
  moveLine(message, test.lance, "Lance testado");
  const line = message.lastElementChild;
  const result = document.createElement("span");
  result.className = "test-result";
  result.textContent = test.capturas.length ? `olhou ${test.alvo}, pode sofrer` : `olhou ${test.alvo}, sem captura`;
  line.append(result, ...test.capturas.map(moveNotation));
}

async function playMove(move) {
  if (!matchMedia("(prefers-reduced-motion: reduce)").matches) {
    const displacements = move.torre ? [move, move.torre] : [move];
    const animations = displacements.map(({origem, destino}) => {
      const from = document.querySelector(`[data-square="${origem}"]`);
      const to = document.querySelector(`[data-square="${destino}"]`);
      const piece = from?.querySelector("img");
      if (!piece || !to) return Promise.resolve();
      const start = from.getBoundingClientRect();
      const end = to.getBoundingClientRect();
      piece.classList.add("moving-piece");
      return piece.animate(
        [{transform:"translate(0, 0)"}, {transform:`translate(${end.x-start.x}px, ${end.y-start.y}px)`}],
        {duration:430, easing:"ease-in-out", fill:"forwards"}
      ).finished;
    });
    await Promise.allSettled(animations);
  }
  fen = move.fen;
  drawBoard();
}

async function showRound(data) {
  if (!data.visualizacao) {
    if (fen !== data.fen) {
      fen = data.fen;
      drawBoard();
    }
    appendMessage("agent", data.reply);
    return;
  }
  const message = appendMessage("agent", "");
  const {simulacao, recomendacao, jogadas, explicar} = data.visualizacao;
  for (const test of data.visualizacao.testes ?? []) showTest(message, test);
  if (simulacao && !recomendacao) showSimulation(message, simulacao);
  if (recomendacao) moveLine(message, recomendacao, "Lance recomendado");
  if (recomendacao || explicar) {
    const explanation = document.createElement("p");
    explanation.className = "move-explanation";
    explanation.textContent = data.reply;
    message.append(explanation);
    message.parentElement.scrollTop = message.parentElement.scrollHeight;
  }
  for (const [index, move] of jogadas.entries()) {
    await new Promise(resolve => setTimeout(resolve, 550));
    await playMove(move);
    moveLine(message, move, index === 0 ? "Lance das brancas" : "Resposta das pretas");
  }
  if (data.fim) appendMessage("agent", data.fim);
}

function updateInput() {
  button.disabled = busy || !field.value.trim();
  field.style.height = "auto";
  field.style.height = field.scrollHeight + "px";
}

async function requestRound(waiting, url, body) {
  busy = true;
  selected = null;
  updateInput();
  updateSquares();
  const pending = appendMessage("status", waiting);
  try {
    if (location.protocol === "file:") throw new Error("Abra Xadrez.vbs para conversar com o agente.");
    const response = await fetch(url, {method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(body)});
    const data = await response.json();
    if (!response.ok) throw new Error(data.detail || "Falha ao concluir a rodada.");
    pending.remove();
    await showRound(data);
    if (data.reiniciou) {
      scenario = data.cenario;
      playedRounds.length = 0;
      historyMessages.length = 0;
    }
    if (data.desfez) playedRounds.pop();
    if (data.retorno) playedRounds.push(data.retorno);
    round = data.rodada ?? null;
    legal = {fen:data.fen, movimentos:data.movimentos};
    return data;
  } catch (error) {
    if (!pending.isConnected) document.querySelector("#messages").append(pending);
    pending.textContent = error.message;
    return null;
  } finally {
    busy = false;
    updateInput();
    updateSquares();
  }
}

const boardElement = document.querySelector("#board");
boardElement.addEventListener("click", event => {
  const square = event.target.closest(".cell");
  if (square) chooseSquare(square.dataset.square);
});
boardElement.addEventListener("keydown", event => {
  const square = event.target.closest(".cell");
  if (!square || (event.key !== "Enter" && event.key !== " ")) return;
  event.preventDefault();
  chooseSquare(square.dataset.square);
});
field.addEventListener("input",updateInput);
window.addEventListener("resize",updateInput);
field.addEventListener("keydown", event => {
  if (event.key === "Enter" && !event.shiftKey && !event.isComposing) {
    event.preventDefault();
    if (!button.disabled) form.requestSubmit();
  }
});
form.addEventListener("submit", async event => {
  event.preventDefault();
  const message = field.value.trim();
  if (!message || busy) return;
  appendMessage("user", message);
  field.value = "";
  const data = await requestRound("Consultando o agente…", "/chat", {fen, cenario:scenario, rodada:round,
    anterior:playedRounds.at(-1), history:historyMessages.slice(-12), message});
  if (data) historyMessages.push({role:"user",content:message},{role:"assistant",content:data.reply});
  else if (!field.value) field.value = message;
  updateInput();
  field.focus();
});

async function loadLegalMoves() {
  if (location.protocol === "file:") return;
  const response = await fetch("/movimentos?posicao=" + position);
  if (!response.ok) throw new Error("Não foi possível carregar os lances.");
  legal = await response.json();
  updateSquares();
}
drawBoard();
loadLegalMoves().catch(error => appendMessage("status", error.message));
