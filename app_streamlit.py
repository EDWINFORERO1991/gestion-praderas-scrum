"""Visualizaciones básicas del seguimiento del proyecto y de la pradera.

Ejecutar con:  streamlit run app_streamlit.py
"""

from __future__ import annotations

import sys
from datetime import date
from pathlib import Path

import pandas as pd
import pydeck as pdk
import streamlit as st

RAIZ = Path(__file__).parent
sys.path.insert(0, str(RAIZ / "src"))

from praderas import parametros as P  # noqa: E402
from praderas import mapa, pradera, seguimiento  # noqa: E402
from praderas.datos import cargar_dataset, cargar_tabla  # noqa: E402
from praderas.motor import evaluar  # noqa: E402

DATOS = RAIZ / "datos"
COLOR = {P.DESCANSO_INSUFICIENTE: "🔴", P.DESCANSO_ADECUADO: "🟢", P.DESCANSO_EXCESIVO: "🟡"}


@st.cache_data
def rango_de_fechas() -> tuple[date, date]:
    """Primer y último movimiento real: límites del selector de fecha."""
    fechas = [r.fecha for r in cargar_dataset(DATOS / "dataset_prueba.csv") if not r.es_sintetico and r.fecha]
    return min(fechas), max(fechas)


@st.cache_data
def cargar_todo(fecha_consulta: date):
    registros = cargar_dataset(DATOS / "dataset_prueba.csv")
    resultados = evaluar(registros)
    potreros = pradera.estado_potreros([r for r in registros if not r.es_sintetico], fecha_consulta)
    rotaciones = pradera.estado_rotaciones(potreros)
    backlog = cargar_tabla(DATOS / "sprint_backlog.csv", ("fecha_terminacion",))
    registro = cargar_tabla(DATOS / "registro_diario.csv", ("fecha",))
    tabla_bd = seguimiento.burndown(backlog, registro, P.SPRINT_1)
    metricas = seguimiento.metricas_sprint(backlog, registro, P.PUNTOS_HU)
    cambios = seguimiento.cambios_backlog(backlog, P.PUNTOS_HU)
    impedimentos = cargar_tabla(DATOS / "impedimentos.csv", ("fecha",))
    return resultados, potreros, rotaciones, tabla_bd, metricas, cambios, impedimentos


def vista_sprint(tabla_bd: pd.DataFrame, metricas: dict, cambios: pd.DataFrame, impedimentos: pd.DataFrame):
    st.subheader("Seguimiento del Sprint 1 (30-nov al 12-dic-2026)")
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


def bateria_html(rotacion: str, dias: float, nivel: float, clasificacion: str) -> str:
    """Barra tipo batería de celular: se llena hasta el mínimo de descanso de la época."""
    r, g, b = mapa.COLOR_RGB.get(clasificacion, mapa.COLOR_SIN_DATO)
    return (
        f"<div style='margin:4px 0'><b>{rotacion}</b> · {dias:.1f} días"
        f"<div style='display:flex;align-items:center;gap:3px'>"
        f"<div style='width:180px;height:18px;border:2px solid #555;border-radius:4px;padding:1px'>"
        f"<div style='width:{nivel*100:.0f}%;height:100%;background:rgb({r},{g},{b});border-radius:2px'></div>"
        f"</div><div style='width:4px;height:8px;background:#555;border-radius:1px'></div>"
        f"<span style='font-size:0.8em;margin-left:6px'>{nivel*100:.0f} % del mínimo</span></div></div>"
    )


