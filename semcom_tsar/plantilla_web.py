"""
Genera la demo interactiva como un unico index.html autonomo.

Incrusta los datos precalculados (JSON) dentro del HTML para que funcione
abriendo el archivo con doble clic, sin servidor ni Python. Toda la logica de
interaccion (elegir fractura, mover el slider de Eb/N0, redibujar el panel)
corre en JavaScript puro en el navegador.
"""

from __future__ import annotations

import json
import os

from . import exportar_web

HTML = r"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Comunicacion semantica del T-SAR - demo interactiva</title>
<style>
  :root { --verde:#2ca02c; --amarillo:#e6b800; --rojo:#d62728; --gris:#7f7f7f; }
  * { box-sizing: border-box; }
  body { font-family: system-ui, "Segoe UI", Roboto, sans-serif; margin:0;
         background:#0f1115; color:#e8e8e8; }
  header { padding:18px 24px; background:#171a21; border-bottom:1px solid #2a2f3a; }
  header h1 { margin:0; font-size:19px; }
  header p { margin:6px 0 0; color:#9aa4b2; font-size:13px; }
  .controles { display:flex; flex-wrap:wrap; gap:24px; align-items:center;
               padding:16px 24px; background:#13161c; border-bottom:1px solid #2a2f3a; }
  .control { display:flex; flex-direction:column; gap:6px; }
  .control label { font-size:12px; color:#9aa4b2; text-transform:uppercase;
                   letter-spacing:.5px; }
  select, input[type=range] { accent-color:#4f8cff; }
  select { background:#1e222b; color:#e8e8e8; border:1px solid #3a4150;
           border-radius:6px; padding:7px 10px; font-size:14px; min-width:220px; }
  .valor { font-variant-numeric: tabular-nums; font-size:15px; font-weight:600; }
  .panel { display:grid; grid-template-columns:1fr 1fr; gap:20px; padding:24px;
           max-width:1100px; margin:0 auto; }
  .lado { background:#171a21; border:1px solid #2a2f3a; border-radius:10px;
          padding:16px; }
  .lado h2 { margin:0 0 12px; font-size:15px; color:#cdd5e0; }
  canvas { image-rendering: pixelated; width:100%; border-radius:6px;
           background:#000; }
  .semaforo { margin:14px 0 10px; padding:10px; border-radius:8px;
              text-align:center; font-weight:700; font-size:18px; color:#fff;
              letter-spacing:1px; }
  .diag { font-family: ui-monospace, "SFMono-Regular", Consolas, monospace;
          font-size:12.5px; line-height:1.5; color:#d7dde6;
          background:#0d0f14; border-radius:6px; padding:10px; white-space:pre-wrap; }
  .meta { margin-top:10px; font-size:13px; color:#9aa4b2; }
  .ok { color:#5fd38d; font-weight:600; }
  .fail { color:#ff7b72; font-weight:600; }
  .bitsgrid { display:grid; grid-template-columns:repeat(10, 1fr); gap:3px;
              margin:4px 0; }
  .bit { aspect-ratio:1; border-radius:2px; background:#2a2f3a; }
  .bit.one { background:#cdd5e0; }
  .bit.err { outline:2px solid #ff3b30; outline-offset:-2px;
             box-shadow:0 0 6px #ff3b30; }
  footer { padding:14px 24px; color:#6b7483; font-size:12px; text-align:center; }
  .nota { max-width:1100px; margin:0 auto; padding:0 24px 8px; color:#9aa4b2;
          font-size:12.5px; }
</style>
</head>
<body>
<header>
  <h1>Comunicacion semantica del T-SAR: del radar a la decision</h1>
  <p>Elige un tipo de fractura y la calidad del enlace (Eb/N0). El sistema
     clasifica la firma de radar, arma la trama de 60 bits, la transmite por un
     canal BPSK ruidoso y reconstruye el diagnostico en el centro de coordinacion.</p>
</header>

<div class="controles">
  <div class="control">
    <label for="fractura">Tipo de fractura</label>
    <select id="fractura"></select>
  </div>
  <div class="control">
    <label for="ebn0">Eb/N0 del enlace</label>
    <input type="range" id="ebn0" min="0" max="0" step="1" style="width:260px">
  </div>
  <div class="control">
    <label>Valor</label>
    <span class="valor" id="ebn0val">-- dB</span>
  </div>
  <div class="control">
    <label>&nbsp;</label>
    <button id="reroll" style="background:#243049;color:#e8e8e8;border:1px solid #3a4150;
      border-radius:6px;padding:8px 14px;cursor:pointer;font-size:13px">
      Otra realizacion de ruido</button>
  </div>
</div>

<div class="panel">
  <div class="lado">
    <h2>Lo que ve el T-SAR (transmisor, en sitio)</h2>
    <canvas id="lienzo" width="64" height="64"></canvas>
    <div class="semaforo" id="sem_tx">--</div>
    <div class="diag" id="diag_tx">--</div>
    <div class="meta" id="meta_tx"></div>
  </div>
  <div class="lado">
    <h2>Recibido en el centro de coordinacion</h2>
    <div class="bitsgrid" id="bits"></div>
    <div class="meta" id="estado_canal" style="margin:2px 0 12px"></div>
    <div class="semaforo" id="sem_rx">--</div>
    <div class="diag" id="diag_rx">--</div>
    <div class="meta" id="meta_rx"></div>
  </div>
</div>

<div class="nota">
  Nota: las firmas de radar son sinteticas (imitan el C-scan segun la Tabla 3
  del informe) y el clasificador es por reglas; la demo comprueba el transporte
  del significado, no la deteccion fisica de fracturas.
</div>

<footer>Demo generada a partir del proyecto semcom_tsar (Pieza A).</footer>

<script id="datos" type="application/json">__DATOS__</script>
<script>
const DATOS = JSON.parse(document.getElementById("datos").textContent);
const COLOR = {0:"var(--verde)",1:"var(--amarillo)",2:"var(--rojo)",3:"var(--gris)"};
const selFractura = document.getElementById("fractura");
const slEbn0 = document.getElementById("ebn0");
const ebn0val = document.getElementById("ebn0val");

// Rellenar menu de fracturas.
for (const cod of Object.keys(DATOS.fracturas)) {
  const op = document.createElement("option");
  op.value = cod;
  op.textContent = DATOS.fracturas[cod].nombre;
  selFractura.appendChild(op);
}
// Rango del slider segun la rejilla de Eb/N0.
slEbn0.min = 0;
slEbn0.max = DATOS.ebn0_db.length - 1;
slEbn0.value = DATOS.ebn0_db.indexOf(4) >= 0 ? DATOS.ebn0_db.indexOf(4) : 0;

let realizacionIdx = 0;

function decodB64(b64) {
  const bin = atob(b64);
  const arr = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) arr[i] = bin.charCodeAt(i);
  return arr;
}

// Paleta tipo "inferno" aproximada para pintar la firma.
function inferno(t) {
  t = Math.max(0, Math.min(1, t));
  const r = Math.min(255, Math.round(255 * Math.pow(t, 0.55)));
  const g = Math.min(255, Math.round(255 * Math.pow(Math.max(0, t-0.2)/0.8, 1.4)));
  const b = Math.round(255 * Math.max(0, Math.min(1, 1.6*t*(1-t)*2)));
  return [r, g, b];
}

function pintarFirma(b64) {
  const lado = DATOS.img_lado;
  const px = decodB64(b64);
  const cv = document.getElementById("lienzo");
  cv.width = lado; cv.height = lado;
  const ctx = cv.getContext("2d");
  const imgData = ctx.createImageData(lado, lado);
  for (let i = 0; i < lado*lado; i++) {
    const [r,g,b] = inferno(px[i] / 255);
    imgData.data[i*4+0] = r;
    imgData.data[i*4+1] = g;
    imgData.data[i*4+2] = b;
    imgData.data[i*4+3] = 255;
  }
  ctx.putImageData(imgData, 0, 0);
}

function pintarBits(bits_rx, errores) {
  const grid = document.getElementById("bits");
  grid.innerHTML = "";
  const errSet = new Set(errores);
  for (let i = 0; i < bits_rx.length; i++) {
    const d = document.createElement("div");
    d.className = "bit" + (bits_rx[i] ? " one":"") + (errSet.has(i) ? " err":"");
    grid.appendChild(d);
  }
}

function render() {
  const cod = selFractura.value;
  const fr = DATOS.fracturas[cod];
  const ebIdx = parseInt(slEbn0.value, 10);
  const eb = DATOS.ebn0_db[ebIdx];
  ebn0val.textContent = eb + " dB";

  // Lado transmisor.
  pintarFirma(fr.img_b64);
  const semTx = document.getElementById("sem_tx");
  semTx.textContent = DATOS.decision_nombres[fr.decision].toUpperCase();
  semTx.style.background = COLOR[fr.decision];
  document.getElementById("diag_tx").textContent = fr.diagnostico;
  document.getElementById("meta_tx").textContent =
    "Clasificador: confianza " + Math.round(fr.confianza*100) + "%";

  // Lado receptor: una realizacion de ruido.
  const reals = fr.canal[String(eb)];
  realizacionIdx = ((realizacionIdx % reals.length) + reals.length) % reals.length;
  const r = reals[realizacionIdx];
  pintarBits(r.bits_rx, r.errores);

  const est = document.getElementById("estado_canal");
  if (r.crc_ok) {
    est.innerHTML = r.n_err + " bit(s) con error &middot; <span class='ok'>CRC OK</span>";
  } else {
    est.innerHTML = r.n_err + " bit(s) con error &middot; " +
      "<span class='fail'>CRC FALLA &rarr; retransmitir</span>";
  }

  const semRx = document.getElementById("sem_rx");
  if (r.crc_ok) {
    semRx.textContent = DATOS.decision_nombres[r.decision_rx].toUpperCase();
    semRx.style.background = COLOR[r.decision_rx];
    document.getElementById("diag_rx").textContent = r.diag_rx;
    document.getElementById("meta_rx").innerHTML =
      "<span class='ok'>Significado preservado por la comunicacion semantica.</span>";
  } else {
    semRx.textContent = "TRAMA DESCARTADA";
    semRx.style.background = "var(--gris)";
    document.getElementById("diag_rx").textContent =
      "(El CRC detecto el error. La trama se descarta y se pide de nuevo; no se\n" +
      "toma una decision equivocada. Asi llegaria la trama corrupta:)\n\n" + r.diag_rx;
    document.getElementById("meta_rx").innerHTML =
      "<span class='fail'>Error detectado: sube la edad de la informacion, " +
      "pero evita una decision equivocada.</span>";
  }
}

selFractura.addEventListener("change", () => { realizacionIdx = 0; render(); });
slEbn0.addEventListener("input", () => { realizacionIdx = 0; render(); });
document.getElementById("reroll").addEventListener("click", () => {
  realizacionIdx++; render();
});
render();
</script>
</body>
</html>
"""


def generar(ruta: str | None = None) -> str:
    datos = exportar_web.construir_datos()
    json_str = json.dumps(datos, separators=(",", ":"))
    # Evita cerrar el <script> por accidente si apareciera la secuencia.
    json_str = json_str.replace("</", "<\\/")
    html = HTML.replace("__DATOS__", json_str)
    if ruta is None:
        ruta = os.path.join(os.path.dirname(__file__), "..", "web", "index.html")
    ruta = os.path.abspath(ruta)
    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    with open(ruta, "w", encoding="utf-8") as fh:
        fh.write(html)
    tam = os.path.getsize(ruta) / 1024
    print(f"Demo interactiva generada: {ruta} ({tam:.0f} KB)")
    return ruta


if __name__ == "__main__":
    generar()
