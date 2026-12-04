"""
Clasificador de B-scans FDTD por vecino mas cercano sobre plantillas.

A diferencia de la Pieza A (firmas geometricas limpias), aqui los B-scans son
el resultado real del FDTD, donde el eco de las varillas domina y las grietas
finas son reflectores debiles. Para clasificar:

  1. Se construye una plantilla promedio por fractura (varias realizaciones).
  2. Un B-scan nuevo se asigna a la fractura cuya plantilla minimiza la
     distancia (correlacion) tras restar el eco comun de las varillas.

Es deliberadamente simple y mide que tan separables son las clases con la
fisica real, sin inflar el resultado.
"""

from __future__ import annotations

import numpy as np

from . import bscan, firmas


def _vector(B: np.ndarray, lado: int = 32) -> np.ndarray:
    """Reduce un B-scan a un vector de caracteristicas normalizado."""
    env = bscan.normalizar(B)
    util = env[: env.shape[0] * 3 // 4, :]
    nz, nx = util.shape
    pz, px = nz // lado, max(1, nx // lado)
    rec = util[: pz * lado, : px * (nx // px)]
    # Submuestreo por bloques (promedio).
    red = rec.reshape(lado, pz, rec.shape[1] // px, px).mean(axis=(1, 3))
    v = red.ravel()
    v = v - v.mean()
    n = np.linalg.norm(v)
    return v / n if n > 0 else v


def construir_plantillas(f: float = 3.3e9, por_clase: int = 3,
                         seed: int = 0) -> dict[int, np.ndarray]:
    rng = np.random.default_rng(seed)
    plantillas = {}
    for cod in firmas.GENERADORES:
        vs = []
        for _ in range(por_clase):
            s = int(rng.integers(1, 10000))
            B = bscan.bscan_fractura(cod, f=f, seed=s)
            vs.append(_vector(B))
        plantillas[cod] = np.mean(vs, axis=0)
    return plantillas


def clasificar(B: np.ndarray, plantillas: dict[int, np.ndarray]) -> tuple[int, float]:
    v = _vector(B)
    mejor, mejor_sim = None, -2.0
    for cod, p in plantillas.items():
        sim = float(np.dot(v, p / (np.linalg.norm(p) + 1e-12)))
        if sim > mejor_sim:
            mejor, mejor_sim = cod, sim
    # Confianza: similitud reescalada a [0,1].
    conf = max(0.0, min(1.0, (mejor_sim + 1) / 2))
    return mejor, conf


def evaluar(f: float = 3.3e9, por_clase: int = 3, pruebas: int = 4,
            seed: int = 1) -> np.ndarray:
    """Matriz de confusion con plantillas de entrenamiento y casos de prueba."""
    plantillas = construir_plantillas(f=f, por_clase=por_clase, seed=seed)
    rng = np.random.default_rng(seed + 100)
    cods = list(firmas.GENERADORES)
    M = np.zeros((len(cods), len(cods)), dtype=int)
    for i, verdad in enumerate(cods):
        for _ in range(pruebas):
            s = int(rng.integers(20000, 40000))
            B = bscan.bscan_fractura(verdad, f=f, seed=s)
            pred, _ = clasificar(B, plantillas)
            M[i, cods.index(pred)] += 1
    return M


if __name__ == "__main__":
    import time
    t0 = time.time()
    M = evaluar(por_clase=3, pruebas=4)
    cods = list(firmas.GENERADORES)
    exact = np.trace(M) / M.sum()
    print("Matriz de confusion (B-scans FDTD):")
    print("     " + " ".join(f"F{c:<3d}" for c in cods))
    for i, c in enumerate(cods):
        print(f"F{c:<3d} " + " ".join(f"{M[i, j]:4d}" for j in range(len(cods))))
    print(f"\nExactitud global: {exact:.1%}  ({time.time()-t0:.0f} s)")
