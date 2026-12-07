"""Interface Streamlit do PathLab e gerenciamento das simulações da sessão."""

from dataclasses import dataclass
from math import isclose
from time import perf_counter
from typing import Literal

import pandas as pd
import streamlit as st

import config
from buscas import ResultadoBusca, bfs, dfs, dijkstra
from editor_mapa import CHAVE_EDITOR, exibir_editor_mapa
from experimentos import configuracoes_json, executar_experimentos
from mapa import Mapa, MapaInvalido, Obstaculo, Ponto, gerar_mapa, validar_mapa
from prm import ID_INICIO, ID_OBJETIVO, amostrar_pontos, construir_prm
from tutorial import COMPARACAO, EXPERIMENTOS, SIMULADOR, exibir_tutorial, iniciar_tutorial
from visualizacao import (
    BFS, DFS, DIJKSTRA, INICIO, VERTICE, Camadas, figura_comparacao, figura_mapa,
    grafico_buscas, grafico_evolucao, png,
)

SOBRE = "Sobre o projeto"

ROTULOS_BUSCAS = {"bfs": "BFS", "dfs": "DFS", "dijkstra": "Dijkstra"}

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
    st.session_state.update(grafo=None, tempo_prm=None, bfs=None, dfs=None, dijkstra=None, erro_prm=None)


def limpar_mapa() -> None:
    estado = st.session_state
    estado.update(mapa=None, erro_mapa=None, bloqueio_mapa=False, experimentos=None,
                  erro_experimentos=None, experimentos_solicitados=False, erro_edicao_mapa=None,
                  revisao_mapa=estado.get("revisao_mapa", 0) + 1)
    estado["obstaculo-em-edicao"] = None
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
            estado.update(experimentos=None, erro_experimentos=None, experimentos_solicitados=False)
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
    if mapa is None or st.session_state.bloqueio_mapa:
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
    algoritmos = {"bfs": bfs, "dfs": dfs, "dijkstra": dijkstra}
    for nome in nomes:
        st.session_state[nome] = algoritmos[nome](grafo, ID_INICIO, ID_OBJETIVO)
    if navegar:
        st.session_state.navegacao = COMPARACAO


def recalcular_rotas() -> None:
    construir_prm_atual()
    executar_buscas(*ROTULOS_BUSCAS)


def simulacao_completa() -> None:
    sincronizar_parametros()
    if st.session_state.mapa is None:
        gerar_mapa_atual()
    recalcular_rotas()
    st.session_state.navegacao = SIMULADOR


def atualizar_experimentos(parametros: Parametros) -> None:
    estado = st.session_state
    estado.update(experimentos=None, erro_experimentos=None)
    if estado.mapa is None or estado.bloqueio_mapa:
        return
    try:
        estado.experimentos = executar_experimentos(estado.mapa, parametros.seed, parametros.k)
    except ValueError as erro:
        estado.erro_experimentos = str(erro)


def aplicar_mapa_editado(mapa: Mapa, parametros: Parametros) -> None:
    estado = st.session_state
    navegavel = validar_mapa(mapa)
    estado.update(
        mapa=mapa, bloqueio_mapa=not navegavel, experimentos=None, erro_experimentos=None,
        erro_edicao_mapa=None, revisao_mapa=estado.get("revisao_mapa", 0) + 1,
        erro_mapa=None if navegavel else "A grade não encontrou passagem entre S e G. Ajuste os obstáculos.",
    )
    recalcular_rotas()
    if estado.get("experimentos_solicitados"):
        atualizar_experimentos(parametros)


def editar_no_mapa() -> None:
    estado = st.session_state
    evento = estado[CHAVE_EDITOR].get("acao")
    if not isinstance(evento, dict):
        return
    parametros = sincronizar_parametros()
    mapa: Mapa | None = estado.mapa
    revisao = estado.get("revisao_mapa", 0)
    indice = evento.get("indice")
    if mapa is None or evento.get("revisao") != revisao or type(indice) is not int:
        return
    if not 0 <= indice < len(mapa.obstaculos):
        return

    acao = evento.get("acao")
    estado.erro_edicao_mapa = None
    estado["obstaculo-selecionado"] = indice
    if acao == "selecionar":
        return
    try:
        if acao == "excluir":
            editado = mapa.sem_obstaculo(indice)
            estado["obstaculo-selecionado"] = min(indice, len(editado.obstaculos) - 1)
        elif acao == "editar":
            retangulo = evento.get("retangulo")
            campos = ("x", "y", "largura", "altura")
            if not isinstance(retangulo, dict) or not all(isinstance(retangulo.get(c), (int, float)) for c in campos):
                raise ValueError("A edição precisa definir a posição e as dimensões do obstáculo.")
            editado = mapa.com_obstaculo(indice, Obstaculo(*(float(retangulo[c]) for c in campos)))
        else:
            return
    except ValueError as erro:
        estado.erro_edicao_mapa = str(erro)
        estado.revisao_mapa = revisao + 1
        return
    if editado == mapa:
        estado.revisao_mapa = revisao + 1
        return
    aplicar_mapa_editado(editado, parametros)


