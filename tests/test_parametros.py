"""Pruebas unitarias de los parámetros del modelo."""

from datetime import date

import pytest

from praderas import parametros as P


@pytest.mark.parametrize("fecha, esperado", [
    (date(2026, 12, 1), "seca"), (date(2027, 4, 30), "seca"),
    (date(2026, 5, 1), "lluviosa"), (date(2026, 11, 30), "lluviosa"),
])
def test_epoca_cambia_el_1_de_diciembre_y_el_1_de_mayo(fecha, esperado):
    assert P.epoca(fecha) == esperado


def test_alturas_minimas_de_marzo_son_las_mas_bajas():
    assert P.alturas_minimas(3) == (25, 15)
    assert min(v[0] for v in P.ALTURAS_MES.values()) == 25


def test_mes_invalido_genera_error():
    with pytest.raises(ValueError):
        P.alturas_minimas(13)


def test_backlog_suma_49_puntos():
    assert sum(P.PUNTOS_HU.values()) == 49
