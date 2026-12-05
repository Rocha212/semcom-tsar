# Comunicación semántica del diagnóstico del T-SAR (Pieza A)

Implementación en Python de la cadena de **comunicación semántica** descrita en
el informe *"Comunicación semántica y evaluación según la NSR-10 de las
fracturas sísmicas detectadas con un radar T-SAR biestático"*.

Esta es la **Pieza A** del proyecto: toda la parte reproducible sin el radar
físico ni un dataset de campo. Cubre la trama semántica de 60 bits, las
modulaciones digitales (BPSK/QPSK/8-PSK), las métricas de los tres niveles de
Weaver y la generación de las figuras del informe.

La **Pieza B** (abajo) añade una simulación FDTD 2D propia que genera B-scans
*reales* por las ecuaciones de Maxwell, en vez de firmas dibujadas a mano.

## Qué reproduce

| Script | Resultado | Referencia en el informe |
|---|---|---|
| `trama.py` | Trama de 60 bits (8 bytes) con CRC-8; codifica/decodifica el significado | Tabla 4, Fig. 3 |
| `modulacion.py` | BPSK/QPSK/8-PSK con Gray, filtro RRC, canal AWGN | Sec. 2.3 y 3.2 |
| `metricas.py` | BER/FER teóricas, compresión ρ, distorsión semántica Ds | Tabla 1, Ec. 1, 7, 9 |
| `fig_compresion.py` | Volumen por nivel de Weaver y tiempo a 1 kbit/s | **Figura 4** |
| `fig_constelaciones.py` | Trama F1 en BPSK a 10/4/0 dB | **Figura 5** |
| `fig_comparador.py` | BPSK vs QPSK vs 8-PSK al mismo Es/N0 | **Figura 6** |
| `fig_ber.py` | Curvas Pb y Ptrama + Monte Carlo del CRC | **Figura 7** |
| `firmas.py` | Genera firmas de radar sintéticas (C-scan) de F1–F10 | Tabla 3 |
| `clasificador.py` | Clasificador por reglas firma → tipo de fractura | Sec. 3.1 |
| `demo.py` | Panel end-to-end: radar → diagnóstico → canal → decisión | Fig. 3 |
| `fig_galeria.py` | Galería de las 10 firmas | Fig. 1 (análogo) |
| `fig_confusion.py` | Matriz de confusión del clasificador | Tabla 7 |

### La demo end-to-end (lo que comprueba la comunicación semántica)

`demo.py` genera un panel que muestra la cadena completa:

```
firma de radar → clasificador → trama 60 bits → canal BPSK ruidoso
                                                        ↓
   decisión recibida ← interpretador ← decodificador (CRC) ←
```

- **Izquierda**: lo que "ve" el T-SAR (C-scan sintético) y el diagnóstico
  extraído en sitio, con su semáforo de decisión (verde/amarillo/rojo).
- **Derecha**: la trama de 60 bits tras el canal (los bits con error se marcan
  en rojo) y el diagnóstico reconstruido en el centro de coordinación.

Con buen canal el significado llega intacto; con canal degradado, el CRC-8
detecta el error y pide retransmisión, **sin producir una decisión equivocada**
(justo el punto del informe). El clasificador acierta ~99 % sobre las firmas
sintéticas ruidosas (meta ≥90 % de la Tabla 7).

### Demo interactiva (navegador)

`plantilla_web.py` genera **`web/index.html`**, una página autónoma (todos los
datos van embebidos; no necesita servidor ni Python). Ábrela en el navegador y:

- elige el tipo de fractura (F1–F10),
- mueve el slider de **Eb/N0** (−2 a 14 dB),
- usa "Otra realización de ruido" para ver distintas realizaciones del canal.

El panel se actualiza en vivo: izquierda la firma de radar + diagnóstico en
sitio; derecha los 60 bits recibidos (los erróneos se resaltan), el estado del
CRC y el diagnóstico reconstruido. Con buen enlace el significado llega intacto;
con enlace malo, el CRC marca la trama para retransmisión.

```bash
.venv/bin/python -m semcom_tsar.plantilla_web   # genera web/index.html
```

Las cifras clave coinciden con el informe:

- Dato crudo: **65.6 MB/m²** → **6.1 días** a 1 kbit/s.
- Trama: **60 bit** → **0.06 s**. Compresión **ρ ≈ 69 dB** (66 dB con FEC 1/2).
- BPSK a 10 dB: Pb ≈ 3.9×10⁻⁶. A 8 dB se descarta ≈1 % de las tramas (hipótesis d).
- Al mismo Es/N0 = 7 dB: SER de BPSK ≈ 8×10⁻⁴, QPSK ≈ 2.5×10⁻², 8-PSK ≈ 2.3×10⁻¹.

