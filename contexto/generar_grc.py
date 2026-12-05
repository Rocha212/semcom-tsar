"""Genera 1_trama_semantica_bpsk.grc y 2_comparador_modulaciones.grc.

Requiere GNU Radio 3.10. Uso: python generar_grc.py (desde esta carpeta).
"""
import sys
from pathlib import Path
from gnuradio import gr
from gnuradio.grc.core.platform import Platform
import numpy as np

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import simular_constelaciones as S

OUT = str(AQUI) + "/"

platform = Platform(name="gen", prefs=gr.prefs(), version=gr.version(),
                    version_parts=(gr.major_version(), gr.api_version(), gr.minor_version()),
                    install_prefix=gr.prefix())
platform.build_library()


def blk(nombre_blk, bid, x, y, **p):
    return {"name": nombre_blk, "id": bid, "parameters": {k: str(v) for k, v in p.items()},
            "states": {"coordinate": [x, y], "rotation": 0, "state": "enabled"}}


def cplx_list(tabla):
    return "[" + ", ".join(f"({c.real:.16g}{c.imag:+.16g}j)" for c in tabla) + "]"


def options(fid, title, desc):
    return {"parameters": {"id": fid, "title": title, "author": "Tomas Rocha Castano",
                           "description": desc, "generate_options": "qt_gui",
                           "output_language": "python", "window_size": "(1200,800)"},
            "states": {"coordinate": [8, 8], "rotation": 0, "state": "enabled"}}


def comunes(y0=8):
    return [
        blk("samp_rate", "variable", 200, y0, value="32000"),
        blk("sps", "variable", 300, y0, value="4"),
        blk("alpha", "variable", 380, y0, value="0.35"),
        blk("span", "variable", 460, y0, value="11"),
        blk("ntaps", "variable", 540, y0, value="span*sps + 1"),
    ]


def rrc_tx(name, x, y):
    return blk(name, "root_raised_cosine_filter", x, y, type="interp_fir_filter_ccf",
               interp="sps", gain="sps**0.5", samp_rate="samp_rate",
               sym_rate="samp_rate/sps", alpha="alpha", ntaps="ntaps",
               comment="RRC transmisor: ganancia sqrt(sps) -> energia unitaria")


def rrc_rx(name, x, y):
    return blk(name, "root_raised_cosine_filter", x, y, type="fir_filter_ccf",
               decim="sps", gain="sps**0.5", samp_rate="samp_rate",
               sym_rate="samp_rate/sps", alpha="alpha", ntaps="ntaps",
               comment="Filtro adaptado: decima por sps y entrega 1 muestra por simbolo\n"
                       "(retardo total de los dos filtros = span simbolos)")


def const_sink(name, x, y, titulo, hint):
    return blk(name, "qtgui_const_sink_x", x, y, type="complex", name=f'"{titulo}"',
               size="1024", autoscale="False", xmin="-2", xmax="2", ymin="-2", ymax="2",
               nconnections="1", update_time="0.10", grid="True", gui_hint=hint,
               marker1="0", color1='"blue"', style1="0", width1="1", alpha1="0.6",
               label1=f'"{titulo}"', legend="False")


def guardar(data, archivo):
    fg = platform.make_flow_graph()
    fg.import_data(data)
    fg.rewrite()
    fg.validate()
    errs = fg.get_error_messages()
    if errs:
        raise SystemExit(f"{archivo}: {errs}")
    platform.save_flow_graph(OUT + archivo, fg)
    print("ok", archivo)


