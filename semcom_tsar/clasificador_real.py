"""
Clasificador de daño sobre el dataset REAL de imagenes (Mendeley).

Extrae caracteristicas de los pixeles reales de cada imagen (estadisticas de
intensidad, histograma de orientaciones del gradiente tipo HOG simplificado, y
textura local) y entrena un RandomForest con particion entrenamiento/prueba
estratificada. No usa las etiquetas como entrada: solo los pixeles.

Esta es la etapa de clasificacion de daño (nivel B de Weaver); su salida
alimenta la trama semantica de 60 bits.
"""

from __future__ import annotations

import numpy as np
from scipy import ndimage
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score
from sklearn.model_selection import train_test_split

from . import dataset_real


def caracteristicas(img: np.ndarray) -> np.ndarray:
    """Vector de caracteristicas de una imagen en gris (lado x lado, [0,1])."""
    feats = []

    # 1) Estadisticas globales de intensidad.
    feats += [img.mean(), img.std(), np.median(img),
              np.percentile(img, 10), np.percentile(img, 90)]

    # 2) Gradientes (Sobel): magnitud y orientacion.
    gx = ndimage.sobel(img, axis=1)
    gy = ndimage.sobel(img, axis=0)
    mag = np.hypot(gx, gy)
    ang = (np.degrees(np.arctan2(gy, gx)) % 180)
    feats += [mag.mean(), mag.std(), (mag > 0.5 * mag.max()).mean()]

    # 3) Histograma de orientaciones del gradiente (HOG simplificado, 9 bins),
    #    ponderado por la magnitud -> captura grietas diagonales vs verticales.
    pesos = mag.ravel()
    hist, _ = np.histogram(ang.ravel(), bins=9, range=(0, 180), weights=pesos)
    s = hist.sum()
    feats += list(hist / s if s > 0 else hist)

    # 4) Textura: varianza local (ventana 5x5) -> spalling/aplastamiento es
    #    caotico; una grieta limpia es mas localizada.
    media = ndimage.uniform_filter(img, size=5)
    media2 = ndimage.uniform_filter(img ** 2, size=5)
    var_local = np.clip(media2 - media ** 2, 0, None)
    feats += [var_local.mean(), var_local.std()]

    # 5) Energia por cuadrantes (reparto espacial del daño).
    h, w = img.shape
    for sub in (img[:h//2, :w//2], img[:h//2, w//2:],
                img[h//2:, :w//2], img[h//2:, w//2:]):
        feats.append(float(sub.mean()))

    # 6) Fraccion de pixeles oscuros (grietas/sombras) y claros (acero/spalling).
    feats += [(img < 0.25).mean(), (img > 0.75).mean()]

    return np.asarray(feats, dtype=float)


def construir_matriz(lado: int = 96, limite: int | None = None, seed: int = 0):
    """Devuelve (X, y, rutas): matriz de caracteristicas y clases reales."""
    muestras = dataset_real.listar_muestras()
    rng = np.random.default_rng(seed)
    rng.shuffle(muestras)
    if limite:
        muestras = muestras[:limite]
    X, y, rutas = [], [], []
    for ruta, cod in muestras:
        try:
            img = dataset_real.cargar_imagen(ruta, lado=lado)
        except Exception:
            continue
        X.append(caracteristicas(img))
        y.append(cod)
        rutas.append(ruta)
    return np.array(X), np.array(y), rutas


def entrenar_y_evaluar(seed: int = 0):
    """Entrena RandomForest con split estratificado y devuelve metricas."""
    X, y, _ = construir_matriz(seed=seed)
    Xtr, Xte, ytr, yte = train_test_split(
        X, y, test_size=0.25, stratify=y, random_state=seed)
    clf = RandomForestClassifier(
        n_estimators=300, max_depth=None, class_weight="balanced",
        random_state=seed, n_jobs=-1)
    clf.fit(Xtr, ytr)
    ypred = clf.predict(Xte)
    clases = dataset_real.CLASES
    return {
        "clf": clf,
        "accuracy": accuracy_score(yte, ypred),
        "f1_macro": f1_score(yte, ypred, average="macro", labels=clases),
        "f1_weighted": f1_score(yte, ypred, average="weighted", labels=clases),
        "confusion": confusion_matrix(yte, ypred, labels=clases),
        "n_train": len(ytr),
        "n_test": len(yte),
        "ytest": yte,
        "ypred": ypred,
    }


if __name__ == "__main__":
    import time
    t0 = time.time()
    r = entrenar_y_evaluar()
    print(f"Entrenado en {time.time()-t0:.1f} s sobre imagenes reales.")
    print(f"Muestras: {r['n_train']} entrenamiento / {r['n_test']} prueba")
    print(f"Exactitud (prueba): {r['accuracy']:.1%}")
    print(f"F1 macro: {r['f1_macro']:.3f} | F1 ponderado: {r['f1_weighted']:.3f}")
    print("Matriz de confusion (filas=verdad, col=pred), clases "
          + str(dataset_real.CLASES) + ":")
    print(r["confusion"])
