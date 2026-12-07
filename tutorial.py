"""Tour guiado do PathLab e navegação entre as etapas."""

from dataclasses import asdict, dataclass

import streamlit as st
from streamlit.components.v2 import component

SIMULADOR = "Simulador"
COMPARACAO = "Comparação"
EXPERIMENTOS = "Experimentos"


@dataclass(frozen=True)
class Etapa:
    titulo: str
    texto: str
    alvos: tuple[str, ...]
    pagina: str = SIMULADOR


ETAPAS = (
    Etapa("Configure a simulação",
          "Neste painel você define a seed, a quantidade de obstáculos, a origem S, o objetivo G, "
          "o número de amostras N e a quantidade de vizinhos k.",
          (".st-key-parametros-painel summary",)),
    Etapa("Gere o mapa",
          "Gerar mapa usa a seed para sortear os obstáculos e verificar se existe passagem entre S e G. "
          "Ao gerar outro mapa, as edições manuais dos obstáculos são substituídas.",
          (".st-key-gerar-mapa button",)),
    Etapa("Construa o PRM",
          "Construir PRM sorteia N pontos em regiões livres e tenta ligar cada ponto aos k vizinhos "
          "mais próximos. O grafo guarda apenas as ligações livres de obstáculos.",
          (".st-key-construir-prm button",)),
    Etapa("Execute a simulação completa",
          "Este botão prepara o mapa e o grafo e executa BFS, DFS e Dijkstra. Se já houver um mapa, "
          "a simulação usa os obstáculos atuais.",
          (".st-key-simulacao-completa button",)),
    Etapa("Explore as camadas do mapa",
          "Com o mapa aberto, use Camadas para mostrar ou ocultar obstáculos, vértices, arestas, "
          "vértices visitados e caminhos.",
          (".st-key-camadas button", ".st-key-mapa-principal h3")),
    Etapa("Edite um obstáculo",
          "Selecione um retângulo diretamente no mapa. Arraste o corpo para mover, use as alças para "
          "redimensionar ou clique em Excluir obstáculo. Use o painel para informar valores exatos.",
          (".st-key-mapa-interativo", ".st-key-editor-obstaculos h3", ".st-key-mapa-principal h3")),
    Etapa("Exporte o mapa e os caminhos",
          "No menu Exportar, escolha o mapa, o PRM ou um caminho encontrado e baixe a imagem em PNG.",
          (".st-key-exportar button", ".st-key-mapa-principal h3")),
    Etapa("Compare os algoritmos",
          "Com o PRM construído, Comparar algoritmos executa BFS, DFS e Dijkstra no mesmo grafo e "
          "abre a tela de comparação.",
          (".st-key-comparar-algoritmos button",)),
    Etapa("Interprete a comparação",
          "Compare quantos vértices cada busca visitou e quanto cada rota percorreu. A BFS minimiza "
          "o número de arestas. Dijkstra minimiza a distância total. A DFS explora um ramo por vez.",
          (".st-key-metricas-buscas", ".st-key-comparacao-titulo"), COMPARACAO),
    Etapa("Rode experimentos",
          "Com um mapa válido, execute os experimentos para comparar 50, 100, 200 e 500 amostras. "
          "Os resultados podem ser baixados em CSV e a configuração do mapa em JSON.",
          (".st-key-executar-experimentos button", ".st-key-experimentos-titulo"), EXPERIMENTOS),
)


_DIALOGO = """
<dialog aria-labelledby="titulo" aria-describedby="descricao">
  <div class="destaque" aria-hidden="true"></div>
  <div class="cartao">
    <header>
      <span id="progresso" role="status"></span>
      <button id="pular" type="button">Pular tutorial</button>
    </header>
    <h2 id="titulo" tabindex="-1"></h2>
    <p id="descricao"></p>
    <footer>
      <button id="voltar" type="button">Voltar</button>
      <button id="avancar" type="button"></button>
    </footer>
  </div>
</dialog>
"""

