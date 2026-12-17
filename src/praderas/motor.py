"""Motor del algoritmo: evalúa todos los registros y entrega una tabla de resultados.

Flujo:
1. La historia real (registros MV-*) se ordena por fecha y hora y se usa para
   construir las ocupaciones de cada lote, los descansos y el último destino.
2. Cada registro (real o sintético) pasa por las reglas de ``validaciones``.
3. Los casos sintéticos se evalúan contra la historia real, sin modificarla,
   para que un caso de prueba no contamine los resultados de los demás.
4. La regla de máximo dos movimientos por día se aplica al final, contando
   solo los registros que no fueron rechazados.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import replace
from datetime import date
from typing import Optional

import pandas as pd

from . import parametros as P
from . import pradera
from . import validaciones as V
from .datos import Registro, catalogo_potreros

ORDEN_SEVERIDAD = {"RECHAZO": 0, "ADVERTENCIA": 1, "ALERTA": 2, "INFO": 3}


def _clave_orden(r: Registro) -> tuple:
    return (r.fecha or date.min, r.hora.isoformat() if r.hora else "99:99", r.n)


def _ultimo_destino(historia: list[Registro], r: Registro) -> Optional[str]:
    """Último destino del lote antes del registro (según la historia real)."""
    clave = _clave_orden(r)
    previos = [h for h in historia
               if h.id_lote == r.id_lote and h.id_registro != r.id_registro and _clave_orden(h) < clave]
    return previos[-1].potrero_destino if previos else None


def _tamano_lote(historia: list[Registro], lote: Optional[str], fecha: Optional[date]) -> Optional[float]:
    """Número de animales del lote en su último movimiento hasta la fecha."""
    previos = [h for h in historia if h.id_lote == lote and h.fecha and fecha and h.fecha <= fecha]
    return previos[-1].n_animales if previos else None


def evaluar_registro(r: Registro, historia: list[Registro], ocupaciones, catalogo, lotes,
                     fecha_corte: date) -> dict:
    """Aplica todas las reglas a un registro y devuelve su fila de resultados."""
    hallazgos: list[V.Hallazgo] = []
    hallazgos += V.validar_fecha(r, fecha_corte)
    hallazgos += V.validar_hora(r)
    hallazgos += V.validar_animales(r)
    hallazgos += V.validar_parametros_mes(r)

    fila = {"descanso_dias": None, "clasificacion_descanso": None,
            "semaforo_salida": None, "carga_ugg_ha": None}

    if r.es_movimiento:
        hallazgos += V.validar_potrero(r, catalogo)
        hallazgos += V.validar_alturas(r)
        hallazgos += V.validar_datos_completos(r)
        hallazgos += V.validar_flujo(r, _ultimo_destino(historia, r))

        rechazado = any(h.severidad == "RECHAZO" for h in hallazgos)
        if not rechazado and r.fecha:
            ingreso_min, salida_min = P.alturas_minimas(r.fecha.month)
            ingreso_min = r.alerta_ingreso_cm or ingreso_min
            salida_min = r.altura_min_salida_cm or salida_min

            if pradera.ingreso_bajo(r.altura_ingreso_cm, ingreso_min):
                hallazgos.append(V.Hallazgo("INGRESO_BAJO", "ALERTA",
                                            f"Ingreso de {r.altura_ingreso_cm:g} cm, por debajo del "
                                            f"mínimo de {ingreso_min:g} cm."))

            semaforo = pradera.semaforo_salida(r.altura_salida_cm, salida_min)
            fila["semaforo_salida"] = semaforo
            if semaforo in {"AMARILLO", "ROJO"}:
                hallazgos.append(V.Hallazgo(f"SALIDA_{semaforo}", "ALERTA",
                                            f"Salida de {r.altura_salida_cm:g} cm (mínimo "
                                            f"{salida_min:g} cm): semáforo {semaforo.lower()}."))

            dias, estado = pradera.descanso_previo(ocupaciones, r.potrero_destino, r.fecha)
            if estado == "ocupado":
                hallazgos.append(V.Hallazgo("POTRERO_OCUPADO", "ADVERTENCIA",
                                            "El potrero todavía tenía ganado en esa fecha."))
            elif estado == "calculado":
                clase = pradera.clasificar_descanso(dias, r.fecha)
                fila.update(descanso_dias=dias, clasificacion_descanso=clase)
                if clase == P.DESCANSO_INSUFICIENTE:
                    hallazgos.append(V.Hallazgo("DESCANSO_INSUFICIENTE", "ALERTA",
                                                f"{clase}: {dias} días; el descanso empezó en época "
                                                f"{P.epoca_descanso(pradera.inicio_descanso(dias, r.fecha))}."))
                elif clase == P.DESCANSO_EXCESIVO:
                    hallazgos.append(V.Hallazgo("DESCANSO_EXCESIVO", "ALERTA",
                                                f"{clase}: {dias} días en época {P.epoca(r.fecha)}."))

            if r.n_animales and r.peso_promedio_kg and r.area_util_ha:
                fila["carga_ugg_ha"] = pradera.carga_ugg_ha(r.n_animales, r.peso_promedio_kg, r.area_util_ha)
    else:
        hallazgos += V.validar_ajuste(r, _tamano_lote(historia, r.id_lote, r.fecha), lotes)

    fila.update({
        "n": r.n, "id_registro": r.id_registro, "tipo_registro": r.tipo_registro,
        "fecha": r.fecha, "hora": r.hora.strftime("%H:%M") if r.hora else None,
        "rotacion": r.rotacion, "id_lote": r.id_lote, "potrero_destino": r.potrero_destino,
        "n_animales": r.n_animales, "es_sintetico": r.es_sintetico,
        "caso_esperado": r.caso_esperado, "_hallazgos": hallazgos,
    })
    return fila


def _aplicar_maximo_diario(filas: list[dict], registros: list[Registro]) -> None:
    """Marca los movimientos de los días con más de MAX_MOVIMIENTOS_DIA movimientos.

    Los registros reales se cuentan entre sí; un caso sintético se cuenta junto
    con los reales y los demás sintéticos de su mismo día.
    """
    aceptados = [(f, r) for f, r in zip(filas, registros)
                 if r.es_movimiento and r.fecha
                 and not any(h.severidad == "RECHAZO" for h in f["_hallazgos"])]
    reales = Counter(r.fecha for _, r in aceptados if not r.es_sintetico)
    sinteticos = Counter(r.fecha for _, r in aceptados if r.es_sintetico)
    for fila, r in aceptados:
        total = reales[r.fecha] + (sinteticos[r.fecha] if r.es_sintetico else 0)
        if total > P.MAX_MOVIMIENTOS_DIA:
            fila["_hallazgos"].append(V.Hallazgo(
                "MAX_MOVIMIENTOS_DIA", "ADVERTENCIA",
                f"{total} movimientos el mismo día (máximo {P.MAX_MOVIMIENTOS_DIA})."))


def evaluar(registros: list[Registro], fecha_corte: date = P.FECHA_CORTE_PRUEBAS) -> pd.DataFrame:
    """Evalúa todos los registros y devuelve una tabla con indicadores y hallazgos."""
    historia = sorted((r for r in registros if not r.es_sintetico and r.es_movimiento), key=_clave_orden)
    ocupaciones = pradera.construir_ocupaciones(historia)
    catalogo = catalogo_potreros(registros)
    lotes = {r.id_lote for r in historia if r.id_lote}

    # El área útil sale del catálogo cuando el registro no la trae (así lo hará la app).
    registros = [replace(r, area_util_ha=catalogo[r.potrero_destino])
                 if r.es_movimiento and r.area_util_ha is None and r.potrero_destino in catalogo else r
                 for r in registros]
    filas = [evaluar_registro(r, historia, ocupaciones, catalogo, lotes, fecha_corte) for r in registros]
    _aplicar_maximo_diario(filas, registros)

    for fila in filas:
        hallazgos = sorted(fila.pop("_hallazgos"), key=lambda h: ORDEN_SEVERIDAD[h.severidad])
        fila["codigos"] = ";".join(h.codigo for h in hallazgos)
        fila["severidad"] = hallazgos[0].severidad if hallazgos else "OK"
        fila["aceptado"] = not any(h.severidad == "RECHAZO" for h in hallazgos)
        fila["mensajes"] = " | ".join(h.mensaje for h in hallazgos)
    columnas = ["n", "id_registro", "tipo_registro", "fecha", "hora", "rotacion", "id_lote",
                "potrero_destino", "n_animales", "descanso_dias", "clasificacion_descanso",
                "semaforo_salida", "carga_ugg_ha", "severidad", "aceptado", "codigos",
                "mensajes", "es_sintetico", "caso_esperado"]
    return pd.DataFrame(filas)[columnas]


def resumen(resultados: pd.DataFrame) -> dict:
    """Conteos para el informe: registros por severidad y por código."""
    codigos = Counter(c for fila in resultados["codigos"] for c in fila.split(";") if c)
    return {
        "registros": len(resultados),
        "aceptados": int(resultados["aceptado"].sum()),
        "rechazados": int((~resultados["aceptado"]).sum()),
        "por_severidad": resultados["severidad"].value_counts().to_dict(),
        "por_codigo": dict(codigos.most_common()),
    }