## Cómo ejecutar

```bash
python -m venv .venv
.venv/bin/pip install -r requirements.txt

# Corre todo y genera las figuras en figuras/
.venv/bin/python -m semcom_tsar.main
```

Cada módulo también se puede correr solo, por ejemplo:

```bash
.venv/bin/python -m semcom_tsar.trama        # demostración de la trama
.venv/bin/python -m semcom_tsar.metricas     # métricas y compresión
.venv/bin/python -m semcom_tsar.fig_ber      # solo la Figura 7
```

Las figuras se guardan en `figuras/` como PNG.

## Pieza B: simulación FDTD 2D (B-scans reales por Maxwell)

En vez de instalar gprMax (requiere GPU/CUDA y horas por caso en 3D), la Pieza B
incluye un **solver FDTD 2D propio en NumPy** (modo TMz) que simula el radar
sobre una sección de concreto con varillas, estribos y una grieta. Genera
B-scans reales resolviendo las ecuaciones de Maxwell; corre en segundos por
traza, sin dependencias externas.

| Módulo | Qué hace |
|---|---|
| `fdtd.py` | Solver FDTD 2D (Ez, Hx, Hy) con pérdidas, PEC y bordes absorbentes |
| `escenas.py` | Escenas de concreto (εr=7, tan δ=0.1) + varillas + grieta F1–F10 |
| `bscan.py` | Barre la antena y apila las trazas en un radargrama (B-scan) |
| `clasificador_fdtd.py` | Clasifica B-scans reales por plantillas (vecino más cercano) |
| `demo_fdtd.py` | Panel end-to-end: escena → FDTD → B-scan → trama → canal |
| `fig_bscan.py` | Escena + B-scan de una fractura |
| `fig_galeria_fdtd.py` | B-scans FDTD de las 10 fracturas |
| `fig_confusion_fdtd.py` | Matriz de confusión sobre B-scans reales |

Ejecutar la Pieza B (tarda ~10–15 min; resuelve Maxwell muchas veces):

```bash
.venv/bin/python -m semcom_tsar.main_fdtd
```

**Resultado honesto:** sobre B-scans FDTD reales el clasificador acierta **~80 %**,
no 99 % como con las firmas limpias de la Pieza A. El error es físico: F3, F4 y
F5 producen ecos difusos parecidos cuando el eco de las varillas de acero domina
sobre el de una grieta fina de aire (justo lo que anticipa la sección 2.5 del
informe). Eso es una limitación real del radar, no un bug.

**Alcance:** es una aproximación 2D con fines de generación de datos y
demostración; no sustituye un FDTD 3D validado (gprMax). Si el profesor exige
gprMax, los mismos modelos de `escenas.py` se pueden portar a gprMax en 2D.

## Pieza C: dataset REAL de daño en concreto (imágenes)

Para robustecer el trabajo con datos reales, la Pieza C usa un **dataset público
de imágenes reales** de daño en concreto reforzado y entrena un clasificador que
alimenta la misma cadena de comunicación semántica.

**Dataset:** *Reinforced concrete structure segmentation dataset*, Mendeley Data,
id `yfhwfcrfmk` (v1, 2026), licencia **CC-BY 4.0**. 1841 imágenes reales (640×360)
con 8 categorías de daño anotadas como polígonos (formato LabelMe): grietas
estructurales y no estructurales, spalling leve/moderado, delaminación, corrosión
de refuerzo, aplastamiento de concreto y deformación estructural.
Fuente: https://data.mendeley.com/datasets/yfhwfcrfmk/1

**Encaje con el informe:** el dataset cubre la etapa de *clasificación de daño*
(nivel B de Weaver) — extraer el tipo de daño de la imagen —, que el informe
propone como extensión con una red convolucional (sección 3.1). Las fotos de
superficie no reemplazan al radar T-SAR (que ve el interior); complementan la
cadena: el radar y el FDTD (Pieza B) cubren la detección interna, y las imágenes
reales validan la clasificación del tipo de daño.

Mapeo categoría del dataset → fractura del informe:

| Categoría (dataset) | Fractura |
|---|---|
| Structural crack | F1 grieta estructural |
| Microcrack | F2 microfisura |
| Minor/Moderate spalling, Concrete crushing | F3 aplastamiento |
| Delamination, Rebar corrosion | F8 adherencia / acero expuesto |
| Structural deformation | F9 deformación global |

