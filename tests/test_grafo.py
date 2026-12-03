import pytest

from grafo import Grafo


def test_peso_euclidiano_simetria_e_contagem_sem_duplicatas():
    grafo = Grafo()
    a = grafo.adicionar_vertice((0, 0))
    b = grafo.adicionar_vertice((3, 4))
    assert grafo.adicionar_aresta(a, b)
    assert not grafo.adicionar_aresta(b, a)
    assert not grafo.adicionar_aresta(a, a)
    assert grafo.vizinhos(a) == ((b, 5),)
    assert grafo.vizinhos(b) == ((a, 5),)
    assert grafo.coordenadas(b) == (3, 4)
    assert grafo.tem_aresta(a, b)
    assert grafo.total_vertices() == 2
    assert grafo.total_arestas() == 1
    assert list(grafo.arestas()) == [(a, b, 5)]
    assert grafo.grau(a) == grafo.grau(b) == 1
    assert grafo.grau_medio() == 1


def test_componentes_incluem_vertices_isolados():
    grafo = Grafo()
    assert grafo.componentes_conexos() == []
    assert grafo.grau_medio() == 0
    for x in range(5):
        grafo.adicionar_vertice((x, 0))
    grafo.adicionar_aresta(0, 1)
    grafo.adicionar_aresta(1, 2)
    grafo.adicionar_aresta(0, 2)
    assert grafo.componentes_conexos() == [{0, 1, 2}, {3}, {4}]
    assert grafo.grau_medio() == pytest.approx(6 / 5)


def test_vertice_inexistente_nao_altera_grafo():
    grafo = Grafo()
    grafo.adicionar_vertice((0, 0))
    with pytest.raises(KeyError):
        grafo.adicionar_aresta(0, -1)
    assert grafo.total_arestas() == 0
