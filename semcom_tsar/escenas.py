"""
Construccion de escenas de concreto reforzado para el FDTD 2D.

Cada escena es una seccion transversal (plano x-z) de un elemento de concreto
con sus varillas, estribos y una grieta. La grieta se modela como una ranura
rellena de aire (eps_r~1) o agua (eps_r~80), segun el informe. Los patrones
de grieta corresponden a las fracturas F1-F10 (vista 2D de la Tabla 3).

Convencion:
  x = ancho del elemento (horizontal, la cara superior es z=0)
  z = profundidad hacia el interior (crece hacia abajo)
  La antena barre sobre la cara superior (z pequeno).

Parametros del concreto (informe): eps_r = 7, tan delta = 0.1.
"""

from __future__ import annotations

import numpy as np

from .fdtd import C0, EPS0, Escena

# Propiedades de los materiales.
EPS_CONCRETO = 7.0
TAN_DELTA = 0.1
EPS_AIRE = 1.0
EPS_AGUA = 80.0


def _sigma_desde_tan_delta(eps_r: float, tan_delta: float, f: float) -> float:
    """sigma = omega * eps0 * eps_r * tan(delta)."""
    return 2 * np.pi * f * EPS0 * eps_r * tan_delta


def _disco(mask_shape, cx, cz, r):
    nz, nx = mask_shape
    zz, xx = np.mgrid[0:nz, 0:nx]
    return (xx - cx) ** 2 + (zz - cz) ** 2 <= r ** 2


def _segmento(eps, cx0, cz0, cx1, cz1, grosor, valor):
    """Pinta una ranura (grieta) a lo largo de un segmento, en 'valor' eps_r."""
    nz, nx = eps.shape
    zz, xx = np.mgrid[0:nz, 0:nx]
    dx, dz = cx1 - cx0, cz1 - cz0
    long2 = dx * dx + dz * dz
    if long2 == 0:
        return
    t = ((xx - cx0) * dx + (zz - cz0) * dz) / long2
    t = np.clip(t, 0, 1)
    px, pz = cx0 + t * dx, cz0 + t * dz
    dist = np.sqrt((xx - px) ** 2 + (zz - pz) ** 2)
    eps[dist <= grosor] = valor


def escena_base(nx: int, nz: int, dx: float, f: float,
                con_varillas: bool = True) -> Escena:
    """Columna de concreto con una capa de varillas y estribos."""
    eps_r = np.full((nz, nx), EPS_CONCRETO)
    sigma = np.full((nz, nx), _sigma_desde_tan_delta(EPS_CONCRETO, TAN_DELTA, f))
    pec = np.zeros((nz, nx), dtype=bool)

    # Capa de aire sobre la cara (zona de la antena).
    aire = nz // 10
    eps_r[:aire, :] = EPS_AIRE
    sigma[:aire, :] = 0.0

    if con_varillas:
        # Recubrimiento: varillas a ~40 mm de la cara.
        rec = aire + int(0.040 / dx)
        r_var = max(2, int(0.006 / dx))          # varilla de ~12 mm diametro
        # Varillas longitudinales (una fila).
        for cx in np.linspace(nx * 0.2, nx * 0.8, 4):
            m = _disco((nz, nx), int(cx), rec, r_var)
            pec |= m
        # Estribo: un marco rectangular tenue (lineas PEC).
        x0, x1 = int(nx * 0.15), int(nx * 0.85)
        pec[rec, x0:x1] = True

    esc = Escena(nx=nx, nz=nz, dx=dx, eps_r=eps_r, sigma=sigma, pec=pec)
    return esc


def _rellenar_grieta(esc: Escena, segmentos, relleno: str):
    valor = EPS_AGUA if relleno == "agua" else EPS_AIRE
    for (x0, z0, x1, z1, gr) in segmentos:
        _segmento(esc.eps_r, x0, z0, x1, z1, gr, valor)
    # Ajustamos sigma donde cambio eps: el aire no conduce; el agua si.
    es_grieta = np.isclose(esc.eps_r, valor)
    if relleno == "agua":
        esc.sigma[es_grieta] = 2.0   # agua salobre aprox.
    else:
        esc.sigma[es_grieta] = 0.0