def restaurar_padroes() -> None:
    st.session_state.update(CONTROLES_PADRAO)
    limpar_mapa()
    st.session_state.navegacao = SIMULADOR


def painel_controles() -> Parametros:
    with st.expander("Parâmetros e execução por etapa", icon=":material/tune:", key="parametros-painel"):
        grade = st.grid(4, min_column_width=145, gap="small")
        grade.number_input("Seed", min_value=0, max_value=2**32 - 1, step=1, key="seed",
                           help="101 é provisória até a definição da seed oficial.")
        grade.number_input("Obstáculos ao gerar", min_value=0, max_value=40, step=1, key="quantidade")
        grade.number_input("Amostras N", min_value=0, max_value=1000, step=10, key="n")
        grade.number_input("Vizinhos k", min_value=1, max_value=50, step=1, key="k")
        grade.number_input("Origem S · X", 0.0, float(config.LARGURA), step=1.0, key="inicio_x")
        grade.number_input("Origem S · Y", 0.0, float(config.ALTURA), step=1.0, key="inicio_y")
        grade.number_input("Objetivo G · X", 0.0, float(config.LARGURA), step=1.0, key="objetivo_x")
        grade.number_input("Objetivo G · Y", 0.0, float(config.ALTURA), step=1.0, key="objetivo_y")
        parametros = sincronizar_parametros()
        estado = st.session_state
        with st.container(horizontal=True, gap="small"):
            st.button("Gerar mapa", key="gerar-mapa", on_click=gerar_mapa_atual,
                      help="Gera um novo mapa pela seed e substitui as edições dos obstáculos.")
            st.button("Construir PRM", key="construir-prm", disabled=estado.mapa is None or estado.bloqueio_mapa,
                      on_click=construir_prm_atual)
            for sigla, rotulo in ROTULOS_BUSCAS.items():
                st.button(f"Executar {rotulo}", key=f"executar-{sigla}", disabled=estado.grafo is None,
                          on_click=executar_buscas, args=(sigla,))
            st.button("Restaurar configurações padrão", icon=":material/restart_alt:",
                      type="tertiary", on_click=restaurar_padroes)

    with st.container(horizontal=True, gap="small"):
        st.button("Executar simulação completa", icon=":material/play_arrow:", type="primary",
                  key="simulacao-completa", disabled=estado.mapa is not None and estado.bloqueio_mapa,
                  on_click=simulacao_completa)
        st.button("Comparar algoritmos", key="comparar-algoritmos", icon=":material/compare_arrows:",
                  disabled=estado.grafo is None, on_click=executar_buscas, args=tuple(ROTULOS_BUSCAS),
                  kwargs={"navegar": True})
    return parametros


def exibir_figura(figura, *, alt: str, largura: int | Literal["stretch"] = "stretch") -> None:
    st.image(png(figura, dpi=140), width=largura, alt=alt)


