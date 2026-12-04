"""
Demostracion end-to-end con B-scans FDTD reales (Pieza B).

Cadena:  escena de concreto -> FDTD -> B-scan -> clasificador FDTD ->
         trama de 60 bits -> canal BPSK ruidoso -> decision recibida.

A diferencia de demo.py (Pieza A, firmas sinteticas), aqui la "imagen" que ve
el radar se obtiene resolviendo las ecuaciones de Maxwell. Panel lado a lado:
la escena + B-scan + diagnostico | la trama recibida + decision.
"""

from __future__ import annotations

import numpy as np

from . import bscan, clasificador_fdtd, demo, escenas, firmas, trama
from .demo import COLOR_DECISION, DECISION_POR_FRACTURA
from .estilo import guardar, plt


def panel(cod_verdadero: int, ebn0_db: float = 6.0, seed: int = 0,
          plantillas=None, nombre: str | None = None) -> str:
    rng = np.random.default_rng(seed)
    f = 3.3e9

    # --- Escena + FDTD + B-scan ---
    esc = escenas.escena_fractura(cod_verdadero, 160, 130, 2.5e-3, f, seed=seed)
    B = bscan.generar_bscan(esc, f, n_trazas=36)
    env = bscan.normalizar(B)

    # --- Clasificar el B-scan real ---
    if plantillas is None:
        plantillas = clasificador_fdtd.construir_plantillas(f=f)
    cod_pred, conf = clasificador_fdtd.clasificar(B, plantillas)

    # --- Armar la trama con lo clasificado ---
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
    gs = fig.add_gridspec(2, 3, height_ratios=[1.25, 1], width_ratios=[1, 1, 1])

    # Escena.
    ax_esc = fig.add_subplot(gs[0, 0])
    vis = esc.eps_r.copy(); vis[esc.pec] = -5
    ax_esc.imshow(vis, cmap="viridis", aspect="auto")
    ax_esc.set_title(f"Escena (verdad: {firmas.GENERADORES[cod_verdadero][0]})",
                     fontsize=9)
    ax_esc.set_xticks([]); ax_esc.set_yticks([])

    # B-scan.
    ax_b = fig.add_subplot(gs[0, 1])
    ax_b.imshow(env[: env.shape[0]*3//4, :], cmap="gray", aspect="auto")
    ax_b.set_title("B-scan FDTD (lo que mide el radar)", fontsize=9)
    ax_b.set_xticks([]); ax_b.set_yticks([])

    # Bits recibidos.
    ax_bits = fig.add_subplot(gs[0, 2])
    arr = np.array(bits_rx).reshape(6, 10)
    errores = np.array([a != b for a, b in zip(bits, bits_rx)]).reshape(6, 10)
    ax_bits.imshow(arr, cmap="gray_r", vmin=0, vmax=1)
    ys, xs = np.nonzero(errores)
    ax_bits.scatter(xs, ys, s=90, facecolors="none", edgecolors="red", lw=2)
    estado = "CRC OK" if crc_ok else "CRC FALLA"
    ax_bits.set_title(f"Trama tras canal (Eb/N0={ebn0_db:.0f} dB)\n"
                      f"{n_err} error(es) | {estado}", fontsize=9)
    ax_bits.set_xticks([]); ax_bits.set_yticks([])

    # Diagnostico en sitio.
    ax_s = fig.add_subplot(gs[1, 0:2])
    demo._caja_diagnostico(ax_s, "Diagnostico en sitio (clasificacion del B-scan)",
                           fractura, conf,
                           extra=f"clasificador FDTD: predijo "
                                 f"{firmas.GENERADORES.get(cod_pred, ('?',))[0]}, "
                                 f"confianza {conf:.0%}")

    # Diagnostico recibido.
    ax_r = fig.add_subplot(gs[1, 2])
    extra = ("Significado preservado." if crc_ok
             else "CRC detecto el error:\nse pide retransmision.")
    demo._caja_diagnostico(ax_r, "Recibido en el centro", fractura_rx, conf,
                           extra=extra)

    fig.suptitle("Pieza B: del FDTD real a la decision por comunicacion semantica",
                 fontsize=13, y=0.99)
    if nombre is None:
        nombre = f"demo_fdtd_F{cod_verdadero}.png"
    return guardar(fig, nombre)


if __name__ == "__main__":
    plantillas = clasificador_fdtd.construir_plantillas()
    print(panel(1, ebn0_db=8.0, seed=1, plantillas=plantillas))
    print(panel(6, ebn0_db=8.0, seed=6, plantillas=plantillas))
