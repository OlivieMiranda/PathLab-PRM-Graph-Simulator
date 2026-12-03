"""Interface Streamlit do PathLab e gerenciamento das simulações da sessão."""

from dataclasses import dataclass
from pathlib import Path
from time import perf_counter

import pandas as pd
import streamlit as st

import config
from buscas import bfs, dfs
from experimentos import configuracoes_json, executar_experimentos
from mapa import MapaInvalido, Ponto, gerar_mapa
from prm import ID_INICIO, ID_OBJETIVO, amostrar_pontos, construir_prm
from visualizacao import (
    BFS, DFS, INICIO, VERTICE, Camadas, figura_comparacao, figura_mapa,
    grafico_buscas, grafico_evolucao, png,
)

SIMULADOR = "Simulador"
COMPARACAO = "Comparação BFS × DFS"
EXPERIMENTOS = "Experimentos"
SOBRE = "Sobre o projeto"

CONTROLES_PADRAO = {
    "seed": config.SEED_PADRAO,
    "quantidade": config.OBSTACULOS_PADRAO,
    "n": config.AMOSTRAS_PADRAO,
    "k": config.VIZINHOS_PADRAO,
    "inicio_x": float(config.INICIO_PADRAO[0]),
    "inicio_y": float(config.INICIO_PADRAO[1]),
    "objetivo_x": float(config.OBJETIVO_PADRAO[0]),
    "objetivo_y": float(config.OBJETIVO_PADRAO[1]),
}


@dataclass(frozen=True)
class Parametros:
    seed: int
    quantidade: int
    n: int
    k: int
    inicio: Ponto
    objetivo: Ponto

    @property
    def parametros_mapa(self) -> tuple[int, int, Ponto, Ponto]:
        return self.seed, self.quantidade, self.inicio, self.objetivo


def limpar_prm() -> None:
    st.session_state.update(grafo=None, tempo_prm=None, bfs=None, dfs=None, erro_prm=None)


def limpar_mapa() -> None:
    st.session_state.update(mapa=None, erro_mapa=None, bloqueio_mapa=False, experimentos=None)
    limpar_prm()


def sincronizar_parametros() -> Parametros:
    estado = st.session_state
    parametros = Parametros(
        estado.seed, estado.quantidade, estado.n, estado.k,
        (estado.inicio_x, estado.inicio_y), (estado.objetivo_x, estado.objetivo_y),
    )
    anteriores = estado.get("parametros")
    if anteriores is None or anteriores.parametros_mapa != parametros.parametros_mapa:
        limpar_mapa()
    else:
        if (anteriores.n, anteriores.k) != (parametros.n, parametros.k):
            limpar_prm()
        if anteriores.k != parametros.k:
            estado.experimentos = None
    estado.parametros = parametros
    return parametros


def gerar_mapa_atual() -> None:
    parametros = sincronizar_parametros()
    limpar_mapa()
    try:
        st.session_state.mapa = gerar_mapa(*parametros.parametros_mapa)
    except MapaInvalido as erro:
        st.session_state.erro_mapa = str(erro)
        st.session_state.bloqueio_mapa = True
    except ValueError as erro:
        st.session_state.erro_mapa = str(erro)


def construir_prm_atual() -> None:
    parametros = sincronizar_parametros()
    limpar_prm()
    mapa = st.session_state.mapa
    if mapa is None:
        return
    try:
        amostras = amostrar_pontos(mapa, parametros.n, parametros.seed)
        inicio = perf_counter()
        st.session_state.grafo = construir_prm(mapa, amostras, parametros.k)
        st.session_state.tempo_prm = perf_counter() - inicio
    except ValueError as erro:
        st.session_state.erro_prm = str(erro)


def executar_buscas(*nomes: str, navegar: bool = False) -> None:
    sincronizar_parametros()
    grafo = st.session_state.grafo
    if grafo is None:
        return
    algoritmos = {"bfs": bfs, "dfs": dfs}
    for nome in nomes:
        st.session_state[nome] = algoritmos[nome](grafo, ID_INICIO, ID_OBJETIVO)
    if navegar:
        st.session_state.navegacao = COMPARACAO


def simulacao_completa() -> None:
    gerar_mapa_atual()
    construir_prm_atual()
    executar_buscas("bfs", "dfs")
    st.session_state.navegacao = SIMULADOR


def restaurar_padroes() -> None:
    st.session_state.update(CONTROLES_PADRAO)
    limpar_mapa()
    st.session_state.navegacao = SIMULADOR


