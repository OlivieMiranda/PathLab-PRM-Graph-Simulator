"""Editor de obstáculos sobre a figura do mapa."""

from base64 import b64encode
from collections.abc import Callable
from dataclasses import asdict

from matplotlib.figure import Figure
from streamlit.components.v2 import component

from mapa import Mapa
from visualizacao import CONTORNO, OBSTACULO, png

CHAVE_EDITOR = "mapa-interativo"

_HTML = """
<section aria-label="Edição direta no mapa">
  <div class="barra">
    <span id="instrucoes">Clique para selecionar. Arraste o obstáculo ou uma das alças.</span>
    <button type="button" id="excluir">Excluir obstáculo</button>
  </div>
  <div class="figura">
    <img draggable="false" />
    <div class="eixos" role="group" aria-label="Obstáculos do mapa"></div>
  </div>
</section>
"""

_CSS = """
.barra {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: .5rem;
  margin-bottom: .5rem;
}

#instrucoes { font-size: .86rem; line-height: 1.4; flex: 1 1 16rem; }
#excluir {
  border: 1px solid var(--st-border-color, #334761);
  border-radius: var(--st-button-radius, 8px);
  color: var(--st-text-color, #eaf2fc);
  background: transparent;
  padding: .4rem .7rem;
  font: inherit;
  font-size: .86rem;
  cursor: pointer;
}

#excluir:hover:not(:disabled) { border-color: currentColor; }
#excluir:disabled { cursor: default; opacity: .55; }
.figura { position: relative; }
.figura img { display: block; width: 100%; border-radius: var(--st-base-radius, 10px); }
.eixos { position: absolute; pointer-events: none; }
.retangulo { position: absolute; }
.corpo {
  display: block;
  width: 100%;
  height: 100%;
  border: 1px solid var(--contorno);
  margin: 0;
  padding: 0;
  background: var(--obstaculo);
  color: #d5fbf3;
  cursor: grab;
}

.corpo:hover { border-color: #d5fbf3; }
.corpo, .alca { pointer-events: auto; touch-action: none; }
.corpo:focus-visible, #excluir:focus-visible { outline: 2px solid #76e8d1; outline-offset: 2px; }
.retangulo[data-selecionado] { z-index: 1; }
.retangulo[data-selecionado] .corpo { border: 2px solid #76e8d1; }
.retangulo[data-arrastando] .corpo { cursor: grabbing; }
.numero { background: #0c1524; padding: .1rem .3rem; border-radius: .2rem; }
.retangulo:not([data-selecionado]) .numero { display: none; }
.alca {
  position: absolute;
  display: none;
  width: 20px;
  height: 20px;
}
.retangulo[data-selecionado] .alca { display: grid; place-items: center; }
.alca::after {
  content: "";
  width: 8px;
  height: 8px;
  background: #d5fbf3;
  border: 1px solid #101b2c;
  border-radius: 2px;
}
.alca[data-direcao=nw] { left: -10px; top: -10px; cursor: nwse-resize; }
.alca[data-direcao=ne] { right: -10px; top: -10px; cursor: nesw-resize; }
.alca[data-direcao=sw] { left: -10px; bottom: -10px; cursor: nesw-resize; }
.alca[data-direcao=se] { right: -10px; bottom: -10px; cursor: nwse-resize; }
"""

