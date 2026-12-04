"""
Demostracion end-to-end de la comunicacion semantica del T-SAR.

Cadena completa (Figura 3 del informe):

  firma de radar  ->  clasificador  ->  trama de 60 bits  ->  canal BPSK ruidoso
                                                                     |
     decision recibida  <-  interpretador  <-  decodificador (CRC)  <-

Genera un panel lado a lado:
  IZQUIERDA  = lo que "ve" el T-SAR y el diagnostico extraido en sitio.
  DERECHA    = lo que llega al centro de coordinacion tras el canal degradado.

Asi se comprueba visualmente si la comunicacion semantica preserva el
significado (o si el CRC detecta el error y pide retransmision).
"""

from __future__ import annotations

import numpy as np

from . import clasificador, firmas, modulacion, trama
from .estilo import guardar, plt

# Decision NSR-10 por tipo de fractura (simplificacion de la Tabla 6 para la
# demo: el riesgo "critico/severo" -> rojo; "alto" -> amarillo; "bajo" -> verde).
# 0=verde, 1=amarillo, 2=rojo.
DECISION_POR_FRACTURA = {
    1: 2,   # F1 critico
    2: 1,   # F2 moderado-alto
    3: 2,   # F3 critico
    4: 2,   # F4 critico
    5: 2,   # F5 critico
    6: 1,   # F6 alto
    7: 1,   # F7 alto
    8: 1,   # F8 alto
    9: 2,   # F9 severo global
    10: 0,  # F10 bajo para el portico
    11: 3,  # indeterminada -> ensayo adicional
    0: 0,   # ninguna -> verde
}

COLOR_DECISION = {0: "#2ca02c", 1: "#e6b800", 2: "#d62728", 3: "#7f7f7f"}


def construir_trama(img: np.ndarray) -> tuple[trama.Fractura, float]:
    """Clasifica la firma y arma la trama semantica en sitio."""
    cod, confianza = clasificador.clasificar(img)
    f = trama.Fractura(
        continua=0,
        piso=1,
        elemento=3,
        tipo_elemento=0,                      # columna
        tipo_fractura=cod,
        orientacion=4,                        # 45 grados (demo)
        humedad=0,
        clase_ancho=3,
        profundidad=22,
        posicion_refuerzo=2,
        seccion=40,
        hiperbolas=2,
        confianza=int(round(confianza * 15)),
        decision=DECISION_POR_FRACTURA.get(cod, 3),
    )
    return f, confianza


def transmitir(bits: list[int], ebn0_db: float,
               rng: np.random.Generator) -> tuple[list[int], bool]:
    """Pasa la trama por BPSK + AWGN y devuelve (bits_rx, crc_ok)."""
    tx = modulacion.bits_a_simbolos(np.array(bits), "BPSK")
    esn0 = modulacion.ebn0_a_esn0_db(ebn0_db, "BPSK")
    rx = modulacion.awgn(tx, esn0, rng)
    etiquetas = modulacion.demodular(rx, "BPSK")
    bits_rx = modulacion.simbolos_a_bits(etiquetas, "BPSK")[: len(bits)]
    f_rx, crc_ok = trama.decodificar(list(bits_rx))
    return list(bits_rx), crc_ok


def _caja_diagnostico(ax, titulo, fractura, confianza, extra=""):
    ax.axis("off")
    dec = fractura.decision
    color = COLOR_DECISION.get(dec, "#333")
    texto = fractura.descripcion()
    ax.text(0.5, 1.02, titulo, transform=ax.transAxes, ha="center",
            va="bottom", fontsize=11, fontweight="bold")
    # Semaforo de decision.
    ax.add_patch(plt.Rectangle((0.02, 0.80), 0.96, 0.15,
                 transform=ax.transAxes, color=color, alpha=0.85))
    ax.text(0.5, 0.875, trama.DECISION[dec].upper(), transform=ax.transAxes,
            ha="center", va="center", fontsize=13, fontweight="bold",
            color="white")
    # Texto del diagnostico, envuelto.
    import textwrap
    envuelto = "\n".join(textwrap.wrap(texto, 46))
    ax.text(0.03, 0.72, envuelto, transform=ax.transAxes, va="top",
            fontsize=8.5, family="monospace")
    if extra:
        ax.text(0.03, 0.06, extra, transform=ax.transAxes, va="bottom",
                fontsize=8.5, color="#333")


