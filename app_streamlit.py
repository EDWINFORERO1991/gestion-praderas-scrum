"""Visualizaciones básicas del seguimiento del proyecto y de la pradera.

Ejecutar con:  streamlit run app_streamlit.py
"""

from __future__ import annotations

import sys
from datetime import date
from pathlib import Path

import pandas as pd
import streamlit as st

RAIZ = Path(__file__).parent
sys.path.insert(0, str(RAIZ / "src"))

from praderas import parametros as P  # noqa: E402
from praderas import pradera, seguimiento  # noqa: E402
from praderas.datos import cargar_dataset, cargar_tabla  # noqa: E402
from praderas.motor import evaluar  # noqa: E402

DATOS = RAIZ / "datos"
COLOR = {P.DESCANSO_INSUFICIENTE: "🔴", P.DESCANSO_ADECUADO: "🟢", P.DESCANSO_EXCESIVO: "🟡"}


@st.cache_data
def cargar_todo(fecha_referencia: date):
    registros = cargar_dataset(DATOS / "dataset_prueba.csv")
    resultados = evaluar(registros)
    potreros = pradera.estado_potreros([r for r in registros if not r.es_sintetico])
    rotaciones = pradera.estado_rotaciones(potreros, fecha_referencia)
    backlog = cargar_tabla(DATOS / "sprint_backlog.csv", ("fecha_terminacion",))
    registro = cargar_tabla(DATOS / "registro_diario.csv", ("fecha",))
    tabla_bd = seguimiento.burndown(backlog, registro, P.SPRINT_1)
    metricas = seguimiento.metricas_sprint(backlog, registro, P.PUNTOS_HU)
    cambios = seguimiento.cambios_backlog(backlog, P.PUNTOS_HU)
    impedimentos = cargar_tabla(DATOS / "impedimentos.csv", ("fecha",))
    return resultados, potreros, rotaciones, tabla_bd, metricas, cambios, impedimentos


def vista_sprint(tabla_bd: pd.DataFrame, metricas: dict, cambios: pd.DataFrame, impedimentos: pd.DataFrame):
    st.subheader("Seguimiento del Sprint 1 (30-nov al 13-dic-2026)")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Avance", f"{metricas['avance_porcentual']} %")
    c2.metric("Tareas terminadas", f"{metricas['tareas_terminadas']} de {metricas['tareas_totales']}")
    c3.metric("Velocidad", f"{metricas['velocidad']} pts",
              delta=f"{metricas['velocidad'] - metricas['puntos_comprometidos']} vs. compromiso")
    c4.metric("Horas reales", f"{metricas['horas_reales']:g} h",
              delta=f"{metricas['desviacion_h']:g} h sobre lo estimado", delta_color="inverse")

    st.markdown("**Burndown Chart**: el trabajo pendiente solo baja cuando una tarea queda en Done.")
    grafico = tabla_bd.set_index("fecha")[["ideal", "tpf", "esfuerzo_acum"]].rename(columns={
        "ideal": "Línea ideal", "tpf": "Trabajo pendiente (h)", "esfuerzo_acum": "Esfuerzo real acumulado (h)"})
    st.line_chart(grafico)

    st.markdown("**Cambios del backlog al cierre**")
    st.dataframe(cambios, hide_index=True, use_container_width=True)
    abiertos = int((impedimentos["estado"].str.lower() == "abierto").sum())
    st.markdown("**Recomendaciones para la Sprint Review y la Retrospectiva**")
    for reco in seguimiento.recomendaciones(metricas, tabla_bd, abiertos):
        st.write("• " + reco)


def vista_pradera(rotaciones: pd.DataFrame, potreros: pd.DataFrame):
    st.subheader("Estado del descanso")
    st.caption("Rotación: suma del último descanso de sus potreros ÷ número de potreros, "
               "clasificada con la época de la fecha de referencia.")
    vista = rotaciones.copy()
    vista.insert(0, "semáforo", vista["clasificacion"].map(COLOR))
    st.dataframe(vista, hide_index=True, use_container_width=True)

    st.markdown("**Por potrero** (para detectar el potrero que se degrada aunque la rotación se vea bien)")
    rotacion = st.selectbox("Rotación", sorted(potreros["rotacion"].unique()))
    detalle = potreros[potreros["rotacion"] == rotacion].copy()
    detalle.insert(0, "semáforo", detalle["clasificacion"].map(COLOR))
    st.dataframe(detalle, hide_index=True, use_container_width=True)
    st.bar_chart(detalle.set_index("potrero")["ultimo_descanso_dias"])


def vista_registros(resultados: pd.DataFrame):
    st.subheader("Validación de los 115 registros de prueba")
    c1, c2, c3 = st.columns(3)
    c1.metric("Registros", len(resultados))
    c2.metric("Aceptados", int(resultados["aceptado"].sum()))
    c3.metric("Rechazados", int((~resultados["aceptado"]).sum()))

    codigos = resultados["codigos"].str.split(";").explode()
    conteo = codigos[codigos != ""].value_counts()
    st.markdown("**Hallazgos por código**")
    st.bar_chart(conteo)

    severidades = st.multiselect("Severidad", ["RECHAZO", "ADVERTENCIA", "ALERTA", "INFO", "OK"],
                                 default=["RECHAZO", "ADVERTENCIA", "ALERTA"])
    filtrado = resultados[resultados["severidad"].isin(severidades)]
    st.dataframe(filtrado[["id_registro", "fecha", "rotacion", "potrero_destino", "severidad",
                           "codigos", "mensajes", "caso_esperado"]],
                 hide_index=True, use_container_width=True)
    st.download_button("Descargar resultados (CSV)", resultados.to_csv(index=False).encode("utf-8"),
                       file_name="resultados_registros.csv", mime="text/csv")


def main():
    st.set_page_config(page_title="Gestión inteligente de praderas", layout="wide")
    st.title("Gestión inteligente de praderas · Proyecto Ganadero 01")
    fecha_referencia = st.sidebar.date_input("Fecha de referencia", value=date(2026, 12, 15))
    st.sidebar.caption(f"Época: {P.epoca(fecha_referencia)}")
    resultados, potreros, rotaciones, tabla_bd, metricas, cambios, impedimentos = cargar_todo(fecha_referencia)

    pestana_sprint, pestana_pradera, pestana_registros = st.tabs(["Sprint", "Pradera", "Registros"])
    with pestana_sprint:
        vista_sprint(tabla_bd, metricas, cambios, impedimentos)
    with pestana_pradera:
        vista_pradera(rotaciones, potreros)
    with pestana_registros:
        vista_registros(resultados)


if __name__ == "__main__":
    main()
