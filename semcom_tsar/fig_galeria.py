"""
Galeria de las 10 firmas de radar sinteticas (F1-F10), una por panel.
Permite ver que cada patron es distinto y coincide con la Tabla 3.
"""

from __future__ import annotations

from . import firmas
from .estilo import guardar, plt


def figura(nombre: str = "fig8_galeria_firmas.png", seed: int = 7) -> str:
    fig, axes = plt.subplots(2, 5, figsize=(14, 6.6),
                             constrained_layout=False)
    fig.set_layout_engine("none")
    for ax, cod in zip(axes.ravel(), firmas.GENERADORES):
        img = firmas.generar(cod, seed=seed + cod)
        ax.imshow(img, cmap="inferno", origin="upper", aspect="equal")
        ax.set_title(firmas.GENERADORES[cod][0], fontsize=9)
        ax.set_xticks([])
        ax.set_yticks([])
    fig.suptitle("Firmas de radar sinteticas del T-SAR (C-scan) por tipo de fractura",
                 y=1.0)
    fig.subplots_adjust(hspace=0.25)
    return guardar(fig, nombre)


if __name__ == "__main__":
    print("Guardada:", figura())
