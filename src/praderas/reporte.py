"""Ejecución completa y generación de salidas (CSV, gráfico y reporte en Markdown)."""

from __future__ import annotations

from datetime import date
from pathlib import Path

import pandas as pd

from . import parametros as P
from . import pradera, seguimiento
from .casos import verificar
from .datos import cargar_dataset, cargar_tabla
from .motor import evaluar, resumen


def ejecutar(carpeta_datos: str | Path, carpeta_salida: str | Path,
             fecha_corte: date = P.FECHA_CORTE_PRUEBAS,
             fecha_referencia: date = date(2026, 12, 15),
             calendario: P.CalendarioSprint = P.SPRINT_1,
             grafico: bool = True) -> dict:
    """Corre los dos módulos y guarda los resultados. Devuelve un resumen."""
    datos, salida = Path(carpeta_datos), Path(carpeta_salida)
    salida.mkdir(parents=True, exist_ok=True)

    # 1. Módulo de la pradera
    registros = cargar_dataset(datos / "dataset_prueba.csv")
    resultados = evaluar(registros, fecha_corte)
    resultados["cumple_caso_esperado"] = [verificar(c, e)[0] for c, e in
                                          zip(resultados["codigos"], resultados["caso_esperado"])]
    historia = [r for r in registros if not r.es_sintetico]
    potreros = pradera.estado_potreros(historia)
    rotaciones = pradera.estado_rotaciones(potreros, fecha_referencia)

    # 2. Módulo de seguimiento Scrum
    backlog = cargar_tabla(datos / "sprint_backlog.csv", ("fecha_terminacion",))
    registro = cargar_tabla(datos / "registro_diario.csv", ("fecha",))
    impedimentos = cargar_tabla(datos / "impedimentos.csv", ("fecha",))
    tabla_bd = seguimiento.burndown(backlog, registro, calendario)
    metricas = seguimiento.metricas_sprint(backlog, registro, P.PUNTOS_HU)
    cambios = seguimiento.cambios_backlog(backlog, P.PUNTOS_HU)
    abiertos = int((impedimentos["estado"].str.lower() == "abierto").sum())
    recos = seguimiento.recomendaciones(metricas, tabla_bd, abiertos)
    product_backlog = pd.read_csv(datos / "product_backlog.csv")
    release_1 = product_backlog[product_backlog["sprint"].astype(str).isin({"1", "2", "3"})]
    pendientes_release = int(release_1["puntos"].sum()) - metricas["velocidad"]
    faltan_sprints = seguimiento.sprints_restantes(pendientes_release, metricas["velocidad"])

    # 3. Salidas (la exportación a CSV es la HU07)
    resultados.to_csv(salida / "resultados_registros.csv", index=False)
    potreros.to_csv(salida / "estado_potreros.csv", index=False)
    rotaciones.to_csv(salida / "estado_rotaciones.csv", index=False)
    tabla_bd.to_csv(salida / "burndown_sprint1.csv", index=False)
    cambios.to_csv(salida / "cambios_backlog_sprint1.csv", index=False)
    if grafico:
        dibujar_burndown(tabla_bd, salida / "burndown_sprint1.png")

    info = {
        "pradera": resumen(resultados),
        "casos_que_cumplen": int(resultados["cumple_caso_esperado"].sum()),
        "scrum": metricas,
        "recomendaciones": recos,
        "puntos_pendientes_release_1": pendientes_release,
        "sprints_restantes_al_ritmo_actual": faltan_sprints,
    }
    escribir_reporte(info, rotaciones, cambios, salida / "reporte.md")
    return info


def dibujar_burndown(tabla: pd.DataFrame, ruta: Path) -> None:
    """Gráfico del Burndown Chart: línea ideal, trabajo pendiente y esfuerzo real."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    etiquetas = ["Inicio"] + [f.strftime("%d-%m") for f in tabla["fecha"]]
    total = tabla["tpi"].iloc[0]
    fig, ax = plt.subplots(figsize=(9, 4.5))
    ax.plot(etiquetas, [total] + list(tabla["ideal"]), "--", color="#8A8A8A", label="Línea ideal")
    ax.plot(etiquetas, [total] + list(tabla["tpf"]), "-o", color="#0B2A5B", label="Trabajo pendiente (h estimadas)")
    ax.plot(etiquetas, [0] + list(tabla["esfuerzo_acum"]), "-s", color="#D99A00", label="Esfuerzo real acumulado (h)")
    ax.set_ylabel("Horas")
    ax.set_title("Burndown Chart · Sprint 1")
    ax.grid(axis="y", alpha=0.3)
    ax.legend(frameon=False)
    plt.xticks(rotation=45)
    fig.tight_layout()
    fig.savefig(ruta, dpi=150)
    plt.close(fig)


def escribir_reporte(info: dict, rotaciones: pd.DataFrame, cambios: pd.DataFrame, ruta: Path) -> None:
    """Reporte corto en Markdown con los resultados principales."""
    p, s = info["pradera"], info["scrum"]
    lineas = [
        "# Reporte de seguimiento y control",
        "",
        "## 1. Seguimiento del Sprint 1",
        f"- Tareas terminadas: {s['tareas_terminadas']} de {s['tareas_totales']}",
        f"- Avance: {s['avance_porcentual']} % ({s['horas_estimadas_terminadas']:g} de {s['horas_estimadas']:g} h estimadas)",
        f"- Horas reales trabajadas: {s['horas_reales']:g} h",
        f"- Velocidad: {s['velocidad']} puntos de {s['puntos_comprometidos']} comprometidos",
        f"- Puntos pendientes del Release 1.0: {info['puntos_pendientes_release_1']}",
        f"- Sprints restantes al ritmo actual: {info['sprints_restantes_al_ritmo_actual']}",
        "",
        "### Cambios del backlog al cierre",
        cambios.to_markdown(index=False) if hasattr(cambios, "to_markdown") else cambios.to_string(index=False),
        "",
        "### Recomendaciones",
        *[f"{i}. {r}" for i, r in enumerate(info["recomendaciones"], start=1)],
        "",
        "## 2. Validación de la pradera",
        f"- Registros evaluados: {p['registros']} (aceptados {p['aceptados']}, rechazados {p['rechazados']})",
        f"- Casos que cumplen el resultado esperado: {info['casos_que_cumplen']} de {p['registros']}",
        "",
        "### Hallazgos por código",
        *[f"- {codigo}: {n}" for codigo, n in p["por_codigo"].items()],
        "",
        "### Estado por rotación (promedio del último descanso)",
        rotaciones.to_string(index=False),
        "",
    ]
    ruta.write_text("\n".join(lineas), encoding="utf-8")