# -------------------- Diagrama 1: trama F1 en BPSK --------------------
trama = "[" + ", ".join(map(str, S.trama_f1())) + "]"
b1 = comunes() + [
    # GNU Radio World solo permite referenciar un control en vivo "a secas",
    # no dentro de una expresion. Por eso el slider ES la amplitud del ruido
    # (lineal) y no un valor en dB que luego entra a una formula.
    # amplitud = 10^(-Eb/N0[dB]/20); BPSK: Es/N0 = Eb/N0.
    blk("noise_amp", "variable_qtgui_range", 860, 8,
        label='"Amplitud del ruido (0,316 = Eb/N0 10 dB)"', rangeType="float",
        value="0.316", start="0.2", stop="1.3", step="0.01", widget="counter_slider",
        orient="QtCore.Qt.Horizontal", gui_hint="1,0,1,2",
        comment="amplitud = 10^(-Eb/N0[dB]/20), BPSK: Es/N0 = Eb/N0.\n"
                "0,794 = -2 dB; 0,631 = 4 dB; 0,316 = 10 dB; 0,200 = 14 dB."),
    blk("trama_f1", "variable", 1000, 8, value=trama,
        comment="Trama F1 de la tabla 4 (60 bits, CRC-8 incluido):\n"
                "piso 1, C-3, columna, F1, psi=45, seca, 2-3 mm, 22 cm,\n"
                "nucleo, 40 %, hiperbolas interrumpidas, confianza 12, rojo"),
    blk("src", "blocks_vector_source_x", 16, 160, type="byte", vector="trama_f1", repeat="True", vlen="1", tags="[]"),
    blk("thr", "blocks_throttle", 200, 160, type="byte", samples_per_second="samp_rate/sps", vlen="1", ignoretag="True"),
    blk("mapeo", "digital_chunks_to_symbols_xx", 380, 160, in_type="byte", out_type="complex",
        symbol_table="[-1, 1]", dimension="1", num_ports="1", comment="bit 0 -> -1, bit 1 -> +1"),
    rrc_tx("rrc_tx", 560, 140),
    blk("ruido", "analog_noise_source_x", 560, 300, type="complex", noise_type="analog.GR_GAUSSIAN",
        amp="noise_amp", seed="1"),
    blk("canal", "blocks_add_xx", 800, 180, type="complex", num_inputs="2", vlen="1",
        comment="Canal AWGN"),
    rrc_rx("rrc_rx", 920, 160),
    const_sink("constelacion", 1180, 120, "BPSK recibida (1 muestra por simbolo)", "0,0,1,1"),
    blk("parte_real", "blocks_complex_to_real", 1180, 240, vlen="1"),
    blk("decision", "digital_binary_slicer_fb", 1340, 240),
    blk("retardo", "blocks_delay", 380, 400, type="byte", delay="span", num_ports="1", vlen="1", showports="False",
        comment="Alinea los bits enviados con los recibidos (retardo de span simbolos)"),
    blk("comparar", "blocks_xor_xx", 1340, 380, type="byte", num_inputs="2"),
    blk("a_float", "blocks_char_to_float", 1480, 380, vlen="1", scale="1"),
    blk("promedio", "blocks_moving_average_xx", 1640, 360, type="float", length="12000",
        scale="1.0/12000", max_iter="4000", vlen="1"),
    blk("ber", "qtgui_number_sink", 1840, 360, name='"BER medida (12 000 bits)"', type="float",
        autoscale="False", avg="0", graph_type="qtgui.NUM_GRAPH_HORIZ", nconnections="1",
        min="0", max="0.2", update_time="0.25", gui_hint="0,1,1,1", label1='"BER"', unit1='""',
        color1='("black", "black")', factor1="1"),
]
c1 = [["src", "0", "thr", "0"], ["thr", "0", "mapeo", "0"], ["mapeo", "0", "rrc_tx", "0"],
      ["rrc_tx", "0", "canal", "0"], ["ruido", "0", "canal", "1"], ["canal", "0", "rrc_rx", "0"],
      ["rrc_rx", "0", "constelacion", "0"], ["rrc_rx", "0", "parte_real", "0"],
      ["parte_real", "0", "decision", "0"], ["decision", "0", "comparar", "0"],
      ["thr", "0", "retardo", "0"], ["retardo", "0", "comparar", "1"],
      ["comparar", "0", "a_float", "0"], ["a_float", "0", "promedio", "0"], ["promedio", "0", "ber", "0"]]
