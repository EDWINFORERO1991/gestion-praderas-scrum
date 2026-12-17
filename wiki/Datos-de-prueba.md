# Datos de prueba

El archivo `datos/dataset_prueba.csv` tiene **115 registros** de la Matriz de Data Prueba (Actividad 04): 26 variables (V01 a V26) en seis características.

| Fuente | Registros | Uso |
|---|---|---|
| Historia real del Proyecto Ganadero 01 (MV-*) | 80 | Movimientos de cuatro rotaciones, de mayo a diciembre de 2026 |
| Ajustes proyectados (AJ-*) | 8 | Traslados y salidas de animales |
| Casos sintéticos (SIN-*) | 27 | Casos extremos o erróneos creados para las pruebas |

## Polígonos de los potreros

`datos/potreros_pg01.geojson` tiene los 16 potreros (P1 a P4 de las rotaciones R01PE a R04PE), levantados en campo y exportados de KML a GeoJSON (WGS84). Cada polígono mide 8,5 ha; el área útil del catálogo (5,95 a 8,41 ha) descuenta lo que no es pradera. `datos/perimetro_pg01.geojson` es el límite de la finca.

Cada registro trae su **resultado esperado** (columna `caso_esperado`). La prueba integrada lo traduce a códigos con `casos.py` y lo compara con lo que calcula el algoritmo.

## Técnicas de diseño de pruebas (ISTQB)

- **Partición de equivalencia:** grupos de valores que el sistema debe tratar igual: registros normales, con alerta, con advertencia, con error y ajustes.
- **Análisis de valores límite:** los extremos de cada rango, por ejemplo una altura de ingreso exactamente igual al mínimo de marzo (25 cm), que no debe generar alerta, o 29, 30, 49 y 50 días de descanso en la época lluviosa.

## Otros archivos de entrada

| Archivo | Contenido |
|---|---|
| `sprint_backlog.csv` | Las 10 tareas del Sprint 1 con su estimado, horas reales, fecha de terminación y estado |
| `registro_diario.csv` | Sesiones de trabajo del Daily Scrum |
| `impedimentos.csv` | Registro de impedimentos (Impediment Log) |
| `product_backlog.csv` | Las ocho historias con épica, prioridad, puntos y Sprint |
| `parametros_mes.csv` | Alturas mínimas de ingreso y salida por mes |
| `pesajes.csv` | Pesajes de los lotes |
| `burndown_excel_referencia.csv` | Burndown calculado en Excel, para comparar en la prueba integrada |
