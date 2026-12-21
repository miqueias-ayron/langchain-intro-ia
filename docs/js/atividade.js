// O peão acompanha a leitura, e os passos marcados ficam salvos no navegador.
const casas = [...document.querySelectorAll(".casas a")];
const titulos = casas.map(casa => document.querySelector(casa.hash));
const peao = document.querySelector(".peao");
document.querySelector(".casas").append(peao);

function moverPeao() {
  let atual = 0;
  titulos.forEach((titulo, indice) => {
    if (titulo.getBoundingClientRect().top < window.innerHeight * 0.4) atual = indice;
  });
  const casa = casas[atual].parentElement;
  peao.style.transform = `translate(${casa.offsetLeft}px, ${casa.offsetTop}px)`;
  const imagem = atual === casas.length - 1 ? "imagens/dama.svg" : "imagens/peao.svg";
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
  const casa = casas.find(item => item.hash === "#" + caixa.dataset.passo);
  const chave = "xadrez-langchain-" + casa.hash;
  const mostrar = () => casa.classList.toggle("feito", caixa.checked);
  caixa.checked = localStorage.getItem(chave) === "sim";
  mostrar();
  caixa.addEventListener("change", () => {
    localStorage.setItem(chave, caixa.checked ? "sim" : "nao");
    mostrar();
  });
});
