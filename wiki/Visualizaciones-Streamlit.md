# Visualizaciones en Streamlit

```bash
streamlit run app_streamlit.py
```

El tablero tiene tres pestañas y una barra lateral con la **fecha de referencia** (define la época con la que se clasifica el estado actual de las rotaciones).

| Pestaña | Qué muestra |
|---|---|
| **Sprint** | Avance, tareas terminadas, velocidad y horas reales; el Burndown Chart (línea ideal, trabajo pendiente y esfuerzo real); los cambios del backlog y las recomendaciones |
| **Pradera** | Semáforo por rotación (🔴 Descanso Insuficiente, 🟢 Adecuado, 🟡 Excesivo) y, al elegir una rotación, el detalle por potrero con su último descanso |
| **Registros** | Registros aceptados y rechazados, gráfico de hallazgos por código, tabla filtrable por severidad y botón para descargar los resultados en CSV |

La lógica del tablero usa las mismas funciones que `main.py`, de modo que lo que se ve es lo mismo que validan las pruebas.
