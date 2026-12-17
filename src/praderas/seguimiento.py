"""Seguimiento y control del Sprint con Scrum.

Calcula, a partir del Sprint Backlog y del registro diario de horas:

* el Burndown Chart (TPI, TDIA, TPF, línea ideal y línea de esfuerzo),
* la velocidad (puntos de las historias terminadas),
* las métricas de avance y desviación de las estimaciones,
* los cambios del backlog al cierre (lo que vuelve al Product Backlog),
* y recomendaciones de control para la Sprint Review y la Retrospectiva.

Regla clave: el trabajo pendiente solo baja cuando una tarea queda en Done, y
baja en sus horas ESTIMADAS; las horas reales se muestran aparte como esfuerzo.
"""

from __future__ import annotations

import math
from datetime import date, timedelta

import pandas as pd

from .parametros import CalendarioSprint

ESTADOS_TERMINADO = {"done", "hecho", "terminado", "finalizado", "completado", "cerrado"}


def dias_habiles(calendario: CalendarioSprint) -> list[date]:
    """Días hábiles del Sprint: según los días de la semana y sin festivos."""
    dias, dia = [], calendario.inicio
    while dia <= calendario.fin:
        if dia.weekday() in calendario.dias_habiles_semana and dia not in calendario.festivos:
            dias.append(dia)
        dia += timedelta(days=1)
    return dias


def _terminada(estado) -> bool:
    return str(estado).strip().lower() in ESTADOS_TERMINADO


def burndown(backlog: pd.DataFrame, registro: pd.DataFrame, calendario: CalendarioSprint) -> pd.DataFrame:
    """Tabla del Burndown Chart, un renglón por día hábil.

    backlog: codigo, estimado_h, estado, fecha_terminacion.
    registro: fecha, codigo, horas.
    """
    dias = dias_habiles(calendario)
    total = float(backlog["estimado_h"].sum())
    terminadas = backlog[backlog["estado"].map(_terminada)]
    filas, pendiente, esfuerzo = [], total, 0.0
    for i, dia in enumerate(dias, start=1):
        del_dia = registro[registro["fecha"] == dia]
        tdia = float(terminadas.loc[terminadas["fecha_terminacion"] == dia, "estimado_h"].sum())
        horas = float(del_dia["horas"].sum())
        esfuerzo += horas
        filas.append({
            "dia": i, "fecha": dia,
            "tareas_trabajadas": ", ".join(dict.fromkeys(del_dia["codigo"])) or "Sin trabajo registrado",
            "tpi": pendiente, "tdia": tdia, "tpf": pendiente - tdia,
            "ideal": round(total - total * i / len(dias), 4),
            "horas_dia": horas, "esfuerzo_acum": esfuerzo,
        })
        pendiente -= tdia
    return pd.DataFrame(filas)


def velocidad(backlog: pd.DataFrame, puntos_hu: dict[str, int]) -> int:
    """Puntos de las historias cuyas tareas del Sprint están todas en Done."""
    puntos = 0
    for hu, tareas in backlog.groupby("hu"):
        if tareas["estado"].map(_terminada).all():
            puntos += puntos_hu.get(hu, 0)
    return puntos


def metricas_sprint(backlog: pd.DataFrame, registro: pd.DataFrame, puntos_hu: dict[str, int]) -> dict:
    """Indicadores de avance del Sprint."""
    hecho = backlog["estado"].map(_terminada)
    estimado_total = float(backlog["estimado_h"].sum())
    estimado_hecho = float(backlog.loc[hecho, "estimado_h"].sum())
    real_hecho = float(backlog.loc[hecho, "real_h"].fillna(0).sum())
    comprometidos = sum(puntos_hu.get(hu, 0) for hu in backlog["hu"].unique())
    return {
        "tareas_totales": int(len(backlog)),
        "tareas_terminadas": int(hecho.sum()),
        "horas_estimadas": estimado_total,
        "horas_estimadas_terminadas": estimado_hecho,
        "horas_pendientes": estimado_total - estimado_hecho,
        "horas_reales": float(registro["horas"].sum()),
        "avance_porcentual": round(100 * estimado_hecho / estimado_total, 1) if estimado_total else 0.0,
        "desviacion_h": round(real_hecho - estimado_hecho, 2),
        "puntos_comprometidos": comprometidos,
        "velocidad": velocidad(backlog, puntos_hu),
        "horas_por_responsable": registro.groupby("responsable")["horas"].sum().to_dict(),
    }


