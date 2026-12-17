# Arquitectura

## Flujo general

```mermaid
flowchart LR
    A[datos/*.csv] --> B[datos.py<br/>lectura y limpieza]
    B --> C[motor.py<br/>evalúa cada registro]
    C --> D[validaciones.py<br/>reglas de registro]
    C --> E[pradera.py<br/>descanso, salida, ingreso, carga]
    B --> F[seguimiento.py<br/>Burndown, velocidad, backlog]
    C --> G[reporte.py<br/>CSV, PNG y reporte.md]
    F --> G
    G --> H[app_streamlit.py<br/>visualizaciones]
    E --> M[mapa.py<br/>polígonos + semáforo]
    K[datos/*.geojson] --> M
    M --> H
```

## Módulos (`src/praderas/`)

| Archivo | Responsabilidad |
|---|---|
| `parametros.py` | Todos los valores del modelo en un solo lugar: épocas, alturas por mes, límites de descanso, franjas horarias, 1 UGG = 450 kg, calendario del Sprint y puntos de las historias. |
| `datos.py` | Lee los CSV y convierte cada fila en un `Registro` con tipos claros. "Sin dato" y las celdas vacías quedan como `None`. |
| `validaciones.py` | Una función por regla. Cada regla devuelve `Hallazgo(codigo, severidad, mensaje)`. |
| `pradera.py` | Reglas de la pradera como funciones puras, ocupaciones de cada lote, descanso previo y estado por potrero y por rotación. |
| `motor.py` | Combina las reglas: arma la historia real, evalúa cada registro y aplica la regla de máximo dos movimientos por día. |
| `casos.py` | Traduce el "resultado esperado" de la Matriz de Data Prueba a códigos para compararlo en la prueba integrada. |
| `seguimiento.py` | Burndown Chart, velocidad, métricas, cambios del backlog, comparación de versiones del backlog y recomendaciones. |
| `mapa.py` | Une los polígonos de los potreros (GeoJSON) con el estado del descanso y asigna el color según la vista: por rotación o por potrero. Calcula el área del polígono, el centroide de la etiqueta y el nivel de la batería de descanso. |
| `reporte.py` | Ejecución completa y generación de las salidas. |

## Decisiones de diseño

1. **Funciones puras y pequeñas.** Cada regla recibe datos y devuelve un resultado sin leer archivos. Así se prueba sola (prueba unitaria) y luego en conjunto (prueba integrada).
2. **Parámetros separados de la lógica.** Si cambia una altura mínima o el límite de descanso, se cambia en `parametros.py` y no se toca el código de las reglas.
3. **La historia real no se contamina.** Los casos sintéticos se evalúan contra la historia real sin modificarla, para que un caso de prueba no altere el resultado de otro.
4. **Severidades.** RECHAZO (el registro no se acepta), ADVERTENCIA (se acepta, pero hay que justificar), ALERTA (manejo de la pradera) e INFO.
5. **Nombres en español y sin tildes en el código**, iguales a los de la Matriz de Data Prueba (V01 a V26), para mantener la trazabilidad.
