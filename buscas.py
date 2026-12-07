"""BFS, DFS e Dijkstra com métricas coletadas sem renderização."""

from collections import deque
from collections.abc import Iterator
from dataclasses import dataclass
from heapq import heappop, heappush
from math import inf
from time import perf_counter

from grafo import Grafo


@dataclass(frozen=True)
class ResultadoBusca:
    ordem_visita: tuple[int, ...]
    predecessores: dict[int, int | None]
    caminho: tuple[int, ...]
    distancia: float | None
    tempo: float

    @property
    def sucesso(self) -> bool:
        return bool(self.caminho)

    @property
    def vertices_visitados(self) -> int:
        return len(self.ordem_visita)

    @property
    def vertices_caminho(self) -> int:
        return len(self.caminho)

    @property
    def arestas_caminho(self) -> int:
        return max(0, self.vertices_caminho - 1)


def reconstruir_caminho(predecessores: dict[int, int | None], destino: int) -> tuple[int, ...]:
    """Segue a cadeia de predecessores do destino de volta à origem."""
    if destino not in predecessores:
        return ()
    caminho = []
    atual: int | None = destino
    while atual is not None:
        caminho.append(atual)
        atual = predecessores[atual]
    return tuple(reversed(caminho))


def calcular_distancia(grafo: Grafo, caminho: tuple[int, ...]) -> float | None:
    """Soma os pesos armazenados para os pares consecutivos do caminho."""
    if not caminho:
        return None
    return sum(
        (dict(grafo.vizinhos(a))[b] for a, b in zip(caminho, caminho[1:])),
        start=0.0,
    )


def _vizinhos_ordenados(grafo: Grafo, vertice: int) -> list[int]:
    return sorted(vizinho for vizinho, _ in grafo.vizinhos(vertice))


def _resultado(
    grafo: Grafo,
    destino: int,
    ordem: list[int],
    predecessores: dict[int, int | None],
    inicio_medicao: float,
) -> ResultadoBusca:
    caminho = reconstruir_caminho(predecessores, destino)
    distancia = calcular_distancia(grafo, caminho)
    return ResultadoBusca(tuple(ordem), predecessores, caminho, distancia, perf_counter() - inicio_medicao)


def bfs(grafo: Grafo, origem: int, destino: int) -> ResultadoBusca:
    """Descobre ao enfileirar e visita ao retirar da fila, em ordem crescente de ID."""
    inicio = perf_counter()
    grafo.coordenadas(origem)
    grafo.coordenadas(destino)
    fila = deque([origem])
    predecessores: dict[int, int | None] = {origem: None}
    ordem = []
    while fila:
        atual = fila.popleft()
        ordem.append(atual)
        if atual == destino:
            break
        for vizinho in _vizinhos_ordenados(grafo, atual):
            if vizinho not in predecessores:
                predecessores[vizinho] = atual
                fila.append(vizinho)
    return _resultado(grafo, destino, ordem, predecessores, inicio)


def dfs(grafo: Grafo, origem: int, destino: int) -> ResultadoBusca:
    """Visita cada ramo até esgotá-lo, retomando o próximo vizinho pela pilha."""
    inicio = perf_counter()
    grafo.coordenadas(origem)
    grafo.coordenadas(destino)
    predecessores: dict[int, int | None] = {origem: None}
    ordem = [origem]
    pilha: list[tuple[int, Iterator[int]]] = [(origem, iter(_vizinhos_ordenados(grafo, origem)))]
    while pilha:
        atual, vizinhos_pendentes = pilha[-1]
        if atual == destino:
            break
        vizinho = next(vizinhos_pendentes, None)
        if vizinho is None:
            pilha.pop()
        elif vizinho not in predecessores:
            predecessores[vizinho] = atual
            # O vizinho recém-descoberto é visitado imediatamente ao entrar no ramo.
            ordem.append(vizinho)
            pilha.append((vizinho, iter(_vizinhos_ordenados(grafo, vizinho))))
    return _resultado(grafo, destino, ordem, predecessores, inicio)


def dijkstra(grafo: Grafo, origem: int, destino: int) -> ResultadoBusca:
    """Encontra o caminho de menor distância somando os pesos das arestas."""
    inicio = perf_counter()
    grafo.coordenadas(origem)
    grafo.coordenadas(destino)
    distancias = {origem: 0.0}
    predecessores: dict[int, int | None] = {origem: None}
    fronteira = [(0.0, origem)]
    ordem = []
    while fronteira:
        distancia, atual = heappop(fronteira)
        if distancia != distancias[atual]:
            continue  # Uma atualização já colocou uma entrada melhor na fila.
        ordem.append(atual)
        if atual == destino:
            break
        for vizinho, peso in grafo.vizinhos(atual):
            alternativa = distancia + peso
            if alternativa < distancias.get(vizinho, inf):
                distancias[vizinho] = alternativa
                predecessores[vizinho] = atual
                heappush(fronteira, (alternativa, vizinho))
    return _resultado(grafo, destino, ordem, predecessores, inicio)
