from pathlib import Path

from streamlit.testing.v1 import AppTest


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
    clicar(app, "Construir PRM")
    grafo = app.session_state.grafo
    assert grafo.total_vertices() == 52
    clicar(app, "Executar BFS")
    assert app.session_state.bfs is not None and app.session_state.dfs is None
    clicar(app, "Executar DFS")
    assert app.session_state.dfs is not None
    clicar(app, "Comparar algoritmos")
    assert app.session_state.grafo is grafo
    assert app.session_state.navegacao == "Comparação BFS × DFS"
    assert len(app.table) == 1

    app.number_input(key="seed").set_value(202).run()
    assert not app.exception
    assert app.session_state.mapa is app.session_state.grafo is None
    clicar(app, "Gerar mapa")
    assert app.session_state.mapa != mapa_inicial
    clicar(app, "Restaurar configurações padrão")
    assert app.number_input(key="seed").value == 101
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
    assert [botao.proto.label for botao in app.get("download_button")] == [
        "Baixar resultados CSV", "Baixar configurações JSON",
    ]

    mapa = app.session_state.mapa
    app.number_input(key="k").set_value(3).run()
    assert not app.exception
    assert app.session_state.mapa is mapa
    assert app.session_state.grafo is app.session_state.experimentos is None
    app.segmented_control(key="navegacao").set_value("Sobre o projeto").run()
    assert not app.exception
    assert any(elemento.value == "Sobre o projeto" for elemento in app.subheader)
