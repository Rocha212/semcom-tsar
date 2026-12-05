"""
Ejecuta los dos diagramas de flujo de GNU Radio 3.10 (compilados con grcc a
partir de los .grc del informe) sin pantalla, mide la BER y guarda capturas
reales de la interfaz Qt de GNU Radio.

Uso (con un entorno que tenga GNU Radio 3.10 + qtgui):
    QT_QPA_PLATFORM=offscreen python capturar_grc.py

Salida: figuras/grc_bpsk_*.png, figuras/grc_comparador_*.png y
        figuras/grc_mediciones.json
"""

from __future__ import annotations

import json
import math
import os
import sys

from PyQt5 import Qt, QtCore
from gnuradio import blocks

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, "generado"))
SALIDA = os.path.join(AQUI, "..", "figuras")
os.makedirs(SALIDA, exist_ok=True)

# El bloque Throttle solo limita la velocidad de la simulacion (no cambia las
# muestras). En este entorno sin reloj de tiempo real no deja pasar datos, asi
# que se reemplaza por un Copy: el flujo de senal es identico, solo que corre a
# la maxima velocidad de la CPU (mas bits medidos por segundo).
blocks.throttle = lambda itemsize, rate, ignore_tags=True: blocks.copy(itemsize)

import comparador_modulaciones as comp  # noqa: E402
import trama_semantica_bpsk as tsb  # noqa: E402


def amp_desde_db(db: float) -> float:
    """Amplitud del ruido de GNU Radio para un Es/N0 (o Eb/N0 en BPSK) dado."""
    return 10 ** (-db / 20.0)


def fijar_ruido(tb, amp: float) -> None:
    """Mueve el control deslizante de la interfaz (asi la captura muestra el
    valor usado) y aplica la amplitud al bloque de ruido."""
    tb._noise_amp_win.d_widget.setValue(round(amp, 3))
    tb.set_noise_amp(amp)


def correr(qapp, tb, segundos: float, ancho: int = 1100, alto: int = 640):
    tb.start()
    tb.show()
    tb.resize(ancho, alto)
    loop = QtCore.QEventLoop()
    QtCore.QTimer.singleShot(int(segundos * 1000), loop.quit)
    loop.exec_()


def ber_teorica(ebn0_db: float) -> float:
    return 0.5 * math.erfc(math.sqrt(10 ** (ebn0_db / 10)))


def main() -> None:
    qapp = Qt.QApplication(sys.argv)
    medidas = {"bpsk": [], "comparador": []}

    # ------------------------------------------------------------------
    # 1) Trama F1 de 60 bits en BPSK: BER medida en vivo por GNU Radio.
    # ------------------------------------------------------------------
    for ebn0 in (10.0, 4.0, 0.0):
        tb = tsb.trama_semantica_bpsk()
        fijar_ruido(tb, amp_desde_db(ebn0))
        # Sonda adicional sobre la salida del contador de errores (XOR) para
        # medir la BER acumulada en todo el intervalo, no solo la ventana.
        cnt = blocks.vector_sink_f()
        tb.connect((tb.a_float, 0), (cnt, 0))
        correr(qapp, tb, 4.0)
        pix = tb.grab()
        tb.stop(); tb.wait()
        datos = list(cnt.data())
        # Se descartan los primeros simbolos (retardo de los filtros).
        datos = datos[200:]
        ber = sum(datos) / max(len(datos), 1)
        ruta = os.path.join(SALIDA, f"grc_bpsk_{int(ebn0)}dB.png")
        pix.save(ruta)
        medidas["bpsk"].append({
            "ebn0_db": ebn0, "amp_ruido": amp_desde_db(ebn0),
            "bits": len(datos), "ber_gnuradio": ber,
            "ber_teorica": ber_teorica(ebn0), "captura": os.path.basename(ruta),
        })
        print(f"BPSK Eb/N0={ebn0:4.1f} dB  bits={len(datos):7d}  "
              f"BER GNU Radio={ber:.3e}  teorica={ber_teorica(ebn0):.3e}")
        tb.close()

    # ------------------------------------------------------------------
    # 2) Comparador BPSK / QPSK / 8-PSK con el mismo Es/N0.
    # ------------------------------------------------------------------
    for esn0 in (7.0, 14.0):
        tb = comp.comparador_modulaciones()
        fijar_ruido(tb, amp_desde_db(esn0))
        sinks = {}
        for m in ("bpsk", "qpsk", "8psk"):
            s = blocks.vector_sink_c()
            tb.connect((getattr(tb, f"rrc_rx_{m}"), 0), (s, 0))
            sinks[m] = s
        correr(qapp, tb, 3.0, ancho=1500, alto=560)
        pix = tb.grab()
        tb.stop(); tb.wait()
        ruta = os.path.join(SALIDA, f"grc_comparador_{int(esn0)}dB.png")
        pix.save(ruta)
        fila = {"esn0_db": esn0, "captura": os.path.basename(ruta)}
        for m, s in sinks.items():
            fila[f"n_{m}"] = len(s.data())
        medidas["comparador"].append(fila)
        print(f"Comparador Es/N0={esn0} dB -> {ruta}")
        tb.close()

    with open(os.path.join(SALIDA, "grc_mediciones.json"), "w") as f:
        json.dump(medidas, f, indent=2)


if __name__ == "__main__":
    main()
