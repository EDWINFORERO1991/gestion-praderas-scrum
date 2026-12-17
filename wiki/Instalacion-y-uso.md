# Instalación y uso

## Requisitos

- Python 3.10 o superior
- Paquetes de `requirements.txt`: pandas, matplotlib, pytest, streamlit y tabulate

```bash
python -m venv .venv
source .venv/bin/activate        # en Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## Ejecutar el algoritmo

```bash
python main.py
```

Opciones:

| Opción | Valor por defecto | Para qué sirve |
|---|---|---|
| `--datos` | `datos` | Carpeta con los CSV de entrada |
| `--salida` | `salidas` | Carpeta donde se guardan los resultados |
| `--fecha-corte` | `2027-04-30` | Un registro con fecha posterior se rechaza como fecha futura |
| `--fecha-referencia` | `2026-12-15` | Fecha cuya época se usa para clasificar el estado actual de las rotaciones |

Salida en pantalla:

```
Seguimiento del Sprint 1
  Avance: 40.0 % | velocidad 5 de 12 puntos
  Horas pendientes: 12 | horas reales: 11
Validación de la pradera
  Registros: 115 | aceptados 107 | rechazados 8
  Casos que cumplen lo esperado: 115 de 115
```

## Archivos que genera (carpeta `salidas/`)

| Archivo | Contenido |
|---|---|
| `resultados_registros.csv` | Cada registro con su descanso, clasificación, semáforo, carga, severidad y códigos (exportación de la HU07) |
| `estado_potreros.csv` | Último descanso y clasificación de cada potrero |
| `estado_rotaciones.csv` | Promedio del último descanso por rotación y su clasificación |
| `burndown_sprint1.csv` y `.png` | Tabla y gráfico del Burndown Chart |
| `cambios_backlog_sprint1.csv` | Historias terminadas y las que vuelven al Product Backlog |
| `reporte.md` | Resumen con métricas y recomendaciones |

## Correr las pruebas

```bash
python -m pytest            # resumen
python -m pytest -v         # detalle de cada prueba
```

## Abrir las visualizaciones

```bash
streamlit run app_streamlit.py
```
