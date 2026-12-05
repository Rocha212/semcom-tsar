# Simulación de la sección 3.2 (Parte 1, nivel A)

Archivos de las figuras 5 y 6 del informe y los diagramas de flujo de GNU Radio que describe el texto.

| Archivo | Contenido |
|---|---|
| `simular_constelaciones.py` | Simulación en NumPy de la cadena de GNU Radio. Genera `fig5_bpsk_ruido.{pdf,png}` y `fig6_comparador.{pdf,png}` (semilla 2026). |
| `1_trama_semantica_bpsk.grc` | Trama F1 de 60 bits (CRC-8) en BPSK, con control deslizante de la amplitud del ruido y BER medida en vivo. |
| `2_comparador_modulaciones.grc` | BPSK, QPSK y 8-PSK con el mismo ruido (un solo control de amplitud para las tres). |
| `generar_grc.py` | Regenera los dos `.grc` a partir de los mismos parámetros del script de simulación. |

## Cadena común

- Constelaciones con energía media 1 y código Gray (QPSK con giro de π/4).
- Filtro de raíz de coseno alzado: α = 0,35, 4 muestras por símbolo, 11 símbolos de duración, ganancia √4 (energía unitaria).
- Ruido AWGN con amplitud `10**(-EsN0_dB/20)`.
- Filtro adaptado que diezma a 1 muestra por símbolo (retardo de 11 símbolos).
- Ejes fijos en ±2 (sin autoescala), para que las nubes se puedan comparar entre capturas.

## Control deslizante del ruido

GNU Radio World solo permite que un control en vivo (slider) se use solo, no
dentro de una fórmula. Por eso el slider **es** directamente la amplitud lineal
del ruido, en vez de un valor en dB que luego entra a un cálculo. La equivalencia
con Eb/N0 o Es/N0 está en la etiqueta y en el comentario del bloque:

- amplitud = `10**(-Eb/N0[dB]/20)` (archivo 1) o `10**(-Es/N0[dB]/20)` (archivo 2).
- Archivo 1: 0,316 = Eb/N0 10 dB; 0,631 = 4 dB; 0,794 = −2 dB.
- Archivo 2: 0,447 = Es/N0 7 dB; 0,316 = 10 dB; 0,100 = 20 dB.

## Uso

Regenerar las figuras (Python con numpy y matplotlib):

```
python simular_constelaciones.py
```

Abrir los diagramas: cargar el `.grc` en GNU Radio Companion 3.10 o en GNU Radio World y ejecutar. Los dos se compilaron con `grcc` y corrieron sin errores en GNU Radio 3.10. No se probaron en GNU Radio World.

Regenerar los `.grc` (requiere GNU Radio 3.10):

```
python generar_grc.py
```
