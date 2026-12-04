"""Galeria de los B-scans FDTD de las 10 fracturas, para comparar patrones."""

from __future__ import annotations

import numpy as np

from . import bscan, firmas
from .estilo import guardar, plt


def figura(nombre: str = "fdtd_galeria.png", f: float = 3.3e9) -> str:
    fig, axes = plt.subplots(2, 5, figsize=(15, 7))
    fig.set_layout_engine("none")
    for ax, cod in zip(axes.ravel(), firmas.GENERADORES):
        B = bscan.bscan_fractura(cod, f=f, seed=cod)
        env = bscan.normalizar(B)
        util = env[: env.shape[0] * 3 // 4, :]
        ax.imshow(util, cmap="gray", aspect="auto")
        ax.set_title(firmas.GENERADORES[cod][0], fontsize=9)
        ax.set_xticks([]); ax.set_yticks([])
    fig.suptitle("B-scans FDTD (reales por Maxwell) de las 10 fracturas", y=1.0)
    fig.subplots_adjust(hspace=0.25)
    return guardar(fig, nombre)


if __name__ == "__main__":
    print(figura())
