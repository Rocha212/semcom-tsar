#!/usr/bin/env python3
# -*- coding: utf-8 -*-

#
# SPDX-License-Identifier: GPL-3.0
#
# GNU Radio Python Flow Graph
# Title: Trama semantica F1 en BPSK sobre AWGN
# Author: Tomas Rocha Castano
# Description: Figura 5 del informe: constelacion y BER de la trama de 60 bits
# GNU Radio version: 3.10.12.0

from PyQt5 import Qt
from gnuradio import qtgui
from PyQt5 import QtCore
from gnuradio import analog
from gnuradio import blocks
from gnuradio import digital
from gnuradio import filter
from gnuradio.filter import firdes
from gnuradio import gr
from gnuradio.fft import window
import sys
import signal
from PyQt5 import Qt
from argparse import ArgumentParser
from gnuradio.eng_arg import eng_float, intx
from gnuradio import eng_notation
import sip
import threading



class trama_semantica_bpsk(gr.top_block, Qt.QWidget):

    def __init__(self):
        gr.top_block.__init__(self, "Trama semantica F1 en BPSK sobre AWGN", catch_exceptions=True)
        Qt.QWidget.__init__(self)
        self.setWindowTitle("Trama semantica F1 en BPSK sobre AWGN")
        qtgui.util.check_set_qss()
        try:
            self.setWindowIcon(Qt.QIcon.fromTheme('gnuradio-grc'))
        except BaseException as exc:
            print(f"Qt GUI: Could not set Icon: {str(exc)}", file=sys.stderr)
        self.top_scroll_layout = Qt.QVBoxLayout()
        self.setLayout(self.top_scroll_layout)
        self.top_scroll = Qt.QScrollArea()
        self.top_scroll.setFrameStyle(Qt.QFrame.NoFrame)
        self.top_scroll_layout.addWidget(self.top_scroll)
        self.top_scroll.setWidgetResizable(True)
        self.top_widget = Qt.QWidget()
        self.top_scroll.setWidget(self.top_widget)
        self.top_layout = Qt.QVBoxLayout(self.top_widget)
        self.top_grid_layout = Qt.QGridLayout()
        self.top_layout.addLayout(self.top_grid_layout)

        self.settings = Qt.QSettings("gnuradio/flowgraphs", "trama_semantica_bpsk")

        try:
            geometry = self.settings.value("geometry")
            if geometry:
                self.restoreGeometry(geometry)
        except BaseException as exc:
            print(f"Qt GUI: Could not restore geometry: {str(exc)}", file=sys.stderr)
        self.flowgraph_started = threading.Event()

        ##################################################
        # Variables
        ##################################################
        self.sps = sps = 4
        self.span = span = 11
        self.trama_f1 = trama_f1 = [0, 0, 0, 0, 1, 0, 0, 1, 0, 0, 0, 1, 1, 0, 0, 0, 0, 0, 0, 1, 0, 1, 0, 0, 0, 0, 0, 1, 1, 0, 1, 0, 1, 1, 0, 1, 0, 0, 1, 0, 1, 0, 0, 0, 1, 0, 1, 1, 0, 0, 1, 0, 1, 1, 1, 0, 1, 0, 1, 1]
        self.samp_rate = samp_rate = 32000
        self.ntaps = ntaps = span*sps + 1
        self.noise_amp = noise_amp = 0.316
        self.alpha = alpha = 0.35

        ##################################################
        # Blocks
        ##################################################

        self._noise_amp_range = qtgui.Range(0.2, 1.3, 0.01, 0.316, 200)
        self._noise_amp_win = qtgui.RangeWidget(self._noise_amp_range, self.set_noise_amp, "Amplitud del ruido (0,316 = Eb/N0 10 dB)", "counter_slider", float, QtCore.Qt.Horizontal)
        self.top_grid_layout.addWidget(self._noise_amp_win, 1, 0, 1, 2)
        for r in range(1, 2):
            self.top_grid_layout.setRowStretch(r, 1)
        for c in range(0, 2):
            self.top_grid_layout.setColumnStretch(c, 1)
        self.thr = blocks.throttle(gr.sizeof_char*1, (samp_rate/sps),True)
        self.src = blocks.vector_source_b(trama_f1, True, 1, [])
        self.ruido = analog.noise_source_c(analog.GR_GAUSSIAN, noise_amp, 1)
        self.rrc_tx = filter.interp_fir_filter_ccf(
            sps,
            firdes.root_raised_cosine(
                (sps**0.5),
                samp_rate,
                (samp_rate/sps),
                alpha,
                ntaps))
        self.rrc_rx = filter.fir_filter_ccf(
            sps,
            firdes.root_raised_cosine(
                (sps**0.5),
                samp_rate,
                (samp_rate/sps),
                alpha,
                ntaps))
        self.retardo = blocks.delay(gr.sizeof_char*1, span)
        self.promedio = blocks.moving_average_ff(12000, (1.0/12000), 4000, 1)
        self.parte_real = blocks.complex_to_real(1)
        self.mapeo = digital.chunks_to_symbols_bc([-1, 1], 1)
        self.decision = digital.binary_slicer_fb()
        self.constelacion = qtgui.const_sink_c(
            1024, #size
            "BPSK recibida (1 muestra por simbolo)", #name
            1, #number of inputs
            None # parent
        )
        self.constelacion.set_update_time(0.10)
        self.constelacion.set_y_axis((-2), 2)
        self.constelacion.set_x_axis((-2), 2)
        self.constelacion.set_trigger_mode(qtgui.TRIG_MODE_FREE, qtgui.TRIG_SLOPE_POS, 0.0, 0, "")
        self.constelacion.enable_autoscale(False)
        self.constelacion.enable_grid(True)
        self.constelacion.enable_axis_labels(True)

        self.constelacion.disable_legend()

        labels = ["BPSK recibida (1 muestra por simbolo)", '', '', '', '',
            '', '', '', '', '']
        widths = [1, 1, 1, 1, 1,
            1, 1, 1, 1, 1]
        colors = ["blue", "red", "green", "black", "cyan",
            "magenta", "yellow", "dark red", "dark green", "dark blue"]
        styles = [0, 0, 0, 0, 0,
            0, 0, 0, 0, 0]
        markers = [0, 0, 0, 0, 0,
            0, 0, 0, 0, 0]
        alphas = [0.6, 1.0, 1.0, 1.0, 1.0,
            1.0, 1.0, 1.0, 1.0, 1.0]

        for i in range(1):
            if len(labels[i]) == 0:
                self.constelacion.set_line_label(i, "Data {0}".format(i))
            else:
                self.constelacion.set_line_label(i, labels[i])
            self.constelacion.set_line_width(i, widths[i])
            self.constelacion.set_line_color(i, colors[i])
            self.constelacion.set_line_style(i, styles[i])
            self.constelacion.set_line_marker(i, markers[i])
            self.constelacion.set_line_alpha(i, alphas[i])

        self._constelacion_win = sip.wrapinstance(self.constelacion.qwidget(), Qt.QWidget)
        self.top_grid_layout.addWidget(self._constelacion_win, 0, 0, 1, 1)
        for r in range(0, 1):
            self.top_grid_layout.setRowStretch(r, 1)
        for c in range(0, 1):
            self.top_grid_layout.setColumnStretch(c, 1)
        self.comparar = blocks.xor_bb()
        self.canal = blocks.add_vcc(1)
        self.ber = qtgui.number_sink(
            gr.sizeof_float,
            0,
            qtgui.NUM_GRAPH_HORIZ,
            1,
            None # parent
        )
        self.ber.set_update_time(0.25)
        self.ber.set_title("BER medida (12 000 bits)")

        labels = ["BER", '', '', '', '',
            '', '', '', '', '']
        units = ["", '', '', '', '',
            '', '', '', '', '']
        colors = [("black", "black"), ("black", "black"), ("black", "black"), ("black", "black"), ("black", "black"),
            ("black", "black"), ("black", "black"), ("black", "black"), ("black", "black"), ("black", "black")]
        factor = [1, 1, 1, 1, 1,
            1, 1, 1, 1, 1]

        for i in range(1):
            self.ber.set_min(i, 0)
            self.ber.set_max(i, 0.2)
            self.ber.set_color(i, colors[i][0], colors[i][1])
            if len(labels[i]) == 0:
                self.ber.set_label(i, "Data {0}".format(i))
            else:
                self.ber.set_label(i, labels[i])
            self.ber.set_unit(i, units[i])
            self.ber.set_factor(i, factor[i])

        self.ber.enable_autoscale(False)
        self._ber_win = sip.wrapinstance(self.ber.qwidget(), Qt.QWidget)
        self.top_grid_layout.addWidget(self._ber_win, 0, 1, 1, 1)
        for r in range(0, 1):
            self.top_grid_layout.setRowStretch(r, 1)
        for c in range(1, 2):
            self.top_grid_layout.setColumnStretch(c, 1)
        self.a_float = blocks.char_to_float(1, 1)


        ##################################################
        # Connections
        ##################################################
        self.connect((self.a_float, 0), (self.promedio, 0))
        self.connect((self.canal, 0), (self.rrc_rx, 0))
        self.connect((self.comparar, 0), (self.a_float, 0))
        self.connect((self.decision, 0), (self.comparar, 0))
        self.connect((self.mapeo, 0), (self.rrc_tx, 0))
        self.connect((self.parte_real, 0), (self.decision, 0))
        self.connect((self.promedio, 0), (self.ber, 0))
        self.connect((self.retardo, 0), (self.comparar, 1))
        self.connect((self.rrc_rx, 0), (self.constelacion, 0))
        self.connect((self.rrc_rx, 0), (self.parte_real, 0))
        self.connect((self.rrc_tx, 0), (self.canal, 0))
        self.connect((self.ruido, 0), (self.canal, 1))
        self.connect((self.src, 0), (self.thr, 0))
        self.connect((self.thr, 0), (self.mapeo, 0))
        self.connect((self.thr, 0), (self.retardo, 0))


    def closeEvent(self, event):
        self.settings = Qt.QSettings("gnuradio/flowgraphs", "trama_semantica_bpsk")
        self.settings.setValue("geometry", self.saveGeometry())
        self.stop()
        self.wait()

        event.accept()

    def get_sps(self):
        return self.sps

    def set_sps(self, sps):
        self.sps = sps
        self.set_ntaps(self.span*self.sps + 1)
        self.rrc_rx.set_taps(firdes.root_raised_cosine((self.sps**0.5), self.samp_rate, (self.samp_rate/self.sps), self.alpha, self.ntaps))
        self.rrc_tx.set_taps(firdes.root_raised_cosine((self.sps**0.5), self.samp_rate, (self.samp_rate/self.sps), self.alpha, self.ntaps))
        self.thr.set_sample_rate((self.samp_rate/self.sps))

    def get_span(self):
        return self.span

    def set_span(self, span):
        self.span = span
        self.set_ntaps(self.span*self.sps + 1)
        self.retardo.set_dly(int(self.span))

    def get_trama_f1(self):
        return self.trama_f1

    def set_trama_f1(self, trama_f1):
        self.trama_f1 = trama_f1
        self.src.set_data(self.trama_f1, [])

    def get_samp_rate(self):
        return self.samp_rate

    def set_samp_rate(self, samp_rate):
        self.samp_rate = samp_rate
        self.rrc_rx.set_taps(firdes.root_raised_cosine((self.sps**0.5), self.samp_rate, (self.samp_rate/self.sps), self.alpha, self.ntaps))
        self.rrc_tx.set_taps(firdes.root_raised_cosine((self.sps**0.5), self.samp_rate, (self.samp_rate/self.sps), self.alpha, self.ntaps))
        self.thr.set_sample_rate((self.samp_rate/self.sps))

    def get_ntaps(self):
        return self.ntaps

    def set_ntaps(self, ntaps):
        self.ntaps = ntaps
        self.rrc_rx.set_taps(firdes.root_raised_cosine((self.sps**0.5), self.samp_rate, (self.samp_rate/self.sps), self.alpha, self.ntaps))
        self.rrc_tx.set_taps(firdes.root_raised_cosine((self.sps**0.5), self.samp_rate, (self.samp_rate/self.sps), self.alpha, self.ntaps))

    def get_noise_amp(self):
        return self.noise_amp

    def set_noise_amp(self, noise_amp):
        self.noise_amp = noise_amp
        self.ruido.set_amplitude(self.noise_amp)

    def get_alpha(self):
        return self.alpha

    def set_alpha(self, alpha):
        self.alpha = alpha
        self.rrc_rx.set_taps(firdes.root_raised_cosine((self.sps**0.5), self.samp_rate, (self.samp_rate/self.sps), self.alpha, self.ntaps))
        self.rrc_tx.set_taps(firdes.root_raised_cosine((self.sps**0.5), self.samp_rate, (self.samp_rate/self.sps), self.alpha, self.ntaps))




def main(top_block_cls=trama_semantica_bpsk, options=None):

    qapp = Qt.QApplication(sys.argv)

    tb = top_block_cls()

    tb.start()
    tb.flowgraph_started.set()

    tb.show()

    def sig_handler(sig=None, frame=None):
        tb.stop()
        tb.wait()

        Qt.QApplication.quit()

    signal.signal(signal.SIGINT, sig_handler)
    signal.signal(signal.SIGTERM, sig_handler)

    timer = Qt.QTimer()
    timer.start(500)
    timer.timeout.connect(lambda: None)

    qapp.exec_()

if __name__ == '__main__':
    main()
