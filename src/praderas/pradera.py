"""Indicadores de la pradera: descanso, semáforo de salida, ingreso y carga.

Las funciones de este módulo son "puras": reciben datos y devuelven un
resultado sin leer archivos ni modificar nada. Así cada regla se prueba sola
(pruebas unitarias) y luego se combina en el motor (prueba integrada).
"""

from __future__ import annotations

from dataclasses import dataclass
from collections import Counter
from datetime import date, timedelta
from typing import Iterable, Optional

import pandas as pd

from . import parametros as P
from .datos import Registro


# --- Reglas individuales ------------------------------------------------------

def inicio_descanso(dias: int, fecha_reingreso: date) -> date:
    """Día en que empezó el descanso: el reingreso menos los días de descanso."""
    return fecha_reingreso - timedelta(days=int(dias))


def clasificar_descanso(dias: float, fecha_reingreso: date) -> str:
    """Clasifica el descanso con los límites de la época en que EMPEZÓ.

    La época sale de ``parametros.epoca_descanso`` (corte el 25-nov y el 25-abr).
    Lluviosa: < 30 Insuficiente, 30-49 Adecuado, >= 50 Excesivo.
    Seca:     < 45 Insuficiente, 45-64 Adecuado, >= 65 Excesivo.
    """
    if dias is None or dias < 0:
        raise ValueError("El descanso debe ser un número de días mayor o igual a 0.")
    return clasificar_con_epoca(dias, P.epoca_descanso(inicio_descanso(dias, fecha_reingreso)))


def clasificar_con_epoca(dias: float, epoca: str) -> str:
    """Compara los días de descanso con los límites de una época dada."""
    minimo, alerta_largo = P.DESCANSO_EPOCA[epoca]
    if dias < minimo:
        return P.DESCANSO_INSUFICIENTE
    if dias >= alerta_largo:
        return P.DESCANSO_EXCESIVO
    return P.DESCANSO_ADECUADO


def semaforo_salida(altura_salida: Optional[float], altura_min: float) -> Optional[str]:
    """OK si la salida cumple el mínimo; AMARILLO hasta 2 cm por debajo; ROJO más abajo."""
    if altura_salida is None:
        return None
    if altura_salida >= altura_min:
        return "OK"
    if altura_salida >= altura_min - P.MARGEN_AMARILLO_SALIDA_CM:
        return "AMARILLO"
    return "ROJO"


def ingreso_bajo(altura_ingreso: Optional[float], altura_min_ingreso: float) -> bool:
    """True si el ganado entró con el pasto por debajo de la altura mínima del mes."""
    return altura_ingreso is not None and altura_ingreso < altura_min_ingreso


def carga_ugg_ha(n_animales: float, peso_kg: float, area_ha: float) -> float:
    """Carga animal en UGG/ha: (animales x peso / 450) / área útil."""
    if area_ha is None or area_ha <= 0:
        raise ValueError("El área útil debe ser mayor que 0 para calcular la carga.")
    return round(n_animales * peso_kg / P.KG_POR_UGG / area_ha, 3)


# --- Ocupaciones y descansos a partir de la historia --------------------------

@dataclass
class Ocupacion:
    """Tiempo que un lote estuvo dentro de un potrero."""

    potrero: str
    lote: str
    entrada: date
    salida: Optional[date]        # None: el lote sigue en el potrero
    id_registro: str


def _orden(r: Registro) -> tuple:
    return (r.fecha, r.hora.isoformat() if r.hora else "99:99", r.n)


def construir_ocupaciones(historia: Iterable[Registro]) -> list[Ocupacion]:
    """Arma las ocupaciones de cada lote: entra en una fecha y sale con el siguiente movimiento."""
    por_lote: dict[str, list[Registro]] = {}
    for r in historia:
        if r.es_movimiento and r.fecha and r.id_lote and r.potrero_destino:
            por_lote.setdefault(r.id_lote, []).append(r)
    ocupaciones: list[Ocupacion] = []
    for lote, movimientos in por_lote.items():
        movimientos.sort(key=_orden)
        for i, mov in enumerate(movimientos):
            salida = movimientos[i + 1].fecha if i + 1 < len(movimientos) else None
            ocupaciones.append(Ocupacion(mov.potrero_destino, lote, mov.fecha, salida, mov.id_registro))
    return ocupaciones


def ocupacion_anterior(ocupaciones: list[Ocupacion], potrero: str, fecha: date) -> Optional[Ocupacion]:
    """Última ocupación del potrero que empezó antes de la fecha dada."""
    previas = [o for o in ocupaciones if o.potrero == potrero and o.entrada < fecha]
    return max(previas, key=lambda o: o.entrada) if previas else None


