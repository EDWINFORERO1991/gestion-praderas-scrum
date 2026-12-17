"""Prueba integrada del módulo de la pradera con los 115 registros del data set.

Recorre el camino completo: lectura del CSV -> catálogo -> historia ->
validaciones -> indicadores -> resultado, y compara cada registro con el
resultado esperado de la Matriz de Data Prueba (Actividad 04).
"""

from datetime import date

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
    assert r["por_codigo"]["DESCANSO_INSUFICIENTE"] == 8   # solo descansos cortos reales, sin falsa alarma


def test_estado_de_rotaciones_al_cambio_de_epoca():
    historia = [r for r in REGISTROS if not r.es_sintetico]
    potreros = pradera.estado_potreros(historia)
    rotaciones = pradera.estado_rotaciones(potreros)
    assert len(potreros) == 16 and len(rotaciones) == 4
    # Los 16 últimos descansos empezaron entre el 6-oct y el 24-nov: se juzgan con la
    # época lluviosa y sus 36 a 41 días son adecuados, aunque el reingreso sea en diciembre.
    assert (potreros["epoca_descanso"] == "lluviosa").all()
    assert (potreros["clasificacion"] == P.DESCANSO_ADECUADO).all()
    assert (rotaciones["clasificacion"] == P.DESCANSO_ADECUADO).all()


# --- Estado en una fecha de consulta (mapa de la HU05) ------------------------

HISTORIA = [r for r in REGISTROS if not r.es_sintetico]


def test_estado_al_inicio_no_tiene_descansos_y_cuatro_potreros_ocupados():
    potreros = pradera.estado_potreros(HISTORIA, date(2026, 5, 5))
    assert potreros["ultimo_descanso_dias"].isna().all()
    assert (potreros["situacion"] == "Ocupado").sum() == 4      # un lote por rotación
    assert pradera.estado_rotaciones(potreros).empty


def test_estado_el_1_de_agosto_usa_solo_los_movimientos_hasta_esa_fecha():
    potreros = pradera.estado_potreros(HISTORIA, date(2026, 8, 1)).set_index("potrero")
    p1 = potreros.loc["P1-R01PE"]
    assert p1["ultimo_descanso_dias"] == 43 and p1["epoca_descanso"] == "lluviosa"
    assert p1["situacion"] == "En descanso" and p1["dias_en_descanso"] == 25
    assert (potreros["situacion"] == "Ocupado").sum() == 4


def test_el_estado_cambia_con_la_fecha_de_consulta():
    agosto = pradera.estado_potreros(HISTORIA, date(2026, 8, 1)).set_index("potrero")
    octubre = pradera.estado_potreros(HISTORIA, date(2026, 10, 30)).set_index("potrero")
    assert agosto.loc["P1-R01PE", "fecha_reingreso"] < octubre.loc["P1-R01PE", "fecha_reingreso"]
