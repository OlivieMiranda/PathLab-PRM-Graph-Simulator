from math import dist

import pytest

from mapa import Mapa, Obstaculo, gerar_mapa
from prm import ID_INICIO, ID_OBJETIVO, amostrar_pontos, construir_prm


def test_amostras_reproduziveis_e_cumulativas():
    mapa = gerar_mapa(seed=101)
    amostras = amostrar_pontos(mapa, 100, seed=101)
    assert amostras == amostrar_pontos(mapa, 100, seed=101)
    assert amostras[:50] == amostrar_pontos(mapa, 50, seed=101)
    assert len(set(amostras)) == 100
    assert mapa.inicio not in amostras and mapa.objetivo not in amostras
    assert all(mapa.ponto_livre(ponto) for ponto in amostras)


def test_roadmap_conta_extremos_e_tem_apenas_arestas_livres_com_peso_correto():
    mapa = gerar_mapa(seed=101)
    amostras = amostrar_pontos(mapa, 100, seed=101)
    grafo = construir_prm(mapa, amostras, k=5)
    assert grafo.total_vertices() == 102
    assert grafo.coordenadas(ID_INICIO) == mapa.inicio
    assert grafo.coordenadas(ID_OBJETIVO) == mapa.objetivo
    assert grafo.total_arestas() > 0
    assert len(list(grafo.arestas())) == grafo.total_arestas()
    for a, b, peso in grafo.arestas():
        origem, destino = grafo.coordenadas(a), grafo.coordenadas(b)
        assert mapa.segmento_livre(origem, destino)
        assert peso == pytest.approx(dist(origem, destino))
        assert (a, peso) in grafo.vizinhos(b)


def test_vizinho_bloqueado_nao_e_substituido_pelo_proximo():
    mapa = Mapa((Obstaculo(2, 0, 1, 4),), (1, 1), (4, 1), 10, 10)
    grafo = construir_prm(mapa, [(1, 5), (1, 6)], k=1)
    assert list(grafo.arestas()) == [(2, 3, 1.0)]


def test_empates_sao_ordenados_por_id_e_k_pode_exceder_total_de_candidatos():
    mapa = Mapa(inicio=(2, 2), objetivo=(2.9, 2.8), largura=10, altura=10)
    pontos = [(3, 2), (2, 3)]
    grafo = construir_prm(mapa, pontos, k=1)
    assert grafo.tem_aresta(0, 2)
    assert not grafo.tem_aresta(0, 3)
    assert construir_prm(mapa, pontos, k=10).total_arestas() == 6


def test_roadmap_rejeita_pontos_repetidos_e_pontos_sobre_obstaculo():
    mapa = Mapa((Obstaculo(20, 20, 5, 5),))
    for amostras in ([mapa.inicio], [(20, 22)]):
        with pytest.raises(ValueError, match="vértices únicos"):
            construir_prm(mapa, amostras, k=5)