def panel(codigo_verdadero: int, ebn0_db: float = 4.0,
          seed: int = 0, nombre: str | None = None) -> str:
    """Panel de 2x2: firma + diagnostico en sitio | trama recibida + decision."""
    rng = np.random.default_rng(seed)
    img = firmas.generar(codigo_verdadero, seed=seed + 1)

    # --- En sitio: clasificar y armar la trama ---
    fractura, conf = construir_trama(img)
    bits = trama.codificar(fractura)

    # --- Canal ---
    bits_rx, crc_ok = transmitir(bits, ebn0_db, rng)
    n_err = sum(a != b for a, b in zip(bits, bits_rx))
    fractura_rx, _ = trama.decodificar(bits_rx)

    fig = plt.figure(figsize=(12, 6.5))
    gs = fig.add_gridspec(2, 2, height_ratios=[1.3, 1])

    # Arriba izquierda: firma de radar.
    ax_img = fig.add_subplot(gs[0, 0])
    ax_img.imshow(img, cmap="inferno")
    ax_img.set_title(f"Lo que ve el T-SAR (C-scan)\nverdad: "
                     f"{firmas.GENERADORES[codigo_verdadero][0]}", fontsize=10)
    ax_img.set_xticks([]); ax_img.set_yticks([])

    # Arriba derecha: representacion de la trama recibida (bits).
    ax_bits = fig.add_subplot(gs[0, 1])
    arr = np.array(bits_rx).reshape(6, 10)
    errores = np.array([a != b for a, b in zip(bits, bits_rx)]).reshape(6, 10)
    ax_bits.imshow(arr, cmap="gray_r", vmin=0, vmax=1)
    ys, xs = np.nonzero(errores)
    ax_bits.scatter(xs, ys, s=120, facecolors="none", edgecolors="red", lw=2)
    estado = "CRC OK" if crc_ok else "CRC FALLA -> retransmitir"
    ax_bits.set_title(f"Trama de 60 bits tras el canal (Eb/N0={ebn0_db:.0f} dB)\n"
                      f"{n_err} bit(s) con error  |  {estado}", fontsize=10)
    ax_bits.set_xticks([]); ax_bits.set_yticks([])

    # Abajo izquierda: diagnostico en sitio.
    ax_sitio = fig.add_subplot(gs[1, 0])
    _caja_diagnostico(ax_sitio, "Diagnostico en sitio (transmisor)",
                      fractura, conf,
                      extra=f"clasificador: confianza {conf:.0%}")

    # Abajo derecha: diagnostico reconstruido en el centro.
    ax_centro = fig.add_subplot(gs[1, 1])
    if crc_ok:
        extra = "Significado preservado por la comunicacion semantica."
    else:
        extra = ("Error detectado por el CRC: la trama se descarta y se\n"
                 "pide de nuevo (no se toma una decision equivocada).")
    _caja_diagnostico(ax_centro, "Recibido en el centro de coordinacion",
                      fractura_rx, conf, extra=extra)

    fig.suptitle("Comunicacion semantica del T-SAR: del radar a la decision",
                 fontsize=13, y=0.99)
    if nombre is None:
        nombre = f"demo_F{codigo_verdadero}_eb{int(ebn0_db)}.png"
    return guardar(fig, nombre)


if __name__ == "__main__":
    # Un canal bueno (sin errores) y uno degradado (con errores) para F1.
    print(panel(1, ebn0_db=10.0, seed=2, nombre="demo_F1_buena.png"))
    print(panel(1, ebn0_db=2.0, seed=5, nombre="demo_F1_degradada.png"))
