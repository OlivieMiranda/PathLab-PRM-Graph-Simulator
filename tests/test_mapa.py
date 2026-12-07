import pytest

from mapa import Mapa, MapaInvalido, Obstaculo, gerar_mapa, intersecta_retangulo, validar_mapa


def test_mapa_reproduzivel_com_obstaculos_internos_e_extremos_livres():
    mapa = gerar_mapa(seed=101)
    assert mapa == gerar_mapa(seed=101)
    assert mapa != gerar_mapa(seed=102)
    assert len(mapa.obstaculos) == 10
    assert mapa.ponto_livre(mapa.inicio) and mapa.ponto_livre(mapa.objetivo)
    assert validar_mapa(mapa)
    for obstaculo in mapa.obstaculos:
        assert 8 <= obstaculo.largura <= 20 and 8 <= obstaculo.altura <= 20
        assert 0 <= obstaculo.x <= obstaculo.x + obstaculo.largura <= 100
        assert 0 <= obstaculo.y <= obstaculo.y + obstaculo.altura <= 100


def test_grade_com_pontos_fracionarios_e_barreira_estreita():
    inicio, objetivo = (0.6, 1.2), (4.8, 4.7)
    passagem = Mapa((Obstaculo(2.4, 0, 0.2, 3),), inicio, objetivo, 5, 5)
    bloqueado = Mapa((Obstaculo(2.4, 0, 0.2, 5),), inicio, objetivo, 5, 5)
    assert validar_mapa(passagem)
    assert not validar_mapa(bloqueado)


def test_excluir_obstaculo_preserva_os_demais_e_reabre_passagem():
    parede = Obstaculo(40, 0, 2, 100)
    lateral = Obstaculo(35, 65, 4, 5)
    mapa = Mapa((lateral, parede))
    assert not validar_mapa(mapa)

    editado = mapa.sem_obstaculo(1)
    assert editado.obstaculos == (lateral,)
    assert mapa.obstaculos == (lateral, parede)
    assert validar_mapa(editado)
    assert editado.sem_obstaculo(0).obstaculos == ()
    with pytest.raises(ValueError, match="obstáculo do mapa atual"):
        editado.sem_obstaculo(-1)


@pytest.mark.parametrize("a,b,colide", [
    ((0, 2.5), (5, 2.5), True),
    ((0, 2), (5, 2), True),
    ((0, 4), (4, 0), True),
    ((2.5, 2.5), (2.5, 2.5), True),
    ((0, 1.9), (5, 1.9), False),
    ((2.5, 0), (2.5, 1.9), False),
    ((0, 4), (3.9, 0), False),
])
def test_intersecao_exata_inclui_bordas_e_funciona_nos_dois_sentidos(a, b, colide):
    obstaculo = Obstaculo(2, 2, 1, 1)
    assert intersecta_retangulo(a, b, obstaculo) is colide
    assert intersecta_retangulo(b, a, obstaculo) is colide


def test_intervalo_de_tentativas_termina_em_mapa_impossivel():
    with pytest.raises(MapaInvalido, match="2 tentativas"):
        gerar_mapa(inicio=(1, 1), objetivo=(3, 3), largura=4, altura=4,
                   dimensao_minima=4, dimensao_maxima=4, max_tentativas=2)


@pytest.mark.parametrize("inicio,objetivo", [((-1, 1), (3, 3)), ((5, 5), (5, 5))])
def test_posicoes_invalidas(inicio, objetivo):
    with pytest.raises(ValueError):
        gerar_mapa(inicio=inicio, objetivo=objetivo)
