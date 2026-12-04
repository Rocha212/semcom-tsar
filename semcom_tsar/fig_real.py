"""Figuras del dataset real: galeria de ejemplos y matriz de confusion."""

from __future__ import annotations

import numpy as np

from . import clasificador_real, dataset_real
from .estilo import guardar, plt


def figura_galeria(nombre: str = "real_galeria.png", por_clase: int = 4,
                   seed: int = 0) -> str:
    muestras = dataset_real.listar_muestras()
    rng = np.random.default_rng(seed)
    rng.shuffle(muestras)
    por = {c: [] for c in dataset_real.CLASES}
    for ruta, cod in muestras:
        if len(por[cod]) < por_clase:
            por[cod].append(ruta)

    nfil = len(dataset_real.CLASES)
    fig, axes = plt.subplots(nfil, por_clase, figsize=(2.3*por_clase, 2.3*nfil))
    fig.set_layout_engine("none")
    for i, cod in enumerate(dataset_real.CLASES):
        for j in range(por_clase):
            ax = axes[i, j]
            if j < len(por[cod]):
                img = dataset_real.cargar_imagen(por[cod][j], lado=96)
                ax.imshow(img, cmap="gray")
            ax.set_xticks([]); ax.set_yticks([])
            if j == 0:
                ax.set_ylabel(dataset_real.NOMBRE_CLASE[cod].split(" ", 1)[0],
                              fontsize=10)
    fig.suptitle("Dataset REAL de daño en concreto (Mendeley) por clase", y=1.0)
    fig.subplots_adjust(hspace=0.1, wspace=0.1)
    return guardar(fig, nombre)


def figura_confusion(nombre: str = "real_matriz_confusion.png", seed: int = 0) -> str:
    r = clasificador_real.entrenar_y_evaluar(seed=seed)
    M = r["confusion"]
    clases = dataset_real.CLASES
    etiquetas = [dataset_real.NOMBRE_CLASE[c].split(" ", 1)[0] for c in clases]
    Mn = M / M.sum(axis=1, keepdims=True)

    fig, ax = plt.subplots(figsize=(7, 6))
    im = ax.imshow(Mn, cmap="Greens", vmin=0, vmax=1)
    ax.set_xticks(range(len(clases)), etiquetas)
    ax.set_yticks(range(len(clases)), etiquetas)
    ax.set_xlabel("Prediccion")
    ax.set_ylabel("Verdad")
    for i in range(len(clases)):
        for j in range(len(clases)):
            ax.text(j, i, f"{M[i, j]}\n{Mn[i, j]:.2f}", ha="center", va="center",
                    color="white" if Mn[i, j] > 0.5 else "black", fontsize=8)
    ax.set_title(f"Clasificador sobre imagenes REALES (prueba)\n"
                 f"exactitud {r['accuracy']:.0%} | F1 macro {r['f1_macro']:.2f} | "
                 f"{r['n_test']} imagenes de prueba")
    fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
    ax.grid(False)
    return guardar(fig, nombre)


if __name__ == "__main__":
    print(figura_galeria())
    print(figura_confusion())
