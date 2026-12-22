"use strict";

const field = document.querySelector("textarea");
const form = document.querySelector("form");
const button = form.querySelector("button");
let busy = false;
let legal = {fen:null, movimentos:[]};
let selected = null;
let running = null;    // Rodada do agente em andamento.
let stopping = false;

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
  if (!stopping && !matchMedia("(prefers-reduced-motion: reduce)").matches) {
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

async function showActions(message, actions) {
  for (const action of actions) {
    if (action.tipo === "teste") {
      showTest(message, action);
      continue;
    }
    // Depois de Parar, mostre de uma vez os lances que já aconteceram.
    if (!stopping) await new Promise(resolve => setTimeout(resolve, 550));
    if (action.tipo === "volta") {
      undoMove(message, action);
    } else {
      await playMove(action);
      moveLine(message, action, action.peca === action.peca.toUpperCase() ? "Lance das brancas" : "Resposta das pretas");
    }
  }
}

// Enquanto o agente trabalha, mostra cada ação assim que ela acontece.
async function followAgent(message, progress) {
  while (!progress.done) {
    await new Promise(resolve => setTimeout(resolve, 600));
    const response = await fetch("/andamento").catch(() => null);
    if (progress.done || !response?.ok) continue;
    const {acoes} = await response.json();
    await showActions(message, acoes.slice(progress.shown));
    progress.shown = acoes.length;
  }
}

function showAnswer(message, data) {
  const explanation = document.createElement("p");
  explanation.className = "move-explanation";
  explanation.textContent = data.texto;
  message.append(explanation);
  if (data.fim && data.acoes.some(action => action.tipo === "lance")) appendMessage("status", "Partida encerrada. " + data.fim);
  message.parentElement.scrollTop = message.parentElement.scrollHeight;
}

function updateInput() {
  const canStop = running !== null && !field.value.trim();
  button.disabled = stopping || (busy && running === null) || (!canStop && !field.value.trim());
  button.classList.toggle("stop", canStop);
  button.title = canStop ? "Parar o agente" : "Enviar (Enter)";
  button.setAttribute("aria-label", canStop ? "Parar o agente" : "Enviar orientação");
  field.style.height = "auto";
  field.style.height = field.scrollHeight + "px";
}

async function requestRound(waiting, url, body) {
  busy = true;
  selected = null;
  updateInput();
  updateSquares();
  const message = appendMessage("agent", "");
  const pending = appendMessage("status", waiting);
  const progress = {shown:0, done:false};
  const following = url === "/chat" ? followAgent(message, progress) : null;
  try {
    const response = await fetch(url, {method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(body)});
    const data = await response.json();
    progress.done = true;
    await following;
    if (!response.ok) throw new Error(data.detail || "Falha ao concluir a rodada.");
    pending.remove();
    await showActions(message, data.acoes.slice(progress.shown));
    showAnswer(message, data);
    legal = {fen:data.fen, movimentos:data.movimentos};
    return data;
  } catch (error) {
    progress.done = true;
    pending.textContent = error.message;
    // O agente pode ter jogado antes da falha: mostre o tabuleiro como ele ficou.
    await loadBoard().catch(() => null);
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
    if (!button.disabled && field.value.trim()) form.requestSubmit();
  }
});
form.addEventListener("submit", async event => {
  event.preventDefault();
  const message = field.value.trim();
  if (running) {
    // Sem texto, só para. Com texto, para e atende a mensagem nova.
    if (stopping) return;
    stopping = true;
    updateInput();
    document.querySelector("#messages .status:last-child").textContent = "Parando…";
    await fetch("/parar", {method:"POST"});
    await running;
    stopping = false;
    updateInput();
  }
  if (!message || busy) return;
  appendMessage("user", message);
  field.value = "";
  running = requestRound("O agente está trabalhando…", "/chat", {mensagem:message});
  updateInput();
  const data = await running;
  running = null;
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
