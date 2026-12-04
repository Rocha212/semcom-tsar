"""
Clasificador por reglas de la firma de radar -> tipo de fractura.

Sigue la "linea base por reglas" que propone el informe (seccion 3.1): en vez
de una red profunda, extrae caracteristicas geometricas de la imagen
(orientaciones dominantes, posicion de la energia, continuidad) y las compara
con la firma esperada de cada fractura (Tabla 3).

El objetivo no es un clasificador perfecto, sino uno que produzca el campo
"tipo_fractura" de la trama para alimentar la cadena de comunicacion semantica.
"""

from __future__ import annotations

import numpy as np

from . import firmas


def _momentos_orientacion(img: np.ndarray) -> dict:
    """Caracteristicas de la nube de pixeles brillantes (reflectores)."""
    umbral = img > (0.45 * img.max())
    ys, xs = np.nonzero(umbral)
    n = len(xs)
    N = img.shape[0]
    if n < 5:
        return {"n": n}

    xc, yc = xs.mean(), ys.mean()
    dx, dy = xs - xc, ys - yc

    # Energia por mitad vertical (arriba vs abajo) y por franjas.
    frac_arriba = np.mean(ys < N / 3)
    frac_abajo = np.mean(ys > 2 * N / 3)
    frac_medio = np.mean((ys >= N / 3) & (ys <= 2 * N / 3))

    # Orientaciones: histograma del angulo de cada pixel respecto al centroide.
    ang = np.degrees(np.arctan2(dy, dx)) % 180
    hist, _ = np.histogram(ang, bins=18, range=(0, 180))

    # Dispersion horizontal vs vertical.
    sx, sy = dx.std(), dy.std()

    # Lineas horizontales fuertes: filas con mucha energia continua.
    perfil_fila = umbral.sum(axis=1)
    filas_fuertes = np.sum(perfil_fila > 0.55 * N)
    # Lineas verticales fuertes.
    perfil_col = umbral.sum(axis=0)
    cols_fuertes = np.sum(perfil_col > 0.55 * N)

    # Patron en X: energia en ~45 y ~135 grados a la vez.
    bin45 = hist[int(45 / 10)]
    bin135 = hist[int(135 / 10)]
    es_x = bin45 > 0.12 * n and bin135 > 0.12 * n

    # Diagonales paralelas en una sola direccion (torsion / helice).
    pico = np.argmax(hist)
    ang_pico = pico * 10 + 5
    diag_unica = (20 < ang_pico < 70 or 110 < ang_pico < 160) and not es_x

    return {
        "n": n, "xc": xc, "yc": yc, "sx": sx, "sy": sy,
        "frac_arriba": frac_arriba, "frac_abajo": frac_abajo,
        "frac_medio": frac_medio, "es_x": es_x, "diag_unica": diag_unica,
        "filas_fuertes": int(filas_fuertes), "cols_fuertes": int(cols_fuertes),
        "ang_pico": ang_pico, "cobertura": n / (N * N),
    }


def clasificar(img: np.ndarray) -> tuple[int, float]:
    """
    Devuelve (codigo_fractura, confianza 0..1).

    Reglas ordenadas por especificidad. La confianza es heuristica: cuan
    limpiamente se cumple la regla dominante.
    """
    N = img.shape[0]
    c = _momentos_orientacion(img)
    if c.get("n", 0) < 5:
        return 0, 0.1  # ninguna fractura detectable

    sx, sy = c["sx"] / N, c["sy"] / N  # dispersiones normalizadas

    # --- Patrones con lineas horizontales/verticales continuas (muy distintivos) ---

    # F3: dispersion caotica (mucha cobertura) concentrada en la base.
    if c["cobertura"] > 0.18 and c["frac_abajo"] > 0.5:
        return 3, 0.8

    # F8: varias lineas verticales continuas (traslapo), estrecho en x.
    if c["cols_fuertes"] >= 2 and sx < 0.12 and sy > 0.15:
        return 8, 0.85

    # F7: una traza horizontal larga y continua (junta), muy plana en y.
    if c["filas_fuertes"] >= 1 and sy < 0.10 and c["frac_medio"] > 0.7:
        return 7, 0.85

    # F2: dos grupos de trazas en los extremos, nada en el medio (med ~ 0).
    if c["frac_medio"] < 0.1 and c["frac_arriba"] > 0.3 and c["frac_abajo"] > 0.3:
        return 2, 0.8

    # --- Patrones en X (F5, F10, F1). F5 es es_x; se prueba primero. ---
    es_x = c["es_x"]
    if es_x:
        # F5: X compacta y simetrica dentro del nodo.
        if sx < 0.12 and sy < 0.12 and c["frac_medio"] > 0.9:
            return 5, 0.8
        # F10: X de tamano medio con energia tambien en los extremos.
        if c["frac_arriba"] > 0.08 and c["frac_abajo"] > 0.08 and sx < 0.17:
            return 10, 0.7
        if c["cols_fuertes"] >= 1:
            return 10, 0.7
        # F1: X grande que cruza todo el elemento.
        return 1, 0.85

    # F4: X pequena en el tramo libre (la deteccion de X falla por su tamano);
    # queda med ~ 1, muy plana en y, baja cobertura.
    if c["frac_medio"] > 0.9 and sy < 0.12 and c["cobertura"] < 0.05:
        return 4, 0.75

    # --- Diagonales en una sola direccion: F6 vs F9 ---
    if c["diag_unica"] or (sy > 0.2):
        # F6: helice -> cobertura alta, dispersa en ambos ejes.
        if c["cobertura"] > 0.10 and sx > 0.20:
            return 6, 0.75
        # F9: escalonado -> arriba/medio/abajo balanceado, alto en y.
        if c["frac_arriba"] > 0.25 and c["frac_medio"] > 0.25 and sy > 0.2:
            return 9, 0.7
        return 6, 0.5

    return 11, 0.3  # indeterminada


def matriz_confusion(repeticiones: int = 30, seed: int = 0) -> np.ndarray:
    """Evalua el clasificador sobre firmas sinteticas ruidosas.

    Devuelve una matriz 10x10 (filas = verdad F1..F10, columnas = prediccion).
    """
    rng = np.random.default_rng(seed)
    cods = list(firmas.GENERADORES)
    M = np.zeros((len(cods), len(cods)), dtype=int)
    for i, verdad in enumerate(cods):
        for _ in range(repeticiones):
            img = firmas.generar(verdad, seed=int(rng.integers(1, 1_000_000)))
            pred, _ = clasificar(img)
            if pred in cods:
                M[i, cods.index(pred)] += 1
    return M


if __name__ == "__main__":
    M = matriz_confusion()
    cods = list(firmas.GENERADORES)
    aciertos = np.trace(M)
    total = M.sum()
    print("Matriz de confusion (filas=verdad, columnas=prediccion):")
    print("     " + " ".join(f"F{c:<3d}" for c in cods))
    for i, c in enumerate(cods):
        print(f"F{c:<3d} " + " ".join(f"{M[i, j]:4d}" for j in range(len(cods))))
    print(f"\nExactitud global: {aciertos}/{total} = {aciertos/total:.1%}")
