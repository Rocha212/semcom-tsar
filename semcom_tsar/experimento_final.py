"""
Experimento final (escenario E3 del informe) con el dataset REAL.

Para cada imagen del conjunto de prueba (461 fotos reales de daño que el
clasificador no vio al entrenar):

  1. el clasificador decide el tipo de daño en sitio (nivel B);
  2. se arma la trama semantica de 60 bits con su CRC-8;
  3. la trama cruza el canal con BPSK, QPSK u 8-PSK, en AWGN o Rayleigh,
     con retransmision (ARQ) cuando el CRC detecta un error;
  4. el centro de coordinacion lee el campo de decision (nivel C) y se compara
     con la decision correcta (la que corresponde a la clase verdadera).

Ademas compara la estrategia semantica (S3, 60 bits) con enviar la foto
comprimida en JPEG con el mismo presupuesto del informe (S2, 60 kbit) y
clasificarla en el centro.

    python -m semcom_tsar.experimento_final

Genera las figuras final_*.png y figuras/final_resultados.json.
"""

from __future__ import annotations

import io
import json
import os
import time

import numpy as np
from PIL import Image, ImageFile
from scipy.special import erfc
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (accuracy_score, confusion_matrix, f1_score,
                             precision_recall_fscore_support)
from sklearn.model_selection import train_test_split

from . import clasificador_real, dataset_real, metricas, modulacion, trama
from .demo import DECISION_POR_FRACTURA
from .estilo import FIGURAS_DIR, guardar, plt

ImageFile.LOAD_TRUNCATED_IMAGES = True

MODS = ["BPSK", "QPSK", "8PSK"]
COLOR = {"BPSK": "#1f77b4", "QPSK": "#ff7f0e", "8PSK": "#d62728"}
NOMBRE_MOD = {"BPSK": "BPSK", "QPSK": "QPSK", "8PSK": "8-PSK"}
DEC_NOMBRE = ["verde", "amarillo", "rojo"]
TASA = 1000.0          # simbolos/s del enlace (1 kbaud, como en el informe)
MAX_INTENTOS = 8       # ARQ: intentos maximos por trama
BITS_S2 = 60_000       # presupuesto de S2 por elemento (60 kbit, informe)

# Posicion de los campos dentro de la trama de 60 bits.
_ini = {}
_i = 0
for _n, _b in trama.CAMPOS:
    _ini[_n] = (_i, _b)
    _i += _b
I_TIPO = _ini["tipo_fractura"]
I_DEC = _ini["decision"]


# ---------------------------------------------------------------------------
# Datos y clasificador
# ---------------------------------------------------------------------------

def preparar(seed: int = 0):
    X, y, rutas = clasificador_real.construir_matriz(seed=seed)
    idx = np.arange(len(y))
    itr, ite = train_test_split(idx, test_size=0.25, stratify=y,
                                random_state=seed)
    clf = RandomForestClassifier(n_estimators=300, class_weight="balanced",
                                 random_state=seed, n_jobs=-1)
    clf.fit(X[itr], y[itr])
    proba = clf.predict_proba(X[ite])
    ypred = clf.classes_[proba.argmax(1)]
    return {
        "clf": clf, "X": X, "y": y, "rutas": rutas,
        "itr": itr, "ite": ite, "ytest": y[ite], "ypred": ypred,
        "conf": proba.max(1),
    }


def decision_de(cod) -> np.ndarray:
    return np.vectorize(lambda c: DECISION_POR_FRACTURA.get(int(c), 3))(cod)


# ---------------------------------------------------------------------------
# Tramas y CRC vectorizado (el CRC-8 sin valor inicial es lineal en GF(2))
# ---------------------------------------------------------------------------

def tramas_de(ypred, conf) -> np.ndarray:
    filas = []
    for cod, c in zip(ypred, conf):
        f = trama.Fractura(
            piso=1, elemento=3, tipo_elemento=0, tipo_fractura=int(cod),
            orientacion=4, humedad=0, clase_ancho=3, profundidad=22,
            posicion_refuerzo=2, seccion=40, hiperbolas=2,
            confianza=int(round(float(c) * 15)),
            decision=DECISION_POR_FRACTURA.get(int(cod), 3))
        filas.append(trama.codificar(f))
    return np.array(filas, dtype=np.uint8)


