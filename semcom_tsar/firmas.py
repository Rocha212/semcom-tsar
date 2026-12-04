"""
Generador de "firmas de radar" sinteticas para cada fractura F1-F10.

IMPORTANTE: estas NO son fotos de grietas. Son imagenes 2D que imitan el
C-scan / B-scan del T-SAR, donde una grieta aparece como un reflector porque
su permitividad difiere de la del concreto. Cada firma reproduce el patron
descrito en la Tabla 3 del informe. Sirven para probar la cadena de
comunicacion semantica sin el radar fisico ni gprMax.

Convencion de la imagen (como un C-scan):
    eje horizontal = posicion x sobre la cara del elemento
    eje vertical   = profundidad z hacia el interior
    intensidad     = amplitud del eco (reflector = claro sobre fondo oscuro)

Referencia: Tabla 3 del informe (firma en B-scan/C-scan de cada fractura).
"""

from __future__ import annotations

import numpy as np

N = 96  # lado de la imagen en pixeles


def _lienzo() -> np.ndarray:
    """Fondo de concreto: moteado tenue (dispersion del agregado)."""
    return np.zeros((N, N), dtype=float)


def _linea(img: np.ndarray, x0, y0, x1, y1, grosor=2.0, amp=1.0) -> None:
    """Dibuja un segmento brillante (un reflector) con perfil gaussiano."""
    yy, xx = np.mgrid[0:N, 0:N]
    dx, dy = x1 - x0, y1 - y0
    long2 = dx * dx + dy * dy
    if long2 == 0:
        return
    t = ((xx - x0) * dx + (yy - y0) * dy) / long2
    t = np.clip(t, 0, 1)
    px, py = x0 + t * dx, y0 + t * dy
    dist2 = (xx - px) ** 2 + (yy - py) ** 2
    img += amp * np.exp(-dist2 / (2 * grosor ** 2))


def _hiperbola(img: np.ndarray, xc, yc, a=0.05, amp=0.8, estado="integra") -> None:
    """Hiperbola de difraccion de una varilla (vertice en xc, yc)."""
    xs = np.arange(N)
    ys = yc + a * (xs - xc) ** 2
    for x, y in zip(xs, ys):
        if 0 <= y < N:
            if estado == "interrumpida" and abs(x - xc) < 10:
                continue  # hueco: varilla cortada
            jitter = 2.5 if estado == "deformada" else 0.0
            yy = y + (np.random.default_rng(int(x)).normal(0, jitter) if jitter else 0)
            _linea(img, x, yy, x, yy, grosor=1.2, amp=amp)


def _ruido(img: np.ndarray, rng: np.random.Generator, nivel=0.08) -> np.ndarray:
    """Agrega moteado de fondo y clutter."""
    fondo = rng.normal(0, nivel, img.shape)
    moteado = rng.normal(0, nivel * 0.5, img.shape)
    out = img + fondo + np.abs(moteado)
    return np.clip(out, 0, None)


# ---------------------------------------------------------------------------
# Una funcion por fractura. Cada una devuelve una imagen (N, N) en [0, ~1].
# Los patrones siguen la columna "Firma en B-scan y C-scan" de la Tabla 3.
# ---------------------------------------------------------------------------

def f1(rng):  # Cortante en X: dos bandas a ~45 grados que se cruzan
    img = _lienzo()
    _linea(img, 15, 15, 80, 80, grosor=2.5, amp=1.0)
    _linea(img, 80, 15, 15, 80, grosor=2.5, amp=1.0)
    for xc in (30, 55, 78):  # estribos cortados donde cruza la grieta
        _hiperbola(img, xc, 70, a=0.02, amp=0.5, estado="interrumpida")
    return _ruido(img, rng)


def f2(rng):  # Flexion: trazas cortas perpendiculares al eje en los extremos
    img = _lienzo()
    for y in (12, 20, 28):      # extremo superior
        _linea(img, 20, y, 45, y, grosor=1.8, amp=0.8)
    for y in (68, 76, 84):      # extremo inferior
        _linea(img, 50, y, 75, y, grosor=1.8, amp=0.8)
    return _ruido(img, rng)


