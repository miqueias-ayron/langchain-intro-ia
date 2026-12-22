"use strict";

// A árvore usa os dados de /dados: cada lance das brancas e todas as respostas das pretas.
let data = null;
let depth = 1;
let openMove = null;
let current = null;

const signed = value => value > 0 ? "+" + value : String(value).replace("-", "−");
const nameOf = move => move.origem + move.destino;
const valueOf = move => depth === 1 ? move.saldo : move.saldo_com_resposta;
const isChosenAt = (move, searched) => data.buscas[searched - 1].lance.startsWith(nameOf(move));
const isChosen = move => isChosenAt(move, depth);

function show(node) {
  current = node;
  fen = node.fen;
  drawBoard();
  for (const square of [node.origem, node.destino]) {
    if (square) document.querySelector(`[data-square="${square}"]`).classList.add("moved");
  }
  drawTree();
  drawMap();
}

function text(className, content) {
  const span = document.createElement("span");
  span.className = className;
  span.textContent = content;
  return span;
}

function row(node, parts, onClick) {
  const item = document.createElement("li");
  const button = document.createElement("button");
  button.type = "button";
  button.classList.toggle("current", node === current);
  button.append(...parts);
  button.addEventListener("click", onClick);
  item.append(button);
  return item;
}

function answersOf(move) {
  const list = document.createElement("ul");
  const answers = [...move.respostas].sort((a, b) => a.saldo - b.saldo);
  for (const answer of answers) {
    const parts = [moveNotation(answer)];
    if (answer === answers[0]) parts.push(text("note", "resposta das pretas"));
    parts.push(text("value", signed(answer.saldo)));
    list.append(row(answer, parts, () => show(answer)));
  }
  return list;
}

function drawTree() {
  const list = document.createElement("ul");
  list.append(row(data, [text("", "Posição inicial"), text("value", signed(data.saldo))], () => {
    openMove = null;
    show(data);
  }));
  const children = document.createElement("ul");
  const moves = [...data.lances].sort((a, b) => isChosen(b) - isChosen(a) || valueOf(b) - valueOf(a));
  for (const move of moves) {
    const parts = [moveNotation(move)];
    if (isChosen(move)) parts.push(text("chosen", "escolhido"));
    else if (depth === 2 && isChosenAt(move, 1)) parts.push(text("note", "escolhido com 1"));
    const changed = depth === 2 && move.saldo !== move.saldo_com_resposta;
    parts.push(text("value", changed ? `${signed(move.saldo)} vira ${signed(move.saldo_com_resposta)}` : signed(move.saldo)));
    const item = row(move, parts, () => {
      openMove = openMove === move && current === move ? null : move;
      show(openMove ?? data);
    });
    if (depth === 2 && move.respostas.length) {
      item.firstChild.setAttribute("aria-expanded", String(openMove === move));
      if (openMove === move) item.append(answersOf(move));
    }
    children.append(item);
  }
  list.lastChild.append(children);
  const focused = document.activeElement.closest?.("#tree button.current") !== null;
  const tree = document.querySelector("#tree");
  const scroll = tree.scrollTop;
  tree.replaceChildren(list);
  tree.scrollTop = scroll;
  if (focused) tree.querySelector(".current")?.focus();
}

// Um quadradinho para cada estado gerado, claro nos lances das brancas.
function drawMap() {
  const dots = [];
  for (const move of data.lances) {
    const states = depth === 1 ? [move] : [move, ...move.respostas];
    for (const state of states) {
      const dot = document.createElement("i");
      if (state === move) dot.classList.add("white-move");
      if (move === openMove) dot.classList.add("branch");
      if (state === current) dot.classList.add("current");
      dot.title = nameOf(state);
      dot.addEventListener("click", () => {
        openMove = move;
        show(state);
        document.querySelector("#tree .current").scrollIntoView({block:"nearest"});
      });
      dots.push(dot);
    }
  }
  document.querySelector("#map").replaceChildren(...dots);
}

function setDepth(value) {
  depth = value;
  openMove = null;
  for (const button of document.querySelectorAll("[data-depth]")) {
    button.setAttribute("aria-pressed", String(Number(button.dataset.depth) === depth));
  }
  document.querySelector("#answer-legend").hidden = depth === 1;
  const search = data.buscas[depth - 1];
  document.querySelector("#summary").textContent =
    `Gerou ${search.estados} estados e escolheu ${search.lance}, com saldo previsto de ${signed(search.saldo)}.`;
  show(data);
  document.querySelector("#tree").scrollTop = 0;
}

async function start() {
  const response = await fetch("/dados");
  if (!response.ok) throw new Error("Não foi possível montar a árvore.");
  data = await response.json();
  for (const button of document.querySelectorAll("[data-depth]")) {
    button.addEventListener("click", () => setDepth(Number(button.dataset.depth)));
  }
  setDepth(1);
}
start().catch(error => { document.querySelector("#summary").textContent = error.message; });
