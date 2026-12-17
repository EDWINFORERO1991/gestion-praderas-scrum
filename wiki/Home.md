# Gestión inteligente de praderas

Algoritmo de **seguimiento y control** del proyecto *Gestión inteligente de praderas* (Proyecto Ganadero 01, finca PG01), construido con el marco de trabajo **Scrum** en el espacio académico Gestión de Proyectos (Maestría en Análisis de Datos y Sistemas Inteligentes, Universidad Santo Tomás).

## ¿Qué resuelve?

En los sistemas ganaderos de la altillanura del Vichada, las decisiones de rotación se toman con datos anotados en libreta o en formularios que fallan sin señal. El proyecto construye una herramienta que convierte esos registros en indicadores de la pradera. Este algoritmo es el núcleo de esa herramienta y, a la vez, controla el avance del propio proyecto.

## Los dos módulos

| Módulo | Pregunta que responde | Entrada | Salida |
|---|---|---|---|
| Seguimiento Scrum | ¿Cómo va el Sprint? | Sprint Backlog y registro diario de horas | Burndown Chart, velocidad, avance, cambios del backlog y recomendaciones |
| Pradera | ¿Se está sobrepastoreando? | Movimientos y ajustes de lotes (115 registros de prueba) | Validaciones, descanso clasificado, semáforo de salida, carga y estado por rotación y potrero |

## Resultados con los datos del proyecto

- **Sprint 1:** 4 de 10 tareas terminadas, avance de 40 %, velocidad de 5 de 12 puntos y 12 h que vuelven al Product Backlog. El Burndown calculado es idéntico al de la plantilla de Excel.
- **Pradera:** los 115 registros cumplen su resultado esperado; 8 casos sintéticos se rechazan por errores graves. Los 16 últimos descansos empezaron en la época lluviosa y sus 36 a 41 días son **adecuados**; las cuatro rotaciones quedan en verde.
- **Pruebas:** 200 pruebas superadas (70 unitarias y 130 integradas).
- **Mapa:** los 16 potreros de la finca, dibujados con sus polígonos reales y coloreados por el estado del descanso, por rotación o por potrero, en la fecha de consulta que se elija.

## Páginas

- [Instalación y uso](Instalacion-y-uso)
- [Arquitectura](Arquitectura)
- [Reglas del negocio](Reglas-del-negocio)
- [Seguimiento Scrum](Seguimiento-Scrum)
- [Datos de prueba](Datos-de-prueba)
- [Pruebas](Pruebas)
- [Visualizaciones en Streamlit](Visualizaciones-Streamlit)
