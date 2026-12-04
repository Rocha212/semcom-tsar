"""
Figura 4 del informe: volumen de datos en cada nivel de Weaver y tiempo de
transmision a 1 kbit/s. Muestra por que la comunicacion semantica pasa de
dias a decimas de segundo.
"""

from __future__ import annotations

import numpy as np

from .estilo import guardar, plt
from .metricas import bytes_crudos_por_m2, tiempo_transmision_s


def _etiqueta_tiempo(bits: float) -> str:
    s = tiempo_transmision_s(bits, 1000.0)
    if s >= 86400:
        return f"{s/86400:.1f} dias"
    if s >= 3600:
        return f"{s/3600:.1f} h"
    if s >= 1:
        return f"{s:.1f} s"
    return f"{s*1000:.0f} ms"


def figura(nombre: str = "fig4_compresion_weaver.png") -> str:
    crudo_bits = bytes_crudos_por_m2() * 8
    vol3d_bits = 200 * 200 * 80 * 64          # 3.2 M voxeles * 64 bit = 25.6 MB
    trama_bits = 60
    decision_bits = np.log2(3)                # ~1.58 bit

    niveles = [
        ("Cubo crudo (A)", crudo_bits),
        ("Volumen 3D (A-B)", vol3d_bits),
        ("Trama semantica (B-C)", trama_bits),
        ("Decision (C)", decision_bits),
    ]
    nombres = [n for n, _ in niveles]
    valores = [v for _, v in niveles]

    fig, ax = plt.subplots(figsize=(10, 4.2))
    y = np.arange(len(niveles))
    ax.barh(y, valores, color=["#8c9fd4"] * len(niveles), edgecolor="#33497a")
    ax.set_yticks(y)
    ax.set_yticklabels(nombres)
    ax.set_xscale("log")
    ax.set_xlim(1, 1e13)
    ax.set_xlabel("Bits (escala logaritmica)")
    ax.invert_yaxis()
    for yi, v in zip(y, valores):
        if v >= 1e6:
            txt = f"{v/8/1e6:.1f} MB: {_etiqueta_tiempo(v)}"
        else:
            txt = f"{v:.0f} bit: {_etiqueta_tiempo(v)}" if v >= 2 else f"{v:.2f} bit"
        ax.text(v * 1.5, yi, txt, va="center", fontsize=9)
    ax.set_title("Volumen por nivel de Weaver y tiempo a 1 kbit/s")
    return guardar(fig, nombre)


if __name__ == "__main__":
    print("Guardada:", figura())
