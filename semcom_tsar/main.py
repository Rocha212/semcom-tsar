"""
Punto de entrada: ejecuta la cadena completa de comunicacion semantica del
T-SAR (Pieza A del informe) y genera todas las figuras.

Uso:
    python -m semcom_tsar.main
"""

from __future__ import annotations

from . import (
    clasificador,
    demo,
    fig_ber,
    fig_comparador,
    fig_compresion,
    fig_confusion,
    fig_constelaciones,
    fig_galeria,
    firmas,
    plantilla_web,
    trama,
)
from .metricas import compresion, tiempo_transmision_s


def demostrar_trama() -> None:
    print("=" * 70)
    print("TRAMA SEMANTICA DE 60 BITS (Tabla 4)")
    print("=" * 70)
    f = trama.ejemplo_f1()
    bits = trama.codificar(f)
    cadena = "".join(map(str, bits))
    print(f"Trama ({len(bits)} bits): {cadena}")
    print(f"En hexadecimal: {trama._bits_a_bytes(bits).hex()}  ({len(bits)//8} bytes)")
    f_rx, crc_ok = trama.decodificar(bits)
    print(f"CRC-8 valido: {crc_ok}")
    print(f"Significado reconstruido en el receptor:\n  {f_rx.descripcion()}")
    print()


def demostrar_compresion() -> None:
    print("=" * 70)
    print("COMPRESION ENTRE EL DATO CRUDO Y LA TRAMA (Ecuaciones 1 y 7)")
    print("=" * 70)
    c = compresion()
    print(f"Dato crudo por m2:        {c['crudo_MB']:.1f} MB")
    print(f"Trama semantica:          {c['trama_bytes']} bytes (60 bit)")
    print(f"Compresion sin FEC:       {c['rho_sin_fec']:.2e}  ({c['rho_sin_fec_dB']:.1f} dB)")
    print(f"Compresion con FEC 1/2:   {c['rho_con_fec']:.2e}  ({c['rho_con_fec_dB']:.1f} dB)")
    dias = tiempo_transmision_s(c["crudo_bytes"] * 8) / 86400
    print(f"Tiempo del dato crudo @ 1 kbit/s:  {dias:.1f} dias")
    print(f"Tiempo de la trama   @ 1 kbit/s:  {tiempo_transmision_s(60):.3f} s")
    print()


def demostrar_clasificador() -> None:
    print("=" * 70)
    print("CLASIFICADOR DE FIRMAS DE RADAR (nivel B)")
    print("=" * 70)
    import numpy as np
    M = clasificador.matriz_confusion(repeticiones=50, seed=0)
    exact = np.trace(M) / M.sum()
    print(f"Exactitud global sobre firmas ruidosas: {exact:.1%}")
    print()


def generar_figuras() -> None:
    print("=" * 70)
    print("GENERANDO FIGURAS")
    print("=" * 70)
    print("Figura 4 (compresion):      ", fig_compresion.figura())
    print("Figura 5 (constelaciones):  ", fig_constelaciones.figura())
    print("Figura 6 (comparador):      ", fig_comparador.figura())
    print("Figura 7 (BER/FER):         ", fig_ber.figura())
    print("Figura 8 (galeria firmas):  ", fig_galeria.figura())
    print("Figura 9 (matriz confusion):", fig_confusion.figura())
    print()


def generar_demos() -> None:
    print("=" * 70)
    print("PANELES DEMO END-TO-END (un panel por fractura)")
    print("=" * 70)
    # Canal degradado (4 dB) para F1 y uno bueno (10 dB); luego una galeria.
    print(demo.panel(1, ebn0_db=10.0, seed=2, nombre="demo_F1_buena.png"))
    print(demo.panel(1, ebn0_db=2.0, seed=5, nombre="demo_F1_degradada.png"))
    for cod in firmas.GENERADORES:
        ruta = demo.panel(cod, ebn0_db=8.0, seed=cod,
                          nombre=f"demo_F{cod}.png")
        print(ruta)
    print()


def generar_demo_interactiva() -> None:
    print("=" * 70)
    print("DEMO INTERACTIVA (HTML autonomo)")
    print("=" * 70)
    print(plantilla_web.generar())
    print()


def main() -> None:
    demostrar_trama()
    demostrar_compresion()
    demostrar_clasificador()
    generar_figuras()
    generar_demos()
    generar_demo_interactiva()
    print("Listo. Figuras y paneles en 'figuras/'; demo interactiva en 'web/index.html'.")


if __name__ == "__main__":
    main()