def editar_obstaculos(mapa: Mapa, parametros: Parametros) -> int | None:
    estado = st.session_state
    with st.container(border=True, key="editor-obstaculos"):
        st.subheader("Obstáculos", anchor=False)
        if not mapa.obstaculos:
            st.caption("Gere um mapa com obstáculos para editar suas posições e dimensões.")
            return None

        indices = range(len(mapa.obstaculos))
        if estado.get("obstaculo-selecionado", 0) not in indices:
            estado["obstaculo-selecionado"] = 0
        indice = st.selectbox("Selecionar obstáculo", indices, format_func=lambda i: f"Obstáculo {i + 1}",
                              key="obstaculo-selecionado")
        if indice is None:
            return None
        obstaculo = mapa.obstaculos[indice]
        if estado.get("obstaculo-em-edicao") != (indice, obstaculo) or "obstaculo-x" not in estado:
            estado.update({
                "obstaculo-em-edicao": (indice, obstaculo),
                "obstaculo-x": float(obstaculo.x), "obstaculo-y": float(obstaculo.y),
                "obstaculo-largura": float(obstaculo.largura), "obstaculo-altura": float(obstaculo.altura),
            })
        with st.form("editar-obstaculo", border=False):
            grade = st.grid(2, min_column_width=120, gap="small")
            x = grade.number_input("Posição X", 0.0, float(mapa.largura), step=1.0, format="%.2f", key="obstaculo-x")
            y = grade.number_input("Posição Y", 0.0, float(mapa.altura), step=1.0, format="%.2f", key="obstaculo-y")
            largura = grade.number_input("Largura", 0.01, float(mapa.largura), step=1.0, format="%.2f",
                                         key="obstaculo-largura")
            altura = grade.number_input("Altura", 0.01, float(mapa.altura), step=1.0, format="%.2f",
                                        key="obstaculo-altura")
            aplicar = st.form_submit_button("Aplicar alterações", key="aplicar-obstaculo", type="primary",
                                            width="stretch", icon=":material/check:")

        if aplicar:
            try:
                mapa_editado = mapa.com_obstaculo(indice, Obstaculo(x, y, largura, altura))
            except ValueError as erro:
                st.error(str(erro))
            else:
                if mapa_editado != mapa:
                    with st.spinner("Atualizando o mapa e as rotas…"):
                        aplicar_mapa_editado(mapa_editado, parametros)
                    st.rerun()
    return indice


def exibir_status(conectado: bool) -> None:
    estado = st.session_state
    with st.container(key="status", border=True, gap="small"):
        st.subheader("Estado da simulação", anchor=False)
        if estado.erro_mapa:
            st.error(estado.erro_mapa)
        elif estado.mapa is None:
            st.info("Gere um mapa ou execute a simulação completa.")
        else:
            st.badge("Mapa navegável", icon=":material/check_circle:", color="green")

        if estado.erro_prm:
            st.error(estado.erro_prm)
        elif estado.grafo is not None and not conectado:
            st.warning("O mapa é navegável, mas o PRM não conectou S a G.")
        elif estado.mapa is not None and estado.grafo is None and not estado.bloqueio_mapa:
            st.caption("Construa o PRM para explorar o grafo.")

        for sigla, nome in ROTULOS_BUSCAS.items():
            resultado = estado.get(sigla)
            if resultado is not None:
                dados = "Sem rota"
                if resultado.distancia is not None:
                    dados = f"{resultado.distancia:.2f} unidades · {resultado.arestas_caminho} arestas"
                st.markdown(f"**{nome}** · {dados}")


def escolher_camadas() -> Camadas:
    with st.popover("Camadas", icon=":material/layers:", key="camadas"):
        return Camadas(
            obstaculos=st.toggle("Obstáculos", value=True),
            vertices=st.toggle("Vértices", value=True),
            arestas=st.toggle("Arestas", value=True),
            identificadores=st.toggle("Identificadores dos vértices"),
            visitados=st.toggle("Vértices visitados"),
            bfs=st.toggle("Caminho BFS", value=True),
            dfs=st.toggle("Caminho DFS", value=True),
            dijkstra=st.toggle("Caminho Dijkstra", value=True),
        )