def cambios_backlog(backlog: pd.DataFrame, puntos_hu: dict[str, int]) -> pd.DataFrame:
    """Estado de cada historia del Sprint al cierre: terminada o devuelta al Product Backlog."""
    filas = []
    for hu, tareas in backlog.groupby("hu"):
        hechas = tareas["estado"].map(_terminada)
        filas.append({
            "hu": hu, "puntos": puntos_hu.get(hu, 0),
            "tareas": int(len(tareas)), "tareas_terminadas": int(hechas.sum()),
            "horas_pendientes": float(tareas.loc[~hechas, "estimado_h"].sum()),
            "decision": "Terminada" if hechas.all() else "Vuelve al Product Backlog",
        })
    return pd.DataFrame(filas)


def comparar_backlogs(anterior: pd.DataFrame, nuevo: pd.DataFrame, clave: str = "hu") -> pd.DataFrame:
    """Compara dos versiones del Product Backlog: historias nuevas, retiradas y modificadas."""
    a, n = anterior.set_index(clave), nuevo.set_index(clave)
    filas = []
    for item in sorted(set(a.index) | set(n.index)):
        if item not in a.index:
            filas.append({clave: item, "cambio": "Nueva", "detalle": ""})
        elif item not in n.index:
            filas.append({clave: item, "cambio": "Retirada", "detalle": ""})
        else:
            campos = [c for c in a.columns if c in n.columns and str(a.at[item, c]) != str(n.at[item, c])]
            if campos:
                detalle = "; ".join(f"{c}: {a.at[item, c]} → {n.at[item, c]}" for c in campos)
                filas.append({clave: item, "cambio": "Modificada", "detalle": detalle})
    return pd.DataFrame(filas, columns=[clave, "cambio", "detalle"])


def sprints_restantes(puntos_pendientes: float, velocidad_actual: float) -> int | None:
    """Sprints que faltan al ritmo actual (None si la velocidad es 0)."""
    if velocidad_actual <= 0:
        return None
    return math.ceil(puntos_pendientes / velocidad_actual)


def recomendaciones(metricas: dict, tabla_burndown: pd.DataFrame, impedimentos_abiertos: int = 0) -> list[str]:
    """Recomendaciones de control a partir de las métricas del Sprint."""
    recos = []
    cierre = tabla_burndown.iloc[-1]
    if cierre["tpf"] > 0:
        recos.append(f"El Sprint cerró con {cierre['tpf']:g} h estimadas pendientes: "
                     "devolver esas tareas al Product Backlog y replanificarlas.")
    if metricas["velocidad"] < metricas["puntos_comprometidos"]:
        recos.append(f"La velocidad ({metricas['velocidad']} puntos) fue menor que lo comprometido "
                     f"({metricas['puntos_comprometidos']} puntos): comprometer en el próximo Sprint "
                     "según la velocidad real.")
    if metricas["desviacion_h"] > 0:
        recos.append(f"Las tareas terminadas tomaron {metricas['desviacion_h']:g} h más de lo estimado: "
                     "revisar la estimación de tareas parecidas.")
    planos = (tabla_burndown["tdia"] == 0).sum()
    if planos > len(tabla_burndown) / 2:
        recos.append(f"En {planos} de {len(tabla_burndown)} días no se terminó ninguna tarea: "
                     "dividir las tareas en partes más pequeñas y revisar los impedimentos en el Daily Scrum.")
    if impedimentos_abiertos:
        recos.append(f"Hay {impedimentos_abiertos} impedimento(s) abierto(s): asignar responsable y fecha.")
    return recos
