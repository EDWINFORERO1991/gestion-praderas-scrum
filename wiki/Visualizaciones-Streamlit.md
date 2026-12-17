# Visualizaciones en Streamlit

```bash
streamlit run app_streamlit.py
```

El tablero tiene cuatro pestañas y una barra lateral con la **fecha de consulta** (entre el primer y el último movimiento real; el mapa y las tablas muestran el estado de cada potrero ese día, con los movimientos registrados hasta esa fecha) y la **regla de la época del descanso** (se juzga con la época del día en que empezó, con corte el 25-nov y el 25-abr).

| Pestaña | Qué muestra |
|---|---|
| **Sprint** | Avance, tareas terminadas, velocidad y horas reales; el Burndown Chart (línea ideal, trabajo pendiente y esfuerzo real); los cambios del backlog y las recomendaciones |
| **Mapa** | Mapa interactivo con los polígonos reales de los 16 potreros. Un selector cambia el color: **por rotación** (todos los potreros toman el color del promedio de su rotación) o **por potrero** (cada uno con su último descanso). Al pasar el cursor se ve qué pasa con el potrero en la fecha de consulta (ocupado por qué lote o cuántos días lleva en descanso) y su último descanso completo. Los potreros ocupados ese día tienen borde negro; los que aún no tienen un descanso completo quedan en gris. Debajo, una **batería** por rotación que se llena hasta el mínimo de descanso de la época |
| **Pradera** | Semáforo por rotación (🔴 Descanso Insuficiente, 🟢 Adecuado, 🟡 Excesivo) y, al elegir una rotación, el detalle por potrero con su último descanso |
| **Registros** | Registros aceptados y rechazados, gráfico de hallazgos por código, tabla filtrable por severidad y botón para descargar los resultados en CSV |

La lógica del tablero usa las mismas funciones que `main.py`, de modo que lo que se ve es lo mismo que validan las pruebas.
