# Pruebas

Se usa **pytest**. Resultado: **200 pruebas superadas** (`salidas/resultado_pruebas.txt`).

## Pruebas unitarias (70)

Cada una revisa una regla aislada con datos mínimos.

| Archivo | Pruebas | Qué revisa |
|---|---|---|
| `test_parametros.py` | 7 | Cambio de época el 1-dic y el 1-may, alturas por mes, mes inválido, 49 puntos del backlog |
| `test_pradera.py` | 30 | Límites del descanso (29/30/49/50 y 44/45/64/65), época del descanso según el día en que empieza (24/25-nov y 24/25-abr), que no haya falsa alarma al pasar al 1-dic, época de la rotación por mayoría, semáforo de salida (20; 19,9; 18; 17,9), ingreso igual al mínimo, carga, área 0, ocupaciones, descanso previo, rotación de 4 y de 16 potreros |
| `test_validaciones.py` | 13 | Fecha futura, domingo, franjas horarias, animales negativos, conteo, parámetros del mes, potrero inexistente, área 0, alturas imposibles, datos faltantes, flujo del lote y ajustes |
| `test_mapa.py` (unitarias) | 12 | Área de un cuadrado de 1 ha, centroide, color por potrero y por rotación, potrero sin dato en gris, que no se altere el GeoJSON original, vista desconocida, nivel de la batería de descanso y borde negro del potrero ocupado |
| `test_seguimiento.py` | 8 | Días hábiles del Sprint 1, Burndown que solo baja con Done, velocidad, métricas, cambios y comparación de backlogs, sprints restantes y recomendaciones |

## Pruebas integradas (130)

Recorren el camino completo: archivo CSV → lectura → reglas → indicadores → salidas.

| Archivo | Pruebas | Qué revisa |
|---|---|---|
| `test_integracion_pradera.py` | 123 | Los 115 registros, uno por uno, contra su resultado esperado; que ningún registro real se rechace; que los errores graves sí; el resumen; el estado de las cuatro rotaciones; y el estado en una fecha de consulta (5-may sin descansos y cuatro potreros ocupados, 1-ago con solo los movimientos hasta ese día, y que el estado cambie con la fecha) |
| `test_mapa.py` (integradas) | 4 | Que haya un polígono por cada uno de los 16 potreros del data set, que el área útil del catálogo no supere el área del polígono, el mapa completo en las dos vistas y que el perímetro contenga los potreros |
| `test_integracion_scrum.py` | 3 | Que el Burndown calculado sea idéntico al de la plantilla de Excel, las métricas del Sprint 1 y que la ejecución completa genere los siete archivos de salida |

## Hallazgos de las pruebas (mejora continua)

1. **Casos sintéticos que no respetan el flujo real.** 18 casos sintéticos tienen un origen distinto al último destino real del lote. El algoritmo los marca con `FLUJO_INCONSISTENTE`. No es un error del código: son datos de prueba que hay que refinar en el próximo Sprint.
2. **Regla de máximo dos movimientos por día.** El caso SIN-15 ("segunda rotación del día, permitida") queda marcado porque el mismo día hay un tercer movimiento (SIN-16). La prueba verifica que la hora de SIN-15 esté permitida, que es lo que ese caso busca probar.
3. **Falsa alarma por el cambio de época (corregida).** Al revisar el mapa, el propietario del producto notó que los descansos que empezaron en noviembre, con lluvia, se juzgaban con la regla de la época seca solo porque el reingreso caía en diciembre: 11 potreros salían en rojo sin estar sobrepastoreados. La regla se cambió para usar la época del día en que empieza el descanso, con corte el 25-nov y el 25-abr, y se corrigió el resultado esperado de esos 11 movimientos reales en la Matriz de Data Prueba.
4. **Fecha de corte.** Los casos con fecha de 2027 (temporada seca proyectada) se aceptan hasta el 30 de abril de 2027; el de junio de 2027 se rechaza como fecha futura. En producción la fecha de corte es la del día en que corre el algoritmo.