def f3(rng):  # Aplastamiento: dispersion caotica + eco fuerte del recubrimiento
    img = _lienzo()
    blob = rng.normal(0, 1, (N, N))
    from scipy.ndimage import gaussian_filter
    blob = gaussian_filter(np.abs(blob), 3)
    img[60:, :] += 1.2 * blob[60:, :] / blob.max()   # zona triturada en la base
    _linea(img, 5, 58, 90, 58, grosor=2.5, amp=1.0)  # recubrimiento separado
    return _ruido(img, rng, nivel=0.12)


def f4(rng):  # Columna corta: firma de F1 limitada al tramo libre (banda media)
    img = _lienzo()
    _linea(img, 30, 38, 66, 60, grosor=2.3, amp=1.0)
    _linea(img, 66, 38, 30, 60, grosor=2.3, amp=1.0)
    _linea(img, 0, 36, N, 36, grosor=1.0, amp=0.4)   # borde del muro de relleno
    _linea(img, 0, 62, N, 62, grosor=1.0, amp=0.4)
    return _ruido(img, rng)


def f5(rng):  # Nodo viga-columna: reflector continuo en X dentro del nodo
    img = _lienzo()
    _linea(img, 32, 32, 64, 64, grosor=3.0, amp=1.0)
    _linea(img, 64, 32, 32, 64, grosor=3.0, amp=1.0)
    for xc in (40, 56):  # varillas de la viga desplazadas
        _hiperbola(img, xc, 50, a=0.03, amp=0.5, estado="deformada")
    return _ruido(img, rng)


def f6(rng):  # Torsion: familia de trazas paralelas inclinadas (helice)
    img = _lienzo()
    for d in (-20, 0, 20, 40):
        _linea(img, 10 + d, 10, 50 + d, 85, grosor=1.8, amp=0.8)
    return _ruido(img, rng)


def f7(rng):  # Deslizamiento: traza horizontal continua a la altura de la junta
    img = _lienzo()
    _linea(img, 3, 48, 92, 48, grosor=2.8, amp=1.0)
    for xc in (25, 50, 70):  # varillas que cruzan la junta, desplazadas
        _hiperbola(img, xc, 40, a=0.025, amp=0.45, estado="deformada")
    return _ruido(img, rng)


def f8(rng):  # Adherencia: reflectores paralelos a las varillas en el traslapo
    img = _lienzo()
    for x in (38, 46, 54):
        _linea(img, x, 15, x, 82, grosor=1.6, amp=0.9)
    return _ruido(img, rng)


def f9(rng):  # Asentamiento: reflectores escalonados que se repiten en el eje
    img = _lienzo()
    x = 20
    for y in range(12, 85, 14):
        _linea(img, x, y, x + 12, y, grosor=1.8, amp=0.8)
        x += 8
    return _ruido(img, rng)


def f10(rng):  # Mamposteria de relleno: X en el muro, sin reflectores vecinos
    img = _lienzo()
    _linea(img, 25, 25, 70, 70, grosor=2.0, amp=0.85)
    _linea(img, 70, 25, 25, 70, grosor=2.0, amp=0.85)
    _linea(img, 18, 18, 18, 78, grosor=1.0, amp=0.3)  # separacion muro-portico
    _linea(img, 78, 18, 78, 78, grosor=1.0, amp=0.3)
    return _ruido(img, rng)


# Mapa codigo de fractura -> (nombre corto, generador). El indice coincide con
# el campo "tipo_fractura" de la trama (1..10).
GENERADORES = {
    1: ("F1 cortante en X", f1),
    2: ("F2 flexion", f2),
    3: ("F3 aplastamiento", f3),
    4: ("F4 columna corta", f4),
    5: ("F5 nodo viga-columna", f5),
    6: ("F6 torsion", f6),
    7: ("F7 deslizamiento", f7),
    8: ("F8 adherencia", f8),
    9: ("F9 asentamiento", f9),
    10: ("F10 mamposteria", f10),
}


def generar(codigo: int, seed: int | None = None) -> np.ndarray:
    """Genera la firma de radar de la fractura 'codigo' (1..10)."""
    rng = np.random.default_rng(seed)
    nombre, fn = GENERADORES[codigo]
    img = fn(rng)
    m = img.max()
    return img / m if m > 0 else img


if __name__ == "__main__":
    for cod, (nombre, _) in GENERADORES.items():
        img = generar(cod, seed=cod)
        print(f"{nombre:24s} shape={img.shape} max={img.max():.2f} "
              f"energia={img.sum():.0f}")
