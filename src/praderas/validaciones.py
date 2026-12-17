"""Reglas de validación de cada registro.

Cada regla devuelve un ``Hallazgo`` con un código, una severidad y un mensaje
en lenguaje de campo. Severidades:

* RECHAZO: el registro no se acepta (dato imposible o que rompe el cálculo).
* ADVERTENCIA: se acepta, pero hay que justificar o completar el dato.
* ALERTA: alerta de manejo de la pradera (descanso, altura de ingreso o salida).
* INFO: dato informativo (por ejemplo, el tipo de ajuste).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Optional

from . import parametros as P
from .datos import Registro

SEVERIDADES = ("RECHAZO", "ADVERTENCIA", "ALERTA", "INFO")


@dataclass(frozen=True)
class Hallazgo:
    codigo: str
    severidad: str
    mensaje: str


def _h(codigo: str, severidad: str, mensaje: str) -> Hallazgo:
    if severidad not in SEVERIDADES:
        raise ValueError(f"Severidad desconocida: {severidad}")
    return Hallazgo(codigo, severidad, mensaje)


# --- Reglas comunes a movimientos y ajustes ----------------------------------

def validar_fecha(r: Registro, fecha_corte: date) -> list[Hallazgo]:
    if r.fecha is None:
        return [_h("FECHA_FALTANTE", "RECHAZO", "El registro no tiene fecha.")]
    hallazgos = []
    if r.fecha > fecha_corte:
        hallazgos.append(_h("FECHA_FUTURA", "RECHAZO",
                            f"Fecha {r.fecha} posterior a la fecha de corte {fecha_corte}."))
    if r.fecha.weekday() == 6:
        hallazgos.append(_h("DOMINGO", "ADVERTENCIA",
                            "Movimiento en domingo: registrar la justificación."))
    return hallazgos


def validar_hora(r: Registro) -> list[Hallazgo]:
    if r.hora is None:
        return [_h("HORA_SIN_DATO", "INFO", "El registro no tiene hora.")]
    if not any(inicio <= r.hora <= fin for inicio, fin in P.FRANJAS_MOVIMIENTO):
        return [_h("HORA_FUERA_FRANJA", "ADVERTENCIA",
                   f"Hora {r.hora:%H:%M} fuera de las franjas 06:00-08:00 y 09:00-11:00.")]
    return []


def validar_animales(r: Registro) -> list[Hallazgo]:
    hallazgos = []
    if r.n_animales is not None and r.n_animales < 0:
        hallazgos.append(_h("ANIMALES_NEGATIVOS", "RECHAZO", "El número de animales es negativo."))
    if (r.conteo_verificacion is not None and r.n_animales is not None
            and r.conteo_verificacion != r.n_animales):
        hallazgos.append(_h("CONTEO_DIFERENTE", "ADVERTENCIA",
                            f"El técnico contó {r.conteo_verificacion:g} y se registraron "
                            f"{r.n_animales:g}: verificar."))
    return hallazgos


def validar_parametros_mes(r: Registro) -> list[Hallazgo]:
    """Los parámetros del registro (V13-V15) deben coincidir con la tabla mensual."""
    if r.mes is None:
        return []
    if r.fecha is not None and r.mes != r.fecha.month:
        return [_h("PARAMETRO_INCONSISTENTE", "ADVERTENCIA",
                   f"El mes del registro ({r.mes}) no coincide con la fecha ({r.fecha}).")]
    ingreso, salida = P.alturas_minimas(r.mes)
    if ((r.alerta_ingreso_cm is not None and r.alerta_ingreso_cm != ingreso)
            or (r.altura_min_salida_cm is not None and r.altura_min_salida_cm != salida)):
        return [_h("PARAMETRO_INCONSISTENTE", "ADVERTENCIA",
                   f"Las alturas mínimas del registro no coinciden con las del mes {r.mes}.")]
    return []


# --- Reglas de movimientos ---------------------------------------------------

def validar_potrero(r: Registro, catalogo: dict[str, float]) -> list[Hallazgo]:
    hallazgos = []
    if r.potrero_destino not in catalogo:
        hallazgos.append(_h("POTRERO_INEXISTENTE", "RECHAZO",
                            f"El potrero {r.potrero_destino} no existe en el catálogo."))
    elif r.area_util_ha is None or r.area_util_ha <= 0:
        hallazgos.append(_h("AREA_CERO", "RECHAZO",
                            "El área útil es 0: no se puede calcular la carga (división por cero)."))
    if r.potrero_origen and r.potrero_origen == r.potrero_destino:
        hallazgos.append(_h("ORIGEN_IGUAL_DESTINO", "RECHAZO",
                            "El potrero de origen es igual al de destino."))
    return hallazgos


def validar_alturas(r: Registro) -> list[Hallazgo]:
    alturas = [r.altura_ingreso_cm, r.altura_control_d4_cm, r.altura_control_d8_cm, r.altura_salida_cm]
    medidas = [a for a in alturas if a is not None]
    hallazgos = []
    if any(a < 0 for a in medidas):
        hallazgos.append(_h("ALTURA_NEGATIVA", "RECHAZO", "Hay una altura negativa."))
    if any(a > P.ALTURA_MAXIMA_CM for a in medidas):
        hallazgos.append(_h("ALTURA_FUERA_RANGO", "RECHAZO",
                            f"Hay una altura mayor que {P.ALTURA_MAXIMA_CM} cm."))
    if (r.altura_ingreso_cm is not None and r.altura_salida_cm is not None
            and r.altura_salida_cm > r.altura_ingreso_cm):
        hallazgos.append(_h("SALIDA_MAYOR_INGRESO", "ADVERTENCIA",
                            "La altura de salida es mayor que la de ingreso."))
    return hallazgos


def validar_datos_completos(r: Registro) -> list[Hallazgo]:
    faltantes = []
    if r.altura_ingreso_cm is None:
        faltantes.append("altura de ingreso")
    if r.peso_promedio_kg is None or r.fecha_pesaje is None:
        faltantes.append("pesaje")
    hallazgos = []
    if faltantes:
        hallazgos.append(_h("DATO_FALTANTE", "ADVERTENCIA", "Falta: " + ", ".join(faltantes) + "."))
    if r.n_animales == 0:
        hallazgos.append(_h("CARGA_CERO", "ADVERTENCIA", "0 animales: la carga queda en 0."))
    if r.fecha_pesaje and r.fecha and r.fecha_pesaje > r.fecha:
        hallazgos.append(_h("PESAJE_POSTERIOR", "ADVERTENCIA",
                            "La fecha del pesaje es posterior al movimiento."))
    return hallazgos


def validar_flujo(r: Registro, ultimo_destino: Optional[str]) -> list[Hallazgo]:
    """El origen debe ser el último destino del mismo lote."""
    if ultimo_destino is None:
        return [_h("PRIMER_INGRESO", "INFO", "Primer ingreso del lote: no hay origen previo.")]
    if r.potrero_origen and r.potrero_origen != ultimo_destino:
        return [_h("FLUJO_INCONSISTENTE", "ADVERTENCIA",
                   f"El origen ({r.potrero_origen}) no coincide con el último destino del lote "
                   f"({ultimo_destino}): pedir justificación.")]
    return []


# --- Reglas de ajustes de lote -----------------------------------------------

def tipo_ajuste(motivo: Optional[str]) -> Optional[str]:
    """Clasifica el motivo del ajuste en SALIDA, ENTRADA, TRASLADO o RECLASIFICACION."""
    m = (motivo or "").strip().lower()
    if m in P.MOTIVOS_SALIDA:
        return "SALIDA"
    if m in P.MOTIVOS_ENTRADA:
        return "ENTRADA"
    if m in P.MOTIVOS_TRASLADO:
        return "TRASLADO"
    if m in P.MOTIVOS_RECLASIFICACION:
        return "RECLASIFICACION"
    return None


def validar_ajuste(r: Registro, tamano_lote: Optional[float], lotes: set[str]) -> list[Hallazgo]:
    tipo = tipo_ajuste(r.motivo_ajuste)
    if tipo is None:
        return [_h("MOTIVO_DESCONOCIDO", "ADVERTENCIA", f"Motivo de ajuste no reconocido: {r.motivo_ajuste}.")]
    efecto = {"SALIDA": "el total del proyecto baja", "ENTRADA": "el total del proyecto sube",
              "TRASLADO": "el balance cuadra: sale de un lote y entra a otro",
              "RECLASIFICACION": "cambia el tipo de animal, no la cantidad"}[tipo]
    hallazgos = [_h(f"AJUSTE_{tipo}", "INFO", f"Ajuste de {r.n_animales:g} animales: {efecto}.")]
    if tipo in {"SALIDA", "TRASLADO"} and tamano_lote is not None and (r.n_animales or 0) > tamano_lote:
        hallazgos.append(_h("AJUSTE_EXCEDE_LOTE", "RECHAZO",
                            f"Salen {r.n_animales:g} animales de un lote de {tamano_lote:g}."))
    if tipo == "TRASLADO" and r.lote_contraparte not in lotes:
        hallazgos.append(_h("LOTE_INEXISTENTE", "RECHAZO",
                            f"El lote de destino {r.lote_contraparte} no existe."))
    return hallazgos
