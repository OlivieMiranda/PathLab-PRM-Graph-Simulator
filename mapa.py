"""Geração, colisões e verificação de conectividade do ambiente contínuo."""

from bisect import bisect_left
from collections import deque
from dataclasses import dataclass, replace
from math import ceil, isfinite
from random import Random

import config

Ponto = tuple[float, float]
Celula = tuple[int, int]


@dataclass(frozen=True)
class Obstaculo:
    x: float
    y: float
    largura: float
    altura: float

    def contem(self, ponto: Ponto) -> bool:
        x, y = ponto
        return self.x <= x <= self.x + self.largura and self.y <= y <= self.y + self.altura


@dataclass(frozen=True)
class Mapa:
    obstaculos: tuple[Obstaculo, ...] = ()
    inicio: Ponto = config.INICIO_PADRAO
    objetivo: Ponto = config.OBJETIVO_PADRAO
    largura: float = config.LARGURA
    altura: float = config.ALTURA

    def contem(self, ponto: Ponto) -> bool:
        x, y = ponto
        return 0 <= x <= self.largura and 0 <= y <= self.altura

    def ponto_livre(self, ponto: Ponto) -> bool:
        return self.contem(ponto) and not any(obst.contem(ponto) for obst in self.obstaculos)

    def segmento_livre(self, a: Ponto, b: Ponto) -> bool:
        return self.contem(a) and self.contem(b) and not any(
            intersecta_retangulo(a, b, obst) for obst in self.obstaculos
        )

    def com_obstaculo(self, indice: int, obstaculo: Obstaculo) -> "Mapa":
        """Substitui um obstáculo mantendo o retângulo dentro do ambiente."""
        if not 0 <= indice < len(self.obstaculos):
            raise ValueError("Selecione um obstáculo do mapa atual.")
        if not all(isfinite(valor) for valor in (obstaculo.x, obstaculo.y, obstaculo.largura, obstaculo.altura)):
            raise ValueError("Informe coordenadas e dimensões finitas.")
        if obstaculo.largura <= 0 or obstaculo.altura <= 0:
            raise ValueError("A largura e a altura precisam ser positivas.")
        if not self.contem((obstaculo.x, obstaculo.y)) or not self.contem(
            (obstaculo.x + obstaculo.largura, obstaculo.y + obstaculo.altura)
        ):
            raise ValueError("O obstáculo precisa caber inteiro dentro do mapa.")
        if obstaculo.contem(self.inicio) or obstaculo.contem(self.objetivo):
            raise ValueError("O obstáculo precisa deixar livres as posições S e G.")
        obstaculos = list(self.obstaculos)
        obstaculos[indice] = obstaculo
        return replace(self, obstaculos=tuple(obstaculos))

    def sem_obstaculo(self, indice: int) -> "Mapa":
        if not 0 <= indice < len(self.obstaculos):
            raise ValueError("Selecione um obstáculo do mapa atual.")
        return replace(self, obstaculos=self.obstaculos[:indice] + self.obstaculos[indice + 1:])


class MapaInvalido(ValueError):
    """A geração esgotou as tentativas de produzir um ambiente navegável."""


def intersecta_retangulo(a: Ponto, b: Ponto, obst: Obstaculo) -> bool:
    """Recorta o intervalo de α em A + α(B − A) pelas duas faixas do retângulo."""
    entrada, saida = 0.0, 1.0
    for origem, destino, minimo, maximo in (
        (a[0], b[0], obst.x, obst.x + obst.largura),
        (a[1], b[1], obst.y, obst.y + obst.altura),
    ):
        delta = destino - origem
        if delta == 0:
            if not minimo <= origem <= maximo:
                return False
            continue
        primeiro, segundo = sorted(((minimo - origem) / delta, (maximo - origem) / delta))
        entrada = max(entrada, primeiro)
        saida = min(saida, segundo)
        if entrada > saida:
            return False
    # Se entrada == saída, o segmento toca a borda em um único ponto.
    return True


def _indices_proximos(eixo: list[float], coordenada: float) -> range:
    superior = bisect_left(eixo, coordenada)
    if eixo[superior] == coordenada:
        return range(superior, superior + 1)
    return range(superior - 1, superior + 1)


