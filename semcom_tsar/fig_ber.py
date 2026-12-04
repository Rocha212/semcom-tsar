"""
Figura 7 del informe: probabilidad de error de bit (Pb) y de trama (Ptrama,
60 bits) para BPSK en AWGN, con curvas teoricas (ecuacion 9) y una simulacion
de Monte Carlo de la fraccion de tramas descartadas por el CRC-8.
"""

from __future__ import annotations

import numpy as np

from . import modulacion, trama
from .estilo import guardar, plt
from .metricas import p_trama, pb_bpsk


def monte_carlo_crc(ebn0_db: float, n_tramas: int, rng: np.random.Generator):
    """Fraccion de tramas con error detectado por el CRC y errores no detectados
    en los campos criticos (tipo de fractura y decision)."""
    base = trama.ejemplo_f1()
    bits_tx = np.array(trama.codificar(base), dtype=int)
    descartadas = 0
    no_detectados_criticos = 0
    esn0 = modulacion.ebn0_a_esn0_db(ebn0_db, "BPSK")
    for _ in range(n_tramas):
        tx = modulacion.bits_a_simbolos(bits_tx, "BPSK")
        rx = modulacion.awgn(tx, esn0, rng)
        etiquetas = modulacion.demodular(rx, "BPSK")
        bits_rx = modulacion.simbolos_a_bits(etiquetas, "BPSK")[: len(bits_tx)]
        frac, crc_ok = trama.decodificar(list(bits_rx))
        if not crc_ok:
            descartadas += 1
        else:
            # Error no detectado: CRC paso pero cambio un campo critico.
            if (frac.tipo_fractura != base.tipo_fractura
                    or frac.decision != base.decision):
                no_detectados_criticos += 1
    return descartadas / n_tramas, no_detectados_criticos / n_tramas


def figura(nombre: str = "fig7_ber_fer.png", n_tramas: int = 5000,
           seed: int = 3) -> str:
    rng = np.random.default_rng(seed)
    ebn0 = np.linspace(-2, 14, 200)
    pb = pb_bpsk(ebn0)
    pfr = p_trama(pb)

    puntos_eb = [-2, 0, 2, 4, 6, 8, 10]
    frac_descartadas = []
    for eb in puntos_eb:
        d, _ = monte_carlo_crc(eb, n_tramas, rng)
        frac_descartadas.append(d)

    fig, ax = plt.subplots(figsize=(8, 5))
    ax.semilogy(ebn0, pb, "-", color="#1f77b4", label="Pb teorica (BPSK)")
    ax.semilogy(ebn0, pfr, "--", color="#d62728",
                label=f"Ptrama teorica ({trama.TOTAL_BITS} bit)")
    fd = np.array(frac_descartadas)
    mask = fd > 0
    ax.semilogy(np.array(puntos_eb)[mask], fd[mask], "ko", ms=7,
                label="Tramas descartadas por CRC (simulacion)")
    ax.set_xlabel("Eb/N0 (dB)")
    ax.set_ylabel("Probabilidad")
    ax.set_ylim(1e-8, 2)
    ax.set_xlim(-2, 14)
    ax.legend(loc="lower left", fontsize=9)
    ax.set_title("BER y FER para BPSK en AWGN (sin codigo de canal)")
    ruta = guardar(fig, nombre)

    print("Fraccion de tramas descartadas por CRC (simulacion):")
    for eb, d in zip(puntos_eb, frac_descartadas):
        print(f"  Eb/N0={eb:3d} dB -> {d:.4f}")
    return ruta


if __name__ == "__main__":
    print("Guardada:", figura())
