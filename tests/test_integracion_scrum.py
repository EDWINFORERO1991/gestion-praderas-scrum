"""Prueba integrada del seguimiento Scrum y de la ejecución completa del programa."""

import pandas as pd
import pytest

from praderas import parametros as P
from praderas import seguimiento as S
from praderas.datos import cargar_tabla
from praderas.reporte import ejecutar
from conftest import DATOS


def test_burndown_reproduce_la_plantilla_de_excel(sprint_backlog, registro_diario):
    calculado = S.burndown(sprint_backlog, registro_diario, P.SPRINT_1)
    excel = cargar_tabla(DATOS / "burndown_excel_referencia.csv", ("fecha",))
    assert list(calculado["fecha"]) == list(excel["fecha"])
    for columna in ["tpi", "tdia", "tpf", "horas_dia", "esfuerzo_acum"]:
        assert list(calculado[columna]) == list(excel[columna]), columna
    assert calculado["ideal"].round(3).tolist() == pytest.approx(excel["ideal"].round(3).tolist(), abs=1e-3)


def test_metricas_del_sprint_1(sprint_backlog, registro_diario):
    m = S.metricas_sprint(sprint_backlog, registro_diario, P.PUNTOS_HU)
    assert (m["tareas_terminadas"], m["tareas_totales"]) == (4, 10)
    assert (m["horas_estimadas_terminadas"], m["horas_pendientes"], m["horas_reales"]) == (8, 12, 11)
    assert (m["velocidad"], m["puntos_comprometidos"]) == (5, 12)


def test_ejecucion_completa_genera_todas_las_salidas(tmp_path):
    info = ejecutar(DATOS, tmp_path, grafico=True)
    for archivo in ["resultados_registros.csv", "estado_potreros.csv", "estado_rotaciones.csv",
                    "burndown_sprint1.csv", "burndown_sprint1.png", "cambios_backlog_sprint1.csv",
                    "reporte.md"]:
        assert (tmp_path / archivo).exists(), archivo
    assert info["casos_que_cumplen"] == 115
    assert info["sprints_restantes_al_ritmo_actual"] == 7
    exportado = pd.read_csv(tmp_path / "resultados_registros.csv")
    assert len(exportado) == 115 and "codigos" in exportado.columns   # exportación CSV (HU07)