def barra_lateral() -> Parametros:
    with st.sidebar:
        st.html('<div class="sidebar-title"><span class="sidebar-mark" aria-hidden="true">⌘</span>'
                '<div><strong>PathLab</strong><span>Ambiente de simulação</span></div></div>')
        st.markdown("### Parâmetros")
        with st.container(key="entradas"):
            esquerda, direita = st.columns(2, gap="small")
            esquerda.number_input("Seed", min_value=0, max_value=2**32 - 1, step=1, key="seed",
                                  help="101 é provisória até a definição da seed oficial.")
            direita.number_input("Obstáculos", min_value=0, max_value=40, step=1, key="quantidade")
            esquerda, direita = st.columns(2, gap="small")
            esquerda.number_input("Amostras N", min_value=0, max_value=1000, step=10, key="n")
            direita.number_input("Vizinhos k", min_value=1, max_value=50, step=1, key="k")
            st.html('<div class="coord-label"><b class="coord-s">S</b> Posição inicial</div>')
            x, y = st.columns(2, gap="small")
            x.number_input("S · X", 0.0, float(config.LARGURA), step=1.0, key="inicio_x")
            y.number_input("S · Y", 0.0, float(config.ALTURA), step=1.0, key="inicio_y")
            st.html('<div class="coord-label"><b class="coord-g">G</b> Posição objetivo</div>')
            x, y = st.columns(2, gap="small")
            x.number_input("G · X", 0.0, float(config.LARGURA), step=1.0, key="objetivo_x")
            y.number_input("G · Y", 0.0, float(config.ALTURA), step=1.0, key="objetivo_y")

        parametros = sincronizar_parametros()
        estado = st.session_state
        st.markdown("### Execução")
        st.button("Executar simulação completa", icon=":material/play_arrow:", type="primary",
                  width="stretch", on_click=simulacao_completa)
        col1, col2 = st.columns(2, gap="small")
        col1.button("Gerar mapa", width="stretch", on_click=gerar_mapa_atual)
        col2.button("Construir PRM", width="stretch", disabled=estado.mapa is None,
                    on_click=construir_prm_atual)
        col1, col2 = st.columns(2, gap="small")
        col1.button("Executar BFS", width="stretch", disabled=estado.grafo is None,
                    on_click=executar_buscas, args=("bfs",))
        col2.button("Executar DFS", width="stretch", disabled=estado.grafo is None,
                    on_click=executar_buscas, args=("dfs",))
        st.button("Comparar algoritmos", icon=":material/compare_arrows:", width="stretch",
                  disabled=estado.grafo is None, on_click=executar_buscas, args=("bfs", "dfs"),
                  kwargs={"navegar": True})
        st.button("Restaurar configurações padrão", icon=":material/restart_alt:", width="stretch",
                  type="tertiary", on_click=restaurar_padroes)
    return parametros


def exibir_figura(figura, largura="stretch") -> None:
    st.image(png(figura, dpi=140), width=largura)


def exibir_status(conectado: bool) -> None:
    estado = st.session_state
    with st.container(key="status"):
        st.markdown("#### Estado da simulação")
        if estado.erro_mapa:
            titulo = "Caminho físico não encontrado" if estado.bloqueio_mapa else "Parâmetros inválidos"
            st.error(f"**{titulo}**\n\n{estado.erro_mapa}")
        elif estado.mapa is None:
            st.info("Mapa não gerado. Use **Gerar mapa** para validar o ambiente.")
        else:
            st.html('<div class="status-line ok"><i></i>Mapa válido</div>')
            st.caption("Caminho físico confirmado pela grade de 1 unidade.")

        if estado.erro_prm:
            st.error(estado.erro_prm)
        elif estado.grafo is not None:
            st.html('<div class="status-line ok"><i></i>PRM construído</div>')
            if not conectado:
                st.warning("O mapa é navegável, mas o PRM não conectou S a G.")
        elif estado.mapa is not None:
            st.caption("Construa o PRM para explorar o grafo.")

        for nome, resultado in (("BFS", estado.bfs), ("DFS", estado.dfs)):
            if resultado is not None:
                classe = f"status-{nome.lower()}"
                texto = "Caminho encontrado" if resultado.sucesso else "Caminho não encontrado"
                dados = f"{resultado.arestas_caminho} arestas" if resultado.sucesso else ""
                st.html(f'<div class="search-status {classe}"><b>{nome}</b> {texto}<small>{dados}</small></div>')