_JS = """
function limitar(valor, min, max) {
  return Math.min(max, Math.max(min, valor))
}

function ajustar(base, direcao, dx, dy, mapa) {
  if (direcao === "mover") {
    return {
      ...base,
      x: limitar(base.x + dx, 0, mapa.largura - base.largura),
      y: limitar(base.y + dy, 0, mapa.altura - base.altura),
    }
  }
  const minLargura = Math.min(1, base.largura)
  const minAltura = Math.min(1, base.altura)
  const direita = base.x + base.largura
  const topo = base.y + base.altura
  const x = direcao.endsWith("w") ? limitar(base.x + dx, 0, direita - minLargura) : base.x
  const y = direcao.startsWith("s") ? limitar(base.y + dy, 0, topo - minAltura) : base.y
  const novaDireita = direcao.endsWith("e") ? limitar(direita + dx, x + minLargura, mapa.largura) : direita
  const novoTopo = direcao.startsWith("n") ? limitar(topo + dy, y + minAltura, mapa.altura) : topo
  return { x, y, largura: novaDireita - x, altura: novoTopo - y }
}

export default function ({ parentElement, data, setTriggerValue }) {
  const img = parentElement.querySelector("img")
  const eixos = parentElement.querySelector(".eixos")
  const excluir = parentElement.querySelector("#excluir")
  const foco = parentElement.activeElement?.dataset.indice
  let selecionado = data.selecionado
  let gesto = null
  let aguardando = false

  img.src = data.imagem
  img.alt = data.alt
  Object.assign(eixos.style, {
    left: data.area.esquerda + "%",
    top: data.area.topo + "%",
    width: data.area.largura + "%",
    height: data.area.altura + "%",
  })
  eixos.style.setProperty("--obstaculo", data.cores.obstaculo)
  eixos.style.setProperty("--contorno", data.cores.contorno)

  const caixas = data.obstaculos.map((obstaculo, indice) => {
    const elemento = document.createElement("div")
    elemento.className = "retangulo"
    elemento.dataset.indice = indice

    const corpo = document.createElement("button")
    corpo.type = "button"
    corpo.className = "corpo"
    corpo.dataset.indice = indice
    corpo.setAttribute("aria-label", "Obstáculo " + (indice + 1))
    corpo.setAttribute("aria-describedby", "instrucoes")
    corpo.onclick = (evento) => {
      if (evento.detail === 0 && indice !== selecionado && !aguardando) {
        selecionar(indice)
        enviar("selecionar", indice)
      }
    }

    const numero = document.createElement("span")
    numero.className = "numero"
    numero.textContent = indice + 1
    numero.setAttribute("aria-hidden", "true")
    corpo.append(numero)
    elemento.append(corpo)
    for (const direcao of ["nw", "ne", "sw", "se"]) {
      const alca = document.createElement("span")
      alca.className = "alca"
      alca.dataset.direcao = direcao
      alca.setAttribute("aria-hidden", "true")
      elemento.append(alca)
    }
    pintar(elemento, obstaculo)
    return elemento
  })

  eixos.replaceChildren(...caixas)
  eixos.setAttribute("aria-busy", "false")
  selecionar(selecionado)
  if (foco != null) caixas[selecionado]?.querySelector("button").focus({ preventScroll: true })

  function selecionar(indice) {
    selecionado = indice
    caixas.forEach((caixa, i) => {
      const ativa = i === indice
      caixa.toggleAttribute("data-selecionado", ativa)
      caixa.querySelector("button").setAttribute("aria-pressed", String(ativa))
    })
    excluir.disabled = indice == null || aguardando
    excluir.textContent = indice == null ? "Excluir obstáculo" : "Excluir obstáculo " + (indice + 1)
  }

  function pintar(elemento, retangulo) {
    Object.assign(elemento.style, {
      left: 100 * retangulo.x / data.largura + "%",
      bottom: 100 * retangulo.y / data.altura + "%",
      width: 100 * retangulo.largura / data.largura + "%",
      height: 100 * retangulo.altura / data.altura + "%",
    })
  }

  function enviar(acao, indice, retangulo) {
    aguardando = true
    excluir.disabled = true
    eixos.setAttribute("aria-busy", "true")
    setTriggerValue("acao", { acao, indice, revisao: data.revisao, retangulo })
  }

  excluir.onclick = () => enviar("excluir", selecionado)

  eixos.onpointerdown = (evento) => {
    if (aguardando || gesto || evento.button !== 0) return
    const caixa = evento.target.closest(".retangulo")
    if (!caixa) return
    const indice = Number(caixa.dataset.indice)
    gesto = {
      indice,
      ponteiro: evento.pointerId,
      direcao: evento.target.dataset.direcao ?? "mover",
      x: evento.clientX,
      y: evento.clientY,
      selecaoAnterior: selecionado,
      proposta: null,
    }
    selecionar(indice)
    caixa.querySelector("button").focus({ preventScroll: true })
    evento.preventDefault()
    eixos.setPointerCapture(evento.pointerId)
  }

  eixos.onpointermove = (evento) => {
    if (gesto?.ponteiro !== evento.pointerId) return
    const dx = evento.clientX - gesto.x
    const dy = evento.clientY - gesto.y
    if (!gesto.proposta && Math.hypot(dx, dy) < 3) return
    const area = eixos.getBoundingClientRect()
    gesto.proposta = ajustar(data.obstaculos[gesto.indice], gesto.direcao,
                            dx * data.largura / area.width, -dy * data.altura / area.height, data)
    caixas[gesto.indice].setAttribute("data-arrastando", "")
    pintar(caixas[gesto.indice], gesto.proposta)
  }

  eixos.onpointerup = (evento) => {
    if (gesto?.ponteiro !== evento.pointerId) return
    const { indice, selecaoAnterior, proposta } = gesto
    gesto = null
    caixas[indice].removeAttribute("data-arrastando")
    if (proposta) {
      enviar("editar", indice, proposta)
    } else if (indice !== selecaoAnterior) {
      enviar("selecionar", indice)
    }
  }

  function cancelar(evento) {
    if (gesto?.ponteiro !== evento.pointerId) return
    const { indice, selecaoAnterior } = gesto
    gesto = null
    caixas[indice].removeAttribute("data-arrastando")
    pintar(caixas[indice], data.obstaculos[indice])
    selecionar(selecaoAnterior)
  }
  eixos.onpointercancel = cancelar
  eixos.onlostpointercapture = cancelar
}
"""

_EDITOR = component("pathlab_editor_mapa", html=_HTML, css=_CSS, js=_JS)


def exibir_editor_mapa(
    figura: Figure, mapa: Mapa, selecionado: int | None, revisao: int, alt: str, on_acao_change: Callable[[], None],
) -> None:
    imagem = b64encode(png(figura, dpi=140)).decode("ascii")
    # O PNG resolve o layout dos eixos. As mesmas proporções alinham a camada de edição.
    caixa = figura.axes[0].get_position()
    _EDITOR(
        key=CHAVE_EDITOR, width=620, on_acao_change=on_acao_change,
        data={
            "imagem": f"data:image/png;base64,{imagem}", "alt": alt,
            "largura": mapa.largura, "altura": mapa.altura, "selecionado": selecionado, "revisao": revisao,
            "obstaculos": [asdict(obstaculo) for obstaculo in mapa.obstaculos],
            "area": {
                "esquerda": 100 * caixa.x0, "topo": 100 * (1 - caixa.y1),
                "largura": 100 * caixa.width, "altura": 100 * caixa.height,
            },
            "cores": {"obstaculo": OBSTACULO, "contorno": CONTORNO},
        },
    )