def exportar_figuras() -> None:
    estado = st.session_state
    mapa, grafo = estado.mapa, estado.grafo
    busca_bfs, busca_dfs, busca_dijkstra = estado.bfs, estado.dfs, estado.get("dijkstra")
    if mapa is None:
        return
    with st.popover("Exportar", icon=":material/download:", key="exportar"):
        opcoes = {
            "Mapa de obstáculos": ("mapa", lambda: figura_mapa(mapa, camadas=Camadas(marcadores=False))),
        }
        if grafo is not None:
            opcoes["Roadmap PRM"] = ("prm", lambda: figura_mapa(mapa, grafo))
            if busca_bfs and busca_bfs.sucesso:
                opcoes["Caminho BFS"] = ("caminho_bfs", lambda: figura_mapa(mapa, grafo, busca_bfs))
            if busca_dfs and busca_dfs.sucesso:
                opcoes["Caminho DFS"] = ("caminho_dfs", lambda: figura_mapa(mapa, grafo, busca_dfs=busca_dfs))
            if busca_dijkstra and busca_dijkstra.sucesso:
                opcoes["Caminho Dijkstra"] = (
                    "caminho_dijkstra", lambda: figura_mapa(mapa, grafo, busca_dijkstra=busca_dijkstra),
                )
            if busca_bfs and busca_dfs:
                opcoes["Comparação BFS × DFS"] = (
                    "comparacao_bfs_dfs", lambda: figura_comparacao(mapa, grafo, busca_bfs, busca_dfs),
                )
                if busca_dijkstra is not None:
                    opcoes["Comparação BFS × DFS × Dijkstra"] = (
                        "comparacao_bfs_dfs_dijkstra",
                        lambda: figura_comparacao(mapa, grafo, busca_bfs, busca_dfs, dijkstra=busca_dijkstra),
                    )
        escolha = st.selectbox("Tipo de imagem", list(opcoes), key="tipo-imagem")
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
    grade = st.grid(6, min_column_width=140, gap="small")
    for rotulo, valor in metricas:
        grade.metric(rotulo, valor, border=True)

    esquerda, direita = st.columns([1.9, 1], gap="medium")
    painel = esquerda.container(key="mapa-principal", border=True)
    with direita:
        selecionado = editar_obstaculos(mapa, parametros) if mapa is not None else None
        exibir_status(conectado)
    with painel:
        cabecalho = st.container(horizontal=True, horizontal_alignment="distribute", vertical_alignment="center")
        cabecalho.subheader("Mapa do ambiente", anchor=False, width="content")
        if mapa is None:
            st.caption("Aguardando geração do mapa.")
            return
        with cabecalho, st.container(horizontal=True, width="content"):
            camadas = escolher_camadas()
            exportar_figuras()
        alt = "Ambiente de S a G com os obstáculos e as camadas selecionadas do grafo e dos caminhos."
        interativo = camadas.obstaculos and bool(mapa.obstaculos)
        figura = figura_mapa(mapa, grafo, estado.bfs, estado.dfs, camadas, busca_dijkstra=estado.get("dijkstra"),
                            obstaculos_interativos=interativo)
        if erro := estado.get("erro_edicao_mapa"):
            st.error(erro)
        with st.container(horizontal_alignment="center"):
            if interativo:
                exibir_editor_mapa(figura, mapa, selecionado, estado.get("revisao_mapa", 0), alt, editar_no_mapa)
            else:
                exibir_figura(figura, alt=alt, largura=620)


def pagina_comparacao() -> None:
    st.container(key="comparacao-titulo").subheader("Comparação de algoritmos")
    estado = st.session_state
    resultado_bfs, resultado_dfs = estado.bfs, estado.dfs
    if resultado_bfs is None or resultado_dfs is None:
        if estado.bloqueio_mapa:
            st.warning("O mapa precisa permitir uma passagem entre S e G para comparar as buscas.")
        else:
            st.info("Construa o PRM e selecione **Comparar algoritmos** no topo.")
        return

    resultado_dijkstra = estado.get("dijkstra")
    resultados = {"BFS": resultado_bfs, "DFS": resultado_dfs}
    if resultado_dijkstra is not None:
        resultados["Dijkstra"] = resultado_dijkstra

    with st.container(key="comparacao-mapas"):
        st.caption("As buscas usam o mesmo grafo. Os círculos amarelos indicam vértices visitados.")
        exibir_figura(
            figura_comparacao(estado.mapa, estado.grafo, resultado_bfs, resultado_dfs, dijkstra=resultado_dijkstra),
            alt=f"Caminhos e vértices visitados por {', '.join(resultados)} no mesmo mapa.",
        )
    st.markdown("### Métricas das buscas")
    rotulos = ["Encontrou caminho?", "Vértices visitados", "Vértices no caminho", "Arestas no caminho",
               "Distância total (unidades)", "Tempo de execução (ms)"]

    def valores(resultado: ResultadoBusca) -> list[str]:
        return ["Sim" if resultado.sucesso else "Não", str(resultado.vertices_visitados),
                str(resultado.vertices_caminho), str(resultado.arestas_caminho),
                f"{resultado.distancia:.2f}" if resultado.distancia is not None else "—",
                f"{resultado.tempo * 1000:.4f}"]

    st.container(key="metricas-buscas").table(
        pd.DataFrame({"Métrica": rotulos, **{nome: valores(resultado) for nome, resultado in resultados.items()}}),
        alt="Compare o número de arestas, a distância total e o tempo de cada busca.",
    )
    for grupo in (
        (("Vértices visitados", "vertices_visitados", "vértices", 1),
         ("Tamanho do caminho", "arestas_caminho", "arestas", 1)),
        (("Distância total", "distancia", "unidades", 1), ("Tempo de execução", "tempo", "ms", 1000)),
    ):
        for coluna, (titulo, atributo, unidade, escala) in zip(st.columns(2), grupo):
            dados = [getattr(r, atributo) for r in resultados.values()]
            with coluna:
                exibir_figura(
                    grafico_buscas(titulo, [v * escala if v is not None else None for v in dados], unidade),
                    alt=f"{titulo} por algoritmo, em {unidade}.",
                )

    for nome, resultado in resultados.items():
        with st.expander(f"{nome} · ordem de visita e caminho"):
            st.markdown("**Ordem de visita**")
            st.write(" → ".join(map(str, resultado.ordem_visita)))
            st.markdown("**Sequência do caminho**")
            st.write(" → ".join(map(str, resultado.caminho)) if resultado.sucesso else "Nenhum caminho encontrado.")
    st.markdown("A BFS minimiza o número de arestas. Dijkstra minimiza a soma dos pesos das arestas. "
                "A DFS segue um ramo de cada vez até encontrar uma rota.")
    if resultado_bfs.distancia is None:
        st.write("A grade confirmou um caminho no ambiente. O roadmap desta execução deixou S e G em "
                 "componentes distintos.")
    elif resultado_dijkstra is not None and resultado_dijkstra.distancia is not None:
        if isclose(resultado_bfs.distancia, resultado_dijkstra.distancia):
            st.write("Neste grafo, os caminhos da BFS e de Dijkstra têm a mesma distância total.")
        else:
            st.write("Neste grafo, Dijkstra encontrou um caminho de menor distância total que o da BFS.")


