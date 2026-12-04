"""
Demostracion end-to-end con el dataset REAL de imagenes (Pieza C).

Cadena:  imagen real de daño -> clasificador entrenado -> trama de 60 bits
         -> canal BPSK ruidoso -> decision en el centro de coordinacion.

Es la version "con dataset real" de la demo: la imagen que entra NO es
sintetica ni FDTD, es una foto real de concreto daniado del dataset Mendeley.
"""

from __future__ import annotations

import numpy as np

from . import clasificador_real, dataset_real, demo, trama
from .demo import DECISION_POR_FRACTURA
from .estilo import guardar, plt


def panel(ruta_img: str, cod_verdad: int, clf, ebn0_db: float = 6.0,
          seed: int = 0, nombre: str | None = None) -> str:
    rng = np.random.default_rng(seed)

    # --- Clasificar la imagen real ---
    img = dataset_real.cargar_imagen(ruta_img, lado=96)
    x = clasificador_real.caracteristicas(img).reshape(1, -1)
    cod_pred = int(clf.predict(x)[0])
    proba = clf.predict_proba(x)[0]
    conf = float(proba.max())

    # --- Armar la trama ---
    fractura = trama.Fractura(
        piso=1, elemento=3, tipo_elemento=0, tipo_fractura=cod_pred,
        orientacion=4, humedad=0, clase_ancho=3, profundidad=22,
        posicion_refuerzo=2, seccion=40, hiperbolas=2,
        confianza=int(round(conf * 15)),
        decision=DECISION_POR_FRACTURA.get(cod_pred, 3),
    )
    bits = trama.codificar(fractura)

    # --- Canal ---
    bits_rx, crc_ok = demo.transmitir(bits, ebn0_db, rng)
    n_err = sum(a != b for a, b in zip(bits, bits_rx))
    fractura_rx, _ = trama.decodificar(bits_rx)

    # --- Figura ---
    fig = plt.figure(figsize=(13, 6.6))
    gs = fig.add_gridspec(2, 3, height_ratios=[1.25, 1])

    ax_img = fig.add_subplot(gs[0, 0])
    ax_img.imshow(img, cmap="gray")
    ax_img.set_title(f"Imagen REAL de daño\nverdad: "
                     f"{dataset_real.NOMBRE_CLASE[cod_verdad]}", fontsize=9)
    ax_img.set_xticks([]); ax_img.set_yticks([])

    ax_pr = fig.add_subplot(gs[0, 1])
    clases = dataset_real.CLASES
    etiquetas = [dataset_real.NOMBRE_CLASE[c].split()[0] for c in clases]
    colores = ["#4f8cff" if c == cod_pred else "#9aa4b2" for c in clases]
    ax_pr.bar(range(len(clases)), proba, color=colores)
    ax_pr.set_xticks(range(len(clases)), etiquetas, rotation=30, fontsize=8)
    ax_pr.set_ylim(0, 1)
    ax_pr.set_title("Probabilidad del clasificador real", fontsize=9)

    ax_bits = fig.add_subplot(gs[0, 2])
    arr = np.array(bits_rx).reshape(6, 10)
    err = np.array([a != b for a, b in zip(bits, bits_rx)]).reshape(6, 10)
    ax_bits.imshow(arr, cmap="gray_r", vmin=0, vmax=1)
    ys, xs = np.nonzero(err)
    ax_bits.scatter(xs, ys, s=90, facecolors="none", edgecolors="red", lw=2)
    estado = "CRC OK" if crc_ok else "CRC FALLA"
    ax_bits.set_title(f"Trama tras canal (Eb/N0={ebn0_db:.0f} dB)\n"
                      f"{n_err} error(es) | {estado}", fontsize=9)
    ax_bits.set_xticks([]); ax_bits.set_yticks([])

    ax_s = fig.add_subplot(gs[1, 0:2])
    acierto = "ACIERTO" if cod_pred == cod_verdad else "ERROR de clasificacion"
    demo._caja_diagnostico(ax_s, "Diagnostico en sitio (imagen real)",
                           fractura, conf,
                           extra=f"predijo {dataset_real.NOMBRE_CLASE.get(cod_pred,'?')} "
                                 f"({conf:.0%}) - {acierto}")

    ax_r = fig.add_subplot(gs[1, 2])
    extra = ("Significado preservado." if crc_ok
             else "CRC detecto el error:\nretransmision.")
    demo._caja_diagnostico(ax_r, "Recibido en el centro", fractura_rx, conf,
                           extra=extra)

    fig.suptitle("Pieza C: de una imagen real de daño a la decision",
                 fontsize=13, y=0.99)
    if nombre is None:
        nombre = "demo_real.png"
    return guardar(fig, nombre)


if __name__ == "__main__":
    r = clasificador_real.entrenar_y_evaluar()
    clf = r["clf"]
    # Un ejemplo por clase.
    muestras = dataset_real.listar_muestras()
    vistos = set()
    i = 0
    for ruta, cod in muestras:
        if cod in vistos:
            continue
        vistos.add(cod)
        i += 1
        print(panel(ruta, cod, clf, ebn0_db=8.0, seed=i,
                    nombre=f"demo_real_F{cod}.png"))
        if len(vistos) == len(dataset_real.CLASES):
            break
