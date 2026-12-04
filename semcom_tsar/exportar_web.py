"""
Exporta a JSON todo lo necesario para la demo interactiva en el navegador.

Precalcula, para cada fractura F1-F10:
  - la firma de radar (matriz reducida, en base64 de bytes 0-255);
  - el diagnostico en sitio (clasificacion + trama de 60 bits + decision);
y para cada combinacion (fractura x Eb/N0) varias realizaciones del canal
BPSK+AWGN (bits recibidos, posiciones con error, CRC ok).

El HTML lee este JSON y actualiza el panel en vivo sin Python ni servidor.
"""

from __future__ import annotations

import base64
import json
import os

import numpy as np

from . import clasificador, demo, firmas, modulacion, trama

# Rejilla de Eb/N0 y numero de realizaciones de ruido por combinacion.
EBN0_DB = list(range(-2, 15))        # -2 .. 14 dB
REALIZACIONES = 12                   # varias nubes de ruido por punto
IMG_LADO = 64                        # la firma se reduce a 64x64 para la web


def _reducir(img: np.ndarray, lado: int) -> np.ndarray:
    """Submuestrea la imagen a (lado, lado) por promedio de bloques."""
    N = img.shape[0]
    paso = N // lado
    recorte = img[: paso * lado, : paso * lado]
    return recorte.reshape(lado, paso, lado, paso).mean(axis=(1, 3))


def _img_a_base64(img: np.ndarray) -> str:
    """Normaliza a 0-255 y codifica los bytes de la imagen en base64."""
    m = img.max()
    norm = (img / m if m > 0 else img) * 255
    return base64.b64encode(norm.astype(np.uint8).tobytes()).decode("ascii")


def construir_datos(seed: int = 0) -> dict:
    rng = np.random.default_rng(seed)
    salida = {
        "img_lado": IMG_LADO,
        "ebn0_db": EBN0_DB,
        "realizaciones": REALIZACIONES,
        "n_bits": trama.TOTAL_BITS,
        "decision_nombres": {str(k): v for k, v in trama.DECISION.items()},
        "fracturas": {},
    }

    for cod, (nombre, _) in firmas.GENERADORES.items():
        img = firmas.generar(cod, seed=100 + cod)
        fractura, conf = demo.construir_trama(img)
        bits_tx = trama.codificar(fractura)

        reduc = _reducir(img, IMG_LADO)
        entrada = {
            "nombre": nombre,
            "img_b64": _img_a_base64(reduc),
            "diagnostico": fractura.descripcion(),
            "decision": int(fractura.decision),
            "confianza": float(conf),
            "bits_tx": [int(b) for b in bits_tx],
            "canal": {},  # ebn0 -> lista de realizaciones
        }

        for eb in EBN0_DB:
            realizaciones = []
            for _ in range(REALIZACIONES):
                bits_rx, crc_ok = demo.transmitir(bits_tx, float(eb), rng)
                bits_rx = [int(b) for b in bits_rx]
                errores = [i for i, (a, b) in enumerate(zip(bits_tx, bits_rx))
                           if a != b]
                # Diagnostico reconstruido (para mostrar si cambio el significado).
                f_rx, _ = trama.decodificar(bits_rx)
                realizaciones.append({
                    "bits_rx": bits_rx,
                    "errores": errores,
                    "crc_ok": bool(crc_ok),
                    "n_err": len(errores),
                    "diag_rx": f_rx.descripcion(),
                    "decision_rx": int(f_rx.decision),
                    "tipo_rx": int(f_rx.tipo_fractura),
                })
            entrada["canal"][str(eb)] = realizaciones

        salida["fracturas"][str(cod)] = entrada

    return salida


def exportar(ruta: str | None = None) -> str:
    datos = construir_datos()
    if ruta is None:
        ruta = os.path.join(os.path.dirname(__file__), "..", "web", "datos.json")
    ruta = os.path.abspath(ruta)
    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    with open(ruta, "w", encoding="utf-8") as fh:
        json.dump(datos, fh, separators=(",", ":"))
    tam = os.path.getsize(ruta) / 1024
    print(f"Datos exportados a {ruta} ({tam:.0f} KB)")
    return ruta


if __name__ == "__main__":
    exportar()
