import json

import pytest

import config
from buscas import bfs, dfs, dijkstra
from experimentos import configuracoes_json, executar_experimentos
from mapa import Mapa, Obstaculo, gerar_mapa
from prm import amostrar_pontos, construir_prm


def test_experimentos_medem_a_mesma_amostragem_e_metricas_das_buscas(monkeypatch):
    seed = 101
    mapa = gerar_mapa(seed=seed)
    grafos = []

    def registrar_prm(ambiente, pontos, k):
        assert ambiente is mapa and k == 5
        grafo = construir_prm(ambiente, pontos, k)
        grafos.append(grafo)
        return grafo

    monkeypatch.setattr("experimentos.construir_prm", registrar_prm)
    tabela = executar_experimentos(mapa, seed=seed, k=5)
    assert tabela["n"].tolist() == list(config.AMOSTRAS_EXPERIMENTOS)
    assert tabela["vertices"].tolist() == [52, 102, 202, 502]
    amostras = amostrar_pontos(mapa, 500, seed=seed)
    for linha, grafo in zip(tabela.itertuples(), grafos, strict=True):
        assert [grafo.coordenadas(i) for i in grafo.vertices()] == [mapa.inicio, mapa.objetivo, *amostras[:linha.n]]
        assert linha.arestas == grafo.total_arestas()
        assert linha.componentes == len(grafo.componentes_conexos())
        assert linha.grau_medio == pytest.approx(2 * linha.arestas / linha.vertices)
        assert linha.tempo_prm_ms >= 0 and linha.tempo_bfs_ms >= 0 and linha.tempo_dfs_ms >= 0
        assert linha.tempo_dijkstra_ms >= 0
        assert linha.sucesso_bfs == linha.sucesso_dfs == linha.sucesso_dijkstra
        assert linha.distancia_dijkstra <= min(linha.distancia_bfs, linha.distancia_dfs) + 1e-9
        for sigla, busca in (("bfs", bfs), ("dfs", dfs), ("dijkstra", dijkstra)):
            resultado = busca(grafo, 0, 1)
            assert getattr(linha, f"visitados_{sigla}") == resultado.vertices_visitados
            assert getattr(linha, f"vertices_caminho_{sigla}") == resultado.vertices_caminho
            assert getattr(linha, f"arestas_caminho_{sigla}") == resultado.arestas_caminho
            assert getattr(linha, f"distancia_{sigla}") == pytest.approx(resultado.distancia)


def test_exportacao_de_configuracao_e_metricas_sem_caminho():
    mapa = Mapa((Obstaculo(2, 0, 1, 3),), (1, 1), (4, 1), 5, 5)
    tabela = executar_experimentos(mapa, seed=23, k=1, valores_n=(0,))
    linha = tabela.iloc[0]
    assert linha["componentes"] == 2
    assert not linha["sucesso_bfs"] and not linha["sucesso_dfs"]
    assert not linha["sucesso_dijkstra"]
    assert tabela["distancia_bfs"].isna().all() and tabela["distancia_dfs"].isna().all()
    assert tabela["distancia_dijkstra"].isna().all()
    dados = json.loads(configuracoes_json(mapa, 23, 1, tabela["n"].tolist()))
    assert dados["seed"] == 23 and dados["k"] == 1 and dados["valores_n"] == [0]
    assert dados["mapa"]["inicio"] == [1, 1]
    assert dados["mapa"]["objetivo"] == [4, 1]
    assert dados["mapa"]["obstaculos"] == [{"x": 2, "y": 0, "largura": 1, "altura": 3}]
