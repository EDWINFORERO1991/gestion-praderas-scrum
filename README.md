# Gestión inteligente de praderas · Seguimiento y control con Scrum

Algoritmo en Python para el proyecto **Gestión inteligente de praderas** (Proyecto Ganadero 01, finca PG01), desarrollado en el espacio académico *Gestión de Proyectos* de la Maestría en Análisis de Datos y Sistemas Inteligentes (Universidad Santo Tomás).

**Enlaces**

- Aplicación en línea (Streamlit): https://gestion-praderas-pg01.streamlit.app
- Documentación (wiki): https://github.com/EDWINFORERO1991/gestion-praderas-scrum/wiki

Tiene dos módulos:

| Módulo | Qué hace |
|---|---|
| **Seguimiento Scrum** | Construye el Burndown Chart del Sprint 1, calcula la velocidad, el avance y la desviación de las estimaciones, identifica qué historias vuelven al Product Backlog y genera recomendaciones de control. |
| **Pradera** | Valida los registros de movimientos y ajustes de lotes, calcula el descanso de cada potrero y lo clasifica (Descanso Insuficiente, Adecuado o Excesivo), aplica el semáforo de altura de salida, la alerta de altura de ingreso y la carga animal (UGG/ha), y resume el estado por rotación y por potrero. |

## Uso rápido

```bash
pip install -r requirements.txt
python main.py                 # corre los dos módulos y guarda los resultados en salidas/
python -m pytest               # 200 pruebas: 70 unitarias y 130 integradas
streamlit run app_streamlit.py # tablero con mapa interactivo
```

## Estructura

```
datos/            CSV de entrada (data set de 115 registros, Sprint Backlog, registro diario...)
src/praderas/     código del algoritmo (parámetros, datos, reglas, motor, seguimiento, reporte)
tests/            pruebas unitarias e integradas (pytest)
salidas/          resultados: CSV, Burndown en PNG, reporte.md y resultado de las pruebas
wiki/             documentación en Markdown para la wiki de GitHub
app_streamlit.py  tablero con visualizaciones básicas
main.py           punto de entrada por línea de comandos
```

## Documentación

La documentación completa está en la carpeta [`wiki/`](wiki/Home.md). Para publicarla como wiki de GitHub:

1. En el repositorio, abre la pestaña **Wiki** y crea la primera página (cualquier texto).
2. Clona la wiki: `git clone https://github.com/<usuario>/<repositorio>.wiki.git`
3. Copia ahí los archivos de `wiki/`, haz `git add .`, `git commit -m "Wiki"` y `git push`.

## Autor

Edwin Forero Leaño · Gestión de Proyectos MADSI · Cohorte VI 2026-2