| Módulo | Qué hace |
|---|---|
| `dataset_real.py` | Carga el dataset, mapea categorías a F1–F10 |
| `clasificador_real.py` | Extrae features (HOG, textura, intensidad) + RandomForest |
| `demo_real.py` | Panel end-to-end: imagen real → trama → canal |
| `fig_real.py` | Galería de imágenes reales + matriz de confusión |

**Resultado (honesto, split estratificado):** entrenando con 1380 imágenes y
evaluando con 461 nunca vistas, **~80 % de exactitud** (F1 macro 0.75). Los
errores son razonables: F2 (microfisura) se confunde con F1 (grieta estructural),
y F3 (spalling) con F8 (corrosión), porque son visualmente similares.

### Descargar el dataset

El dataset (~150 MB) se descarga aparte y va en `dataset_rc/`:

```bash
mkdir -p dataset_rc && cd dataset_rc
curl -L -o imagedata.zip "https://data.mendeley.com/public-files/datasets/yfhwfcrfmk/files/bc8250cb-048b-456d-a724-ab33b1f13db5/file_downloaded"
curl -L -o labeldata.zip "https://data.mendeley.com/public-files/datasets/yfhwfcrfmk/files/9a6f7387-b7c2-4d7b-b24d-c89a3799e832/file_downloaded"
unzip -q imagedata.zip -d imagedata && unzip -q labeldata.zip -d labeldata
```

Luego:

```bash
.venv/bin/pip install scikit-learn
.venv/bin/python -m semcom_tsar.main_real
```

## Informe final y experimento E3

El informe final está en `informe_final/informe_final.pdf` (fuente LaTeX en
`informe_final/informe_final.tex`, figuras en `informe_final/figuras/`). Compila
con pdfLaTeX en Overleaf (subir el `.tex` y la carpeta `figuras/`).

Experimento de extremo a extremo con el dataset real (requiere el dataset):

```bash
.venv/bin/python -m semcom_tsar.experimento_final   # ~4 min
```

Transmite las 461 tramas de prueba (x40) con BPSK, QPSK y 8-PSK en AWGN y
Rayleigh, con ARQ, compara contra enviar la foto en JPEG y calcula la SNR
disponible tras los muros. Genera `figuras/final_*.png` y
`figuras/final_resultados.json`.

Capturas reales de GNU Radio 3.10 (requiere GNU Radio con qtgui):

```bash
cd gnuradio
grcc -o generado 1_trama_semantica_bpsk.grc
grcc -o generado 2_comparador_modulaciones.grc
QT_QPA_PLATFORM=offscreen python capturar_grc.py
```

Genera `figuras/grc_*.png` y `figuras/grc_mediciones.json` (BER medida por GNU
Radio sobre unos 2·10⁷ bits por punto).

## Estructura

```
semcom_tsar/
  __init__.py
  trama.py              # trama semántica de 60 bits + CRC-8 + base de conocimiento
  modulacion.py         # BPSK/QPSK/8-PSK, Gray, RRC, AWGN
  metricas.py           # BER/FER, compresión, distorsión semántica
  firmas.py             # firmas de radar sintéticas F1–F10 (Tabla 3)
  clasificador.py       # clasificador por reglas firma → fractura
  demo.py               # panel end-to-end radar → decisión
  estilo.py             # estilo común de matplotlib
  fig_compresion.py     # Figura 4
  fig_constelaciones.py # Figura 5
  fig_comparador.py     # Figura 6
  fig_ber.py            # Figura 7
  fig_galeria.py        # galería de firmas
  fig_confusion.py      # matriz de confusión
  main.py               # ejecuta la Pieza A
  # --- Pieza B (FDTD) ---
  fdtd.py               # solver FDTD 2D
  escenas.py            # escenas de concreto con grietas
  bscan.py              # generación de B-scans
  clasificador_fdtd.py  # clasificador de B-scans reales
  demo_fdtd.py          # panel end-to-end FDTD
  fig_bscan.py          # escena + B-scan
  fig_galeria_fdtd.py   # galería de B-scans
  fig_confusion_fdtd.py # matriz de confusión FDTD
  main_fdtd.py          # ejecuta la Pieza B
  # --- Pieza C (dataset real) ---
  dataset_real.py       # carga del dataset Mendeley
  clasificador_real.py  # features + RandomForest sobre imágenes reales
  demo_real.py          # panel end-to-end con imagen real
  fig_real.py           # galería + matriz de confusión reales
  main_real.py          # ejecuta la Pieza C
figuras/                # salida PNG (fig*, demo_*, fdtd_*, real_*, demo_real_*)
web/index.html          # demo interactiva autónoma
dataset_rc/             # dataset real (se descarga aparte, ver arriba)
requirements.txt
```