def _segmentos_fractura(cod: int, nx: int, nz: int, dx: float,
                        ancho_mm: float, theta_deg: float) -> list:
    """Devuelve la lista de segmentos (grietas) de cada fractura en la malla."""
    g = max(1, int((ancho_mm / 1000.0) / dx / 2))   # medio ancho en celdas
    aire = nz // 10
    z0 = aire + int(0.02 / dx)     # arranca bajo el recubrimiento
    z1 = nz - int(0.02 / dx)
    cx = nx // 2
    # Inclinacion fuera de plano theta: reduce la longitud proyectada (coseno).
    prof = int((z1 - z0) * max(0.25, np.cos(np.radians(theta_deg))))

    if cod == 1:   # F1 cortante en X
        return [(int(nx*0.25), z0, int(nx*0.75), z0 + prof, g),
                (int(nx*0.75), z0, int(nx*0.25), z0 + prof, g)]
    if cod == 2:   # F2 flexion: trazas cortas horizontales cerca de la cara
        return [(int(nx*0.2), z0, int(nx*0.45), z0, g),
                (int(nx*0.55), z0 + prof//2, int(nx*0.8), z0 + prof//2, g)]
    if cod == 3:   # F3 aplastamiento: zona danada ancha cerca de la base
        segs = []
        for _ in range(8):
            rx0 = np.random.randint(int(nx*0.2), int(nx*0.8))
            rz0 = np.random.randint(z0 + prof//2, z1)
            segs.append((rx0, rz0, rx0 + np.random.randint(-6, 6),
                         rz0 + np.random.randint(-6, 6), g))
        return segs
    if cod == 4:   # F4 columna corta: X en el tramo medio
        zm0, zm1 = int(nz*0.4), int(nz*0.65)
        return [(int(nx*0.35), zm0, int(nx*0.65), zm1, g),
                (int(nx*0.65), zm0, int(nx*0.35), zm1, g)]
    if cod == 5:   # F5 nodo: X compacta en el centro
        zc = nz // 2
        return [(cx - 12, zc - 12, cx + 12, zc + 12, g),
                (cx + 12, zc - 12, cx - 12, zc + 12, g)]
    if cod == 6:   # F6 torsion: diagonales paralelas
        return [(int(nx*0.2)+d, z0, int(nx*0.5)+d, z1, g)
                for d in (0, int(nx*0.2), int(nx*0.4))]
    if cod == 7:   # F7 deslizamiento: traza horizontal continua
        zc = nz // 2
        return [(int(nx*0.1), zc, int(nx*0.9), zc, g)]
    if cod == 8:   # F8 adherencia: reflectores verticales (paralelos a varillas)
        return [(int(nx*c), z0, int(nx*c), z1, g) for c in (0.4, 0.5, 0.6)]
    if cod == 9:   # F9 asentamiento: escalonado
        segs = []
        x = int(nx*0.25); z = z0
        paso = (z1 - z0) // 5
        for _ in range(5):
            segs.append((x, z, x + 10, z, g)); x += 8; z += paso
        return segs
    if cod == 10:  # F10 mamposteria: X con bordes verticales
        return [(int(nx*0.3), z0, int(nx*0.7), z1, g),
                (int(nx*0.7), z0, int(nx*0.3), z1, g),
                (int(nx*0.18), z0, int(nx*0.18), z1, max(1, g-1)),
                (int(nx*0.82), z0, int(nx*0.82), z1, max(1, g-1))]
    return []


def escena_fractura(cod: int, nx: int, nz: int, dx: float, f: float,
                    ancho_mm: float = 3.0, theta_deg: float = 0.0,
                    relleno: str = "aire", seed: int = 0) -> Escena:
    """Escena completa: concreto + varillas + grieta de la fractura 'cod'."""
    np.random.seed(seed)
    esc = escena_base(nx, nz, dx, f, con_varillas=True)
    segs = _segmentos_fractura(cod, nx, nz, dx, ancho_mm, theta_deg)
    _rellenar_grieta(esc, segs, relleno)
    return esc


if __name__ == "__main__":
    dx = 2e-3
    esc = escena_fractura(1, nx=200, nz=160, dx=dx, f=3.3e9, ancho_mm=3.0)
    print(f"Escena F1: {esc.nx}x{esc.nz}, dx={dx*1000:.1f} mm")
    print(f"eps_r rango: {esc.eps_r.min():.1f}..{esc.eps_r.max():.1f}")
    print(f"celdas PEC (acero): {esc.pec.sum()}")
    print(f"celdas de grieta (aire): {np.isclose(esc.eps_r, 1.0).sum()}")
