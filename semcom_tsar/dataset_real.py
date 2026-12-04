"""
Carga del dataset REAL de daño en concreto reforzado (Mendeley yfhwfcrfmk).

Dataset: "Reinforced concrete structure segmentation dataset" (2026), 1841
imagenes reales de concreto con 8 categorias de daño anotadas como poligonos
(formato LabelMe). Lo usamos para la etapa de clasificacion de daño (nivel B
de Weaver): a partir de la imagen real se identifica el tipo de daño, que luego
se transmite con la trama semantica de 60 bits.

Mapeo de las categorias del dataset a la taxonomia F1-F10 del informe:

  Structural crack      -> F1 (cortante/estructural, critico)
  Microcrack            -> F2 (fisuras finas, flexion/moderado)
  Minor spalling        -> F3 (aplastamiento inicial)
  Moderate spalling     -> F3 (aplastamiento)
  Delamination          -> F8 (adherencia/recubrimiento separado)
  Rebar corrosion       -> F8 (acero expuesto/empalmes)
  Concrete crushing     -> F3 (nucleo triturado, critico)
  Structural deformation-> F9 (global/asentamiento)

Atribucion: datos de Mendeley Data (yfhwfcrfmk v1), CC-BY. El dataset se
descarga aparte (ver README); este modulo solo lo lee.
"""

from __future__ import annotations

import collections
import glob
import json
import os

import numpy as np
from PIL import Image

RAIZ = os.path.join(os.path.dirname(__file__), "..", "dataset_rc")
DIR_IMG = os.path.join(RAIZ, "imagedata")
DIR_LBL = os.path.join(RAIZ, "labeldata")

# Categoria del dataset -> codigo de fractura del informe.
MAPEO = {
    "Structural crack": 1,       # F1
    "Microcrack": 2,             # F2
    "Minor spalling": 3,         # F3
    "Moderate spalling": 3,      # F3
    "Concrete crushing": 3,      # F3
    "Delamination": 8,           # F8
    "Rebar corrosion": 8,        # F8
    "Structural deformation": 9,  # F9
}

# Para no sobre-fragmentar, trabajamos con las clases con suficientes muestras.
CLASES = [1, 2, 3, 8, 9]
NOMBRE_CLASE = {
    1: "F1 grieta estructural",
    2: "F2 microfisura",
    3: "F3 aplastamiento/spalling",
    8: "F8 adherencia/corrosion",
    9: "F9 deformacion global",
}


def _etiqueta_dominante(ruta_json: str) -> int | None:
    """Clase de la imagen = fractura mas frecuente entre sus poligonos."""
    try:
        d = json.load(open(ruta_json))
    except Exception:
        return None
    conteo = collections.Counter()
    for sh in d.get("shapes", []):
        cod = MAPEO.get(sh.get("label"))
        if cod is not None:
            conteo[cod] += 1
    if not conteo:
        return None
    cod = conteo.most_common(1)[0][0]
    return cod if cod in CLASES else None


def listar_muestras() -> list[tuple[str, int]]:
    """Devuelve [(ruta_imagen, codigo_fractura), ...] para todo el dataset."""
    muestras = []
    for ruta_json in sorted(glob.glob(os.path.join(DIR_LBL, "*.json"))):
        stem = os.path.splitext(os.path.basename(ruta_json))[0]
        cod = _etiqueta_dominante(ruta_json)
        if cod is None:
            continue
        # La imagen puede tener varias extensiones.
        img = None
        for ext in (".jpg", ".JPG", ".jpeg", ".png", ".PNG"):
            cand = os.path.join(DIR_IMG, stem + ext)
            if os.path.exists(cand):
                img = cand
                break
        if img:
            muestras.append((img, cod))
    return muestras


def cargar_imagen(ruta: str, lado: int = 96) -> np.ndarray:
    """Carga una imagen en gris, redimensionada a (lado, lado), en [0,1]."""
    im = Image.open(ruta).convert("L").resize((lado, lado))
    return np.asarray(im, dtype=float) / 255.0


def distribucion() -> dict[int, int]:
    c = collections.Counter(cod for _, cod in listar_muestras())
    return dict(sorted(c.items()))


if __name__ == "__main__":
    ms = listar_muestras()
    print(f"Muestras utilizables: {len(ms)}")
    print("Distribucion por clase:")
    for cod, n in distribucion().items():
        print(f"  {NOMBRE_CLASE[cod]:32s} {n}")
    # Verifica que una imagen carga bien.
    img = cargar_imagen(ms[0][0])
    print(f"Ejemplo: {os.path.basename(ms[0][0])} -> shape {img.shape}, "
          f"rango {img.min():.2f}..{img.max():.2f}, clase {ms[0][1]}")
