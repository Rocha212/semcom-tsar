"""
Punto de entrada de la Pieza B (simulacion FDTD real).

Genera los B-scans por FDTD, evalua el clasificador sobre ellos y produce los
paneles end-to-end. Es mas lento que la Pieza A (resuelve Maxwell), del orden
de minutos. Uso:

    python -m semcom_tsar.main_fdtd
"""

from __future__ import annotations

import time

import numpy as np

from . import (
    clasificador_fdtd,
    demo_fdtd,
    fig_bscan,
    fig_confusion_fdtd,
    fig_galeria_fdtd,
    firmas,
)


def main() -> None:
    t0 = time.time()
    print("=" * 70)
    print("PIEZA B: SIMULACION FDTD 2D (ecuaciones de Maxwell)")
    print("=" * 70)
    print("Generando B-scans FDTD y figuras (puede tardar varios minutos)...\n")

    print("Galeria de B-scans:   ", fig_galeria_fdtd.figura())
    print("Escena+B-scan de F1:  ", fig_bscan.figura_escena_y_bscan(1))

    print("\nEvaluando el clasificador sobre B-scans FDTD reales...")
    M = clasificador_fdtd.evaluar(por_clase=3, pruebas=4)
    exact = np.trace(M) / M.sum()
    print(f"Exactitud global: {exact:.0%} (las confusiones F3/F4/F5 son fisicas)")
    print("Matriz de confusion: ", fig_confusion_fdtd.figura())

    print("\nPaneles end-to-end (FDTD -> clasificador -> trama -> canal):")
    plantillas = clasificador_fdtd.construir_plantillas()
    for cod in firmas.GENERADORES:
        ruta = demo_fdtd.panel(cod, ebn0_db=8.0, seed=cod, plantillas=plantillas)
        print("  ", ruta)

    print(f"\nListo en {time.time()-t0:.0f} s. Figuras en 'figuras/' (prefijo fdtd_ y demo_fdtd_).")


if __name__ == "__main__":
    main()
