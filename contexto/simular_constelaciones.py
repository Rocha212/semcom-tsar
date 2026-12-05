"""
Simulacion de las figuras 5 y 6 del informe
"Comunicacion semantica y evaluacion segun la NSR-10 ..." (T. Rocha Castano).

Reproduce, con NumPy, la misma cadena de los dos diagramas de flujo de GNU Radio
(1_trama_semantica_bpsk.grc y 2_comparador_modulaciones.grc):

  bits -> simbolos (energia media 1) -> filtro RRC interpolador (4 muestras/simbolo)
       -> + ruido AWGN complejo -> filtro RRC adaptado decimador (1 muestra/simbolo)
       -> constelacion y decision por distancia minima

Con filtros de energia unitaria, la varianza compleja del ruido por muestra es
sigma^2 = 1/(Es/N0), es decir, la amplitud del bloque "Noise Source" de GNU Radio
es  noise_amp = 10**(-Es/N0[dB]/20), con Es/N0 = k * Eb/N0 (k = bits por simbolo).

Uso:  python simular_constelaciones.py      (requiere numpy y matplotlib)
Salida: fig5_bpsk_ruido.pdf/.png y fig6_comparador.pdf/.png en esta carpeta,
        y un resumen de BER/SER medidas frente a las teoricas.
"""
from math import erfc, sqrt, sin, pi
from pathlib import Path

import numpy as np
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

# ---------------------------------------------------------------------------
# Parametros comunes (los mismos de los archivos .grc)
# ---------------------------------------------------------------------------
SPS = 4            # muestras por simbolo
ALPHA = 0.35       # factor de caida del coseno alzado
SPAN = 11          # duracion del filtro en simbolos
NTAPS = SPAN * SPS + 1   # 45 coeficientes; retardo total de los 2 filtros = SPAN simbolos
SALIDA = Path(__file__).resolve().parent


def rrc_taps(sps=SPS, alpha=ALPHA, ntaps=NTAPS):
    """Igual a firdes.root_raised_cosine(sqrt(sps), sps, 1.0, alpha, ntaps) de GNU Radio.

    firdes normaliza la suma de los coeficientes a la ganancia; con ganancia sqrt(sps)
    la energia del filtro queda en ~1, de modo que la salida del filtro adaptado en el
    instante de muestreo es el simbolo transmitido.
    """
    ntaps |= 1
    h = np.empty(ntaps)
    for i in range(ntaps):
        xi = i - ntaps // 2
        x1 = pi * xi / sps
        x2 = 4 * alpha * xi / sps
        x3 = x2 * x2 - 1
        if abs(x3) >= 1e-6:
            if i != ntaps // 2:
                num = np.cos((1 + alpha) * x1) + np.sin((1 - alpha) * x1) / (4 * alpha * xi / sps)
            else:
                num = np.cos((1 + alpha) * x1) + (1 - alpha) * pi / (4 * alpha)
            den = x3 * pi
        else:
            x3 = (1 - alpha) * x1
            x2 = (1 + alpha) * x1
            num = (np.sin(x2) * (1 + alpha) * pi
                   - np.cos(x3) * ((1 - alpha) * pi * sps) / (4 * alpha * xi)
                   + np.sin(x3) * sps * sps / (4 * alpha * xi * xi))
            den = -32 * pi * alpha ** 3 * xi / sps
        h[i] = 4 * alpha * num / den
    return h * sqrt(sps) / h.sum()


# ---------------------------------------------------------------------------
# Constelaciones con energia media unitaria y codigo Gray
# ---------------------------------------------------------------------------
def tabla_psk(m):
    """Tabla de simbolos de M-PSK indexada por el valor de los bits (Gray)."""
    tabla = np.empty(m, complex)
    fase0 = pi / 4 if m == 4 else 0.0
    for p in range(m):                 # p: posicion sobre el circulo
        gray = p ^ (p >> 1)            # bits que lleva esa posicion
        tabla[gray] = np.exp(1j * (fase0 + 2 * pi * p / m))
    if m == 2:
        tabla = np.array([-1.0 + 0j, 1.0 + 0j])   # bit 0 -> -1, bit 1 -> +1
    return tabla


