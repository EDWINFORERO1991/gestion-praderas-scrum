"""Punto de entrada: python main.py [--datos datos] [--salida salidas]

Corre el seguimiento del Sprint (Burndown, velocidad, recomendaciones) y la
validación de la pradera sobre el data set de prueba, y guarda los resultados.
"""

from __future__ import annotations

import argparse
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "src"))

from praderas import parametros as P  # noqa: E402
from praderas.reporte import ejecutar  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description="Seguimiento y control del proyecto de gestión de praderas.")
    parser.add_argument("--datos", default="datos", help="Carpeta con los CSV de entrada.")
    parser.add_argument("--salida", default="salidas", help="Carpeta donde se guardan los resultados.")
    parser.add_argument("--fecha-corte", default=P.FECHA_CORTE_PRUEBAS.isoformat(),
                        help="Fechas posteriores se rechazan como futuras (AAAA-MM-DD).")
    parser.add_argument("--fecha-referencia", default="2026-12-15",
                        help="Fecha para clasificar el estado actual de las rotaciones (AAAA-MM-DD).")
    args = parser.parse_args()

    info = ejecutar(args.datos, args.salida,
                    fecha_corte=date.fromisoformat(args.fecha_corte),
                    fecha_referencia=date.fromisoformat(args.fecha_referencia))

    s, p = info["scrum"], info["pradera"]
    print("Seguimiento del Sprint 1")
    print(f"  Avance: {s['avance_porcentual']} % | velocidad {s['velocidad']} de {s['puntos_comprometidos']} puntos")
    print(f"  Horas pendientes: {s['horas_pendientes']:g} | horas reales: {s['horas_reales']:g}")
    print("Validación de la pradera")
    print(f"  Registros: {p['registros']} | aceptados {p['aceptados']} | rechazados {p['rechazados']}")
    print(f"  Casos que cumplen lo esperado: {info['casos_que_cumplen']} de {p['registros']}")
    print(f"Resultados guardados en: {Path(args.salida).resolve()}")


if __name__ == "__main__":
    main()
