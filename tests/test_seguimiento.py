"""Pruebas unitarias del seguimiento Scrum (Burndown, velocidad, backlog)."""

from datetime import date

import pandas as pd

from praderas import seguimiento as S
from praderas.parametros import SPRINT_1, CalendarioSprint


def test_sprint_1_tiene_11_dias_habiles():
    dias = S.dias_habiles(SPRINT_1)
    assert len(dias) == 11
    assert date(2026, 12, 8) not in dias     # festivo
    assert date(2026, 12, 6) not in dias     # domingo


def _mini_sprint():
    cal = CalendarioSprint(numero=9, inicio=date(2026, 6, 1), fin=date(2026, 6, 4), capacidad_h=6)
    backlog = pd.DataFrame({
        "codigo": ["A", "B", "C"], "hu": ["HU01", "HU01", "HU02"],
        "estimado_h": [2, 2, 2], "real_h": [3, 2, None],
        "estado": ["Done", "Done", "To Do"],
        "fecha_terminacion": [date(2026, 6, 2), date(2026, 6, 3), None],
        "responsable": ["X", "X", "X"],
    })
    registro = pd.DataFrame({"fecha": [date(2026, 6, 1), date(2026, 6, 2), date(2026, 6, 3)],
                             "codigo": ["A", "A", "B"], "horas": [1, 2, 2], "responsable": ["X"] * 3})
    return cal, backlog, registro


def test_burndown_solo_baja_cuando_la_tarea_esta_en_done():
    cal, backlog, registro = _mini_sprint()
    tabla = S.burndown(backlog, registro, cal)
    assert list(tabla["tpf"]) == [6, 4, 2, 2]          # el día 1 se trabajó pero no se terminó nada
    assert list(tabla["esfuerzo_acum"]) == [1, 3, 5, 5]
    assert list(tabla["ideal"]) == [4.5, 3.0, 1.5, 0.0]


def test_velocidad_cuenta_solo_historias_completas():
    _, backlog, _ = _mini_sprint()
    assert S.velocidad(backlog, {"HU01": 5, "HU02": 3}) == 5


def test_metricas_y_desviacion():
    _, backlog, registro = _mini_sprint()
    m = S.metricas_sprint(backlog, registro, {"HU01": 5, "HU02": 3})
    assert m["avance_porcentual"] == 66.7
    assert m["desviacion_h"] == 1          # A tomó 3 h y se estimó en 2
    assert m["puntos_comprometidos"] == 8


def test_cambios_del_backlog_al_cierre():
    _, backlog, _ = _mini_sprint()
    cambios = S.cambios_backlog(backlog, {"HU01": 5, "HU02": 3}).set_index("hu")
    assert cambios.at["HU01", "decision"] == "Terminada"
    assert cambios.at["HU02", "decision"] == "Vuelve al Product Backlog"


def test_comparar_backlogs_detecta_nuevas_retiradas_y_cambios():
    antes = pd.DataFrame({"hu": ["HU01", "HU02", "HU03"], "puntos": [5, 8, 8]})
    despues = pd.DataFrame({"hu": ["HU01", "HU02a", "HU03"], "puntos": [5, 5, 13]})
    cambios = S.comparar_backlogs(antes, despues).set_index("hu")["cambio"].to_dict()
    assert cambios == {"HU02": "Retirada", "HU02a": "Nueva", "HU03": "Modificada"}


def test_sprints_restantes():
    assert S.sprints_restantes(31, 5) == 7
    assert S.sprints_restantes(10, 0) is None


def test_recomendaciones_ante_un_sprint_atrasado():
    cal, backlog, registro = _mini_sprint()
    tabla = S.burndown(backlog, registro, cal)
    m = S.metricas_sprint(backlog, registro, {"HU01": 5, "HU02": 3})
    recos = " ".join(S.recomendaciones(m, tabla, impedimentos_abiertos=1))
    assert "pendientes" in recos and "velocidad" in recos and "impedimento" in recos
