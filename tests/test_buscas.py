from math import dist

import pytest

from buscas import bfs, calcular_distancia, dfs, reconstruir_caminho
from grafo import Grafo


@pytest.fixture
def grafo():
    rede = Grafo()
    for ponto in ((0, 0), (0, 2), (1, 0), (2, 0), (8, 8)):
        rede.adicionar_vertice(ponto)
    for a, b in ((0, 2), (2, 3), (0, 1), (1, 2)):
        rede.adicionar_aresta(a, b)
    return rede


def test_bfs_e_dfs_seguem_ids_e_reconstroem_caminhos_distintos(grafo):
    largura = bfs(grafo, 0, 3)
    profundidade = dfs(grafo, 0, 3)
    assert largura.ordem_visita == profundidade.ordem_visita == (0, 1, 2, 3)
    assert largura.predecessores == {0: None, 1: 0, 2: 0, 3: 2}
    assert profundidade.predecessores == {0: None, 1: 0, 2: 1, 3: 2}
    assert largura.caminho == (0, 2, 3)
    assert profundidade.caminho == (0, 1, 2, 3)
    assert largura.sucesso and profundidade.sucesso
    assert largura.vertices_visitados == profundidade.vertices_visitados == 4
    assert largura.vertices_caminho == 3 and largura.arestas_caminho == 2
    assert profundidade.vertices_caminho == 4 and profundidade.arestas_caminho == 3
    assert largura.distancia == 2
    assert profundidade.distancia == pytest.approx(3 + dist((0, 2), (1, 0)))
    assert largura.tempo >= 0 and profundidade.tempo >= 0


def test_bfs_distingue_descobertos_de_processados(grafo):
    resultado = bfs(grafo, 0, 1)
    assert resultado.ordem_visita == (0, 1)
    assert resultado.predecessores == {0: None, 1: 0, 2: 0}


@pytest.mark.parametrize("buscar", [bfs, dfs])
def test_busca_desconectada_e_origem_igual_ao_destino(grafo, buscar):
    sem_rota = buscar(grafo, 0, 4)
    assert not sem_rota.sucesso
    assert sem_rota.vertices_visitados == 4
    assert sem_rota.caminho == () and sem_rota.distancia is None
    assert sem_rota.arestas_caminho == sem_rota.vertices_caminho == 0
    assert reconstruir_caminho(sem_rota.predecessores, 4) == ()
    rota_nula = buscar(grafo, 4, 4)
    assert rota_nula.caminho == (4,) and rota_nula.sucesso
    assert rota_nula.distancia == calcular_distancia(grafo, (4,)) == 0
