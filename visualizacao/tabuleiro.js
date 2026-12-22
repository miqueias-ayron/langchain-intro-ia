"use strict";

// Peças de Colin M. L. Burnett, distribuídas com python-chess.
const pieces = {
  K:["white-king","rei branco"], Q:["white-queen","dama branca"], B:["white-bishop","bispo branco"],
  N:["white-knight","cavalo branco"], R:["white-rook","torre branca"], P:["white-pawn","peão branco"],
  q:["black-queen","dama preta"], n:["black-knight","cavalo preto"],
  k:["black-king","rei preto"], b:["black-bishop","bispo preto"], r:["black-rook","torre preta"], p:["black-pawn","peão preto"]
};
let fen = null;

function drawBoard() {
  const board = document.querySelector("#board");
  const description = [];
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