def _matriz_crc() -> np.ndarray:
    G = np.zeros((trama.BITS_SIN_CRC, 8), dtype=np.uint8)
    for i in range(trama.BITS_SIN_CRC):
        e = [0] * trama.BITS_SIN_CRC
        e[i] = 1
        G[i] = trama._crc8_de_bits(e)
    return G


G_CRC = _matriz_crc()


def crc_ok(bits: np.ndarray) -> np.ndarray:
    carga = bits[:, : trama.BITS_SIN_CRC].astype(np.int64)
    sind = (carga @ G_CRC) % 2
    return np.all(sind == bits[:, trama.BITS_SIN_CRC:], axis=1)


def campo(bits: np.ndarray, pos) -> np.ndarray:
    i, b = pos
    pesos = 1 << np.arange(b - 1, -1, -1)
    return bits[:, i: i + b].astype(int) @ pesos


# ---------------------------------------------------------------------------
# Canal: M-PSK con Gray, AWGN o Rayleigh plano (CSI perfecta)
# ---------------------------------------------------------------------------

def canal(bits: np.ndarray, mod: str, esn0_db: float, tipo: str,
          rng: np.random.Generator) -> np.ndarray:
    n, L = bits.shape
    k = modulacion.BITS_POR_SIMBOLO[mod]
    tx = modulacion.bits_a_simbolos(bits.ravel(), mod)
    # (L es multiplo de k: 60 bits = 60, 30 o 20 simbolos)
    sigma = np.sqrt(1.0 / (2.0 * 10 ** (esn0_db / 10)))
    ruido = rng.normal(0, sigma, tx.shape) + 1j * rng.normal(0, sigma, tx.shape)
    if tipo == "rayleigh":
        h = (rng.normal(0, 1, tx.shape) + 1j * rng.normal(0, 1, tx.shape)) / np.sqrt(2)
        rx = (h * tx + ruido) / h          # ecualizacion con CSI perfecta
    else:
        rx = tx + ruido
    et = modulacion.demodular(rx, mod)
    return modulacion.simbolos_a_bits(et, mod)[: n * L].reshape(n, L).astype(np.uint8)


def transmitir_arq(bits: np.ndarray, mod: str, esn0_db: float, tipo: str,
                   rng: np.random.Generator):
    """Devuelve (bits_rx, intentos, entregada, error_no_detectado)."""
    n = len(bits)
    rx_final = np.zeros_like(bits)
    intentos = np.zeros(n, dtype=int)
    entregada = np.zeros(n, dtype=bool)
    pendientes = np.arange(n)
    primer_fer = None
    for intento in range(1, MAX_INTENTOS + 1):
        rx = canal(bits[pendientes], mod, esn0_db, tipo, rng)
        ok = crc_ok(rx)
        if primer_fer is None:
            primer_fer = 1.0 - ok.mean()
        idx_ok = pendientes[ok]
        rx_final[idx_ok] = rx[ok]
        intentos[idx_ok] = intento
        entregada[idx_ok] = True
        pendientes = pendientes[~ok]
        if len(pendientes) == 0:
            break
    intentos[pendientes] = MAX_INTENTOS
    no_det = entregada & np.any(rx_final != bits, axis=1)
    return rx_final, intentos, entregada, no_det, primer_fer


def distorsion(dec_real: np.ndarray, dec_rx: np.ndarray) -> float:
    """Ds promedio con la matriz de costos del informe (decisiones 0..2).

    Una decision no entregada (-1) se trata de forma conservadora como rojo
    (no habitar hasta que llegue el diagnostico).
    """
    d = np.where(dec_rx < 0, 2, np.clip(dec_rx, 0, 2))
    return float(np.mean(metricas.MATRIZ_COSTOS[dec_real, d]))


# ---------------------------------------------------------------------------
# Estrategia S2: enviar la foto comprimida (JPEG) y clasificar en el centro
# ---------------------------------------------------------------------------

