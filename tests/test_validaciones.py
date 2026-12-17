"""Pruebas unitarias de las reglas de validación de cada registro."""

from datetime import date

from praderas import validaciones as V

CORTE = date(2027, 4, 30)
CATALOGO = {"P1-R01PE": 5.95, "P2-R01PE": 7.22}


def codigos(hallazgos):
    return {h.codigo for h in hallazgos}


def test_registro_normal_no_genera_hallazgos(nuevo_registro):
    r = nuevo_registro()
    hallazgos = (V.validar_fecha(r, CORTE) + V.validar_hora(r) + V.validar_animales(r)
                 + V.validar_parametros_mes(r) + V.validar_potrero(r, CATALOGO)
                 + V.validar_alturas(r) + V.validar_datos_completos(r))
    assert hallazgos == []


def test_fecha_futura_se_rechaza(nuevo_registro):
    h = V.validar_fecha(nuevo_registro(fecha="2027-06-01", mes=6), CORTE)
    assert ("FECHA_FUTURA", "RECHAZO") in {(x.codigo, x.severidad) for x in h}


def test_domingo_pide_justificacion(nuevo_registro):
    assert "DOMINGO" in codigos(V.validar_fecha(nuevo_registro(fecha="2026-06-14"), CORTE))


def test_franjas_horarias(nuevo_registro):
    assert V.validar_hora(nuevo_registro(hora="09:00")) == []
    assert V.validar_hora(nuevo_registro(hora="11:00")) == []
    assert "HORA_FUERA_FRANJA" in codigos(V.validar_hora(nuevo_registro(hora="08:30")))
    assert "HORA_SIN_DATO" in codigos(V.validar_hora(nuevo_registro(hora="Sin dato")))


def test_animales_negativos_y_conteo_diferente(nuevo_registro):
    assert "ANIMALES_NEGATIVOS" in codigos(V.validar_animales(nuevo_registro(n_animales=-10, conteo_verificacion=-10)))
    assert "CONTEO_DIFERENTE" in codigos(V.validar_animales(nuevo_registro(n_animales=30, conteo_verificacion=28)))


def test_parametros_del_mes_deben_coincidir(nuevo_registro):
    assert "PARAMETRO_INCONSISTENTE" in codigos(V.validar_parametros_mes(nuevo_registro(alerta_ingreso_cm=30)))
    assert "PARAMETRO_INCONSISTENTE" in codigos(V.validar_parametros_mes(nuevo_registro(mes=7)))


def test_potrero_inexistente_area_cero_y_origen_igual(nuevo_registro):
    assert "POTRERO_INEXISTENTE" in codigos(V.validar_potrero(nuevo_registro(potrero_destino="P9-R09PE"), CATALOGO))
    assert "AREA_CERO" in codigos(V.validar_potrero(nuevo_registro(area_util_ha=0), CATALOGO))
    assert "ORIGEN_IGUAL_DESTINO" in codigos(V.validar_potrero(nuevo_registro(potrero_origen="P2-R01PE"), CATALOGO))


def test_alturas_imposibles(nuevo_registro):
    assert "ALTURA_NEGATIVA" in codigos(V.validar_alturas(nuevo_registro(altura_ingreso_cm=-5)))
    assert "ALTURA_FUERA_RANGO" in codigos(V.validar_alturas(nuevo_registro(altura_ingreso_cm=150)))
    assert "SALIDA_MAYOR_INGRESO" in codigos(V.validar_alturas(nuevo_registro(altura_ingreso_cm=40, altura_salida_cm=45)))


def test_datos_faltantes_carga_cero_y_pesaje_posterior(nuevo_registro):
    assert "DATO_FALTANTE" in codigos(V.validar_datos_completos(nuevo_registro(altura_ingreso_cm="Sin dato")))
    assert "CARGA_CERO" in codigos(V.validar_datos_completos(nuevo_registro(n_animales=0)))
    assert "PESAJE_POSTERIOR" in codigos(V.validar_datos_completos(nuevo_registro(fecha_pesaje="2026-07-01")))


def test_flujo_del_lote(nuevo_registro):
    r = nuevo_registro(potrero_origen="P1-R01PE")
    assert V.validar_flujo(r, "P1-R01PE") == []
    assert "FLUJO_INCONSISTENTE" in codigos(V.validar_flujo(r, "P4-R01PE"))
    assert "PRIMER_INGRESO" in codigos(V.validar_flujo(r, None))


def test_tipos_de_ajuste():
    assert V.tipo_ajuste("Muerte") == "SALIDA"
    assert V.tipo_ajuste("Compra") == "ENTRADA"
    assert V.tipo_ajuste("Traslado a otro lote") == "TRASLADO"
    assert V.tipo_ajuste("Reclasificación") == "RECLASIFICACION"
    assert V.tipo_ajuste("Otro") is None


def test_ajuste_que_supera_el_lote_se_rechaza(nuevo_registro):
    r = nuevo_registro(tipo_registro="Ajuste", motivo_ajuste="Muerte", n_animales=40)
    assert "AJUSTE_EXCEDE_LOTE" in codigos(V.validar_ajuste(r, 28, {"L-R01"}))
    r2 = nuevo_registro(tipo_registro="Ajuste", motivo_ajuste="Muerte", n_animales=2)
    assert codigos(V.validar_ajuste(r2, 28, {"L-R01"})) == {"AJUSTE_SALIDA"}


def test_traslado_a_lote_inexistente(nuevo_registro):
    r = nuevo_registro(tipo_registro="Ajuste", motivo_ajuste="Traslado a otro lote",
                       n_animales=5, lote_contraparte="L-R99")
    assert "LOTE_INEXISTENTE" in codigos(V.validar_ajuste(r, 30, {"L-R01", "L-R02"}))
