"""
Figura 6 del informe: BPSK, QPSK y 8-PSK con el MISMO ruido (mismo Es/N0),
que es lo que ocurre en un canal fisico comun. Como comparten Es/N0, QPSK
queda con 3 dB menos de Eb/N0 y 8-PSK con ~4.8 dB menos. Se mide la SER.
"""

from __future__ import annotations

import numpy as np

from . import modulacion
from .estilo import guardar, plt
from .metricas import ser_mpsk


def figura(nombre: str = "fig6_comparador_modulaciones.png",
           esn0_db: float = 7.0, n_simbolos: int = 60000, seed: int = 2) -> str:
    rng = np.random.default_rng(seed)
    mods = [("BPSK", 2), ("QPSK", 4), ("8PSK", 8)]

    fig, axes = plt.subplots(1, 3, figsize=(12, 4.2), sharey=True)
    for ax, (mod, M) in zip(axes, mods):
        k = modulacion.BITS_POR_SIMBOLO[mod]
        bits = rng.integers(0, 2, n_simbolos * k)
        tx = modulacion.bits_a_simbolos(bits, mod)
        rx = modulacion.awgn(tx, esn0_db, rng)  # MISMO Es/N0 para todas
        etiquetas_rx = modulacion.demodular(rx, mod)
        # SER: comparar etiquetas transmitidas vs recibidas.
        etiquetas_tx = modulacion.demodular(tx, mod)
        ser = np.mean(etiquetas_tx != etiquetas_rx)
        ser_teo = float(ser_mpsk(esn0_db, M))
        ebn0_equiv = modulacion.esn0_a_ebn0_db(esn0_db, mod)

        m = min(1500, len(rx))
        ax.scatter(rx[:m].real, rx[:m].imag, s=4, alpha=0.30, color="#1f77b4")
        tabla = modulacion.constelacion(M)
        ax.scatter(tabla.real, tabla.imag, marker="x", s=120, color="red",
                   linewidths=2)
        ax.axhline(0, color="gray", lw=0.6)
        ax.axvline(0, color="gray", lw=0.6)
        ax.set_xlim(-2.2, 2.2)
        ax.set_ylim(-2.2, 2.2)
        ax.set_aspect("equal")
        ax.set_xlabel("I (en fase)")
        ax.set_title(f"{mod}, Eb/N0 = {ebn0_equiv:.1f} dB")
        texto = f"SER medida: {ser:.2e}\nteorica: {ser_teo:.2e}"
        ax.text(0.03, 0.03, texto, transform=ax.transAxes, fontsize=8,
                va="bottom", ha="left",
                bbox=dict(boxstyle="round", fc="white", ec="gray", alpha=0.85))
    axes[0].set_ylabel("Q (cuadratura)")
    fig.suptitle(f"BPSK vs QPSK vs 8-PSK con el mismo ruido (Es/N0 = {esn0_db:.0f} dB)",
                 y=1.02)
    return guardar(fig, nombre)


if __name__ == "__main__":
    print("Guardada:", figura())
