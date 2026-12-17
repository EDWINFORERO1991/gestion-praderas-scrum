"""Pruebas del mapa semaforizado (HU05): unitarias con un cuadrado de prueba
e integradas con los 16 polígonos reales de la finca PG01."""

import pandas as pd
import pytest

from praderas import mapa as M
from praderas import parametros as P
from praderas import pradera
from conftest import DATOS


# Cuadrado de 100 m x 100 m (1 ha) cerca del ecuador.
LADO = 100 / 111_320
CUADRADO = [[0, 0], [LADO, 0], [LADO, LADO], [0, LADO], [0, 0]]


def _geojson(*potreros):
    return {"type": "FeatureCollection", "features": [
        {"type": "Feature", "properties": {"potrero": p, "rotacion": p.split("-")[1]},
         "geometry": {"type": "Polygon", "coordinates": [CUADRADO]}} for p in potreros]}


POTREROS = pd.DataFrame([
    {"potrero": "P1-R01PE", "rotacion": "R01PE", "ultimo_descanso_dias": 38,
     "inicio_descanso": "2026-10-17", "fecha_reingreso": "2026-11-24", "epoca_descanso": "lluviosa",
     "clasificacion": P.DESCANSO_ADECUADO},
    {"potrero": "P2-R01PE", "rotacion": "R01PE", "ultimo_descanso_dias": 20,
     "inicio_descanso": "2026-11-16", "fecha_reingreso": "2026-12-06", "epoca_descanso": "lluviosa",
     "clasificacion": P.DESCANSO_INSUFICIENTE},
])
ROTACIONES = pd.DataFrame([
    {"rotacion": "R01PE", "potreros": 2, "descanso_promedio_dias": 29.0,
     "clasificacion": P.DESCANSO_INSUFICIENTE, "potreros_en_alerta": 1},
])


# --- Unitarias ---------------------------------------------------------------


def test_area_de_un_cuadrado_de_una_hectarea():
    assert M.area_ha(CUADRADO) == pytest.approx(1.0, rel=0.01)


def test_centroide_ignora_el_vertice_que_cierra_el_anillo():
    assert M.centroide(CUADRADO) == pytest.approx([LADO / 2, LADO / 2])


def test_vista_potrero_usa_el_color_de_cada_potrero():
    salida = M.colorear(_geojson("P1-R01PE", "P2-R01PE"), POTREROS, ROTACIONES, M.VISTA_POTRERO)
    colores = [f["properties"]["color"][:3] for f in salida["features"]]
    assert colores == [M.COLOR_RGB[P.DESCANSO_ADECUADO], M.COLOR_RGB[P.DESCANSO_INSUFICIENTE]]


def test_vista_rotacion_pinta_todos_los_potreros_con_el_color_de_la_rotacion():
    salida = M.colorear(_geojson("P1-R01PE", "P2-R01PE"), POTREROS, ROTACIONES, M.VISTA_ROTACION)
    colores = {tuple(f["properties"]["color"][:3]) for f in salida["features"]}
    assert colores == {tuple(M.COLOR_RGB[P.DESCANSO_INSUFICIENTE])}


def test_potrero_sin_estado_queda_gris_y_sin_dato():
    salida = M.colorear(_geojson("P3-R01PE"), POTREROS, ROTACIONES, M.VISTA_POTRERO)
    props = salida["features"][0]["properties"]
    assert props["color"][:3] == M.COLOR_SIN_DATO
    assert props["descanso_dias"] == M.SIN_DATO


def test_colorear_no_modifica_el_geojson_original():
    original = _geojson("P1-R01PE")
    M.colorear(original, POTREROS, ROTACIONES)
    assert "color" not in original["features"][0]["properties"]


def test_vista_desconocida_se_rechaza():
    with pytest.raises(ValueError):
        M.colorear(_geojson("P1-R01PE"), POTREROS, ROTACIONES, "finca")


@pytest.mark.parametrize("dias, epoca, esperado", [
    (45, "seca", 1.0),         # alcanzó el mínimo de 45 días
    (36, "seca", 0.8),         # 36 / 45
    (15, "lluviosa", 0.5),     # 15 / 30
    (80, "lluviosa", 1.0),     # nunca pasa de lleno
])


def test_nivel_de_la_bateria_de_descanso(dias, epoca, esperado):
    assert M.nivel_bateria(dias, epoca) == pytest.approx(esperado)


# --- Integradas con los polígonos reales -----------------------------------


@pytest.fixture(scope="module")


def poligonos():
    return M.cargar_geojson(DATOS / "potreros_pg01.geojson")


def test_hay_un_poligono_por_cada_potrero_del_dataset(poligonos, registros):
    en_mapa = {f["properties"]["potrero"] for f in poligonos["features"]}
    en_datos = {r.id_potrero for r in registros if not r.es_sintetico and r.id_potrero}
    assert en_mapa == en_datos
    assert len(en_mapa) == 16


def test_area_util_del_catalogo_no_supera_el_area_del_poligono(poligonos, registros):
    area_util = {r.id_potrero: r.area_util_ha for r in registros
                 if not r.es_sintetico and r.area_util_ha}
    for elemento in poligonos["features"]:
        potrero = elemento["properties"]["potrero"]
        area_poligono = M.area_ha(elemento["geometry"]["coordinates"][0])
        assert area_util[potrero] <= area_poligono, potrero


def test_mapa_completo_con_el_estado_calculado(poligonos, registros):
    reales = [r for r in registros if not r.es_sintetico]
    potreros = pradera.estado_potreros(reales)
    rotaciones = pradera.estado_rotaciones(potreros)
    for vista in (M.VISTA_POTRERO, M.VISTA_ROTACION):
        salida = M.colorear(poligonos, potreros, rotaciones, vista)
        for elemento in salida["features"]:
            props = elemento["properties"]
            assert props["clasificacion"] != M.SIN_DATO, props["potrero"]
            assert props["color"][:3] == M.COLOR_RGB[props["clasificacion"]]
    # Sin falsa alarma por el cambio de época: las cuatro rotaciones quedan en verde.
    salida = M.colorear(poligonos, potreros, rotaciones, M.VISTA_ROTACION)
    assert {f["properties"]["clasificacion"] for f in salida["features"]} == {P.DESCANSO_ADECUADO}


def test_perimetro_contiene_el_centro_de_los_potreros(poligonos):
    perimetro = M.cargar_geojson(DATOS / "perimetro_pg01.geojson")
    anillo = perimetro["features"][0]["geometry"]["coordinates"][0]
    lat, lon = M.centro_mapa(poligonos)
    lons = [p[0] for p in anillo]
    lats = [p[1] for p in anillo]
    assert min(lons) <= lon <= max(lons) and min(lats) <= lat <= max(lats)


def test_potrero_ocupado_lleva_borde_negro_y_texto_de_situacion():
    potreros = POTREROS.assign(situacion=["Ocupado", "En descanso"], lote=["L-R01", None],
                               desde=["2026-12-06", "2026-12-06"], dias_en_descanso=[None, 9])
    salida = M.colorear(_geojson("P1-R01PE", "P2-R01PE"), potreros, ROTACIONES)
    ocupado, libre = (f["properties"] for f in salida["features"])
    assert ocupado["borde"] == M.BORDE_OCUPADO and ocupado["ancho_borde"] == 3
    assert ocupado["situacion"] == "Ocupado por L-R01 desde 2026-12-06"
    assert libre["borde"] == M.BORDE_LIBRE
    assert libre["situacion"] == "En descanso desde 2026-12-06 (9 días)"