def vista_mapa(rotaciones: pd.DataFrame, potreros: pd.DataFrame):
    st.subheader("Mapa semaforizado del descanso")
    eleccion = st.radio("Ver el color", ["Por rotación", "Por potrero"], horizontal=True)
    vista = mapa.VISTA_ROTACION if eleccion == "Por rotación" else mapa.VISTA_POTRERO
    capa = mapa.colorear(mapa.cargar_geojson(DATOS / "potreros_pg01.geojson"), potreros, rotaciones, vista)
    perimetro = mapa.cargar_geojson(DATOS / "perimetro_pg01.geojson")
    lat, lon = mapa.centro_mapa(capa)
    ocupados = {"type": "FeatureCollection",
                "features": [f for f in capa["features"] if f["properties"]["ancho_borde"] > 1]}
    etiquetas = [{"texto": f["properties"]["potrero"].replace("PE", ""),
                  "posicion": f["properties"]["centroide"]} for f in capa["features"]]

    capas = [
        pdk.Layer("GeoJsonLayer", perimetro, stroked=True, filled=False,
                  get_line_color=[60, 60, 60], line_width_min_pixels=2),
        pdk.Layer("GeoJsonLayer", capa, pickable=True, stroked=True, filled=True,
                  get_fill_color="properties.color", get_line_color=[255, 255, 255],
                  line_width_min_pixels=1, auto_highlight=True),
        pdk.Layer("GeoJsonLayer", ocupados, stroked=True, filled=False,
                  get_line_color=mapa.BORDE_OCUPADO, line_width_min_pixels=3),
        pdk.Layer("TextLayer", etiquetas, get_position="posicion", get_text="texto",
                  get_size=12, get_color=[20, 20, 20]),
    ]
    tooltip = {"html": (
        "<b>{potrero}</b> · rotación {rotacion}<br/>"
        "Área del polígono: {area_poligono_ha} ha<br/>"
        "En la fecha de consulta: {situacion}<br/>"
        "Último descanso completo: {descanso_dias} días, del {inicio_descanso} al {fecha_reingreso} (época {epoca_descanso})<br/>"
        "Potrero: {clasificacion_potrero}<br/>"
        "Rotación: {descanso_rotacion_dias} días · {clasificacion_rotacion}")}
    st.pydeck_chart(pdk.Deck(layers=capas, tooltip=tooltip, map_style="light",
                             initial_view_state=pdk.ViewState(latitude=lat, longitude=lon, zoom=13.5)))
    st.caption("🔴 Descanso Insuficiente (sobrepastoreo) · 🟢 Adecuado · 🟡 Excesivo (subpastoreo) · "
               "⚪ Sin descanso completo a esa fecha. Borde negro: el lote está adentro ese día. "
               "Pase el cursor por un potrero para ver su detalle.")

    st.markdown("**Batería de descanso por rotación** (llena = alcanzó el mínimo de la época en que empezó el descanso)")
    for fila in rotaciones.itertuples():
        nivel = mapa.nivel_bateria(fila.descanso_promedio_dias, fila.epoca_descanso)
        st.markdown(bateria_html(fila.rotacion, fila.descanso_promedio_dias, nivel, fila.clasificacion),
                    unsafe_allow_html=True)


def vista_pradera(rotaciones: pd.DataFrame, potreros: pd.DataFrame):
    st.subheader("Estado del descanso")
    st.caption("Rotación: suma del último descanso de sus potreros ÷ número de potreros, "
               "clasificada con la época en que empezó el descanso de la mayoría de sus potreros.")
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
    primera, ultima = rango_de_fechas()
    fecha_consulta = st.sidebar.date_input("Fecha de consulta", value=ultima,
                                           min_value=primera, max_value=ultima)
    st.sidebar.caption("El mapa y las tablas muestran el estado de cada potrero ese día, "
                       "con los movimientos registrados hasta esa fecha.")
    st.sidebar.markdown("**Regla de la época del descanso**")
    st.sidebar.caption("El descanso se juzga con la época del día en que empezó (salida del lote): "
                       "desde el 25-nov con los límites de la época seca (45/65 días) y desde el "
                       "25-abr con los de la lluviosa (30/50 días).")
    resultados, potreros, rotaciones, tabla_bd, metricas, cambios, impedimentos = cargar_todo(fecha_consulta)

    pestana_sprint, pestana_mapa, pestana_pradera, pestana_registros = st.tabs(["Sprint", "Mapa", "Pradera", "Registros"])
    with pestana_sprint:
        vista_sprint(tabla_bd, metricas, cambios, impedimentos)
    with pestana_mapa:
        vista_mapa(rotaciones, potreros)
    with pestana_pradera:
        vista_pradera(rotaciones, potreros)
    with pestana_registros:
        vista_registros(resultados)


if __name__ == "__main__":
    main()
