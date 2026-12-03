"""Amostragem e construção manual do roadmap probabilístico simplificado."""

from collections.abc import Sequence
from math import dist
from random import Random

from grafo import Grafo
from mapa import Mapa, Ponto

ID_INICIO = 0
ID_OBJETIVO = 1


def amostrar_pontos(mapa: Mapa, n: int, seed: int) -> list[Ponto]:
    """Sorteia N amostras livres e únicas com um gerador independente do mapa."""
    if n < 0:
        raise ValueError("A quantidade de amostras deve ser não negativa.")
    if n == 0:
        return []
    aleatorio = Random(seed)
    amostras = []
    ocupados = {mapa.inicio, mapa.objetivo}
    for _ in range(max(1000, 200 * n)):
        ponto = (aleatorio.uniform(0, mapa.largura), aleatorio.uniform(0, mapa.altura))
        if ponto not in ocupados and mapa.ponto_livre(ponto):
            amostras.append(ponto)
            ocupados.add(ponto)
            if len(amostras) == n:
                return amostras
    raise ValueError(f"A amostragem atingiu o limite de tentativas com {len(amostras)} de {n} pontos.")


def construir_prm(mapa: Mapa, amostras: Sequence[Ponto], k: int) -> Grafo:
    """Conecta cada vértice a até k candidatos próximos, antes de filtrar colisões."""
    if k < 1:
        raise ValueError("A quantidade de vizinhos deve ser positiva.")

    pontos = [mapa.inicio, mapa.objetivo, *amostras]
    if len(set(pontos)) != len(pontos) or not all(mapa.ponto_livre(ponto) for ponto in pontos):
        raise ValueError("O PRM exige vértices únicos, dentro do ambiente e em regiões livres.")

    grafo = Grafo()
    for ponto in pontos:
        grafo.adicionar_vertice(ponto)

    verificados = set()
    for a, origem in enumerate(pontos):
        candidatos = sorted(
            (dist(origem, destino), b) for b, destino in enumerate(pontos) if a != b
        )
        # O par é testado uma vez, mesmo que os dois vértices se escolham.
        for _, b in candidatos[:k]:
            par = (min(a, b), max(a, b))
            if par not in verificados:
                verificados.add(par)
                if mapa.segmento_livre(origem, pontos[b]):
                    grafo.adicionar_aresta(a, b)
    return grafo
