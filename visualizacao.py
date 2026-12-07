"""Figuras Matplotlib para o painel e para exportação em PNG."""

from collections.abc import Sequence
from dataclasses import dataclass
from io import BytesIO
from typing import Literal

from matplotlib.axes import Axes
from matplotlib.collections import LineCollection
from matplotlib.figure import Figure
from matplotlib.layout_engine import ConstrainedLayoutEngine
from matplotlib.lines import Line2D
from matplotlib.patches import Patch, Rectangle
from matplotlib.ticker import MultipleLocator

from buscas import ResultadoBusca
from grafo import Grafo
from mapa import Mapa

FUNDO = "#101b2c"
AREA_LIVRE = "#0c1524"
GRADE = "#24344b"
TEXTO = "#b9c9dc"
OBSTACULO = "#34445b"
CONTORNO = "#60728b"
VERTICE = "#7daaf0"
ARESTA = "#7096cb"
INICIO = "#53dfa4"
OBJETIVO = "#fb7385"
BFS = "#4de4fa"
DFS = "#ffae66"
DIJKSTRA = "#d5a6ff"
VISITADOS = "#f8d567"


@dataclass(frozen=True)
class Camadas:
    obstaculos: bool = True
    vertices: bool = True
    arestas: bool = True
    identificadores: bool = False
    visitados: bool = False
    bfs: bool = True
    dfs: bool = True
    marcadores: bool = True
    dijkstra: bool = True


def _estilizar_eixo(ax: Axes) -> None:
    ax.set_facecolor(AREA_LIVRE)
    ax.set_axisbelow(True)
    ax.grid(color=GRADE, linewidth=0.6, alpha=0.85)
    ax.tick_params(colors=TEXTO, labelsize=9, length=3, color=CONTORNO)
    ax.xaxis.label.set_color(TEXTO)
    ax.yaxis.label.set_color(TEXTO)
    for borda in ax.spines.values():
        borda.set_color(GRADE)


def _desenhar_mapa(
    ax: Axes,
    mapa: Mapa,
    grafo: Grafo | None,
    busca_bfs: ResultadoBusca | None,
    busca_dfs: ResultadoBusca | None,
    busca_dijkstra: ResultadoBusca | None,
    camadas: Camadas,
    obstaculos_interativos: bool = False,
) -> None:
    _estilizar_eixo(ax)
    ax.set(
        xlim=(0, mapa.largura), ylim=(0, mapa.altura), aspect="equal",
        xlabel="X (unidades)", ylabel="Y (unidades)",
    )
    ax.xaxis.set_major_locator(MultipleLocator(mapa.largura / 10))
    ax.yaxis.set_major_locator(MultipleLocator(mapa.altura / 10))
    legenda = []
    if camadas.obstaculos and mapa.obstaculos:
        if not obstaculos_interativos:
            for obst in mapa.obstaculos:
                ax.add_patch(Rectangle(
                    (obst.x, obst.y), obst.largura, obst.altura,
                    facecolor=OBSTACULO, edgecolor=CONTORNO, linewidth=0.85, zorder=2,
                ))
        legenda.append(Patch(facecolor=OBSTACULO, edgecolor=CONTORNO, label="Obstáculos"))

    if grafo:
        if camadas.arestas and grafo.total_arestas():
            segmentos = [(grafo.coordenadas(a), grafo.coordenadas(b)) for a, b, _ in grafo.arestas()]
            ax.add_collection(LineCollection(segmentos, colors=ARESTA, alpha=0.4, linewidths=0.7, zorder=3))
            legenda.append(Line2D([], [], color=ARESTA, linewidth=1, label="Arestas"))
        if camadas.vertices and grafo.total_vertices() > 2:
            x, y = zip(*(grafo.coordenadas(v) for v in grafo.vertices()[2:]))
            ax.scatter(x, y, color=VERTICE, s=12, alpha=0.9, linewidths=0, zorder=4)
            legenda.append(Line2D([], [], color=VERTICE, marker="o", markersize=4, linestyle="", label="Vértices"))

        if camadas.visitados:
            visitados = set()
            for resultado in (busca_bfs, busca_dfs, busca_dijkstra):
                if resultado:
                    visitados.update(resultado.ordem_visita)
            if visitados:
                x, y = zip(*(grafo.coordenadas(v) for v in sorted(visitados)))
                ax.scatter(x, y, s=37, facecolors="none", edgecolors=VISITADOS, linewidths=1, zorder=5)
                legenda.append(Line2D([], [], color=VISITADOS, marker="o", markerfacecolor="none", markersize=5,
                                      linestyle="", label="Visitados"))

        caminhos: tuple[tuple[str, ResultadoBusca | None, bool, str, Literal["-", "--", ":"], int], ...] = (
            ("BFS", busca_bfs, camadas.bfs, BFS, "-", 6),
            ("DFS", busca_dfs, camadas.dfs, DFS, "--", 7),
            ("Dijkstra", busca_dijkstra, camadas.dijkstra, DIJKSTRA, ":", 8),
        )
        for nome, resultado, visivel, cor, estilo, nivel in caminhos:
            if visivel and resultado and resultado.sucesso:
                x, y = zip(*(grafo.coordenadas(v) for v in resultado.caminho))
                ax.plot(x, y, color=cor, linewidth=2.4 if nome == "BFS" else 2,
                        linestyle=estilo, zorder=nivel)
                legenda.append(Line2D([], [], color=cor, linestyle=estilo, linewidth=2, label=nome))

        if camadas.identificadores:
            for v in grafo.vertices():
                ax.annotate(str(v), grafo.coordenadas(v), xytext=(3, -8), textcoords="offset points",
                            color=TEXTO, fontsize=6, clip_on=True, zorder=9)

    if camadas.marcadores:
        for rotulo, ponto, cor, nome in (
            ("S", mapa.inicio, INICIO, "Início"), ("G", mapa.objetivo, OBJETIVO, "Objetivo"),
        ):
            ax.scatter(*ponto, s=90, color=cor, edgecolors=AREA_LIVRE, linewidths=1.4,
                       zorder=10, clip_on=False)
            esquerda = ponto[0] >= mapa.largura * 0.85
            deslocamento_x = -8 if esquerda else 8
            deslocamento_y = -8 if ponto[1] >= mapa.altura * 0.9 else 8
            ax.annotate(rotulo, ponto, xytext=(deslocamento_x, deslocamento_y), textcoords="offset points",
                        ha="right" if esquerda else "left", va="center", color=cor, fontsize=9,
                        weight="bold", bbox={"fc": AREA_LIVRE, "ec": "none", "pad": 1}, zorder=11)
            legenda.append(Line2D([], [], color=cor, marker="o", markersize=5, linestyle="", label=nome))
    if legenda:
        ax.legend(handles=legenda, loc="upper center", bbox_to_anchor=(0.5, -0.13),
                  ncols=min(4, len(legenda)), frameon=False, labelcolor=TEXTO,
                  fontsize=8.5, columnspacing=1.15, handlelength=1.5)


