"""Grafo não direcionado e ponderado, representado por listas de adjacência."""

from collections.abc import Iterator
from math import dist

from mapa import Ponto


class Grafo:
    def __init__(self) -> None:
        self._coordenadas: list[Ponto] = []
        self._adjacencias: dict[int, list[tuple[int, float]]] = {}
        self._total_arestas = 0

    def adicionar_vertice(self, ponto: Ponto) -> int:
        vertice = len(self._coordenadas)
        self._coordenadas.append(ponto)
        self._adjacencias[vertice] = []
        return vertice

    def adicionar_aresta(self, a: int, b: int) -> bool:
        """Armazena a distância nos dois sentidos e conta a conexão uma vez."""
        ponto_a, ponto_b = self.coordenadas(a), self.coordenadas(b)
        if a == b or self.tem_aresta(a, b):
            return False
        peso = dist(ponto_a, ponto_b)
        self._adjacencias[a].append((b, peso))
        self._adjacencias[b].append((a, peso))
        self._total_arestas += 1
        return True

    def vizinhos(self, vertice: int) -> tuple[tuple[int, float], ...]:
        return tuple(self._adjacencias[vertice])

    def coordenadas(self, vertice: int) -> Ponto:
        if vertice not in self._adjacencias:
            raise KeyError(vertice)
        return self._coordenadas[vertice]

    def vertices(self) -> range:
        return range(self.total_vertices())

    def arestas(self) -> Iterator[tuple[int, int, float]]:
        for a, vizinhos in self._adjacencias.items():
            for b, peso in vizinhos:
                if a < b:
                    yield a, b, peso

    def total_vertices(self) -> int:
        return len(self._coordenadas)

    def total_arestas(self) -> int:
        return self._total_arestas

    def grau(self, vertice: int) -> int:
        return len(self._adjacencias[vertice])

    def grau_medio(self) -> float:
        total = self.total_vertices()
        return 2 * self.total_arestas() / total if total else 0.0

    def tem_aresta(self, a: int, b: int) -> bool:
        return any(vizinho == b for vizinho, _ in self._adjacencias[a])

    def componentes_conexos(self) -> list[set[int]]:
        """Agrupa vértices alcançáveis entre si, incluindo os isolados."""
        componentes = []
        descobertos = set()
        for inicio in self.vertices():
            if inicio in descobertos:
                continue
            componente = {inicio}
            descobertos.add(inicio)
            pilha = [inicio]
            while pilha:
                for vizinho, _ in self._adjacencias[pilha.pop()]:
                    if vizinho not in descobertos:
                        descobertos.add(vizinho)
                        componente.add(vizinho)
                        pilha.append(vizinho)
            componentes.append(componente)
        return componentes
