"""Estilo comun y utilidades de figuras para matplotlib (backend sin pantalla)."""

from __future__ import annotations

import os
import tempfile

# El HOME del entorno puede ser de solo lectura; usamos un cache temporal.
os.environ.setdefault("MPLCONFIGDIR", os.path.join(tempfile.gettempdir(), "mpl-cache"))

import matplotlib

matplotlib.use("Agg")  # backend no interactivo: guarda a archivo
import matplotlib.pyplot as plt  # noqa: E402

FIGURAS_DIR = os.path.join(os.path.dirname(__file__), "..", "figuras")

plt.rcParams.update(
    {
        "figure.dpi": 130,
        "savefig.dpi": 130,
        "font.size": 10,
        "axes.grid": True,
        "grid.alpha": 0.3,
        "axes.titlesize": 11,
        "figure.autolayout": True,
    }
)


def guardar(fig, nombre: str) -> str:
    os.makedirs(FIGURAS_DIR, exist_ok=True)
    ruta = os.path.abspath(os.path.join(FIGURAS_DIR, nombre))
    fig.savefig(ruta, bbox_inches="tight")
    plt.close(fig)
    return ruta
