"use strict";

const field = document.querySelector("textarea");
const form = document.querySelector("form");
const button = form.querySelector("button");
let busy = false;
let legal = {fen:null, movimentos:[]};
let selected = null;

function refreshBoard() {
  selected = null;
  drawBoard();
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
  await requestRound("Calculando a resposta das pretas…", "/lance", {lance:move});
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

function moveLine(message, move, description) {
  const line = document.createElement("div");
  line.className = "move-line";
  line.setAttribute("role", "group");
  line.setAttribute("aria-label", description);
  line.append(moveNotation(move));
  message.append(line);
  message.parentElement.scrollTop = message.parentElement.scrollHeight;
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
  refreshBoard();
}

function undoMove(message, move) {
  fen = move.fen;
  refreshBoard();
  const line = document.createElement("div");
  line.className = "move-line test-result";
  line.textContent = "voltou " + move.desfeitos.join(" e ");
  message.append(line);
}

async function showRound(data) {
  const message = appendMessage("agent", "");
  for (const action of data.acoes) {
    if (action.tipo === "teste") {
      showTest(message, action);
      continue;
    }
    await new Promise(resolve => setTimeout(resolve, 550));
    if (action.tipo === "volta") {
      undoMove(message, action);
    } else {
      await playMove(action);
      moveLine(message, action, action.peca === action.peca.toUpperCase() ? "Lance das brancas" : "Resposta das pretas");
    }
  }
  const explanation = document.createElement("p");
  explanation.className = "move-explanation";
  explanation.textContent = data.texto;
  message.append(explanation);
  if (data.fim && data.acoes.some(action => action.tipo === "lance")) appendMessage("status", "Partida encerrada. " + data.fim);
  message.parentElement.scrollTop = message.parentElement.scrollHeight;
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
    const response = await fetch(url, {method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(body)});
    const data = await response.json();
    if (!response.ok) throw new Error(data.detail || "Falha ao concluir a rodada.");
    pending.remove();
    await showRound(data);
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
  const data = await requestRound("Consultando o agente…", "/chat", {mensagem:message});
  if (!data && !field.value) field.value = message;
  updateInput();
  field.focus();
});

async function loadBoard() {
  const response = await fetch("/movimentos");
  if (!response.ok) throw new Error("Não foi possível carregar o tabuleiro.");
  legal = await response.json();
  fen = legal.fen;
  refreshBoard();
}
loadBoard().catch(error => appendMessage("status", error.message));
