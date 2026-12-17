"""Pruebas unitarias de las reglas de la pradera (descanso, salida, ingreso, carga)."""

from datetime import date, timedelta

import pandas as pd
import pytest

from praderas import parametros as P
from praderas import pradera

LLUVIA, SECA = date(2026, 6, 1), date(2026, 12, 15)


def _reingreso(inicio: date, dias: int) -> date:
    return inicio + timedelta(days=dias)


@pytest.mark.parametrize("dias, inicio, esperado", [
    (29, LLUVIA, P.DESCANSO_INSUFICIENTE),   # límite inferior lluvioso
    (30, LLUVIA, P.DESCANSO_ADECUADO),
    (49, LLUVIA, P.DESCANSO_ADECUADO),
    (50, LLUVIA, P.DESCANSO_EXCESIVO),       # alerta de descanso largo
    (44, SECA, P.DESCANSO_INSUFICIENTE),     # límite inferior seco
    (45, SECA, P.DESCANSO_ADECUADO),
    (64, SECA, P.DESCANSO_ADECUADO),
    (65, SECA, P.DESCANSO_EXCESIVO),
])
def test_clasificar_descanso_en_los_limites(dias, inicio, esperado):
    assert pradera.clasificar_descanso(dias, _reingreso(inicio, dias)) == esperado


@pytest.mark.parametrize("inicio, esperado", [
    (date(2026, 11, 24), "lluviosa"),        # último día que se juzga con lluviosa
    (date(2026, 11, 25), "seca"),            # corte anticipado de la época seca
    (date(2027, 1, 15), "seca"),
    (date(2027, 4, 24), "seca"),             # último día que se juzga con seca
    (date(2027, 4, 25), "lluviosa"),         # corte anticipado de la época lluviosa
])
def test_epoca_del_descanso_segun_el_dia_en_que_empieza(inicio, esperado):
    assert P.epoca_descanso(inicio) == esperado


def test_descanso_que_empieza_en_lluvia_no_alarma_al_pasar_al_1_de_diciembre():
    # Salió el 24-nov y reingresa el 30-dic: 36 días juzgados con la época lluviosa.
    assert pradera.clasificar_descanso(36, date(2026, 12, 30)) == P.DESCANSO_ADECUADO
    # Salió el 25-nov y reingresa el 31-dic: ya se juzga con la época seca.
    assert pradera.clasificar_descanso(36, date(2026, 12, 31)) == P.DESCANSO_INSUFICIENTE


def test_descanso_negativo_genera_error():
    with pytest.raises(ValueError):
        pradera.clasificar_descanso(-1, LLUVIA)


@pytest.mark.parametrize("salida, esperado", [
    (20, "OK"), (19.9, "AMARILLO"), (18, "AMARILLO"), (17.9, "ROJO"), (None, None),
])
def test_semaforo_de_salida_con_minimo_de_20(salida, esperado):
    assert pradera.semaforo_salida(salida, 20) == esperado


def test_ingreso_igual_al_minimo_no_es_alerta():
    assert pradera.ingreso_bajo(25, 25) is False
    assert pradera.ingreso_bajo(24.9, 25) is True
    assert pradera.ingreso_bajo(None, 25) is False


def test_carga_ugg_por_hectarea():
    # 40 vacas de 450 kg = 40 UGG en 8 ha = 5 UGG/ha
    assert pradera.carga_ugg_ha(40, 450, 8) == 5.0


def test_carga_con_area_cero_genera_error():
    with pytest.raises(ValueError):
        pradera.carga_ugg_ha(40, 450, 0)


def _ocupaciones(nuevo_registro):
    historia = [
        nuevo_registro(n=1, id_registro="MV-1", fecha="2026-05-01", potrero_origen="", potrero_destino="P1-R01PE"),
        nuevo_registro(n=2, id_registro="MV-2", fecha="2026-05-13", potrero_origen="P1-R01PE", potrero_destino="P2-R01PE"),
        nuevo_registro(n=3, id_registro="MV-3", fecha="2026-06-20", potrero_origen="P2-R01PE", potrero_destino="P1-R01PE"),
    ]
    return pradera.construir_ocupaciones(historia)


def test_ocupaciones_salen_con_el_siguiente_movimiento(nuevo_registro):
    ocupaciones = _ocupaciones(nuevo_registro)
    assert ocupaciones[0].salida == date(2026, 5, 13)
    assert ocupaciones[-1].salida is None  # el lote sigue en el último potrero


def test_descanso_previo(nuevo_registro):
    ocupaciones = _ocupaciones(nuevo_registro)
    # P1 salió el 13-may y vuelve a entrar el 20-jun: 38 días
    assert pradera.descanso_previo(ocupaciones, "P1-R01PE", date(2026, 6, 20)) == (38, "calculado")
    assert pradera.descanso_previo(ocupaciones, "P3-R01PE", date(2026, 6, 20)) == (None, "primer_ingreso")
    assert pradera.descanso_previo(ocupaciones, "P2-R01PE", date(2026, 6, 1)) == (None, "ocupado")


def test_rotacion_promedia_el_ultimo_descanso_de_sus_potreros():
    potreros = pd.DataFrame({
        "potrero": ["P1", "P2", "P3", "P4"], "rotacion": ["R01"] * 4,
        "ultimo_descanso_dias": [25, 38, 42, 55],
        "epoca_descanso": ["lluviosa"] * 4,
        "clasificacion": [P.DESCANSO_INSUFICIENTE, P.DESCANSO_ADECUADO,
                          P.DESCANSO_ADECUADO, P.DESCANSO_EXCESIVO],
    })
    fila = pradera.estado_rotaciones(potreros).iloc[0]
    assert fila["descanso_promedio_dias"] == 40.0          # (25 + 38 + 42 + 55) / 4
    assert fila["clasificacion"] == P.DESCANSO_ADECUADO    # el promedio esconde dos potreros
    assert fila["potreros_en_alerta"] == 2                 # por eso existe la vista por potrero


def test_rotacion_de_16_potreros():
    potreros = pd.DataFrame({"potrero": [f"P{i}" for i in range(16)], "rotacion": ["R09"] * 16,
                             "ultimo_descanso_dias": [40] * 16, "epoca_descanso": ["lluviosa"] * 16,
                             "clasificacion": [P.DESCANSO_ADECUADO] * 16})
    assert pradera.estado_rotaciones(potreros).iloc[0]["potreros"] == 16


@pytest.mark.parametrize("epocas, esperada", [
    (["lluviosa", "lluviosa", "lluviosa", "seca"], "lluviosa"),   # mayoría
    (["seca", "seca", "seca", "lluviosa"], "seca"),
    (["seca", "seca", "lluviosa", "lluviosa"], "seca"),           # empate: la más exigente
])
def test_epoca_de_la_rotacion_es_la_de_la_mayoria(epocas, esperada):
    assert pradera.epoca_rotacion(epocas) == esperada