_ESTILOS = """
dialog {
  --accent: var(--st-primary-color, #107987);
  --text: var(--st-text-color, #eaf2fc);
  --border: var(--st-border-color, #334761);
  position: fixed;
  z-index: 1;
  inset: auto;
  margin: 0;
  padding: 0;
  border: 0;
  overflow: visible;
  width: min(23rem, calc(100vw - 24px));
  max-width: none;
  max-height: none;
  color: var(--text);
  background: transparent;
  font: inherit;
}

dialog::backdrop { background: rgb(0 0 0 / 68%); }
dialog[data-alvo]::backdrop { background: transparent; }
dialog:not([data-alvo]) .destaque { display: none; }

.destaque {
  position: fixed;
  box-sizing: border-box;
  border: 2px solid color-mix(in srgb, var(--accent), white 45%);
  border-radius: var(--st-base-radius, 10px);
  box-shadow: 0 0 0 200vmax rgb(0 0 0 / 68%);
  pointer-events: none;
}

.cartao {
  position: relative;
  box-sizing: border-box;
  max-height: calc(100dvh - 24px);
  overflow: auto;
  padding: 1rem;
  border: 1px solid var(--border);
  border-radius: var(--st-base-radius, 10px);
  background: var(--st-secondary-background-color, #142136);
  box-shadow: 0 10px 35px rgb(0 0 0 / 35%);
}

header, footer { display: flex; align-items: center; justify-content: space-between; gap: 0.5rem; }
header { margin-bottom: 0.45rem; }
#progresso { font-size: 0.87rem; font-weight: 650; }
h2 { margin: 0 0 0.4rem; font-size: 1.25rem; line-height: 1.25; }
p { margin: 0 0 1rem; font-size: 0.95rem; line-height: 1.5; }
button {
  min-height: 2.3rem;
  padding: 0.35rem 0.8rem;
  color: inherit;
  font: inherit;
  font-size: 0.9rem;
  border: 1px solid var(--border);
  border-radius: var(--st-button-radius, 8px);
  background: transparent;
  cursor: pointer;
}
button:focus-visible, h2:focus-visible { outline: 2px solid currentColor; outline-offset: 2px; }
button:hover:not(:disabled) { border-color: currentColor; }
button:disabled { opacity: 0.5; cursor: default; }
#pular { border-color: transparent; }
#avancar { background: var(--accent); color: white; border-color: var(--accent); }
"""

