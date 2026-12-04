"""
Figura 5 del informe: la trama F1 de 60 bits transmitida en BPSK y recibida
con Eb/N0 = 10, 4 y 0 dB. Se grafican los simbolos recibidos y se mide la BER.

Reproduce la cadena de la seccion 3.2.
"""

from __future__ import annotations

import numpy as np

from . import modulacion, trama
from .estilo import guardar, plt
from .metricas import pb_bpsk


def simular(n_tramas: int = 2000, seed: int = 1):
    rng = np.random.default_rng(seed)
    bits_trama = np.array(trama.codificar(trama.ejemplo_f1()), dtype=int)
    # Repetimos la misma trama n_tramas veces (como en el informe).
    bits = np.tile(bits_trama, n_tramas)
    tx = modulacion.bits_a_simbolos(bits, "BPSK")
    return bits, tx, rng


def figura(nombre: str = "fig5_constelaciones_bpsk.png") -> str:
    valores_ebn0 = [10.0, 4.0, 0.0]
    bits, tx, rng = simular()

    fig, axes = plt.subplots(1, 3, figsize=(12, 4.2), sharey=True)
    for ax, ebn0 in zip(axes, valores_ebn0):
        esn0 = modulacion.ebn0_a_esn0_db(ebn0, "BPSK")
        rx = modulacion.awgn(tx, esn0, rng)
        etiquetas = modulacion.demodular(rx, "BPSK")
        bits_rx = modulacion.simbolos_a_bits(etiquetas, "BPSK")[: len(bits)]
        ber = np.mean(bits != bits_rx)
        ber_teo = float(pb_bpsk(ebn0))

        # Se grafican 1200 simbolos como en la Figura 5.
        m = min(1200, len(rx))
        ax.scatter(rx[:m].real, rx[:m].imag, s=4, alpha=0.35, color="#1f77b4")
        ax.scatter([-1, 1], [0, 0], marker="x", s=120, color="red", linewidths=2,
                   label="simbolos ideales")
        ax.axhline(0, color="gray", lw=0.6)
        ax.axvline(0, color="gray", lw=0.6)
        ax.set_xlim(-2.2, 2.2)
        ax.set_ylim(-2.2, 2.2)
        ax.set_aspect("equal")
        ax.set_xlabel("I (en fase)")
        ax.set_title(f"Eb/N0 = {ebn0:.0f} dB")
        texto = f"BER medida: {ber:.2e}\nteorica: {ber_teo:.2e}"
        ax.text(0.03, 0.03, texto, transform=ax.transAxes, fontsize=8,
                va="bottom", ha="left",
                bbox=dict(boxstyle="round", fc="white", ec="gray", alpha=0.85))
    axes[0].set_ylabel("Q (cuadratura)")
    fig.suptitle("Trama F1 (60 bits) en BPSK sobre canal AWGN", y=1.02)
    return guardar(fig, nombre)


if __name__ == "__main__":
    print("Guardada:", figura())
