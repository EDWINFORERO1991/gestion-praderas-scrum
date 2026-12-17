"""Configuración común de las pruebas: ruta del código y datos compartidos."""

import sys
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))

from praderas.datos import cargar_dataset, cargar_tabla, fila_a_registro  # noqa: E402

DATOS = RAIZ / "datos"


@pytest.fixture(scope="session")
def registros():
    return cargar_dataset(DATOS / "dataset_prueba.csv")


@pytest.fixture(scope="session")
def sprint_backlog():
    return cargar_tabla(DATOS / "sprint_backlog.csv", ("fecha_terminacion",))


@pytest.fixture(scope="session")
def registro_diario():
    return cargar_tabla(DATOS / "registro_diario.csv", ("fecha",))


@pytest.fixture
def nuevo_registro():
    """Fabrica un registro mínimo válido; cada prueba cambia solo lo que necesita."""
    def _crear(**cambios):
        base = {
            "n": 1, "id_registro": "T-01", "tipo_registro": "Movimiento", "fecha": "2026-06-10",
            "hora": "07:00", "id_finca": "PG01", "rotacion": "R01PE", "id_lote": "L-R01",
            "id_potrero": "P2-R01PE", "area_util_ha": "7.22", "potrero_origen": "P1-R01PE",
            "potrero_destino": "P2-R01PE", "n_animales": "40", "tipo_animal": "Vaca",
            "altura_ingreso_cm": "45", "altura_salida_cm": "24", "mes": "6",
            "altura_min_salida_cm": "20", "alerta_ingreso_cm": "35", "peso_promedio_kg": "450",
            "fecha_pesaje": "2026-04-30", "codigo_registrador": "AUXGAN-01",
            "conteo_verificacion": "40",
        }
        base.update({k: str(v) for k, v in cambios.items()})
        return fila_a_registro(base)
    return _crear
