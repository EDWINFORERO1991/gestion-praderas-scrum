# Reglas del negocio

Los parámetros los definió el propietario del producto (ingeniero agrónomo) y están en `src/praderas/parametros.py`.

## Épocas

| Época | Desde | Hasta |
|---|---|---|
| Seca | 1 de diciembre | 30 de abril |
| Lluviosa | 1 de mayo | 30 de noviembre |

## Alturas mínimas por mes (cm)

| Mes | Ene | Feb | Mar | Abr | May–Oct | Nov | Dic |
|---|---|---|---|---|---|---|---|
| Ingreso | 29 | 27 | 25 | 30 | 35 | 33 | 31 |
| Salida | 17 | 16 | 15 | 17 | 20 | 19 | 18 |

**Semáforo de salida:** OK si la salida es mayor o igual al mínimo; AMARILLO entre el mínimo − 2 cm y el mínimo; ROJO por debajo del mínimo − 2 cm.

## Clasificación del descanso

El descanso es el número de días entre la salida del lote de un potrero y su siguiente ingreso. Se clasifica con la época del **día en que empezó** (la salida del lote), con un corte anticipado:

- Un descanso que empieza entre el **25 de noviembre y el 24 de abril** se juzga con los límites de la época seca.
- Uno que empieza entre el **25 de abril y el 24 de noviembre** se juzga con los de la época lluviosa.

Así se evita una falsa alarma: un descanso que empezó con lluvia no se juzga con la regla de la época seca solo porque el reingreso cae después del 1 de diciembre. Ejemplo: el lote sale el 24-nov y reingresa el 30-dic, con 36 días; se juzga con la época lluviosa y es adecuado.

| Época | Descanso Insuficiente (Sobrepastoreo) | Descanso Adecuado (Pastoreo Óptimo) | Descanso Excesivo (Subpastoreo) |
|---|---|---|---|
| Lluviosa | menos de 30 días | 30 a 49 días | 50 días o más |
| Seca | menos de 45 días | 45 a 64 días | 65 días o más |

**Vista por rotación:** suma del último descanso de cada potrero ÷ número de potreros, clasificada con la época en que empezó el descanso de la mayoría de sus potreros (si hay empate, la época seca, que es más exigente). Sirve para rotaciones de cualquier tamaño (4, 5 o 16 potreros). La **vista por potrero** conserva la clasificación de cada potrero, porque un promedio puede esconder un potrero que se degrada.

## Reglas de registro

| Código | Severidad | Regla |
|---|---|---|
| FECHA_FUTURA | RECHAZO | Fecha posterior a la fecha de corte |
| ANIMALES_NEGATIVOS | RECHAZO | Número de animales menor que 0 |
| POTRERO_INEXISTENTE | RECHAZO | El potrero no está en el catálogo |
| AREA_CERO | RECHAZO | Área útil 0: no se puede calcular la carga |
| ORIGEN_IGUAL_DESTINO | RECHAZO | El lote no cambia de potrero |
| ALTURA_NEGATIVA | RECHAZO | Alguna altura menor que 0 |
| ALTURA_FUERA_RANGO | RECHAZO | Alguna altura mayor que 100 cm |
| AJUSTE_EXCEDE_LOTE | RECHAZO | Salen más animales de los que tiene el lote |
| LOTE_INEXISTENTE | RECHAZO | Traslado a un lote que no existe |
| DOMINGO | ADVERTENCIA | Movimiento en domingo: registrar la justificación |
| HORA_FUERA_FRANJA | ADVERTENCIA | Fuera de 06:00–08:00 y 09:00–11:00 |
| MAX_MOVIMIENTOS_DIA | ADVERTENCIA | Más de dos movimientos el mismo día |
| FLUJO_INCONSISTENTE | ADVERTENCIA | El origen no es el último destino del lote |
| CONTEO_DIFERENTE | ADVERTENCIA | El conteo del técnico no coincide con el registro |
| DATO_FALTANTE | ADVERTENCIA | Falta la altura de ingreso o el pesaje |
| CARGA_CERO | ADVERTENCIA | 0 animales |
| PESAJE_POSTERIOR | ADVERTENCIA | El pesaje es posterior al movimiento |
| SALIDA_MAYOR_INGRESO | ADVERTENCIA | La salida es mayor que el ingreso |
| POTRERO_OCUPADO | ADVERTENCIA | El potrero todavía tenía ganado |
| PARAMETRO_INCONSISTENTE | ADVERTENCIA | Las alturas mínimas del registro no son las del mes |
| INGRESO_BAJO | ALERTA | Ingreso por debajo de la altura mínima del mes |
| SALIDA_AMARILLO / SALIDA_ROJO | ALERTA | Semáforo de salida |
| DESCANSO_INSUFICIENTE / DESCANSO_EXCESIVO | ALERTA | Clasificación del descanso |
| AJUSTE_SALIDA / ENTRADA / TRASLADO / RECLASIFICACION | INFO | Efecto del ajuste en el total del proyecto |
| PRIMER_INGRESO, HORA_SIN_DATO | INFO | Datos informativos |

## Carga animal

Carga (UGG/ha) = número de animales × peso promedio del último pesaje ÷ 450 ÷ área útil.
