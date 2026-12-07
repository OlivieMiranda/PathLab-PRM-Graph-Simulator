from pathlib import Path

from streamlit.testing.v1 import AppTest

import config
from mapa import Obstaculo


def abrir_app():
    return AppTest.from_file(Path(__file__).resolve().parents[1] / "main.py", default_timeout=25).run()


def clicar(app, rotulo):
    next(botao for botao in app.button if botao.label == rotulo).click().run()
    assert not app.exception


def test_simulador_preserva_mapa_ao_mudar_n_e_invalida_ao_mudar_seed():
    app = abrir_app()
    assert not app.exception
    mapa_inicial = app.session_state.mapa
    assert app.session_state.grafo.total_vertices() == 102

    app.number_input(key="n").set_value(50).run()
    assert not app.exception
    assert app.session_state.mapa is mapa_inicial
    assert app.session_state.grafo is app.session_state.bfs is app.session_state.dfs is None
    assert app.session_state.dijkstra is None
    clicar(app, "Construir PRM")
    grafo = app.session_state.grafo
    assert grafo.total_vertices() == 52
    clicar(app, "Executar BFS")
    assert app.session_state.bfs is not None and app.session_state.dfs is None
    clicar(app, "Executar DFS")
    assert app.session_state.dfs is not None
    clicar(app, "Executar Dijkstra")
    assert app.session_state.dijkstra.sucesso
    assert "Caminho Dijkstra" in app.selectbox(key="tipo-imagem").options
    assert "Comparação BFS × DFS × Dijkstra" in app.selectbox(key="tipo-imagem").options
    clicar(app, "Comparar algoritmos")
    assert app.session_state.grafo is grafo
    assert app.session_state.navegacao == "Comparação"
    assert list(app.table[0].value.columns) == ["Métrica", "BFS", "DFS", "Dijkstra"]

    app.number_input(key="seed").set_value(202).run()
    assert not app.exception
    assert app.session_state.mapa is app.session_state.grafo is None
    assert app.session_state.dijkstra is None
    clicar(app, "Gerar mapa")
    assert app.session_state.mapa != mapa_inicial
    clicar(app, "Restaurar configurações padrão")
    assert app.number_input(key="seed").value == config.SEED_PADRAO
    assert app.number_input(key="n").value == 100
    assert app.session_state.navegacao == "Simulador"
    clicar(app, "Executar simulação completa")
    assert app.session_state.mapa == mapa_inicial


def test_experimentos_renderizam_e_sao_invalidados_ao_mudar_k():
    app = abrir_app()
    assert not app.exception
    app.segmented_control(key="navegacao").set_value("Experimentos").run()
    assert not app.exception
    clicar(app, "Executar experimentos")
    assert len(app.dataframe) == 1
    assert app.session_state.experimentos["n"].tolist() == [50, 100, 200, 500]
    assert "Distância Dijkstra (unidades)" in app.dataframe[0].value.columns
    assert [botao.proto.label for botao in app.get("download_button")] == [
        "Baixar resultados CSV", "Baixar configurações JSON",
    ]

    mapa = app.session_state.mapa
    app.number_input(key="k").set_value(3).run()
    assert not app.exception
    assert app.session_state.mapa is mapa
    assert app.session_state.grafo is app.session_state.experimentos is None
    assert app.session_state.dijkstra is None
    app.segmented_control(key="navegacao").set_value("Sobre o projeto").run()
    assert not app.exception
    assert any(elemento.value == "Sobre o projeto" for elemento in app.subheader)


def test_edicao_de_obstaculo_recalcula_rotas_e_experimentos_e_permite_desbloquear_mapa():
    app = abrir_app()
    assert not app.exception
    assert not app.sidebar.number_input
    assert app.expander(key="parametros-painel").label == "Parâmetros e execução por etapa"
    mapa_inicial, grafo_inicial = app.session_state.mapa, app.session_state.grafo

    app.segmented_control(key="navegacao").set_value("Experimentos").run()
    clicar(app, "Executar experimentos")
    tabela_inicial = app.session_state.experimentos
    app.segmented_control(key="navegacao").set_value("Simulador").run()
    assert app.number_input(key="obstaculo-x").value == mapa_inicial.obstaculos[0].x
    app.selectbox(key="obstaculo-selecionado").select_index(1).run()
    assert not app.exception
    assert app.number_input(key="obstaculo-x").value == mapa_inicial.obstaculos[1].x

    def aplicar(x, y, largura, altura):
        app.number_input(key="obstaculo-x").set_value(x)
        app.number_input(key="obstaculo-y").set_value(y)
        app.number_input(key="obstaculo-largura").set_value(largura)
        app.number_input(key="obstaculo-altura").set_value(altura)
        clicar(app, "Aplicar alterações")

    aplicar(95.0, 40.0, 10.0, 13.0)
    assert "dentro do mapa" in app.error[0].value
    assert app.session_state.mapa is mapa_inicial and app.session_state.grafo is grafo_inicial
    assert app.session_state.experimentos is tabela_inicial

    aplicar(0.0, 40.0, 12.0, 13.0)
    mapa_editado, grafo_editado = app.session_state.mapa, app.session_state.grafo
    assert mapa_editado.obstaculos[1] == Obstaculo(0, 40, 12, 13)
    assert mapa_editado.obstaculos[0] == mapa_inicial.obstaculos[0]
    assert grafo_editado is not grafo_inicial
    assert all(mapa_editado.segmento_livre(grafo_editado.coordenadas(a), grafo_editado.coordenadas(b))
               for a, b, _ in grafo_editado.arestas())
    assert all(app.session_state[nome] is not None for nome in ("bfs", "dfs", "dijkstra"))
    assert app.session_state.experimentos is not None and app.session_state.experimentos is not tabela_inicial

    aplicar(40.0, 0.0, 2.0, 100.0)
    assert app.session_state.mapa.obstaculos[1] == Obstaculo(40, 0, 2, 100)
    assert app.session_state.bloqueio_mapa
    assert all(app.session_state[nome] is None for nome in ("grafo", "bfs", "dfs", "dijkstra", "experimentos"))
    assert "passagem entre S e G" in app.error[0].value

    aplicar(0.0, 40.0, 12.0, 13.0)
    assert app.session_state.mapa == mapa_editado and app.session_state.experimentos is not None
    assert app.session_state.grafo is not None and not app.session_state.bloqueio_mapa
    clicar(app, "Executar simulação completa")
    assert app.session_state.mapa == mapa_editado
