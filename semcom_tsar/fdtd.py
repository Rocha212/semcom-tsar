"""
Solver FDTD 2D (modo TMz) para simular el radar sobre concreto reforzado.

Es una version propia, ligera y sin dependencias externas (solo NumPy), del
tipo de simulacion que haria gprMax en 2D. Resuelve las ecuaciones de Maxwell
en el plano (x, z) para el modo TMz (campos Ez, Hx, Hy) con:

  - medios con permitividad relativa eps_r y conductividad sigma (perdidas);
  - conductores perfectos (varillas y estribos de acero) como celdas PEC;
  - una capa absorbente simple (ABC de amortiguamiento) en los bordes;
  - una fuente puntual tipo Ricker centrada en la banda del radar.

Unidades en SI. La malla es uniforme con paso dx = dz.

NOTA: es una aproximacion 2D con fines didacticos y de generacion de B-scans;
no sustituye un FDTD 3D validado como gprMax, pero captura la fisica esencial
(reflexion en cambios de permitividad, difraccion en bordes, hiperbolas de las
varillas) que el clasificador necesita.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

C0 = 299_792_458.0          # velocidad de la luz (m/s)
EPS0 = 8.8541878128e-12     # permitividad del vacio (F/m)
MU0 = 4e-7 * np.pi          # permeabilidad del vacio (H/m)


@dataclass
class Escena:
    """Propiedades por celda de la malla (nx columnas, nz filas)."""
    nx: int
    nz: int
    dx: float                                   # paso espacial (m)
    eps_r: np.ndarray = field(default=None)     # permitividad relativa
    sigma: np.ndarray = field(default=None)     # conductividad (S/m)
    pec: np.ndarray = field(default=None)       # mascara de conductor perfecto

    def __post_init__(self):
        if self.eps_r is None:
            self.eps_r = np.ones((self.nz, self.nx))
        if self.sigma is None:
            self.sigma = np.zeros((self.nz, self.nx))
        if self.pec is None:
            self.pec = np.zeros((self.nz, self.nx), dtype=bool)


def ricker(t: np.ndarray, fc: float, retardo: float) -> np.ndarray:
    """Pulso de Ricker (segunda derivada de una gaussiana) centrado en fc."""
    arg = (np.pi * fc * (t - retardo)) ** 2
    return (1.0 - 2.0 * arg) * np.exp(-arg)


@dataclass
class ResultadoFDTD:
    traza: np.ndarray       # Ez(t) en el receptor
    dt: float
    pasos: int


def simular_traza(escena: Escena, fc: float,
                  src_xy: tuple[int, int], rx_xy: tuple[int, int],
                  pasos: int | None = None,
                  sc: float = 0.5) -> ResultadoFDTD:
    """
    Lanza un pulso desde src_xy y registra Ez(t) en rx_xy.

    fc: frecuencia central del pulso (Hz).
    src_xy, rx_xy: indices (ix, iz) de fuente y receptor en la malla.
    sc: numero de Courant (estabilidad: <= 1/sqrt(2) en 2D).
    """
    nz, nx, dx = escena.nz, escena.nx, escena.dx
    dt = sc * dx / C0

    if pasos is None:
        # Suficientes pasos para cruzar la escena ida y vuelta.
        pasos = int(2.5 * (nx + nz))

    eps = escena.eps_r * EPS0
    sigma = escena.sigma
    pec = escena.pec

    # Coeficientes de actualizacion de Ez con perdidas (medios con sigma).
    denom = eps / dt + sigma / 2.0
    ca = (eps / dt - sigma / 2.0) / denom
    cb = (1.0 / dx) / denom

    Ez = np.zeros((nz, nx))
    Hx = np.zeros((nz, nx))
    Hy = np.zeros((nz, nx))

    # Perfil de amortiguamiento para el ABC (crece hacia los bordes).
    nabc = 12
    damp = np.ones((nz, nx))
    for i in range(nabc):
        f = (1.0 - i / nabc) ** 2 * 0.35
        damp[i, :] *= (1 - f); damp[nz - 1 - i, :] *= (1 - f)
        damp[:, i] *= (1 - f); damp[:, nx - 1 - i] *= (1 - f)

    sx, sz = src_xy
    rx, rz = rx_xy
    t = np.arange(pasos) * dt
    fuente = ricker(t, fc, retardo=1.0 / fc)

    traza = np.zeros(pasos)
    cbH = dt / (MU0 * dx)

    for n in range(pasos):
        # Actualiza H a partir de Ez.
        Hx[:-1, :] -= cbH * (Ez[1:, :] - Ez[:-1, :])
        Hy[:, :-1] += cbH * (Ez[:, 1:] - Ez[:, :-1])

        # Actualiza Ez a partir de las diferencias de H (rotacional).
        curl = np.zeros((nz, nx))
        curl[1:, 1:] = (Hy[1:, 1:] - Hy[1:, :-1]) - (Hx[1:, 1:] - Hx[:-1, 1:])
        Ez = ca * Ez + cb * curl

        # Inyecta la fuente (soft source).
        Ez[sz, sx] += fuente[n]

        # Conductores perfectos: Ez = 0.
        Ez[pec] = 0.0

        # Amortiguamiento en los bordes (ABC simple).
        Ez *= damp
        Hx *= damp
        Hy *= damp

        traza[n] = Ez[rz, rx]

    return ResultadoFDTD(traza=traza, dt=dt, pasos=pasos)


if __name__ == "__main__":
    # Prueba minima: pulso en espacio libre, debe propagarse sin NaN.
    esc = Escena(nx=120, nz=120, dx=2e-3)
    res = simular_traza(esc, fc=3.3e9, src_xy=(60, 10), rx_xy=(60, 12), pasos=400)
    print(f"dt={res.dt:.3e} s, pasos={res.pasos}, "
          f"max|Ez_rx|={np.max(np.abs(res.traza)):.3e}, "
          f"finito={np.all(np.isfinite(res.traza))}")
