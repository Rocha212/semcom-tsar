"""
Punto de entrada de la Pieza C: clasificacion de daño sobre el dataset REAL de
imagenes (Mendeley) y transmision por la cadena de comunicacion semantica.

Requiere que el dataset este descargado en dataset_rc/ (ver README).

    python -m semcom_tsar.main_real
"""

from __future__ import annotations

import time

from . import clasificador_real, dataset_real, demo_real, fig_real


def main() -> None:
    t0 = time.time()
    print("=" * 70)
    print("PIEZA C: DATASET REAL DE DAÑO EN CONCRETO (Mendeley yfhwfcrfmk)")
    print("=" * 70)

    dist = dataset_real.distribucion()
    total = sum(dist.values())
    print(f"Imagenes reales utilizables: {total}")
    for cod, n in dist.items():
        print(f"  {dataset_real.NOMBRE_CLASE[cod]:32s} {n}")

    print("\nEntrenando el clasificador sobre pixeles reales...")
    r = clasificador_real.entrenar_y_evaluar()
    print(f"  Exactitud (prueba, {r['n_test']} imagenes): {r['accuracy']:.1%}")
    print(f"  F1 macro: {r['f1_macro']:.3f} | F1 ponderado: {r['f1_weighted']:.3f}")

    print("\nGenerando figuras...")
    print("  ", fig_real.figura_galeria())
    print("  ", fig_real.figura_confusion())

    print("\nPaneles end-to-end (imagen real -> trama -> canal):")
    clf = r["clf"]
    vistos = set()
    i = 0
    for ruta, cod in dataset_real.listar_muestras():
        if cod in vistos:
            continue
        vistos.add(cod); i += 1
        print("  ", demo_real.panel(ruta, cod, clf, ebn0_db=8.0, seed=i,
                                    nombre=f"demo_real_F{cod}.png"))
        if len(vistos) == len(dataset_real.CLASES):
            break

    print(f"\nListo en {time.time()-t0:.0f} s. Figuras con prefijo real_ y demo_real_.")


if __name__ == "__main__":
    main()