def pagina_experimentos(parametros: Parametros) -> None:
    st.container(key="experimentos-titulo").subheader("Experimentos de amostragem")
    st.write("Compare N = 50, 100, 200 e 500 com o mesmo mapa, as mesmas posições, a mesma seed e o mesmo k. "
             "Cada execução usa um prefixo do mesmo conjunto de amostras.")
    estado = st.session_state
    mapa = estado.mapa
    if mapa is None:
        st.info("Gere um mapa válido para iniciar os experimentos.")
        return
    if estado.bloqueio_mapa:
        st.warning("O mapa precisa permitir uma passagem entre S e G para executar os experimentos.")
        return

    st.caption(f"Seed {parametros.seed} · k = {parametros.k} · {len(mapa.obstaculos)} obstáculos")
    if st.button("Executar experimentos", type="primary", icon=":material/play_arrow:", key="executar-experimentos"):
        estado.experimentos_solicitados = True
        with st.spinner("Construindo os roadmaps e executando as buscas…"):
            atualizar_experimentos(parametros)
    if erro := estado.get("erro_experimentos"):
        st.error(erro)
    tabela = estado.experimentos
    if tabela is None:
        return

    st.markdown("### Resultados consolidados")
    rotulos = {"n": "Amostras N", "vertices": "Vértices", "arestas": "Arestas", "grau_medio": "Grau médio",
               "componentes": "Componentes conexos", "tempo_prm_ms": "Construção PRM (ms)"}
    for nome, sigla in ROTULOS_BUSCAS.items():
        rotulos.update({
            f"sucesso_{nome}": f"{sigla} encontrou caminho?", f"visitados_{nome}": f"Visitados {sigla}",
            f"vertices_caminho_{nome}": f"Vértices no caminho {sigla}",
            f"arestas_caminho_{nome}": f"Arestas no caminho {sigla}",
            f"distancia_{nome}": f"Distância {sigla} (unidades)", f"tempo_{nome}_ms": f"Tempo {sigla} (ms)",
        })
    st.dataframe(
        tabela.rename(columns=rotulos).round(4), hide_index=True, width="stretch",
        alt="Métricas do grafo e das buscas para cada quantidade de amostras.",
    )
    st.caption("O tempo de construção mede a montagem do grafo a partir das amostras já sorteadas.")
    esquerda, direita = st.columns(2)
    esquerda.download_button("Baixar resultados CSV", tabela.to_csv(index=False).encode("utf-8-sig"),
                             "pathlab_experimentos.csv", "text/csv", on_click="ignore", icon=":material/download:")
    direita.download_button("Baixar configurações JSON", configuracoes_json(
        mapa, parametros.seed, parametros.k, tabela["n"].tolist(),
    ).encode("utf-8"), "pathlab_configuracoes.json", "application/json", on_click="ignore", icon=":material/download:")

    def series_buscas(coluna: str) -> tuple[tuple[str, str, str], ...]:
        return tuple(
            (rotulo, campo, cor)
            for (nome, rotulo), cor in zip(ROTULOS_BUSCAS.items(), (BFS, DFS, DIJKSTRA), strict=True)
            if (campo := coluna.format(nome)) in tabela
        )

    st.markdown("### Evolução das métricas")
    graficos = (
        ("Vértices e arestas", (("Vértices", "vertices", VERTICE), ("Arestas", "arestas", BFS)), "quantidade"),
        ("Grau médio", (("Grau médio", "grau_medio", VERTICE),), "grau"),
        ("Componentes conexos", (("Componentes", "componentes", INICIO),), "componentes"),
        ("Construção do PRM", (("PRM", "tempo_prm_ms", VERTICE),), "ms"),
        ("Vértices visitados", series_buscas("visitados_{}"), "vértices"),
        ("Tamanho dos caminhos", series_buscas("arestas_caminho_{}"), "arestas"),
        ("Distância dos caminhos", series_buscas("distancia_{}"), "unidades"),
        ("Tempo das buscas", series_buscas("tempo_{}_ms"), "ms"),
    )
    for i in range(0, len(graficos), 2):
        for coluna, (titulo, especificacoes, unidade) in zip(st.columns(2), graficos[i:i + 2]):
            series = [(nome, tabela[campo].astype(float).tolist(), cor) for nome, campo, cor in especificacoes]
            with coluna:
                exibir_figura(
                    grafico_evolucao(titulo, tabela["n"].tolist(), series, unidade),
                    alt=f"{titulo} para cada quantidade de amostras, em {unidade}.",
                )