# ---------------------------------------------------------------------------
# Trama semantica F1 de la tabla 4 (60 bits)
# ---------------------------------------------------------------------------
CAMPOS = [  # (campo, bits, valor)
    ("continua", 1, 0),
    ("piso", 4, 1),
    ("elemento C-3 (eje C=2, numero 3 -> 2*16+3)", 8, 35),
    ("tipo de elemento: columna", 3, 0),
    ("tipo de fractura: F1 (0=ninguna, 1..10=F1..F10, 11=indet.)", 4, 1),
    ("orientacion psi = 45 grados (4 x 11,25)", 4, 4),
    ("humedad: seca", 2, 0),
    ("clase de ancho: 2-3 mm", 3, 3),
    ("profundidad z = 22 cm", 6, 22),
    ("posicion: nucleo", 2, 2),
    ("seccion afectada p = 40 %", 7, 40),
    ("hiperbolas: interrumpidas", 2, 2),
    ("confianza: nivel 12 de 15", 4, 12),
    ("decision: rojo", 2, 2),
]


def crc8(bits, poly=0x07):
    """CRC-8 (polinomio x^8+x^2+x+1, valor inicial 0), bit a bit, MSB primero."""
    reg = 0
    for b in bits:
        top = ((reg >> 7) & 1) ^ b
        reg = (reg << 1) & 0xFF
        if top:
            reg ^= poly
    return [(reg >> (7 - i)) & 1 for i in range(8)]


def trama_f1():
    bits = []
    for _, n, v in CAMPOS:
        bits += [(v >> (n - 1 - i)) & 1 for i in range(n)]
    bits += crc8(bits)
    assert len(bits) == 60
    return np.array(bits, dtype=np.uint8)


# ---------------------------------------------------------------------------
# Cadena de transmision (identica a los diagramas de flujo)
# ---------------------------------------------------------------------------
def transmitir(indices, tabla, esn0_db, rng):
    a = tabla[indices]
    h = rrc_taps()
    up = np.zeros(len(a) * SPS, complex)
    up[::SPS] = a
    tx = np.convolve(up, h)[: len(up)]                      # RRC interpolador
    sigma = 10 ** (-esn0_db / 20)                           # amplitud del Noise Source
    ruido = sigma * (rng.standard_normal(len(tx)) + 1j * rng.standard_normal(len(tx))) / sqrt(2)
    rx = np.convolve(tx + ruido, h)[: len(tx)]              # RRC adaptado
    y = rx[::SPS]                                           # 1 muestra por simbolo
    return y[SPAN:], indices[: len(y) - SPAN]               # retardo de SPAN simbolos


def decidir(y, tabla):
    return np.argmin(np.abs(y[:, None] - tabla[None, :]), axis=1)


def errores_de_bit(tx_idx, rx_idx, k):
    dif = np.bitwise_xor(tx_idx, rx_idx)
    return int(sum(((dif >> i) & 1).sum() for i in range(k)))


def q(x):
    return 0.5 * erfc(x / sqrt(2))


def ser_teorica(m, esn0_db):
    g = 10 ** (esn0_db / 10)
    if m == 2:
        return q(sqrt(2 * g))
    if m == 4:
        p = q(sqrt(g))
        return 2 * p - p * p
    return 2 * q(sqrt(2 * g) * sin(pi / m))     # aproximacion de M-PSK


def fmt(x):
    if x == 0:
        return "0"
    e = int(np.floor(np.log10(x)))
    mant = x / 10 ** e
    return f"{mant:.1f}".replace(".", ",") + rf"$\times 10^{{{e}}}$"


def ejes(ax, lim=2.0):
    """Ejes fijos e iguales en los tres paneles (como en el Constellation Sink)."""
    ax.set_xlim(-lim, lim)
    ax.set_ylim(-lim, lim)
    ax.set_aspect("equal")
    ax.axhline(0, color="0.6", lw=0.6)
    ax.axvline(0, color="0.6", lw=0.6)
    ax.grid(True, color="0.9", lw=0.5)
    ax.set_xlabel("I (en fase)")
    ax.tick_params(labelsize=7)


