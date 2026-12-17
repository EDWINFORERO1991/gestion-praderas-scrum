"""Traduce el "resultado esperado" de la Matriz de Data Prueba a códigos.

Cada fila del data set trae un texto como "Alerta roja: salida estimada de
17,5 cm". Este módulo lo convierte en el conjunto de códigos que el algoritmo
debe producir (requeridos) y, para los casos Normal y Límite, en los códigos
que NO debe producir (prohibidos). La prueba integrada compara ambos.
"""

from __future__ import annotations

# Códigos que indican un problema (todo lo que no es INFO).
CODIGOS_PROBLEMA = {
    "FECHA_FALTANTE", "FECHA_FUTURA", "DOMINGO", "HORA_FUERA_FRANJA", "ANIMALES_NEGATIVOS",
    "CONTEO_DIFERENTE", "PARAMETRO_INCONSISTENTE", "POTRERO_INEXISTENTE", "AREA_CERO",
    "ORIGEN_IGUAL_DESTINO", "ALTURA_NEGATIVA", "ALTURA_FUERA_RANGO", "SALIDA_MAYOR_INGRESO",
    "DATO_FALTANTE", "CARGA_CERO", "PESAJE_POSTERIOR", "FLUJO_INCONSISTENTE",
    "INGRESO_BAJO", "SALIDA_AMARILLO", "SALIDA_ROJO", "POTRERO_OCUPADO",
    "DESCANSO_INSUFICIENTE", "DESCANSO_EXCESIVO", "MAX_MOVIMIENTOS_DIA",
    "MOTIVO_DESCONOCIDO", "AJUSTE_EXCEDE_LOTE", "LOTE_INEXISTENTE",
}

# (palabra clave en el texto esperado, código que debe aparecer)
REGLAS = [
    ("rotaciones movidas el mismo día", "MAX_MOVIMIENTOS_DIA"),
    ("tercera rotación", "MAX_MOVIMIENTOS_DIA"),
    ("domingo", "DOMINGO"),
    ("descanso insuficiente", "DESCANSO_INSUFICIENTE"),
    ("alerta roja", "SALIDA_ROJO"),
    ("alerta amarilla", "SALIDA_AMARILLO"),
    ("altura de ingreso negativa", "ALTURA_NEGATIVA"),
    ("fecha futura", "FECHA_FUTURA"),
    ("área útil = 0", "AREA_CERO"),
    ("error: 0 animales", "CARGA_CERO"),
    ("animales negativo", "ANIMALES_NEGATIVOS"),
    ("no existe en el catálogo", "POTRERO_INEXISTENTE"),
    ("fuera de rango", "ALTURA_FUERA_RANGO"),
    ("salida mayor que ingreso", "SALIDA_MAYOR_INGRESO"),
    ("origen igual al destino", "ORIGEN_IGUAL_DESTINO"),
    ("pesaje posterior", "PESAJE_POSTERIOR"),
    ("datos faltantes", "DATO_FALTANTE"),
    ("el técnico contó", "CONTEO_DIFERENTE"),
    ("no coincide con el último destino", "FLUJO_INCONSISTENTE"),
    ("en un lote de", "AJUSTE_EXCEDE_LOTE"),
    ("balance cuadra", "AJUSTE_TRASLADO"),
    ("el total no cambia", "AJUSTE_TRASLADO"),
    ("total del proyecto baja", "AJUSTE_SALIDA"),
    ("carga máxima de 1 ugg/ha", "AJUSTE_SALIDA"),
    ("muerte de 2", "AJUSTE_SALIDA"),
    ("total del proyecto sube", "AJUSTE_ENTRADA"),
    ("cambia el tipo", "AJUSTE_RECLASIFICACION"),
]


def codigos_esperados(texto: str) -> tuple[set[str], set[str]]:
    """Devuelve (códigos requeridos, códigos prohibidos) para un texto esperado."""
    t = (texto or "").lower()
    requeridos = {codigo for clave, codigo in REGLAS if clave in t}
    # "ingreso X cm < Y cm": alerta de ingreso bajo.
    if t.startswith("alerta: ingreso") and "<" in t:
        requeridos.add("INGRESO_BAJO")
    prohibidos: set[str] = set()
    if t.startswith("normal"):
        prohibidos = set(CODIGOS_PROBLEMA)
    elif t.startswith("límite") and "ingreso = mínimo" in t:
        prohibidos = {"INGRESO_BAJO"}
    elif t.startswith("límite") and "segunda rotación" in t:
        prohibidos = {"HORA_FUERA_FRANJA"}
    return requeridos, prohibidos


def verificar(codigos_obtenidos: str, texto_esperado: str) -> tuple[bool, set[str], set[str]]:
    """Compara los códigos obtenidos con los esperados.

    Devuelve (cumple, códigos requeridos que faltan, códigos prohibidos que aparecieron).
    """
    obtenidos = {c for c in (codigos_obtenidos or "").split(";") if c}
    requeridos, prohibidos = codigos_esperados(texto_esperado)
    faltan = requeridos - obtenidos
    sobran = obtenidos & prohibidos
    return (not faltan and not sobran), faltan, sobran
