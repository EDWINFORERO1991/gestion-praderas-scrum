"""Prueba integrada del módulo de la pradera con los 115 registros del data set.

Recorre el camino completo: lectura del CSV -> catálogo -> historia ->
validaciones -> indicadores -> resultado, y compara cada registro con el
resultado esperado de la Matriz de Data Prueba (Actividad 04).
"""

import pytest

from praderas import parametros as P
from praderas import pradera
from praderas.casos import verificar
from praderas.datos import cargar_dataset
from praderas.motor import evaluar, resumen
from conftest import DATOS

REGISTROS = cargar_dataset(DATOS / "dataset_prueba.csv")
RESULTADOS = evaluar(REGISTROS).set_index("id_registro")


def test_el_data_set_tiene_115_registros():
    assert len(REGISTROS) == 115
    assert len(RESULTADOS) == 115


@pytest.mark.parametrize("registro", REGISTROS, ids=[r.id_registro for r in REGISTROS])
def test_cada_registro_cumple_su_resultado_esperado(registro):
    fila = RESULTADOS.loc[registro.id_registro]
    cumple, faltan, sobran = verificar(fila["codigos"], registro.caso_esperado)
    assert cumple, (f"{registro.id_registro}: esperado '{registro.caso_esperado}'. "
                    f"Faltan {sorted(faltan)}; sobran {sorted(sobran)}; obtenidos {fila['codigos']}")


def test_ningun_registro_real_se_rechaza():
    reales = RESULTADOS[~RESULTADOS["es_sintetico"]]
    assert reales["aceptado"].all()


def test_los_errores_graves_se_rechazan():
    rechazados = set(RESULTADOS[~RESULTADOS["aceptado"]].index)
    assert {"SIN-01", "SIN-02", "SIN-03", "SIN-05", "SIN-06", "SIN-07", "SIN-17", "SIN-25"} <= rechazados


def test_resumen_cuenta_todo():
    r = resumen(RESULTADOS.reset_index())
    assert r["aceptados"] + r["rechazados"] == 115
    assert r["por_codigo"]["DESCANSO_INSUFICIENTE"] >= 16


def test_estado_de_rotaciones_en_epoca_seca():
    historia = [r for r in REGISTROS if not r.es_sintetico]
    potreros = pradera.estado_potreros(historia)
    rotaciones = pradera.estado_rotaciones(potreros, P.FECHA_CORTE_PRUEBAS.replace(year=2026, month=12, day=15))
    assert len(potreros) == 16 and len(rotaciones) == 4
    # Con 4 potreros y 12 días de ocupación el descanso (~36 d) no alcanza los 45 d de la época seca.
    assert (rotaciones["clasificacion"] == P.DESCANSO_INSUFICIENTE).all()