def figura_mapa(
    mapa: Mapa,
    grafo: Grafo | None = None,
    busca_bfs: ResultadoBusca | None = None,
    busca_dfs: ResultadoBusca | None = None,
    camadas: Camadas = Camadas(),
    *,
    busca_dijkstra: ResultadoBusca | None = None,
    obstaculos_interativos: bool = False,
) -> Figure:
    figura = Figure(figsize=(7, 6.75), facecolor=FUNDO, layout="constrained")
    _desenhar_mapa(figura.subplots(), mapa, grafo, busca_bfs, busca_dfs, busca_dijkstra, camadas, obstaculos_interativos)
    return figura


def figura_comparacao(
    mapa: Mapa,
    grafo: Grafo,
    bfs: ResultadoBusca,
    dfs: ResultadoBusca,
    *,
    dijkstra: ResultadoBusca | None = None,
) -> Figure:
    largura, quantidade = (11, 2) if dijkstra is None else (15, 3)
    layout = ConstrainedLayoutEngine(w_pad=0.14, h_pad=0.17, wspace=0.04)
    figura = Figure(figsize=(largura, 6.2), facecolor=FUNDO, layout=layout)
    eixos = figura.subplots(1, quantidade)
    camadas = Camadas(visitados=True)
    eixos[0].set_title("BFS · Busca em largura", color=BFS, loc="left", fontsize=12)
    eixos[1].set_title("DFS · Busca em profundidade", color=DFS, loc="left", fontsize=12)
    _desenhar_mapa(eixos[0], mapa, grafo, bfs, None, None, camadas)
    _desenhar_mapa(eixos[1], mapa, grafo, None, dfs, None, camadas)
    if dijkstra is not None:
        eixos[2].set_title("Dijkstra · Menor distância", color=DIJKSTRA, loc="left", fontsize=12)
        _desenhar_mapa(eixos[2], mapa, grafo, None, None, dijkstra, camadas)
    return figura


def grafico_buscas(titulo: str, valores: Sequence[float | None], unidade: str = "") -> Figure:
    figura = Figure(figsize=(4, 2.6), facecolor=FUNDO, layout="constrained")
    ax = figura.subplots()
    _estilizar_eixo(ax)
    ax.set_title(titulo, color=TEXTO, loc="left", fontsize=11, pad=10)
    ax.set_ylabel(unidade, fontsize=9)
    ax.xaxis.grid(False)
    estilos = (("BFS", BFS), ("DFS", DFS), ("Dijkstra", DIJKSTRA))[:len(valores)]
    colunas = ax.bar([nome for nome, _ in estilos], [0 if valor is None else valor for valor in valores],
                     color=[cor for _, cor in estilos], width=0.48)
    ax.set_ylim(0, max((valor or 0 for valor in valores), default=0) * 1.27 or 1)
    ax.bar_label(colunas, ["—" if valor is None else f"{valor:.4g}" for valor in valores],
                 color=TEXTO, fontsize=9, padding=3)
    return figura


def grafico_evolucao(
    titulo: str, amostras: Sequence[int], series: Sequence[tuple[str, Sequence[float], str]], unidade: str = ""
) -> Figure:
    figura = Figure(figsize=(5, 3), facecolor=FUNDO, layout="constrained")
    ax = figura.subplots()
    _estilizar_eixo(ax)
    ax.set_title(titulo, color=TEXTO, loc="left", fontsize=11, pad=12)
    ax.set(xlabel="Amostras (N)", ylabel=unidade, xticks=amostras)
    estilos = ("-", "--", ":", "-.")
    for indice, (nome, valores, cor) in enumerate(series):
        ax.plot(amostras, valores, color=cor, linestyle=estilos[indice % len(estilos)],
                marker="o", markersize=4, label=nome)
    if len(series) > 1:
        ax.legend(frameon=False, labelcolor=TEXTO, fontsize=8)
    return figura


def png(figura: Figure, dpi: int = 240) -> bytes:
    """Codifica uma figura independente da interface gráfica."""
    with BytesIO() as buffer:
        figura.savefig(buffer, format="png", dpi=dpi, facecolor=figura.get_facecolor())
        return buffer.getvalue()
