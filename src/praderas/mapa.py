"""Mapa semaforizado de la pradera (HU05).

Une los polígonos de los potreros (GeoJSON) con el estado del descanso que
calcula el módulo ``pradera``. No dibuja nada: prepara los datos para que la
app los muestre. Así la lógica del mapa se prueba sin abrir Streamlit.

Dos vistas, como se definió en la Actividad 04:
- "rotacion": todos los potreros de una rotación toman el color de la rotación
  (promedio del último descanso de sus potreros, clasificado con la época).
- "potrero": cada potrero toma el color de su propio último descanso.
"""

from __future__ import annotations

import copy
import json
import math
from pathlib import Path

import pandas as pd

from . import parametros as P

VISTA_ROTACION = "rotacion"
VISTA_POTRERO = "potrero"

# Colores RGB del semáforo del descanso.
COLOR_RGB = {
    P.DESCANSO_INSUFICIENTE: [215, 48, 39],   # rojo: sobrepastoreo
    P.DESCANSO_ADECUADO: [26, 152, 80],       # verde: pastoreo óptimo
    P.DESCANSO_EXCESIVO: [254, 196, 79],      # amarillo: subpastoreo
}
COLOR_SIN_DATO = [160, 160, 160]              # gris: potrero sin estado calculado
BORDE_OCUPADO = [20, 20, 20]                  # borde negro: el lote está adentro
BORDE_LIBRE = [255, 255, 255]
SIN_DATO = "Sin dato"


def cargar_geojson(ruta: str | Path) -> dict:
    """Lee un archivo GeoJSON y verifica que sea una colección de polígonos."""
    with open(ruta, encoding="utf-8") as archivo:
        datos = json.load(archivo)
    if datos.get("type") != "FeatureCollection":
        raise ValueError("El archivo no es un FeatureCollection de GeoJSON.")
    for elemento in datos["features"]:
        if elemento["geometry"]["type"] != "Polygon":
            raise ValueError(f"Geometría no soportada: {elemento['geometry']['type']}")
    return datos


def area_ha(anillo: list[list[float]]) -> float:
    """Área de un polígono en hectáreas (fórmula del área de Gauss sobre una
    proyección local; suficiente para potreros de pocas hectáreas)."""
    radio = 6_371_008.8
    lat0 = math.radians(sum(p[1] for p in anillo) / len(anillo))
    xy = [(math.radians(lon) * radio * math.cos(lat0), math.radians(lat) * radio)
          for lon, lat in anillo]
    doble_area = sum(x1 * y2 - x2 * y1 for (x1, y1), (x2, y2) in zip(xy, xy[1:] + xy[:1]))
    return abs(doble_area) / 2 / 10_000


def centroide(anillo: list[list[float]]) -> list[float]:
    """Punto medio de los vértices; sirve para ubicar la etiqueta del potrero."""
    puntos = anillo[:-1] if anillo[0] == anillo[-1] else anillo
    return [sum(p[0] for p in puntos) / len(puntos), sum(p[1] for p in puntos) / len(puntos)]


def centro_mapa(geojson: dict) -> tuple[float, float]:
    """Latitud y longitud del centro de todos los polígonos."""
    lons = [p[0] for f in geojson["features"] for p in f["geometry"]["coordinates"][0]]
    lats = [p[1] for f in geojson["features"] for p in f["geometry"]["coordinates"][0]]
    return (min(lats) + max(lats)) / 2, (min(lons) + max(lons)) / 2


def colorear(geojson: dict, potreros: pd.DataFrame, rotaciones: pd.DataFrame,
             vista: str = VISTA_POTRERO) -> dict:
    """Devuelve una copia del GeoJSON con el estado y el color de cada potrero.

    Cada polígono recibe en ``properties``: área del polígono, último descanso,
    fecha de reingreso, clasificación del potrero, descanso promedio y
    clasificación de su rotación, y el color según la vista elegida.
    """
    if vista not in (VISTA_ROTACION, VISTA_POTRERO):
        raise ValueError(f"Vista desconocida: {vista}")
    por_potrero = potreros.set_index("potrero").to_dict("index")
    por_rotacion = rotaciones.set_index("rotacion").to_dict("index")
    salida = copy.deepcopy(geojson)
    for elemento in salida["features"]:
        props = elemento["properties"]
        anillo = elemento["geometry"]["coordinates"][0]
        estado_p = por_potrero.get(props["potrero"])
        estado_r = por_rotacion.get(props["rotacion"])
        props["area_poligono_ha"] = round(area_ha(anillo), 2)
        props["centroide"] = centroide(anillo)
        props["descanso_dias"] = _texto(estado_p, "ultimo_descanso_dias")
        props["inicio_descanso"] = _texto(estado_p, "inicio_descanso")
        props["fecha_reingreso"] = _texto(estado_p, "fecha_reingreso")
        props["epoca_descanso"] = _texto(estado_p, "epoca_descanso")
        props["clasificacion_potrero"] = _texto(estado_p, "clasificacion")
        props["descanso_rotacion_dias"] = _texto(estado_r, "descanso_promedio_dias")
        props["clasificacion_rotacion"] = _texto(estado_r, "clasificacion")
        props["situacion"] = _situacion(estado_p)
        ocupado = bool(estado_p) and estado_p.get("situacion") == "Ocupado"
        props["borde"] = BORDE_OCUPADO if ocupado else BORDE_LIBRE
        props["ancho_borde"] = 3 if ocupado else 1
        clave = "clasificacion_rotacion" if vista == VISTA_ROTACION else "clasificacion_potrero"
        props["clasificacion"] = props[clave]
        props["color"] = COLOR_RGB.get(props["clasificacion"], COLOR_SIN_DATO) + [190]
    return salida


def nivel_bateria(descanso_dias: float, epoca: str) -> float:
    """Llenado de la "batería" de una rotación: descanso actual frente al
    mínimo adecuado de la época del descanso (1.0 = alcanzó el mínimo)."""
    minimo, _ = P.DESCANSO_EPOCA[epoca]
    return max(0.0, min(1.0, descanso_dias / minimo))


def _situacion(estado: dict | None) -> str:
    """Texto de lo que pasa con el potrero en la fecha de consulta."""
    if not estado or not estado.get("situacion"):
        return SIN_DATO
    if estado["situacion"] == "Ocupado":
        return f"Ocupado por {estado['lote']} desde {estado['desde']}"
    dias = estado.get("dias_en_descanso")
    if dias is None or pd.isna(dias):
        return f"En descanso desde {estado['desde']}"
    return f"En descanso desde {estado['desde']} ({int(dias)} días)"


def _texto(estado: dict | None, campo: str) -> str:
    valor = estado.get(campo) if estado else None
    if valor is None or (not isinstance(valor, str) and pd.isna(valor)):
        return SIN_DATO
    return str(estado[campo])