def escolher_camadas() -> Camadas:
    with st.container(key="camadas"):
        st.markdown("#### Camadas do mapa")
        return Camadas(
            obstaculos=st.toggle("Obstáculos", value=True),
            vertices=st.toggle("Vértices", value=True),
            arestas=st.toggle("Arestas", value=True),
            identificadores=st.toggle("Identificadores dos vértices"),
            visitados=st.toggle("Vértices visitados"),
            bfs=st.toggle("Caminho BFS", value=True),
            dfs=st.toggle("Caminho DFS", value=True),
        )


def exportar_figuras() -> None:
    mapa, grafo = st.session_state.mapa, st.session_state.grafo
    busca_bfs, busca_dfs = st.session_state.bfs, st.session_state.dfs
    if mapa is None:
        return
    with st.container(key="exportar"):
        st.markdown("#### Exportar imagem")
        opcoes = {
            "Mapa de obstáculos": ("mapa", lambda: figura_mapa(mapa, camadas=Camadas(marcadores=False))),
        }
        if grafo is not None:
            opcoes["Roadmap PRM"] = ("prm", lambda: figura_mapa(mapa, grafo))
            if busca_bfs and busca_bfs.sucesso:
                opcoes["Caminho BFS"] = ("caminho_bfs", lambda: figura_mapa(mapa, grafo, busca_bfs))
            if busca_dfs and busca_dfs.sucesso:
                opcoes["Caminho DFS"] = ("caminho_dfs", lambda: figura_mapa(mapa, grafo, busca_dfs=busca_dfs))
            if busca_bfs and busca_dfs:
                opcoes["Comparação BFS × DFS"] = (
                    "comparacao_bfs_dfs", lambda: figura_comparacao(mapa, grafo, busca_bfs, busca_dfs),
                )
        escolha = st.selectbox("Tipo de imagem", list(opcoes))
        nome, criar_figura = opcoes[escolha]
        st.download_button("Baixar PNG", lambda: png(criar_figura()), f"pathlab_{nome}.png", "image/png",
                           icon=":material/download:", width="stretch", on_click="ignore")


def pagina_simulador(parametros: Parametros) -> None:
    estado = st.session_state
    mapa, grafo = estado.mapa, estado.grafo
    componentes = grafo.componentes_conexos() if grafo is not None else []
    conectado = any({ID_INICIO, ID_OBJETIVO} <= componente for componente in componentes)
    metricas = (
        ("Seed", str(parametros.seed)),
        ("Vértices", str(grafo.total_vertices()) if grafo is not None else "—"),
        ("Arestas", str(grafo.total_arestas()) if grafo is not None else "—"),
        ("Grau médio", f"{grafo.grau_medio():.2f}" if grafo is not None else "—"),
        ("Componentes conexos", str(len(componentes)) if grafo is not None else "—"),
        ("Construção do PRM", f"{estado.tempo_prm * 1000:.2f} ms" if estado.tempo_prm is not None else "—"),
    )
    st.html('<div class="metric-grid">' + ''.join(
        f'<div class="metric-tile"><span>{rotulo}</span><strong>{valor}</strong></div>'
        for rotulo, valor in metricas
    ) + '</div>')

    esquerda, direita = st.columns([2.35, 1], gap="medium")
    with esquerda:
        painel = st.container(key="mapa-principal")
    with direita:
        exibir_status(conectado)
        camadas = escolher_camadas() if mapa is not None else Camadas()
        exportar_figuras()
    with painel:
        st.html('<div class="map-heading"><h2>Mapa do ambiente</h2><span>100 × 100 unidades</span></div>')
        if mapa is None:
            st.html('<div class="empty-map"><strong>Aguardando geração do mapa</strong>'
                    '<span>Defina os parâmetros ou execute a simulação completa.</span></div>')
        else:
            exibir_figura(figura_mapa(mapa, grafo, estado.bfs, estado.dfs, camadas))


