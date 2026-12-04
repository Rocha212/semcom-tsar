"""
Generacion de B-scans por FDTD: barre la antena sobre la cara del elemento y
apila las trazas Ez(t) en un radargrama (posicion x vs tiempo).

Incluye remocion del acople directo (sustrae la traza promedio) para que
resalten los reflectores, como en el procesamiento real de GPR.
"""

from __future__ import annotations

import numpy as np

from . import escenas
from .fdtd import Escena, simular_traza


def generar_bscan(esc: Escena, f: float, n_trazas: int = 40,
                  sep_src_rx: int = 4, pasos: int | None = None,
                  remover_directo: bool = True) -> np.ndarray:
    """
    Barre la antena biestatica (fuente + receptor) sobre la cara superior.

    Devuelve una matriz (pasos_tiempo, n_trazas): el radargrama.
    """
    nz, nx = esc.nz, esc.nx
    iz = max(1, nz // 10 - 2)        # antena justo sobre la cara
    xs = np.linspace(nx * 0.15, nx * 0.85, n_trazas).astype(int)

    trazas = []
    for ix in xs:
        src = (int(ix), iz)
        rx = (int(min(nx - 2, ix + sep_src_rx)), iz)
        res = simular_traza(esc, f, src_xy=src, rx_xy=rx, pasos=pasos)
        trazas.append(res.traza)

    B = np.array(trazas).T   # (tiempo, posicion)

    if remover_directo:
        # El acople directo es comun a todas las trazas: se resta el promedio.
        B = B - B.mean(axis=1, keepdims=True)

    return B


def bscan_fractura(cod: int, f: float = 3.3e9, nx: int = 160, nz: int = 130,
                   dx: float = 2.5e-3, ancho_mm: float = 3.0,
                   theta_deg: float = 0.0, relleno: str = "aire",
                   n_trazas: int = 36, seed: int = 0) -> np.ndarray:
    """Construye la escena de la fractura y devuelve su B-scan."""
    esc = escenas.escena_fractura(cod, nx, nz, dx, f, ancho_mm=ancho_mm,
                                  theta_deg=theta_deg, relleno=relleno, seed=seed)
    return generar_bscan(esc, f, n_trazas=n_trazas)


def normalizar(B: np.ndarray) -> np.ndarray:
    """Devuelve |B| normalizado a [0,1] (envolvente aproximada para visual)."""
    env = np.abs(B)
    m = env.max()
    return env / m if m > 0 else env


if __name__ == "__main__":
    import time
    t0 = time.time()
    # Prueba: una sola varilla debe producir una hiperbola.
    esc = escenas.escena_base(nx=160, nz=130, dx=2.5e-3, f=3.3e9)
    B = generar_bscan(esc, 3.3e9, n_trazas=36)
    print(f"B-scan {B.shape} en {time.time()-t0:.1f} s; "
          f"max={np.abs(B).max():.2e}, finito={np.all(np.isfinite(B))}")