def descanso_previo(ocupaciones: list[Ocupacion], potrero: str, fecha: date) -> tuple[Optional[int], str]:
    """Días de descanso del potrero antes de un ingreso.

    Devuelve (días, estado), donde estado es 'calculado', 'primer_ingreso' u
    'ocupado' (el potrero todavía tenía ganado en esa fecha).
    """
    previa = ocupacion_anterior(ocupaciones, potrero, fecha)
    if previa is None:
        return None, "primer_ingreso"
    if previa.salida is None or previa.salida > fecha:
        return None, "ocupado"
    return (fecha - previa.salida).days, "calculado"


# --- Estado actual de potreros y rotaciones (insumo del mapa, HU05) -----------

def estado_potreros(historia: list[Registro], fecha_consulta: Optional[date] = None) -> pd.DataFrame:
    """Estado de cada potrero en la fecha de consulta.

    Solo se usan los movimientos hasta esa fecha (sin fecha: toda la historia).
    Para cada potrero devuelve su último descanso completo y su clasificación,
    y qué pasa ese día: "Ocupado" (el lote está adentro) o "En descanso" con
    los días que lleva descansando.
    """
    if fecha_consulta is not None:
        historia = [r for r in historia if r.fecha and r.fecha <= fecha_consulta]
    ocupaciones = construir_ocupaciones(historia)
    filas = []
    for potrero in sorted({o.potrero for o in ocupaciones}):
        propias = sorted((o for o in ocupaciones if o.potrero == potrero), key=lambda o: o.entrada)
        ultimo = None
        for anterior, siguiente in zip(propias, propias[1:]):
            if anterior.salida is not None:
                ultimo = ((siguiente.entrada - anterior.salida).days, siguiente.entrada)
        rotacion = potrero.split("-", 1)[1] if "-" in potrero else ""
        fila = {"potrero": potrero, "rotacion": rotacion, "ultimo_descanso_dias": None,
                "inicio_descanso": None, "fecha_reingreso": None, "epoca_descanso": None,
                "clasificacion": None}
        if ultimo:
            inicio = inicio_descanso(ultimo[0], ultimo[1])
            fila.update(ultimo_descanso_dias=ultimo[0], inicio_descanso=inicio,
                        fecha_reingreso=ultimo[1], epoca_descanso=P.epoca_descanso(inicio),
                        clasificacion=clasificar_descanso(ultimo[0], ultimo[1]))
        fila.update(_situacion_en_fecha(propias[-1], fecha_consulta))
        filas.append(fila)
    return pd.DataFrame(filas)


def _situacion_en_fecha(ultima: Ocupacion, fecha_consulta: Optional[date]) -> dict:
    """Qué pasa con el potrero en la fecha de consulta, según su última ocupación."""
    if ultima.salida is None:
        return {"situacion": "Ocupado", "lote": ultima.lote, "desde": ultima.entrada,
                "dias_en_descanso": None}
    dias = (fecha_consulta - ultima.salida).days if fecha_consulta else None
    return {"situacion": "En descanso", "lote": None, "desde": ultima.salida,
            "dias_en_descanso": dias}


def epoca_rotacion(epocas: Iterable[str]) -> str:
    """Época de la rotación: la de la mayoría de los descansos de sus potreros.
    Si hay empate se usa la seca, que es la más exigente."""
    conteo = Counter(epocas)
    return "seca" if conteo["seca"] >= conteo["lluviosa"] else "lluviosa"


def estado_rotaciones(potreros: pd.DataFrame) -> pd.DataFrame:
    """Vista por rotación: suma del último descanso de sus potreros / número de potreros.

    El promedio se clasifica con la época en que empezó el descanso de la
    mayoría de sus potreros (empate: seca). Sirve para rotaciones de cualquier tamaño.
    """
    con_dato = potreros.dropna(subset=["ultimo_descanso_dias"])
    filas = []
    for rotacion, grupo in con_dato.groupby("rotacion"):
        promedio = round(grupo["ultimo_descanso_dias"].sum() / len(grupo), 1)
        en_alerta = int((grupo["clasificacion"] != P.DESCANSO_ADECUADO).sum())
        epoca = epoca_rotacion(grupo["epoca_descanso"])
        filas.append({
            "rotacion": rotacion,
            "potreros": len(grupo),
            "descanso_promedio_dias": promedio,
            "epoca_descanso": epoca,
            "clasificacion": clasificar_con_epoca(promedio, epoca),
            "potreros_en_alerta": en_alerta,
        })
    columnas = ["rotacion", "potreros", "descanso_promedio_dias", "epoca_descanso",
                "clasificacion", "potreros_en_alerta"]
    return pd.DataFrame(filas, columns=columnas)
