"""
Figuras de los B-scans simulados por FDTD: la escena (eps_r) y su radargrama.
Sirve para comprobar que la fisica aparece (hiperbolas de varillas, reflectores
de la grieta) antes de usar los B-scans en el clasificador.
"""

from __future__ import annotations

import numpy as np

from . import bscan, escenas, firmas
from .estilo import guardar, plt


def figura_escena_y_bscan(cod: int, nombre: str | None = None,
                          f: float = 3.3e9, **kw) -> str:
    esc = escenas.escena_fractura(cod, 160, 130, 2.5e-3, f, **kw)
    B = bscan.generar_bscan(esc, f, n_trazas=36)
    env = bscan.normalizar(B)

    fig, (a1, a2) = plt.subplots(1, 2, figsize=(11, 5))
    # Escena: mapa de permitividad + acero.
    vis = esc.eps_r.copy()
    vis[esc.pec] = -5  # acero en color distinto
    a1.imshow(vis, cmap="viridis", aspect="auto")
    a1.set_title(f"Escena {firmas.GENERADORES[cod][0]}\n(eps_r; azul oscuro = acero)")
    a1.set_xlabel("x (celdas)"); a1.set_ylabel("z (profundidad, celdas)")

    # B-scan (radargrama): recorta la ventana util en tiempo.
    t_util = env[: env.shape[0] * 3 // 4, :]
    a2.imshow(t_util, cmap="gray", aspect="auto")
    a2.set_title("B-scan FDTD (|Ez| tras remover acople)")
    a2.set_xlabel("posicion de barrido"); a2.set_ylabel("tiempo (muestras)")

    if nombre is None:
        nombre = f"fdtd_F{cod}.png"
    return guardar(fig, nombre)


if __name__ == "__main__":
    print(figura_escena_y_bscan(1))