def validar_mapa(mapa: Mapa, resolucao: float = config.RESOLUCAO_GRADE) -> bool:
    """Busca uma rota numa grade de quatro vizinhos com segmentos livres."""
    if not isfinite(resolucao) or resolucao <= 0:
        raise ValueError("A resolução da grade deve ser positiva e finita.")
    if not mapa.ponto_livre(mapa.inicio) or not mapa.ponto_livre(mapa.objetivo):
        return False
    if mapa.inicio == mapa.objetivo:
        return True

    eixo_x = [min(i * resolucao, mapa.largura) for i in range(ceil(mapa.largura / resolucao) + 1)]
    eixo_y = [min(i * resolucao, mapa.altura) for i in range(ceil(mapa.altura / resolucao) + 1)]

    def conectar(ponto: Ponto) -> set[Celula]:
        # Para pontos fracionários, conecte aos cantos alcançáveis da célula.
        return {
            (i, j)
            for i in _indices_proximos(eixo_x, ponto[0])
            for j in _indices_proximos(eixo_y, ponto[1])
            if mapa.segmento_livre(ponto, (eixo_x[i], eixo_y[j]))
        }

    destinos = conectar(mapa.objetivo)
    if not destinos:
        return False
    descobertos = conectar(mapa.inicio)
    fila = deque(sorted(descobertos))
    while fila:
        i, j = fila.popleft()
        if (i, j) in destinos:
            return True
        for vizinho in ((i - 1, j), (i + 1, j), (i, j - 1), (i, j + 1)):
            x, y = vizinho
            if vizinho in descobertos or not (0 <= x < len(eixo_x) and 0 <= y < len(eixo_y)):
                continue
            if mapa.segmento_livre((eixo_x[i], eixo_y[j]), (eixo_x[x], eixo_y[y])):
                descobertos.add(vizinho)
                fila.append(vizinho)
    return False


def gerar_mapa(
    seed: int = config.SEED_PADRAO,
    quantidade: int = config.OBSTACULOS_PADRAO,
    inicio: Ponto = config.INICIO_PADRAO,
    objetivo: Ponto = config.OBJETIVO_PADRAO,
    *,
    largura: float = config.LARGURA,
    altura: float = config.ALTURA,
    dimensao_minima: int = config.DIMENSAO_MINIMA,
    dimensao_maxima: int = config.DIMENSAO_MAXIMA,
    resolucao: float = config.RESOLUCAO_GRADE,
    max_tentativas: int = config.MAX_TENTATIVAS_MAPA,
) -> Mapa:
    """Retorna o primeiro mapa validado de uma sequência pseudoaleatória."""
    if not all(isfinite(lado) and lado > 0 for lado in (largura, altura)):
        raise ValueError("As dimensões do ambiente devem ser positivas e finitas.")
    if quantidade < 0 or max_tentativas < 1:
        raise ValueError("Informe uma quantidade não negativa e pelo menos uma tentativa.")
    if not 0 < dimensao_minima <= dimensao_maxima:
        raise ValueError("As dimensões dos obstáculos devem ser positivas e ordenadas.")
    if quantidade and dimensao_maxima > min(largura, altura):
        raise ValueError("A dimensão máxima de um obstáculo deve caber no ambiente.")
    vazio = Mapa((), inicio, objetivo, largura, altura)
    if not vazio.contem(inicio) or not vazio.contem(objetivo):
        raise ValueError("A posição inicial e o objetivo devem estar dentro do mapa.")
    if inicio == objetivo:
        raise ValueError("Escolha posições diferentes para S e G.")

    aleatorio = Random(seed)
    for _ in range(max_tentativas):
        obstaculos = []
        # Limite interno para que até um conjunto impossível de sortear termine.
        for _ in range(quantidade * 40):
            lado_x = aleatorio.randint(dimensao_minima, dimensao_maxima)
            lado_y = aleatorio.randint(dimensao_minima, dimensao_maxima)
            x = aleatorio.uniform(0, largura - lado_x)
            y = aleatorio.uniform(0, altura - lado_y)
            obstaculo = Obstaculo(x, y, lado_x, lado_y)
            if not obstaculo.contem(inicio) and not obstaculo.contem(objetivo):
                obstaculos.append(obstaculo)
                if len(obstaculos) == quantidade:
                    break
        mapa = Mapa(tuple(obstaculos), inicio, objetivo, largura, altura)
        if len(obstaculos) == quantidade and validar_mapa(mapa, resolucao):
            return mapa

    raise MapaInvalido(f"A grade não encontrou um mapa navegável em {max_tentativas} tentativas.")
