// Realce de código, botões de copiar, progresso salvo e o peão que acompanha a leitura.
const casas = [...document.querySelectorAll(".casas a")];
const secoes = casas.map(casa => document.querySelector(casa.hash));
const peao = document.querySelector(".peao");

if (window.hljs) {
  document.querySelectorAll("code.language-python").forEach(bloco => hljs.highlightElement(bloco));
}

document.querySelectorAll(".caixa button").forEach(botao => {
  botao.addEventListener("click", async () => {
    const codigo = botao.closest(".caixa").querySelector("code").textContent;
    try {
      await navigator.clipboard.writeText(codigo);
      botao.textContent = "Copiado";
    } catch {
      botao.textContent = "Selecione e copie";
    }
    setTimeout(() => { botao.textContent = "Copiar"; }, 1800);
  });
});

function moverPeao() {
  let atual = 0;
  secoes.forEach((secao, indice) => {
    if (secao.getBoundingClientRect().top < window.innerHeight * 0.4) atual = indice;
  });
  const casa = casas[atual].parentElement;
  const lista = casa.parentElement;
  peao.style.transform = `translate(${lista.offsetLeft + casa.offsetLeft}px, ${lista.offsetTop + casa.offsetTop}px)`;
  const chegou = atual === casas.length - 1;
  const imagem = chegou ? "imagens/dama.svg" : "imagens/peao.svg";
  if (peao.getAttribute("src") !== imagem) peao.src = imagem;
  casas.forEach((item, indice) => {
    if (indice === atual) item.setAttribute("aria-current", "step");
    else item.removeAttribute("aria-current");
  });
}
window.addEventListener("scroll", moverPeao, {passive: true});
window.addEventListener("resize", moverPeao);
moverPeao();

document.querySelectorAll(".concluir input").forEach(caixa => {
  const casa = casas.find(item => item.hash === "#" + caixa.closest("section").id);
  const chave = "xadrez-langchain-" + casa.hash;
  const mostrar = () => casa.classList.toggle("feito", caixa.checked);
  caixa.checked = localStorage.getItem(chave) === "sim";
  mostrar();
  caixa.addEventListener("change", () => {
    localStorage.setItem(chave, caixa.checked ? "sim" : "nao");
    mostrar();
  });
});
