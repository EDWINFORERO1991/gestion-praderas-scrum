# Seguimiento Scrum

## Burndown Chart

| Columna | Significado |
|---|---|
| TPI | Horas estimadas pendientes al iniciar el día |
| TDIA | Horas **estimadas** de las tareas que quedaron en Done ese día |
| TPF | TPI − TDIA |
| Ideal | Total − total × día ÷ días hábiles |
| Esfuerzo acumulado | Horas **reales** trabajadas, sumadas día a día |

La regla clave: **trabajar horas no baja la línea; terminar tareas sí.** Por eso las horas reales se muestran aparte, como esfuerzo.

Los días hábiles salen del calendario del Sprint: lunes a sábado, sin festivos. El Sprint 1 (30-nov al 12-dic-2026, sin el 8-dic) tiene 11 días hábiles.

## Otras métricas

- **Velocidad:** puntos de las historias cuyas tareas del Sprint están todas en Done.
- **Avance:** horas estimadas terminadas ÷ horas estimadas del Sprint.
- **Desviación:** horas reales − horas estimadas de las tareas terminadas.
- **Cambios del backlog:** cada historia queda como *Terminada* o *Vuelve al Product Backlog* con sus horas pendientes. La función `comparar_backlogs` compara dos versiones del Product Backlog e informa historias nuevas, retiradas y modificadas.
- **Sprints restantes:** puntos pendientes del Release 1.0 ÷ velocidad actual.

## Resultados del Sprint 1

| Indicador | Valor |
|---|---|
| Tareas terminadas | 4 de 10 |
| Avance | 40 % (8 de 20 h estimadas) |
| Horas reales | 11 h (7 del técnico agropecuario y 4 del desarrollador) |
| Desviación | +3 h en las tareas terminadas |
| Velocidad | 5 puntos de 12 comprometidos (HU01 terminada) |
| Vuelven al Product Backlog | HU04 (9 h) y HU07 (3 h) |
| Sprints restantes para el Release 1.0 | 7 al ritmo actual (31 puntos ÷ 5) |

## Recomendaciones que genera

1. Devolver las 12 h pendientes al Product Backlog y replanificarlas.
2. Comprometer en el próximo Sprint según la velocidad real (5 puntos), no la estimada (13).
3. Revisar la estimación de tareas parecidas (las terminadas tomaron 3 h más).
4. Dividir las tareas en partes más pequeñas: en 8 de 11 días no se terminó ninguna.
5. Asignar responsable y fecha al impedimento abierto (I-03).
