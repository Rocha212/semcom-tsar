"""
Figura de la matriz de confusion del clasificador sobre firmas sinteticas
ruidosas (nivel B del informe: exactitud de clasificacion, Tabla 7).
"""

from __future__ import annotations

import numpy as np

from . import clasificador, firmas
from .estilo import guardar, plt


def figura(nombre: str = "fig9_matriz_confusion.png",
           repeticiones: int = 50, seed: int = 0) -> str:
    M = clasificador.matriz_confusion(repeticiones=repeticiones, seed=seed)
    cods = list(firmas.GENERADORES)
    etiquetas = [f"F{c}" for c in cods]
    Mn = M / M.sum(axis=1, keepdims=True)

    fig, ax = plt.subplots(figsize=(7.5, 6.5))
    im = ax.imshow(Mn, cmap="Blues", vmin=0, vmax=1)
    ax.set_xticks(range(len(cods)), etiquetas)
    ax.set_yticks(range(len(cods)), etiquetas)
    ax.set_xlabel("Prediccion")
    ax.set_ylabel("Verdad")
    for i in range(len(cods)):
        for j in range(len(cods)):
            if M[i, j]:
                ax.text(j, i, f"{Mn[i, j]:.2f}", ha="center", va="center",
                        color="white" if Mn[i, j] > 0.5 else "black",
                        fontsize=8)
    exact = np.trace(M) / M.sum()
    ax.set_title(f"Matriz de confusion del clasificador\n"
                 f"exactitud global = {exact:.1%} "
                 f"({repeticiones} muestras ruidosas por clase)")
    fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04, label="proporcion")
    ax.grid(False)
    return guardar(fig, nombre)


if __name__ == "__main__":
    print("Guardada:", figura())
