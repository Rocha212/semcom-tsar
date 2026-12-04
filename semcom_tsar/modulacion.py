"""
Modulaciones digitales para el nivel A (tecnico) del enlace.

Implementa BPSK, QPSK y 8-PSK con codificacion Gray, un filtro de raiz de
coseno alzado (RRC) y ruido AWGN, siguiendo la cadena descrita en la
seccion 3.2 del informe. Los simbolos tienen energia media unitaria.

Referencias: seccion 2.3 (constelaciones), seccion 3.2 (eleccion de
modulacion segun los muros), Figuras 5 y 6.
"""

from __future__ import annotations

import numpy as np

# ---------------------------------------------------------------------------
# Constelaciones M-PSK con codificacion Gray (energia unitaria).
# El indice del simbolo es un entero de Gray; los bits se asignan de forma
# que simbolos vecinos difieran en un solo bit (minimiza la BER).
# ---------------------------------------------------------------------------

def _gray(n: int) -> int:
    return n ^ (n >> 1)


def constelacion(M: int) -> np.ndarray:
    """Puntos (complejos) de una constelacion M-PSK, indexados por Gray.

    El punto en el angulo 2*pi*k/M recibe la etiqueta de bits gray(k), de modo
    que simbolos adyacentes difieren en un solo bit.
    """
    tabla = np.zeros(M, dtype=complex)
    for k in range(M):
        etiqueta = _gray(k)
        tabla[etiqueta] = np.exp(1j * 2 * np.pi * k / M)
    return tabla


BITS_POR_SIMBOLO = {"BPSK": 1, "QPSK": 2, "8PSK": 3}
ORDEN = {"BPSK": 2, "QPSK": 4, "8PSK": 8}


def bits_a_simbolos(bits: np.ndarray, modulacion: str) -> np.ndarray:
    """Agrupa bits y los mapea a simbolos complejos de energia unitaria."""
    k = BITS_POR_SIMBOLO[modulacion]
    M = ORDEN[modulacion]
    bits = np.asarray(bits, dtype=int).ravel()
    # Rellena para que sea multiplo de k.
    resto = (-len(bits)) % k
    if resto:
        bits = np.concatenate([bits, np.zeros(resto, dtype=int)])
    grupos = bits.reshape(-1, k)
    pesos = (1 << np.arange(k - 1, -1, -1))
    indices = grupos @ pesos
    tabla = constelacion(M)
    return tabla[indices]


def simbolos_a_bits(indices: np.ndarray, modulacion: str) -> np.ndarray:
    """Convierte indices de simbolo (etiquetas) de vuelta a bits."""
    k = BITS_POR_SIMBOLO[modulacion]
    indices = np.asarray(indices, dtype=int).ravel()
    bits = np.zeros((len(indices), k), dtype=int)
    for j in range(k):
        bits[:, j] = (indices >> (k - 1 - j)) & 1
    return bits.ravel()


def demodular(rx: np.ndarray, modulacion: str) -> np.ndarray:
    """Decision por minima distancia; devuelve etiquetas (indices Gray)."""
    M = ORDEN[modulacion]
    tabla = constelacion(M)
    rx = np.asarray(rx).reshape(-1, 1)
    distancias = np.abs(rx - tabla.reshape(1, -1))
    return np.argmin(distancias, axis=1)


# ---------------------------------------------------------------------------
# Canal AWGN. Es/N0 es la relacion simbolo a ruido; Eb/N0 por bit.
# ---------------------------------------------------------------------------

def awgn(simbolos: np.ndarray, esn0_db: float, rng: np.random.Generator) -> np.ndarray:
    """Agrega ruido AWGN complejo para un Es/N0 dado (dB). Es = 1."""
    esn0 = 10 ** (esn0_db / 10.0)
    # Potencia de ruido por componente (I, Q): N0/2 con Es=1 => sigma^2 = 1/(2 Es/N0)
    sigma = np.sqrt(1.0 / (2.0 * esn0))
    ruido = rng.normal(0, sigma, simbolos.shape) + 1j * rng.normal(0, sigma, simbolos.shape)
    return simbolos + ruido


def ebn0_a_esn0_db(ebn0_db: float, modulacion: str) -> float:
    """Convierte Eb/N0 (dB) a Es/N0 (dB): Es/N0 = Eb/N0 * k."""
    k = BITS_POR_SIMBOLO[modulacion]
    return ebn0_db + 10 * np.log10(k)


def esn0_a_ebn0_db(esn0_db: float, modulacion: str) -> float:
    k = BITS_POR_SIMBOLO[modulacion]
    return esn0_db - 10 * np.log10(k)


# ---------------------------------------------------------------------------
# Filtro de raiz de coseno alzado (RRC), seccion 3.2: alpha=0.35, sps=4,
# 11 simbolos de duracion, energia unitaria. Util para formar la señal en
# banda base y verificar el pulso; la deteccion usa filtro adaptado.
# ---------------------------------------------------------------------------

def rrc_taps(alpha: float = 0.35, sps: int = 4, span: int = 11) -> np.ndarray:
    """Coeficientes de un filtro RRC de energia unitaria."""
    N = span * sps
    t = (np.arange(N + 1) - N / 2) / sps
    h = np.zeros_like(t)
    for i, ti in enumerate(t):
        if abs(ti) < 1e-10:
            h[i] = 1.0 - alpha + 4 * alpha / np.pi
        elif abs(abs(4 * alpha * ti) - 1.0) < 1e-10:
            h[i] = (alpha / np.sqrt(2)) * (
                (1 + 2 / np.pi) * np.sin(np.pi / (4 * alpha))
                + (1 - 2 / np.pi) * np.cos(np.pi / (4 * alpha))
            )
        else:
            num = (
                np.sin(np.pi * ti * (1 - alpha))
                + 4 * alpha * ti * np.cos(np.pi * ti * (1 + alpha))
            )
            den = np.pi * ti * (1 - (4 * alpha * ti) ** 2)
            h[i] = num / den
    h /= np.sqrt(np.sum(h ** 2))  # energia unitaria
    return h


if __name__ == "__main__":
    rng = np.random.default_rng(0)
    for mod in ("BPSK", "QPSK", "8PSK"):
        bits = rng.integers(0, 2, 6000 * BITS_POR_SIMBOLO[mod])
        tx = bits_a_simbolos(bits, mod)
        rx = awgn(tx, ebn0_a_esn0_db(8.0, mod), rng)
        etiquetas = demodular(rx, mod)
        bits_rx = simbolos_a_bits(etiquetas, mod)[: len(bits)]
        ber = np.mean(bits != bits_rx)
        print(f"{mod:5s}  Eb/N0=8 dB  BER={ber:.2e}  Es=1? {np.mean(np.abs(tx)**2):.3f}")
