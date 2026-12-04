"""Matriz de confusion del clasificador sobre B-scans FDTD reales (Pieza B)."""

from __future__ import annotations

import numpy as np

from . import clasificador_fdtd, firmas
from .estilo import guardar, plt


def figura(nombre: str = "fdtd_matriz_confusion.png",
           por_clase: int = 3, pruebas: int = 4, seed: int = 1) -> str:
    M = clasificador_fdtd.evaluar(por_clase=por_clase, pruebas=pruebas, seed=seed)
    cods = list(firmas.GENERADORES)
    etiquetas = [f"F{c}" for c in cods]
    Mn = M / M.sum(axis=1, keepdims=True)

    fig, ax = plt.subplots(figsize=(7.5, 6.5))
    im = ax.imshow(Mn, cmap="Oranges", vmin=0, vmax=1)
    ax.set_xticks(range(len(cods)), etiquetas)
    ax.set_yticks(range(len(cods)), etiquetas)
    ax.set_xlabel("Prediccion")
    ax.set_ylabel("Verdad")
    for i in range(len(cods)):
        for j in range(len(cods)):
            if M[i, j]:
                ax.text(j, i, f"{Mn[i, j]:.2f}", ha="center", va="center",
                        color="white" if Mn[i, j] > 0.5 else "black", fontsize=8)
    exact = np.trace(M) / M.sum()
    ax.set_title(f"Clasificacion de B-scans FDTD reales\n"
                 f"exactitud global = {exact:.0%} "
                 f"(fisica real: F3/F4/F5 se confunden)")
    fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04, label="proporcion")
    ax.grid(False)
    return guardar(fig, nombre)


if __name__ == "__main__":
    print("Guardada:", figura())
