"""Experimentos com amostras cumulativas e métricas medidas no mesmo mapa."""

import json
from collections.abc import Sequence
from dataclasses import asdict
from time import perf_counter

import pandas as pd

import config
from buscas import ResultadoBusca, bfs, dfs, dijkstra
from mapa import Mapa
from prm import ID_INICIO, ID_OBJETIVO, amostrar_pontos, construir_prm


def _metricas_busca(nome: str, resultado: ResultadoBusca) -> dict:
    return {
        f"sucesso_{nome}": resultado.sucesso,
        f"visitados_{nome}": resultado.vertices_visitados,
        f"vertices_caminho_{nome}": resultado.vertices_caminho,
        f"arestas_caminho_{nome}": resultado.arestas_caminho,
        f"distancia_{nome}": resultado.distancia,
        f"tempo_{nome}_ms": resultado.tempo * 1000,
    }


def executar_experimentos(
    mapa: Mapa, seed: int, k: int, valores_n: Sequence[int] = config.AMOSTRAS_EXPERIMENTOS
) -> pd.DataFrame:
    """Usa um prefixo da mesma amostragem e constrói um grafo para cada N."""
    if not valores_n or any(n < 0 for n in valores_n):
        raise ValueError("Informe pelo menos um tamanho de amostragem não negativo.")
    amostras = amostrar_pontos(mapa, max(valores_n), seed)
    linhas = []
    for n in valores_n:
        pontos = amostras[:n]
        inicio = perf_counter()
        grafo = construir_prm(mapa, pontos, k)
        tempo_prm = perf_counter() - inicio
        resultado_bfs = bfs(grafo, ID_INICIO, ID_OBJETIVO)
        resultado_dfs = dfs(grafo, ID_INICIO, ID_OBJETIVO)
        resultado_dijkstra = dijkstra(grafo, ID_INICIO, ID_OBJETIVO)
        linhas.append({
            "n": n,
            "vertices": grafo.total_vertices(),
            "arestas": grafo.total_arestas(),
            "grau_medio": grafo.grau_medio(),
            "componentes": len(grafo.componentes_conexos()),
            "tempo_prm_ms": tempo_prm * 1000,
            **_metricas_busca("bfs", resultado_bfs),
            **_metricas_busca("dfs", resultado_dfs),
            **_metricas_busca("dijkstra", resultado_dijkstra),
        })
    return pd.DataFrame(linhas)


def configuracoes_json(mapa: Mapa, seed: int, k: int, valores_n: Sequence[int]) -> str:
    """Exporta os parâmetros e os retângulos do mapa efetivamente utilizado."""
    parametros = {
        "seed": seed,
        "k": k,
        "valores_n": list(valores_n),
        "amostras_cumulativas": True,
        "resolucao_grade": config.RESOLUCAO_GRADE,
        "quantidade_obstaculos": len(mapa.obstaculos),
        "mapa": asdict(mapa),
    }
    return json.dumps(parametros, ensure_ascii=False, indent=2)