guardar({"options": options("trama_semantica_bpsk", "Trama semantica F1 en BPSK sobre AWGN",
                            "Figura 5 del informe: constelacion y BER de la trama de 60 bits"),
         "blocks": b1, "connections": c1, "metadata": {"file_format": 1}},
        "1_trama_semantica_bpsk.grc")

# -------------------- Diagrama 2: comparador BPSK / QPSK / 8-PSK --------------------
b2 = comunes() + [
    # El slider es directamente la amplitud del ruido (lineal), igual para las
    # tres cadenas; amplitud = 10^(-Es/N0[dB]/20).
    blk("noise_amp", "variable_qtgui_range", 640, 8,
        label='"Amplitud del ruido, igual para las tres (0,447 = Es/N0 7 dB)"',
        rangeType="float", value="0.447", start="0.1", stop="1.0", step="0.01",
        widget="counter_slider", orient="QtCore.Qt.Horizontal", gui_hint="1,0,1,3",
        comment="Mismo ruido para las tres: amplitud = 10^(-Es/N0[dB]/20).\n"
                "1,000 = 0 dB; 0,447 = 7 dB; 0,316 = 10 dB; 0,100 = 20 dB.\n"
                "Eb/N0 = Es/N0 - 10log10(k): BPSK k=1, QPSK k=2, 8-PSK k=3."),
]
c2 = []
for fila, (m, nombre) in enumerate(((2, "BPSK"), (4, "QPSK"), (8, "8-PSK"))):
    y = 140 + 200 * fila
    s = nombre.replace("-", "").lower()
    b2 += [
        blk(f"src_{s}", "analog_random_source_x", 16, y, type="byte", min="0", max=str(m),
            num_samps="10000", repeat="True"),
        blk(f"thr_{s}", "blocks_throttle", 200, y, type="byte", samples_per_second="samp_rate/sps",
            vlen="1", ignoretag="True"),
        blk(f"map_{s}", "digital_chunks_to_symbols_xx", 380, y, in_type="byte", out_type="complex",
            symbol_table=cplx_list(S.tabla_psk(m)), dimension="1", num_ports="1",
            comment=f"{nombre}: energia media 1, codigo Gray"),
        rrc_tx(f"rrc_tx_{s}", 600, y),
        blk(f"ruido_{s}", "analog_noise_source_x", 600, y + 110, type="complex",
            noise_type="analog.GR_GAUSSIAN", amp="noise_amp", seed=str(fila + 1)),
        blk(f"canal_{s}", "blocks_add_xx", 840, y + 20, type="complex", num_inputs="2", vlen="1"),
        rrc_rx(f"rrc_rx_{s}", 960, y),
        const_sink(f"const_{s}", 1220, y, f"{nombre} ({m} simbolos)", f"0,{fila},1,1"),
    ]
    c2 += [[f"src_{s}", "0", f"thr_{s}", "0"], [f"thr_{s}", "0", f"map_{s}", "0"],
           [f"map_{s}", "0", f"rrc_tx_{s}", "0"], [f"rrc_tx_{s}", "0", f"canal_{s}", "0"],
           [f"ruido_{s}", "0", f"canal_{s}", "1"], [f"canal_{s}", "0", f"rrc_rx_{s}", "0"],
           [f"rrc_rx_{s}", "0", f"const_{s}", "0"]]
guardar({"options": options("comparador_modulaciones", "BPSK, QPSK y 8-PSK con el mismo ruido",
                            "Figura 6 del informe: tres constelaciones con el mismo Es/N0"),
         "blocks": b2, "connections": c2, "metadata": {"file_format": 1}},
        "2_comparador_modulaciones.grc")
