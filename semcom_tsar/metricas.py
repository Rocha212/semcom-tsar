"""
Metricas de los tres niveles de Weaver.

- Nivel A: BER y FER teoricas para BPSK (ecuacion 9 del informe).
- Compresion ρ entre el dato crudo y la trama (ecuacion 7).
- Nivel C: distorsion semantica Ds con matriz de costos asimetrica (Tabla 1).

Referencias: Tabla 1, ecuaciones (1), (7), (9) del informe.
"""

from __future__ import annotations

import numpy as np
from scipy.special import erfc

from . import trama

# ---------------------------------------------------------------------------
# Nivel A: probabilidad de error de bit y de trama para BPSK en AWGN.
# Ecuacion (9):  Pb = 1/2 erfc(sqrt(Eb/N0));  Ptrama = 1 - (1 - Pb)^n
# ---------------------------------------------------------------------------

def pb_bpsk(ebn0_db: np.ndarray | float) -> np.ndarray:
    ebn0 = 10 ** (np.asarray(ebn0_db, dtype=float) / 10.0)
    return 0.5 * erfc(np.sqrt(ebn0))


def pb_qpsk(ebn0_db: np.ndarray | float) -> np.ndarray:
    # QPSK tiene la misma BER que BPSK en Eb/N0 (con Gray).
    return pb_bpsk(ebn0_db)


def ser_mpsk(esn0_db: np.ndarray | float, M: int) -> np.ndarray:
    """SER aproximada de M-PSK en AWGN: Ps ~ erfc(sqrt(Es/N0) sin(pi/M))."""
    esn0 = 10 ** (np.asarray(esn0_db, dtype=float) / 10.0)
    if M == 2:
        return 0.5 * erfc(np.sqrt(esn0))
    return erfc(np.sqrt(esn0) * np.sin(np.pi / M))


def p_trama(pb: np.ndarray | float, n: int = trama.TOTAL_BITS) -> np.ndarray:
    pb = np.asarray(pb, dtype=float)
    return 1.0 - (1.0 - pb) ** n


# ---------------------------------------------------------------------------
# Compresion. Ecuacion (1): ~65.6 MB/m2 de dato crudo. Ecuacion (7): ρ.
# ---------------------------------------------------------------------------

def bytes_crudos_por_m2() -> int:
    # N = 201 frecuencias * 101 * 101 posiciones * 2 polarizaciones * 2 bandas
    muestras = 201 * 101 * 101 * 2 * 2
    return muestras * 8  # 64 bit = 8 byte por muestra compleja


def compresion() -> dict[str, float]:
    crudo = bytes_crudos_por_m2()
    trama_bytes = trama.TOTAL_BITS / 8  # 60 bit = 7.5 -> 8 byte en el aire
    rho_sin_fec = crudo / 8.0           # trama de 8 byte
    rho_con_fec = crudo / 16.0          # codigo de canal tasa 1/2 => 120 bit = 15 B ~ 16 B
    return {
        "crudo_bytes": crudo,
        "crudo_MB": crudo / 1e6,
        "trama_bytes": 8,
        "rho_sin_fec": rho_sin_fec,
        "rho_sin_fec_dB": 10 * np.log10(rho_sin_fec),
        "rho_con_fec": rho_con_fec,
        "rho_con_fec_dB": 10 * np.log10(rho_con_fec),
    }


def tiempo_transmision_s(bits: float, tasa_bps: float = 1000.0) -> float:
    return bits / tasa_bps


# ---------------------------------------------------------------------------
# Nivel C: distorsion semantica con matriz de costos asimetrica (Tabla 1).
# Filas: estado real (verde, amarillo, rojo). Columnas: decision tomada.
# Valores del informe (seccion "Costo semantico"):
#   verde real  (0, 1, 3)
#   amarillo    (5, 0, 1)
#   rojo        (50, 10, 0)
# ---------------------------------------------------------------------------

MATRIZ_COSTOS = np.array(
    [
        [0, 1, 3],
        [5, 0, 1],
        [50, 10, 0],
    ],
    dtype=float,
)

ESTADOS = ["verde", "amarillo", "rojo"]


def distorsion_semantica(
    p_estado: np.ndarray,
    p_decision_dado_estado: np.ndarray,
    costos: np.ndarray = MATRIZ_COSTOS,
) -> float:
    """
    Ds = sum_{y, yhat} P(y) P(yhat|y) c(y, yhat).

    p_estado: vector (3,) con P(y).
    p_decision_dado_estado: matriz (3,3) con P(yhat|y) (filas suman 1).
    """
    p_estado = np.asarray(p_estado, dtype=float)
    cond = np.asarray(p_decision_dado_estado, dtype=float)
    conjunta = p_estado[:, None] * cond
    return float(np.sum(conjunta * costos))


if __name__ == "__main__":
    c = compresion()
    print(f"Dato crudo: {c['crudo_MB']:.1f} MB/m2")
    print(f"Compresion sin FEC: {c['rho_sin_fec']:.2e}  ({c['rho_sin_fec_dB']:.1f} dB)")
    print(f"Compresion con FEC 1/2: {c['rho_con_fec']:.2e}  ({c['rho_con_fec_dB']:.1f} dB)")
    print(f"Tiempo trama (60 bit @ 1 kbit/s): {tiempo_transmision_s(60):.3f} s")
    print(f"Tiempo crudo (@ 1 kbit/s): {tiempo_transmision_s(c['crudo_bytes']*8)/86400:.1f} dias")
    for eb in (0, 4, 8, 10):
        pb = pb_bpsk(eb)
        print(f"Eb/N0={eb:2d} dB  Pb={pb:.2e}  Ptrama={p_trama(pb):.2e}")
    # Clasificador perfecto => Ds = 0; clasificador que manda todo a verde:
    ideal = np.eye(3)
    print("Ds ideal:", distorsion_semantica([1/3, 1/3, 1/3], ideal))
    todo_verde = np.array([[1, 0, 0], [1, 0, 0], [1, 0, 0]], float)
    print("Ds todo-verde:", distorsion_semantica([1/3, 1/3, 1/3], todo_verde))