def pagina_comparacao() -> None:
    st.subheader("Comparação BFS × DFS")
    estado = st.session_state
    resultado_bfs, resultado_dfs = estado.bfs, estado.dfs
    if resultado_bfs is None or resultado_dfs is None:
        st.info("Construa o PRM e selecione **Comparar algoritmos** na barra lateral.")
        return

    with st.container(key="comparacao-mapas"):
        st.caption("Mesmo ambiente e mesmo grafo para as duas buscas. Os círculos amarelos indicam vértices visitados.")
        exibir_figura(figura_comparacao(estado.mapa, estado.grafo, resultado_bfs, resultado_dfs))
    st.markdown("### Métricas das buscas")
    rotulos = ["Encontrou caminho?", "Vértices visitados", "Vértices no caminho", "Arestas no caminho",
               "Distância total (unidades)", "Tempo de execução (ms)"]

    def valores(resultado):
        return ["Sim" if resultado.sucesso else "Não", str(resultado.vertices_visitados),
                str(resultado.vertices_caminho), str(resultado.arestas_caminho),
                f"{resultado.distancia:.2f}" if resultado.distancia is not None else "—",
                f"{resultado.tempo * 1000:.4f}"]

    st.table(pd.DataFrame({"Métrica": rotulos, "BFS": valores(resultado_bfs), "DFS": valores(resultado_dfs)}))
    for grupo in (
        (("Vértices visitados", "vertices_visitados", "vértices", 1),
         ("Tamanho do caminho", "arestas_caminho", "arestas", 1)),
        (("Distância total", "distancia", "unidades", 1), ("Tempo de execução", "tempo", "ms", 1000)),
    ):
        for coluna, (titulo, atributo, unidade, escala) in zip(st.columns(2), grupo):
            dados = [getattr(r, atributo) for r in (resultado_bfs, resultado_dfs)]
            with coluna:
                exibir_figura(grafico_buscas(titulo, [v * escala if v is not None else None for v in dados], unidade))

    for nome, resultado in (("BFS", resultado_bfs), ("DFS", resultado_dfs)):
        with st.expander(f"{nome} · ordem de visita e caminho"):
            st.markdown("**Ordem de visita**")
            st.write(" → ".join(map(str, resultado.ordem_visita)))
            st.markdown("**Sequência do caminho**")
            st.write(" → ".join(map(str, resultado.caminho)) if resultado.sucesso else "Nenhum caminho encontrado.")
    st.markdown("A BFS encontra um caminho com o menor número de arestas quando S e G estão conectados. "
                "A distância geométrica depende do peso de cada aresta e pode ser maior mesmo com menos arestas. "
                "A DFS segue um ramo de cada vez e pode retornar caminhos com mais arestas.")
    if resultado_bfs.sucesso and resultado_dfs.sucesso:
        st.write(f"Nesta execução, a BFS visitou {resultado_bfs.vertices_visitados} vértices e percorreu "
                 f"{resultado_bfs.arestas_caminho} arestas. A DFS visitou {resultado_dfs.vertices_visitados} "
                 f"vértices e percorreu {resultado_dfs.arestas_caminho} arestas.")
    else:
        st.write("A grade confirmou um caminho no ambiente. O roadmap desta execução deixou S e G em "
                 "componentes distintos.")


