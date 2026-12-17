"""Lectura y limpieza de los archivos de entrada.

Convierte cada fila del data set en un objeto ``Registro`` con tipos claros
(fechas como ``date``, números como ``float`` o ``int``) y con ``None`` donde
el dato no existe ("Sin dato", celdas vacías o textos que no se pueden leer).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, time
from pathlib import Path
from typing import Optional

import pandas as pd

VACIOS = {"", "sin dato", "—", "-", "nan", "none"}


def _texto(valor) -> Optional[str]:
    if valor is None or (isinstance(valor, float) and pd.isna(valor)):
        return None
    texto = str(valor).strip()
    return None if texto.lower() in VACIOS else texto


def _numero(valor) -> Optional[float]:
    texto = _texto(valor)
    if texto is None:
        return None
    try:
        return float(texto.replace(",", "."))
    except ValueError:
        return None


def _fecha(valor) -> Optional[date]:
    texto = _texto(valor)
    if texto is None:
        return None
    try:
        return datetime.strptime(texto[:10], "%Y-%m-%d").date()
    except ValueError:
        return None


def _hora(valor) -> Optional[time]:
    texto = _texto(valor)
    if texto is None:
        return None
    try:
        return datetime.strptime(texto[:5], "%H:%M").time()
    except ValueError:
        return None


@dataclass
class Registro:
    """Una fila del data set: un movimiento o un ajuste de lote."""

    n: int
    id_registro: str
    tipo_registro: str                 # "Movimiento" o "Ajuste"
    fecha: Optional[date]
    hora: Optional[time]
    id_finca: Optional[str]
    rotacion: Optional[str]
    id_lote: Optional[str]
    id_potrero: Optional[str]
    area_util_ha: Optional[float]
    potrero_origen: Optional[str]
    potrero_destino: Optional[str]
    n_animales: Optional[float]
    tipo_animal: Optional[str]
    altura_ingreso_cm: Optional[float]
    altura_control_d4_cm: Optional[float]
    altura_control_d8_cm: Optional[float]
    altura_salida_cm: Optional[float]
    mes: Optional[int]
    altura_min_salida_cm: Optional[float]
    alerta_ingreso_cm: Optional[float]
    peso_promedio_kg: Optional[float]
    fecha_pesaje: Optional[date]
    motivo_ajuste: Optional[str]
    lote_contraparte: Optional[str]
    codigo_registrador: Optional[str]
    conteo_verificacion: Optional[float]
    fuente: str = ""
    caso_esperado: str = ""

    @property
    def es_movimiento(self) -> bool:
        return self.tipo_registro.lower() == "movimiento"

    @property
    def es_sintetico(self) -> bool:
        """Casos creados solo para probar (no forman parte de la historia real)."""
        return not self.id_registro.startswith("MV-")


def fila_a_registro(fila: dict) -> Registro:
    """Convierte un diccionario (una fila del CSV) en un ``Registro``."""
    mes = _numero(fila.get("mes"))
    return Registro(
        n=int(_numero(fila.get("n")) or 0),
        id_registro=_texto(fila.get("id_registro")) or "",
        tipo_registro=_texto(fila.get("tipo_registro")) or "Movimiento",
        fecha=_fecha(fila.get("fecha")),
        hora=_hora(fila.get("hora")),
        id_finca=_texto(fila.get("id_finca")),
        rotacion=_texto(fila.get("rotacion")),
        id_lote=_texto(fila.get("id_lote")),
        id_potrero=_texto(fila.get("id_potrero")),
        area_util_ha=_numero(fila.get("area_util_ha")),
        potrero_origen=_texto(fila.get("potrero_origen")),
        potrero_destino=_texto(fila.get("potrero_destino")),
        n_animales=_numero(fila.get("n_animales")),
        tipo_animal=_texto(fila.get("tipo_animal")),
        altura_ingreso_cm=_numero(fila.get("altura_ingreso_cm")),
        altura_control_d4_cm=_numero(fila.get("altura_control_d4_cm")),
        altura_control_d8_cm=_numero(fila.get("altura_control_d8_cm")),
        altura_salida_cm=_numero(fila.get("altura_salida_cm")),
        mes=int(mes) if mes is not None else None,
        altura_min_salida_cm=_numero(fila.get("altura_min_salida_cm")),
        alerta_ingreso_cm=_numero(fila.get("alerta_ingreso_cm")),
        peso_promedio_kg=_numero(fila.get("peso_promedio_kg")),
        fecha_pesaje=_fecha(fila.get("fecha_pesaje")),
        motivo_ajuste=_texto(fila.get("motivo_ajuste")),
        lote_contraparte=_texto(fila.get("lote_contraparte")),
        codigo_registrador=_texto(fila.get("codigo_registrador")),
        conteo_verificacion=_numero(fila.get("conteo_verificacion")),
        fuente=_texto(fila.get("fuente")) or "",
        caso_esperado=_texto(fila.get("caso_esperado")) or "",
    )


def cargar_dataset(ruta: str | Path) -> list[Registro]:
    """Lee el data set de prueba y devuelve la lista de registros."""
    ruta = Path(ruta)
    if not ruta.exists():
        raise FileNotFoundError(f"No se encontró el archivo: {ruta}")
    tabla = pd.read_csv(ruta, dtype=str, keep_default_na=False)
    if tabla.empty:
        raise ValueError("El archivo no contiene registros.")
    return [fila_a_registro(fila) for fila in tabla.to_dict("records")]


def catalogo_potreros(registros: list[Registro]) -> dict[str, float]:
    """Catálogo de potreros (id -> área útil) a partir de la historia real."""
    catalogo: dict[str, float] = {}
    for r in registros:
        if not r.es_sintetico and r.id_potrero and r.area_util_ha:
            catalogo.setdefault(r.id_potrero, r.area_util_ha)
    return catalogo


def cargar_tabla(ruta: str | Path, columnas_fecha: tuple[str, ...] = ()) -> pd.DataFrame:
    """Lee un CSV auxiliar (backlog, registro diario, pesajes) con sus fechas."""
    tabla = pd.read_csv(ruta)
    for columna in columnas_fecha:
        tabla[columna] = pd.to_datetime(tabla[columna], errors="coerce").dt.date
    return tabla