def jpeg_presupuesto(ruta: str, max_bytes: int = BITS_S2 // 8) -> bytes:
    im = Image.open(ruta).convert("L").resize((256, 256))
    for q in (85, 75, 65, 55, 45, 35, 25, 15):
        buf = io.BytesIO()
        im.save(buf, "JPEG", quality=q)
        if buf.tell() <= max_bytes:
            return buf.getvalue()
    return buf.getvalue()


def bpsk_bytes(datos: bytes, esn0_db: float, rng) -> bytes:
    bits = np.unpackbits(np.frombuffer(datos, dtype=np.uint8))
    pb = 0.5 * erfc(np.sqrt(10 ** (esn0_db / 10)))   # BPSK: Eb/N0 = Es/N0
    flips = rng.random(bits.shape) < pb
    return np.packbits(bits ^ flips).tobytes()


def clasificar_bytes(clf, datos: bytes):
    try:
        im = Image.open(io.BytesIO(datos))
        im.load()
        img = np.asarray(im.convert("L").resize((96, 96)), dtype=float) / 255.0
    except Exception:
        return None, None
    x = clasificador_real.caracteristicas(img).reshape(1, -1)
    return int(clf.predict(x)[0]), img


# ---------------------------------------------------------------------------
# Experimento
# ---------------------------------------------------------------------------

def correr(reps: int = 40, seed: int = 2026) -> dict:
    t0 = time.time()
    rng = np.random.default_rng(seed)
    P = preparar()
    ytest, ypred, conf = P["ytest"], P["ypred"], P["conf"]
    dec_real = decision_de(ytest)
    dec_sitio = decision_de(ypred)

    res: dict = {"n_test": int(len(ytest)), "n_train": int(len(P["itr"]))}
    res["exactitud_clasificador"] = float(accuracy_score(ytest, ypred))
    res["f1_macro"] = float(f1_score(ytest, ypred, average="macro"))
    pr, rc, f1, sop = precision_recall_fscore_support(
        ytest, ypred, labels=dataset_real.CLASES, zero_division=0)
    res["por_clase"] = {f"F{c}": {"precision": float(p), "exhaustividad": float(r),
                                  "f1": float(f), "n": int(s)}
                        for c, p, r, f, s in zip(dataset_real.CLASES, pr, rc, f1, sop)}
    res["confusion_clases"] = confusion_matrix(
        ytest, ypred, labels=dataset_real.CLASES).tolist()
    res["confusion_decision"] = confusion_matrix(
        dec_real, dec_sitio, labels=[0, 1, 2]).tolist()
    res["exactitud_decision_sitio"] = float(np.mean(dec_real == dec_sitio))
    res["Ds_sitio"] = distorsion(dec_real, dec_sitio)
    res["rojo_como_verde"] = int(np.sum((dec_real == 2) & (dec_sitio == 0)))
    res["rojo_como_amarillo"] = int(np.sum((dec_real == 2) & (dec_sitio == 1)))
    print(f"Clasificador: exactitud {res['exactitud_clasificador']:.1%}, "
          f"decision correcta en sitio {res['exactitud_decision_sitio']:.1%}, "
          f"Ds={res['Ds_sitio']:.3f}")

    # --- S3: tramas semanticas por el canal ---
    base = tramas_de(ypred, conf)
    bits = np.repeat(base, reps, axis=0)
    dreal = np.repeat(dec_real, reps)
    dsit = np.repeat(dec_sitio, reps)
    snr = np.arange(-2, 25, 1.0)
    res["snr_db"] = snr.tolist()
    res["S3"] = {}
    for tipo in ("awgn", "rayleigh"):
        res["S3"][tipo] = {}
        for mod in MODS:
            fila = {k: [] for k in ("fer", "intentos", "entregada", "no_detectado",
                                    "decision_ok", "fidelidad", "Ds", "tiempo_s")}
            for s in snr:
                rx, intentos, ent, nodet, fer = transmitir_arq(bits, mod, s, tipo, rng)
                drx = np.where(ent, campo(rx, I_DEC), -1)
                drx = np.where(drx > 2, 2, drx)   # "ensayo adicional" -> rojo
                fila["fer"].append(float(fer))
                fila["intentos"].append(float(intentos.mean()))
                fila["entregada"].append(float(ent.mean()))
                fila["no_detectado"].append(float(nodet.mean()))
                fila["decision_ok"].append(float(np.mean(drx == dreal)))
                fila["fidelidad"].append(float(np.mean(drx == dsit)))
                fila["Ds"].append(distorsion(dreal, drx))
                k = modulacion.BITS_POR_SIMBOLO[mod]
                fila["tiempo_s"].append(float(intentos.mean() * 60 / k / TASA))
            res["S3"][tipo][mod] = fila
            print(f"  S3 {tipo:8s} {mod}: listo")

    # --- S2: foto JPEG de 60 kbit por BPSK-AWGN, clasificada en el centro ---
    clf = P["clf"]
    rutas_test = [P["rutas"][i] for i in P["ite"]]
    jpgs = [jpeg_presupuesto(r) for r in rutas_test]
    res["S2_bytes_medio"] = float(np.mean([len(j) for j in jpgs]))
    snr2 = np.arange(4, 17, 1.0)
    res["S2"] = {"snr_db": snr2.tolist(), "decision_ok": [], "fidelidad": [],
                 "decodificada": [], "Ds": []}
    ejemplos = {}
    idx_ej = int(np.flatnonzero(ytest == 1)[0])
    for s in snr2:
        ok, fid, dec_ok, ds = [], [], [], []
        drx_all = []
        for j, datos in enumerate(jpgs):
            rx = bpsk_bytes(datos, s, rng)
            cod, img = clasificar_bytes(clf, rx)
            drx = -1 if cod is None else int(decision_de([cod])[0])
            drx = 2 if drx > 2 else drx
            drx_all.append(drx)
            ok.append(cod is not None)
            if j == idx_ej:
                ejemplos[float(s)] = img
        drx_all = np.array(drx_all)
        res["S2"]["decodificada"].append(float(np.mean(ok)))
        res["S2"]["decision_ok"].append(float(np.mean(drx_all == dec_real)))
        res["S2"]["fidelidad"].append(float(np.mean(drx_all == dec_sitio)))
        res["S2"]["Ds"].append(distorsion(dec_real, drx_all))
        print(f"  S2 Es/N0={s:4.1f} dB: decodificadas {np.mean(ok):.1%}, "
              f"decision correcta {np.mean(drx_all == dec_real):.1%}")
    res["S2_tiempo_s"] = float(res["S2_bytes_medio"] * 8 / TASA)

    res["_ejemplo_ruta"] = rutas_test[idx_ej]
    res["_ejemplos"] = ejemplos
    res["_P"] = P
    res["segundos"] = time.time() - t0
    return res


# ---------------------------------------------------------------------------
# Presupuesto de enlace a traves de muros (seccion de modulacion del informe)
# ---------------------------------------------------------------------------

ENLACE = {
    "f_MHz": 915.0, "Pt_dBm": 10.0, "Gt_dBi": 2.0, "Gr_dBi": 2.0,
    "d_m": 300.0, "n_trayecto": 3.0, "margen_desvanecimiento_dB": 10.0,
    "NF_dB": 6.0, "Rs_baud": TASA, "espesor_muro_m": 0.30,
    "perdida_interfaces_dB": 2.0, "eps_r": 7.0,
    "tan_delta_seco": 0.1, "tan_delta_humedo": 0.2,
}


def atenuacion_dB_m(f_hz: float, eps_r: float, tan_d: float) -> float:
    alpha = np.pi * f_hz * np.sqrt(eps_r) * tan_d / 3e8   # Np/m (informe grupal, ec. 6)
    return 8.686 * alpha


def snr_tras_muros(n_muros: np.ndarray, tan_d: float, e=ENLACE) -> np.ndarray:
    f = e["f_MHz"] * 1e6
    pl1 = 20 * np.log10(4 * np.pi * 1.0 * f / 3e8)
    pl = pl1 + 10 * e["n_trayecto"] * np.log10(e["d_m"])
    ruido = -174 + e["NF_dB"] + 10 * np.log10(e["Rs_baud"])
    por_muro = e["perdida_interfaces_dB"] + atenuacion_dB_m(f, e["eps_r"], tan_d) * e["espesor_muro_m"]
    pr = (e["Pt_dBm"] + e["Gt_dBi"] + e["Gr_dBi"] - pl
          - e["margen_desvanecimiento_dB"] - n_muros * por_muro)
    return pr - ruido


def umbral_esn0(res: dict, mod: str, tipo: str = "awgn", fer_obj: float = 0.01) -> float:
    snr = np.array(res["snr_db"])
    fer = np.array(res["S3"][tipo][mod]["fer"])
    # interpolacion en log(FER)
    lf = np.log10(np.clip(fer, 1e-6, 1))
    for i in range(1, len(snr)):
        if fer[i] <= fer_obj < fer[i - 1]:
            t = (np.log10(fer_obj) - lf[i - 1]) / (lf[i] - lf[i - 1])
            return float(snr[i - 1] + t * (snr[i] - snr[i - 1]))
    return float("nan")


# ---------------------------------------------------------------------------
# Figuras
# ---------------------------------------------------------------------------

def fig_fer(res):
    snr = np.array(res["snr_db"])
    fig, axs = plt.subplots(1, 2, figsize=(11, 4.2), sharey=True)
    for ax, tipo, tit in zip(axs, ("awgn", "rayleigh"),
                             ("Canal AWGN", "Canal Rayleigh (multitrayecto en el refuerzo)")):
        for mod in MODS:
            fer = np.array(res["S3"][tipo][mod]["fer"])
            ax.semilogy(snr, np.clip(fer, 1e-5, 1), "o", ms=4, color=COLOR[mod],
                        label=f"{NOMBRE_MOD[mod]} simulada")
            if tipo == "rayleigh" and mod == "BPSK":
                g = 10 ** (snr / 10)
                pb = 0.5 * (1 - np.sqrt(g / (1 + g)))
                ax.semilogy(snr, metricas.p_trama(pb), "-", color=COLOR[mod], lw=1.2,
                            label="BPSK teorica")
            if tipo == "awgn":
                k = modulacion.BITS_POR_SIMBOLO[mod]
                if mod == "BPSK":
                    pb = metricas.pb_bpsk(snr)
                elif mod == "QPSK":
                    pb = metricas.pb_bpsk(snr - 10 * np.log10(2))
                else:
                    pb = metricas.ser_mpsk(snr, 8) / 3
                ax.semilogy(snr, np.clip(metricas.p_trama(pb), 1e-5, 1), "-",
                            color=COLOR[mod], lw=1.2,
                            label=f"{NOMBRE_MOD[mod]} teorica")
        ax.axhline(0.01, color="gray", ls=":", lw=1)
        ax.text(snr[-1], 0.012, "FER = 1 %", ha="right", fontsize=8, color="gray")
        ax.set_ylim(1e-4, 1.3)
        ax.set_xlabel("SNR por simbolo Es/N0 (dB)")
        ax.set_title(tit)
    axs[0].set_ylabel("Fraccion de tramas de 60 bits descartadas (FER)")
    axs[0].legend(fontsize=8, loc="lower left")
    axs[1].legend(fontsize=8, loc="lower left")
    fig.suptitle("Tramas semanticas reales (461 imagenes x 40) por el canal", y=1.02)
    return guardar(fig, "final_fer_canal.png")


def fig_decision(res):
    snr = np.array(res["snr_db"])
    base = res["exactitud_decision_sitio"]
    fig, axs = plt.subplots(1, 3, figsize=(14, 4.2))
    for tipo, ls in (("awgn", "-"), ("rayleigh", "--")):
        for mod in MODS:
            f = res["S3"][tipo][mod]
            lab = f"{NOMBRE_MOD[mod]} {tipo.upper() if tipo == 'awgn' else 'Rayleigh'}"
            axs[0].plot(snr, 100 * np.array(f["decision_ok"]), ls, color=COLOR[mod], label=lab)
            axs[1].semilogy(snr, np.array(f["tiempo_s"]), ls, color=COLOR[mod], label=lab)
            axs[2].semilogy(snr, 100 * np.clip(np.array(f["no_detectado"]), 1e-5, 1),
                            ls, color=COLOR[mod], label=lab)
    axs[0].axhline(100 * base, color="k", lw=0.8, ls=":")
    axs[0].text(snr[-1], 100 * base + 2, f"limite del clasificador ({base:.1%})",
                ha="right", fontsize=8)
    axs[0].set_ylabel("Decisiones correctas en el centro (%)")
    axs[0].set_ylim(0, 100)
    axs[0].set_title("(a) Decision NSR-10 recibida")
    axs[1].set_ylabel("Tiempo medio hasta la decision (s)")
    axs[1].set_title(f"(b) Con retransmision, {int(TASA)} simbolos/s")
    axs[2].set_ylabel("Tramas aceptadas con error no detectado (%)")
    axs[2].set_ylim(1e-3, 10)
    axs[2].set_title("(c) Caso peligroso: el CRC-8 no ve el error")
    for ax in axs:
        ax.set_xlabel("SNR por simbolo Es/N0 (dB)")
    axs[0].legend(fontsize=7, ncol=2, loc="lower right")
    return guardar(fig, "final_decision_canal.png")


def fig_muros(res):
    n = np.arange(0, 6)
    seco = snr_tras_muros(n, ENLACE["tan_delta_seco"])
    hum = snr_tras_muros(n, ENLACE["tan_delta_humedo"])
    fig, ax = plt.subplots(figsize=(8.5, 4.2))
    w = 0.38
    ax.bar(n - w / 2, seco, w, color="#9ecae1", label="Concreto seco (tan d = 0,1)")
    ax.bar(n + w / 2, hum, w, color="#3182bd", label="Concreto humedo (tan d = 0,2)")
    for mod in MODS:
        u = umbral_esn0(res, mod)
        ax.axhline(u, color=COLOR[mod], ls="--", lw=1.4,
                   label=f"{NOMBRE_MOD[mod]} necesita {u:.1f} dB (FER 1 %)")
    ax.set_xticks(n)
    ax.set_xlabel("Muros de concreto reforzado de 30 cm entre el equipo y el exterior")
    ax.set_ylabel("SNR disponible Es/N0 (dB)")
    ax.set_title("SNR del enlace a 915 MHz frente a los muros, y SNR que exige cada\n"
                 "modulacion para descartar menos del 1 % de las tramas")
    ax.legend(fontsize=8, loc="lower left")
    ax.set_xlim(-0.6, 5.7)
    return guardar(fig, "final_muros.png")


def fig_s2_s3(res):
    fig = plt.figure(figsize=(13, 5.2))
    gs = fig.add_gridspec(2, 5, width_ratios=[2.4, 1, 1, 1, 1])
    ax = fig.add_subplot(gs[:, 0])
    snr = np.array(res["snr_db"])
    s3 = res["S3"]["awgn"]["BPSK"]
    ax.plot(snr, 100 * np.array(s3["decision_ok"]), "-o", ms=3, color=COLOR["BPSK"],
            label=f"S3 semantica: trama de 60 bits ({s3['tiempo_s'][-1]*1000:.0f} ms)")
    s2 = res["S2"]
    ax.plot(s2["snr_db"], 100 * np.array(s2["decision_ok"]), "-s", ms=3, color="#7f7f7f",
            label=f"S2: foto JPEG de {res['S2_bytes_medio']*8/1000:.0f} kbit "
                  f"({res['S2_tiempo_s']:.0f} s)")
    ax.axhline(100 * res["exactitud_decision_sitio"], color="k", ls=":", lw=0.8)
    ax.set_xlim(-2, 17)
    ax.set_ylim(0, 100)
    ax.set_xlabel("SNR por simbolo Es/N0 (dB), BPSK, AWGN")
    ax.set_ylabel("Decisiones correctas en el centro (%)")
    ax.set_title("Mismo clasificador, misma modulacion:\nque se envia por el canal")
    ax.legend(fontsize=8, loc="lower right")
    # Ejemplos de la foto recibida en S2
    ej = res["_ejemplos"]
    orig = dataset_real.cargar_imagen(res["_ejemplo_ruta"], lado=96)
    paneles = [("Original (en sitio)", orig)] + [
        (f"S2 recibida, {s:.0f} dB", ej.get(s)) for s in (14.0, 10.0, 8.0)]
    for j, (tit, img) in enumerate(paneles):
        a = fig.add_subplot(gs[0, 1 + j])
        if img is None:
            a.text(0.5, 0.5, "JPEG ilegible", ha="center", va="center", fontsize=9)
            a.set_facecolor("#eeeeee")
        else:
            a.imshow(img, cmap="gray", vmin=0, vmax=1)
        a.set_title(tit, fontsize=8)
        a.set_xticks([]); a.set_yticks([]); a.grid(False)
    # Trama semantica correspondiente
    a = fig.add_subplot(gs[1, 1:])
    a.axis("off")
    texto = ("S3 recibida a 8 dB (misma imagen): 60 bits, CRC-8 correcto\n"
             "Piso 1, C-3, columna: F1 grieta estructural, psi = 45 grados, seca, "
             "2-3 mm,\nz = 22 cm, nucleo, 40 % de seccion -> decision: ROJO")
    a.text(0.02, 0.55, texto, family="monospace", fontsize=8.5, va="center",
           bbox=dict(boxstyle="round", fc="#fde0dd", ec="#d62728"))
    return guardar(fig, "final_s2_vs_s3.png")


def fig_decision_matriz(res):
    cm = np.array(res["confusion_decision"])
    fig, ax = plt.subplots(figsize=(4.6, 3.9))
    norm = cm / np.maximum(cm.sum(1, keepdims=True), 1)
    ax.imshow(norm, cmap="Reds", vmin=0, vmax=1)
    for i in range(3):
        for j in range(3):
            ax.text(j, i, f"{cm[i, j]}\n{norm[i, j]:.2f}", ha="center", va="center",
                    fontsize=9, color="white" if norm[i, j] > 0.6 else "black")
    ax.set_xticks(range(3), DEC_NOMBRE)
    ax.set_yticks(range(3), DEC_NOMBRE)
    ax.set_xlabel("Decision tomada (en sitio)")
    ax.set_ylabel("Decision correcta")
    ax.grid(False)
    ax.set_title(f"Decisiones NSR-10 sobre 461 imagenes reales\n"
                 f"correctas {res['exactitud_decision_sitio']:.1%} | Ds = {res['Ds_sitio']:.2f}",
                 fontsize=9)
    return guardar(fig, "final_matriz_decision.png")


def main() -> None:
    res = correr()
    for f in (fig_fer, fig_decision, fig_muros, fig_s2_s3):
        print("  ", f(res))
    res["umbral_fer1_awgn"] = {m: umbral_esn0(res, m) for m in MODS}
    res["umbral_fer1_rayleigh"] = {m: umbral_esn0(res, m, "rayleigh") for m in MODS}
    n = np.arange(0, 6)
    res["muros"] = {"n": n.tolist(),
                    "snr_seco": snr_tras_muros(n, ENLACE["tan_delta_seco"]).tolist(),
                    "snr_humedo": snr_tras_muros(n, ENLACE["tan_delta_humedo"]).tolist(),
                    "enlace": ENLACE,
                    "dB_m_seco": atenuacion_dB_m(915e6, 7, 0.1),
                    "dB_m_humedo": atenuacion_dB_m(915e6, 7, 0.2)}
    salida = {k: v for k, v in res.items() if not k.startswith("_")}
    with open(os.path.join(FIGURAS_DIR, "final_resultados.json"), "w") as fh:
        json.dump(salida, fh, indent=1)
    print("Umbrales FER 1 % AWGN:", res["umbral_fer1_awgn"])
    print("Umbrales FER 1 % Rayleigh:", res["umbral_fer1_rayleigh"])
    print(f"Listo en {res['segundos']:.0f} s")


if __name__ == "__main__":
    main()