_SCRIPT = """
const limpezas = new WeakMap()
const margem = 12
const espaco = 16

function limitar(valor, min, max) {
  return Math.max(min, Math.min(valor, max))
}

function retanguloVisivel(elemento) {
  if (!elemento) return null
  const area = elemento.getBoundingClientRect()
  const esquerda = Math.max(area.left - 5, 3)
  const topo = Math.max(area.top - 5, 3)
  const direita = Math.min(area.right + 5, window.innerWidth - 3)
  const base = Math.min(area.bottom + 5, window.innerHeight - 3)
  if (direita <= esquerda || base <= topo) return null
  return { esquerda, topo, direita, base }
}

function posicionar(dialogo, destaque, alvo) {
  const { innerWidth: larguraTela, innerHeight: alturaTela } = window
  const largura = dialogo.offsetWidth
  const altura = dialogo.offsetHeight
  const area = retanguloVisivel(alvo)
  dialogo.toggleAttribute("data-alvo", Boolean(area))

  let esquerda = (larguraTela - largura) / 2
  let topo = (alturaTela - altura) / 2
  if (area) {
    destaque.style.left = area.esquerda + "px"
    destaque.style.top = area.topo + "px"
    destaque.style.width = (area.direita - area.esquerda) + "px"
    destaque.style.height = (area.base - area.topo) + "px"

    esquerda = (area.esquerda + area.direita - largura) / 2
    topo = area.base + espaco
    if (topo + altura > alturaTela - margem) {
      topo = area.topo - altura - espaco
      if (topo < margem && area.direita + espaco + largura <= larguraTela - margem) {
        esquerda = area.direita + espaco
        topo = area.topo
      } else if (topo < margem && area.esquerda >= largura + espaco + margem) {
        esquerda = area.esquerda - largura - espaco
        topo = area.topo
      } else if (topo < margem) {
        topo = alturaTela - altura - margem
      }
    }
  }
  dialogo.style.left = limitar(esquerda, margem, larguraTela - largura - margem) + "px"
  dialogo.style.top = limitar(topo, margem, alturaTela - altura - margem) + "px"
}

function encontrarAlvo(seletores) {
  for (const seletor of seletores) {
    const elemento = document.querySelector(seletor)
    if (!elemento) continue
    const painel = elemento.closest("details:not([open])")
    const cabecalho = painel?.querySelector(":scope > summary")
    if (cabecalho && !cabecalho.contains(elemento)) {
      cabecalho.click()
    }
    if (elemento.getBoundingClientRect().height > 0) return elemento
  }
  return null
}

export default function ({ parentElement, data, setTriggerValue }) {
  limpezas.get(parentElement)?.()
  const dialogo = parentElement.querySelector("dialog")
  const destaque = dialogo.querySelector(".destaque")
  const titulo = dialogo.querySelector("#titulo")
  const descricao = dialogo.querySelector("#descricao")
  const pular = dialogo.querySelector("#pular")
  const voltar = dialogo.querySelector("#voltar")
  const avancar = dialogo.querySelector("#avancar")

  titulo.textContent = data.titulo
  descricao.textContent = data.texto
  dialogo.querySelector("#progresso").textContent = "Etapa " + (data.indice + 1) + " de " + data.total
  avancar.textContent = data.indice === data.total - 1 ? "Concluir" : "Próximo"
  avancar.disabled = false
  pular.disabled = false
  voltar.disabled = data.indice === 0

  function enviar(acao) {
    if (avancar.disabled) return
    avancar.disabled = pular.disabled = voltar.disabled = true
    setTriggerValue("acao", { acao, indice: data.indice })
  }
  pular.onclick = () => enviar("sair")
  voltar.onclick = () => enviar("voltar")
  avancar.onclick = () => enviar("avancar")
  dialogo.oncancel = (evento) => {
    evento.preventDefault()
    enviar("sair")
  }

  if (!dialogo.open) dialogo.showModal()
  titulo.focus({ preventScroll: true })

  const inicio = performance.now()
  let alvo = null
  let quadro
  function atualizar() {
    const proximo = encontrarAlvo(data.alvos)
    if (proximo && proximo !== alvo) {
      const area = proximo.getBoundingClientRect()
      if (area.top < margem || area.bottom > window.innerHeight - margem) {
        proximo.scrollIntoView({ block: "center", behavior: "instant" })
      }
    }
    alvo = proximo
    reposicionar()
    // A página e o painel recolhível podem terminar de renderizar depois do componente.
    if (performance.now() - inicio < 550) quadro = requestAnimationFrame(atualizar)
  }
  function reposicionar() {
    posicionar(dialogo, destaque, alvo)
  }
  atualizar()
  window.addEventListener("resize", reposicionar)
  window.addEventListener("scroll", reposicionar, true)

  function limpar() {
    cancelAnimationFrame(quadro)
    window.removeEventListener("resize", reposicionar)
    window.removeEventListener("scroll", reposicionar, true)
  }
  limpezas.set(parentElement, limpar)
  return () => {
    limpar()
    dialogo.close()
    requestAnimationFrame(() => {
      document.querySelector(".st-key-abrir-tutorial button")?.focus({ preventScroll: true })
    })
  }
}
"""

_TOUR = component("pathlab_tutorial", html=_DIALOGO, css=_ESTILOS, js=_SCRIPT)
_CHAVE_COMPONENTE = "tutorial-dialogo"


def iniciar_tutorial() -> None:
    estado = st.session_state
    estado["tutorial-pagina-anterior"] = estado.get("navegacao", SIMULADOR)
    estado["tutorial-etapa"] = 0
    estado.navegacao = ETAPAS[0].pagina


def _mudar_etapa() -> None:
    estado = st.session_state
    atual = estado.get("tutorial-etapa")
    evento = estado[_CHAVE_COMPONENTE].get("acao")
    if atual is None or not isinstance(evento, dict) or evento.get("indice") != atual:
        return

    acao = evento.get("acao")
    if acao == "sair" or (acao == "avancar" and atual == len(ETAPAS) - 1):
        estado.navegacao = estado.pop("tutorial-pagina-anterior", SIMULADOR)
        del estado["tutorial-etapa"]
    elif acao in ("voltar", "avancar"):
        indice = max(0, atual - 1) if acao == "voltar" else atual + 1
        estado["tutorial-etapa"] = indice
        estado.navegacao = ETAPAS[indice].pagina


def exibir_tutorial() -> None:
    indice = st.session_state.get("tutorial-etapa")
    if indice is not None:
        _TOUR(key=_CHAVE_COMPONENTE, data={**asdict(ETAPAS[indice]), "indice": indice, "total": len(ETAPAS)},
              on_acao_change=_mudar_etapa)