def pagina_sobre() -> None:
    st.subheader("Sobre o projeto")
    st.write("O PathLab demonstra como grafos ajudam a planejar caminhos entre uma posição inicial e um "
             "objetivo em um ambiente bidimensional com obstáculos.")
    coluna_prm, coluna_buscas = st.columns(2)
    with coluna_prm:
        st.markdown("### PRM e representação do grafo")
        st.write("O PRM sorteia pontos livres e tenta conectá-los aos vizinhos mais próximos. "
                 "A lista de adjacência guarda os vizinhos de cada vértice junto aos pesos das conexões. "
                 "Cada conexão pode ser percorrida nos dois sentidos e tem como peso a distância euclidiana.")
    with coluna_buscas:
        st.markdown("### Buscas no grafo")
        st.write("A BFS usa uma fila para explorar por camadas e encontrar um caminho com o menor número de arestas. "
                 "A DFS usa uma pilha para seguir cada ramo e retorna o primeiro caminho que alcançar o objetivo. "
                 "Dijkstra usa uma fila de prioridade para encontrar o caminho de menor distância total.")
    st.markdown("### Integrantes")
    st.caption("Arthur Djan, Jeziel Monteiro, Oliviê Miranda")


def main() -> None:
    st.set_page_config(page_title="PathLab", page_icon=":material/route:", layout="wide")
    if "parametros" not in st.session_state:
        st.session_state.update(CONTROLES_PADRAO)
        simulacao_completa()

    with st.container(horizontal=True, horizontal_alignment="distribute", vertical_alignment="center"):
        st.title("PathLab", anchor=False, width="content")
        with st.container(horizontal=True, vertical_alignment="center", width="content"):
            pagina = st.segmented_control("Navegação", [SIMULADOR, COMPARACAO, EXPERIMENTOS, SOBRE],
                                          key="navegacao", selection_mode="single", required=True,
                                          format_func=lambda opcao: "Sobre" if opcao == SOBRE else opcao,
                                          label_visibility="collapsed", wrap=True)
            st.button("Tutorial", icon=":material/help:", key="abrir-tutorial", on_click=iniciar_tutorial)
    parametros = painel_controles()
    if pagina == COMPARACAO:
        pagina_comparacao()
    elif pagina == EXPERIMENTOS:
        pagina_experimentos(parametros)
    elif pagina == SOBRE:
        pagina_sobre()
    else:
        pagina_simulador(parametros)
    exibir_tutorial()


if __name__ == "__main__":
    main()