# ---------------------------------------------------------------------------
# Figura 5: trama F1 en BPSK con Eb/N0 = 10, 4 y 0 dB
# ---------------------------------------------------------------------------
def figura5(rng, n_tramas=2000, n_graf=1200):
    tabla = tabla_psk(2)
    trama = trama_f1()
    bits = np.tile(trama, n_tramas).astype(int)
    fig, axs = plt.subplots(1, 3, figsize=(7.2, 2.55), constrained_layout=True)
    resumen = []
    for ax, ebn0 in zip(axs, (10, 4, 0)):
        y, ref = transmitir(bits, tabla, ebn0, rng)          # k = 1: Es/N0 = Eb/N0
        dec = decidir(y, tabla)
        nerr = errores_de_bit(ref, dec, 1)
        ber = nerr / len(ref)
        teo = 0.5 * erfc(sqrt(10 ** (ebn0 / 10)))
        resumen.append((ebn0, nerr, len(ref), ber, teo))
        ax.plot(y[:n_graf].real, y[:n_graf].imag, ".", ms=2, color="tab:blue", alpha=0.5)
        ax.plot(tabla.real, tabla.imag, "x", color="red", ms=7, mew=1.5)
        ejes(ax)
        # con menos de 10 errores la BER medida no es fiable: se informa el conteo
        med = fmt(ber) if nerr >= 10 else f"{nerr} error{'es' if nerr != 1 else ''} en {round(len(ref)/1000)} k bits"
        ax.set_title(rf"$E_b/N_0$ = {ebn0} dB", fontsize=9)
        ax.text(0.5, 0.03, f"BER medida: {med}\nteórica: {fmt(teo)}", transform=ax.transAxes,
                ha="center", va="bottom", fontsize=6.5, bbox=dict(fc="white", ec="0.7", lw=0.5, alpha=0.85))
    axs[0].set_ylabel("Q (cuadratura)")
    for ext in ("pdf", "png"):
        fig.savefig(SALIDA / f"fig5_bpsk_ruido.{ext}", dpi=300)
    plt.close(fig)
    return resumen


# ---------------------------------------------------------------------------
# Figura 6: BPSK, QPSK y 8-PSK con el mismo ruido (Es/N0 = 7 dB)
# ---------------------------------------------------------------------------
def figura6(rng, esn0_db=7.0, n_sim=60000, n_graf=1500):
    fig, axs = plt.subplots(1, 3, figsize=(7.2, 2.55), constrained_layout=True)
    resumen = []
    for ax, m, nombre in zip(axs, (2, 4, 8), ("BPSK", "QPSK", "8-PSK")):
        k = int(np.log2(m))
        tabla = tabla_psk(m)
        idx = rng.integers(0, m, n_sim)
        y, ref = transmitir(idx, tabla, esn0_db, rng)
        dec = decidir(y, tabla)
        ser = float(np.mean(dec != ref))
        ber = errores_de_bit(ref, dec, k) / (k * len(ref))
        teo = ser_teorica(m, esn0_db)
        ebn0 = esn0_db - 10 * np.log10(k)
        resumen.append((nombre, ebn0, ser, teo, ber))
        ax.plot(y[:n_graf].real, y[:n_graf].imag, ".", ms=2, color="tab:blue", alpha=0.5)
        ax.plot(tabla.real, tabla.imag, "x", color="red", ms=7, mew=1.5)
        ejes(ax)
        ax.set_title(rf"{nombre}, $E_b/N_0$ = {ebn0:.1f} dB".replace(".", ","), fontsize=9)
        ax.text(0.5, 0.03, f"SER medida: {fmt(ser)}\nteórica: {fmt(teo)}", transform=ax.transAxes,
                ha="center", va="bottom", fontsize=6.5, bbox=dict(fc="white", ec="0.7", lw=0.5, alpha=0.85))
    axs[0].set_ylabel("Q (cuadratura)")
    for ext in ("pdf", "png"):
        fig.savefig(SALIDA / f"fig6_comparador.{ext}", dpi=300)
    plt.close(fig)
    return resumen


if __name__ == "__main__":
    rng = np.random.default_rng(2026)
    print("Trama F1 (60 bits):", "".join(map(str, trama_f1())))
    print("\nFigura 5 - BPSK, trama F1")
    for ebn0, nerr, n, ber, teo in figura5(rng):
        print(f"  Eb/N0 = {ebn0:3d} dB: {nerr:6d} errores en {n} bits, BER = {ber:.3e} (teoria {teo:.3e})")
    print("\nFigura 6 - mismo ruido, Es/N0 = 7 dB")
    for nombre, ebn0, ser, teo, ber in figura6(rng):
        print(f"  {nombre:5s} (Eb/N0 = {ebn0:4.1f} dB): SER = {ser:.3e} (teoria {teo:.3e}), BER = {ber:.3e}")
