"""Parámetros del modelo de manejo de la pradera y del seguimiento Scrum.

Todos los valores de esta sección fueron definidos por el propietario del
producto (ingeniero agrónomo) y están documentados en el plan del proyecto
(Actividad 04, Restricciones 3 a 6 y Tabla 18). Cambiar un parámetro aquí
cambia el comportamiento de todo el algoritmo, sin tocar la lógica.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, time

# --- Época del año -----------------------------------------------------------
# Época seca: 1 de diciembre a 30 de abril. Época lluviosa: 1 de mayo a 30 de
# noviembre.
MESES_SECA = {12, 1, 2, 3, 4}

# --- Alturas mínimas por mes (cm) ------------------------------------------
# mes: (altura mínima de ingreso, altura mínima de salida)
ALTURAS_MES: dict[int, tuple[float, float]] = {
    1: (29, 17), 2: (27, 16), 3: (25, 15), 4: (30, 17),
    5: (35, 20), 6: (35, 20), 7: (35, 20), 8: (35, 20),
    9: (35, 20), 10: (35, 20), 11: (33, 19), 12: (31, 18),
}

# Semáforo de salida: amarillo entre (mínimo - 2) y el mínimo; rojo por debajo.
MARGEN_AMARILLO_SALIDA_CM = 2

# --- Descanso (días) por época ----------------------------------------------
# (mínimo, alerta de descanso largo)
DESCANSO_EPOCA = {"lluviosa": (30, 50), "seca": (45, 65)}

# Nombres oficiales de la clasificación del descanso.
DESCANSO_INSUFICIENTE = "Descanso Insuficiente (Sobrepastoreo)"
DESCANSO_ADECUADO = "Descanso Adecuado (Pastoreo Óptimo)"
DESCANSO_EXCESIVO = "Descanso Excesivo (Subpastoreo)"

# --- Reglas de registro -----------------------------------------------------
ALTURA_MAXIMA_CM = 100          # una altura mayor se considera error de digitación
MAX_MOVIMIENTOS_DIA = 2         # máximo dos rotaciones movidas por día
FRANJAS_MOVIMIENTO = ((time(6, 0), time(8, 0)), (time(9, 0), time(11, 0)))
KG_POR_UGG = 450                # 1 UGG = 450 kg de peso vivo

# Fecha de corte de las pruebas: horizonte del plan (fin de la época seca
# 2026-2027). En producción se usa la fecha del día en que corre el algoritmo.
FECHA_CORTE_PRUEBAS = date(2027, 4, 30)

# --- Motivos de ajuste de lote ----------------------------------------------
MOTIVOS_SALIDA = {"muerte", "venta", "salida del predio", "salida del predio (época seca)"}
MOTIVOS_ENTRADA = {"compra", "nacimiento"}
MOTIVOS_TRASLADO = {"traslado a otro lote"}
MOTIVOS_RECLASIFICACION = {"reclasificación", "reclasificacion"}


# Época que se usa para juzgar un descanso: la del día en que el lote SALE del
# potrero (inicio del descanso), con un corte anticipado de 6 días. Así un
# descanso que empezó con lluvia no se juzga con la regla de la época seca solo
# porque el reingreso cae después del 1-dic (evita la falsa alarma del cambio
# de época). Definido por el propietario del producto el 16-dic-2026.
INICIO_DESCANSO_SECA = (11, 25)       # (mes, día): desde el 25-nov se juzga con seca
INICIO_DESCANSO_LLUVIOSA = (4, 25)    # desde el 25-abr se juzga con lluviosa


def epoca_descanso(inicio: date) -> str:
    """Época con la que se juzga un descanso según el día en que empezó."""
    mes_dia = (inicio.month, inicio.day)
    if mes_dia >= INICIO_DESCANSO_SECA or mes_dia < INICIO_DESCANSO_LLUVIOSA:
        return "seca"
    return "lluviosa"


def epoca(fecha: date) -> str:
    """Devuelve 'seca' o 'lluviosa' según el mes de la fecha."""
    return "seca" if fecha.month in MESES_SECA else "lluviosa"


def alturas_minimas(mes: int) -> tuple[float, float]:
    """Altura mínima de ingreso y de salida (cm) para un mes del 1 al 12."""
    if mes not in ALTURAS_MES:
        raise ValueError(f"Mes fuera de rango: {mes}")
    return ALTURAS_MES[mes]


@dataclass(frozen=True)
class CalendarioSprint:
    """Datos de un Sprint para construir su Burndown Chart."""

    numero: int
    inicio: date
    fin: date                      # último día hábil del Sprint
    capacidad_h: float
    festivos: tuple[date, ...] = ()
    dias_habiles_semana: tuple[int, ...] = (0, 1, 2, 3, 4, 5)  # lunes a sábado


SPRINT_1 = CalendarioSprint(
    numero=1,
    inicio=date(2026, 11, 30),
    fin=date(2026, 12, 12),
    capacidad_h=20,
    festivos=(date(2026, 12, 8),),
)

# Puntos de historia comprometidos en el Sprint 1 (Tabla 8 del plan).
PUNTOS_HU = {"HU01": 5, "HU02": 8, "HU03": 8, "HU04": 5,
             "HU05": 13, "HU06": 3, "HU07": 2, "HU08": 5}
