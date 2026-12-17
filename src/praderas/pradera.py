"""Indicadores de la pradera: descanso, semáforo de salida, ingreso y carga.

Las funciones de este módulo son "puras": reciben datos y devuelven un
resultado sin leer archivos ni modificar nada. Así cada regla se prueba sola
(pruebas unitarias) y luego se combina en el motor (prueba integrada).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Iterable, Optional

import pandas as pd

from . import parametros as P
from .datos import Registro


# --- Reglas individuales ------------------------------------------------------

def clasificar_descanso(dias: float, fecha_reingreso: date) -> str:
    """Clasifica el descanso según la época de la fecha de reingreso.

    Lluviosa: < 30 Insuficiente, 30-49 Adecuado, >= 50 Excesivo.
    Seca:     < 45 Insuficiente, 45-64 Adecuado, >= 65 Excesivo.
    """
    if dias is None or dias < 0:
        raise ValueError("El descanso debe ser un número de días mayor o igual a 0.")
    minimo, alerta_largo = P.DESCANSO_EPOCA[P.epoca(fecha_reingreso)]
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

def estado_potreros(historia: list[Registro]) -> pd.DataFrame:
    """Último descanso completo de cada potrero y su clasificación."""
    ocupaciones = construir_ocupaciones(historia)
    filas = []
    for potrero in sorted({o.potrero for o in ocupaciones}):
        propias = sorted((o for o in ocupaciones if o.potrero == potrero), key=lambda o: o.entrada)
        ultimo = None
        for anterior, siguiente in zip(propias, propias[1:]):
            if anterior.salida is not None:
                ultimo = ((siguiente.entrada - anterior.salida).days, siguiente.entrada)
        rotacion = potrero.split("-", 1)[1] if "-" in potrero else ""
        fila = {"potrero": potrero, "rotacion": rotacion,
                "ultimo_descanso_dias": None, "fecha_reingreso": None, "clasificacion": None}
        if ultimo:
            fila.update(ultimo_descanso_dias=ultimo[0], fecha_reingreso=ultimo[1],
                        clasificacion=clasificar_descanso(ultimo[0], ultimo[1]))
        filas.append(fila)
    return pd.DataFrame(filas)


def estado_rotaciones(potreros: pd.DataFrame, fecha_referencia: date) -> pd.DataFrame:
    """Vista por rotación: suma del último descanso de sus potreros / número de potreros.

    El promedio se clasifica con los límites de la época de la fecha de
    referencia (la época actual). Sirve para rotaciones de cualquier tamaño.
    """
    con_dato = potreros.dropna(subset=["ultimo_descanso_dias"])
    filas = []
    for rotacion, grupo in con_dato.groupby("rotacion"):
        promedio = round(grupo["ultimo_descanso_dias"].sum() / len(grupo), 1)
        en_alerta = int((grupo["clasificacion"] != P.DESCANSO_ADECUADO).sum())
        filas.append({
            "rotacion": rotacion,
            "potreros": len(grupo),
            "descanso_promedio_dias": promedio,
            "clasificacion": clasificar_descanso(promedio, fecha_referencia),
            "potreros_en_alerta": en_alerta,
        })
    return pd.DataFrame(filas)