def pagina_experimentos(parametros: Parametros) -> None:
    st.subheader("Experimentos de amostragem")
    st.write("Compare N = 50, 100, 200 e 500 com o mesmo mapa, as mesmas posições, a mesma seed e o mesmo k. "
             "Cada execução usa um prefixo do mesmo conjunto de amostras.")
    mapa = st.session_state.mapa
    if mapa is None:
        st.info("Gere um mapa válido na barra lateral para iniciar os experimentos.")
        return

    st.caption(f"Seed {parametros.seed} · k = {parametros.k} · {len(mapa.obstaculos)} obstáculos")
    if st.button("Executar experimentos", type="primary", icon=":material/play_arrow:"):
        try:
            with st.spinner("Construindo os roadmaps e executando as buscas…"):
                st.session_state.experimentos = executar_experimentos(mapa, parametros.seed, parametros.k)
        except ValueError as erro:
            st.error(str(erro))
    tabela = st.session_state.experimentos
    if tabela is None:
        return

    st.markdown("### Resultados consolidados")
    rotulos = {"n": "Amostras N", "vertices": "Vértices", "arestas": "Arestas", "grau_medio": "Grau médio",
               "componentes": "Componentes conexos", "tempo_prm_ms": "Construção PRM (ms)"}
    for nome in ("bfs", "dfs"):
        sigla = nome.upper()
        rotulos.update({
            f"sucesso_{nome}": f"{sigla} encontrou caminho?", f"visitados_{nome}": f"Visitados {sigla}",
            f"vertices_caminho_{nome}": f"Vértices no caminho {sigla}",
            f"arestas_caminho_{nome}": f"Arestas no caminho {sigla}",
            f"distancia_{nome}": f"Distância {sigla} (unidades)", f"tempo_{nome}_ms": f"Tempo {sigla} (ms)",
        })
    st.dataframe(tabela.rename(columns=rotulos).round(4), hide_index=True, width="stretch")
    st.caption("O tempo de construção mede a montagem do grafo a partir das amostras já sorteadas.")
    esquerda, direita = st.columns(2)
    esquerda.download_button("Baixar resultados CSV", tabela.to_csv(index=False).encode("utf-8-sig"),
                             "pathlab_experimentos.csv", "text/csv", on_click="ignore", icon=":material/download:")
    direita.download_button("Baixar configurações JSON", configuracoes_json(
        mapa, parametros.seed, parametros.k, tabela["n"].tolist(),
    ).encode("utf-8"), "pathlab_configuracoes.json", "application/json", on_click="ignore", icon=":material/download:")

    st.markdown("### Evolução das métricas")
    graficos = (
        ("Vértices e arestas", (("Vértices", "vertices", VERTICE), ("Arestas", "arestas", BFS)), "quantidade"),
        ("Grau médio", (("Grau médio", "grau_medio", VERTICE),), "grau"),
        ("Componentes conexos", (("Componentes", "componentes", INICIO),), "componentes"),
        ("Construção do PRM", (("PRM", "tempo_prm_ms", VERTICE),), "ms"),
        ("Vértices visitados", (("BFS", "visitados_bfs", BFS), ("DFS", "visitados_dfs", DFS)), "vértices"),
        ("Tamanho dos caminhos", (("BFS", "arestas_caminho_bfs", BFS), ("DFS", "arestas_caminho_dfs", DFS)), "arestas"),
        ("Distância dos caminhos", (("BFS", "distancia_bfs", BFS), ("DFS", "distancia_dfs", DFS)), "unidades"),
        ("Tempo das buscas", (("BFS", "tempo_bfs_ms", BFS), ("DFS", "tempo_dfs_ms", DFS)), "ms"),
    )
    for i in range(0, len(graficos), 2):
        for coluna, (titulo, especificacoes, unidade) in zip(st.columns(2), graficos[i:i + 2]):
            series = [(nome, tabela[campo].astype(float).tolist(), cor) for nome, campo, cor in especificacoes]
            with coluna:
                exibir_figura(grafico_evolucao(titulo, tabela["n"].tolist(), series, unidade))


def pagina_sobre() -> None:
    st.subheader("Sobre o projeto")
    st.markdown("**Universidade Federal do Amazonas · Instituto de Ciências Exatas e Tecnologia**")
    st.write("Engenharia de Software · Algoritmos e Estruturas de Dados II")
    st.write("O PathLab demonstra como grafos ajudam a planejar caminhos entre uma posição inicial e um "
             "objetivo em um ambiente bidimensional com obstáculos.")
    coluna_prm, coluna_buscas = st.columns(2)
    with coluna_prm:
        st.markdown("### PRM e representação do grafo")
        st.write("O PRM sorteia pontos livres e tenta conectá-los aos vizinhos mais próximos. "
                 "A lista de adjacência guarda os vizinhos de cada vértice junto aos pesos das conexões. "
                 "Cada conexão pode ser percorrida nos dois sentidos e tem como peso a distância euclidiana.")
    with coluna_buscas:
        st.markdown("### Busca em largura e em profundidade")
        st.write("A BFS usa uma fila para explorar por camadas e encontrar um caminho com o menor número de arestas. "
                 "A DFS usa uma pilha para seguir cada ramo e retorna o primeiro caminho que alcançar o objetivo.")
    st.markdown("### Integrantes")
    st.caption("Arthur Djan, Jeziel Monteiro, Oliviê Miranda")


def main() -> None:
    st.set_page_config(page_title="PathLab — PRM & Graph Simulator", page_icon="🧭", layout="wide")
    st.html(Path(__file__).resolve().parent / "assets" / "estilos.css")
    if "parametros" not in st.session_state:
        st.session_state.update(CONTROLES_PADRAO)
        simulacao_completa()

    parametros = barra_lateral()
    st.html('<div class="app-heading"><p>UFAM — ICET | Engenharia de Software | AED II</p>'
            '<h1>PathLab <span>PRM &amp; Graph Simulator</span></h1></div>')
    pagina = st.segmented_control("Navegação", [SIMULADOR, COMPARACAO, EXPERIMENTOS, SOBRE],
                                  key="navegacao", selection_mode="single", required=True,
                                  label_visibility="collapsed")
    if pagina == COMPARACAO:
        pagina_comparacao()
    elif pagina == EXPERIMENTOS:
        pagina_experimentos(parametros)
    elif pagina == SOBRE:
        pagina_sobre()
    else:
        pagina_simulador(parametros)


if __name__ == "__main__":
    main()
