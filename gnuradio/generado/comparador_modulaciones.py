#!/usr/bin/env python3
# -*- coding: utf-8 -*-

#
# SPDX-License-Identifier: GPL-3.0
#
# GNU Radio Python Flow Graph
# Title: BPSK, QPSK y 8-PSK con el mismo ruido
# Author: Tomas Rocha Castano
# Description: Figura 6 del informe: tres constelaciones con el mismo Es/N0
# GNU Radio version: 3.10.12.0

from PyQt5 import Qt
from gnuradio import qtgui
from PyQt5 import QtCore
from gnuradio import analog
from gnuradio import blocks
import numpy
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



class comparador_modulaciones(gr.top_block, Qt.QWidget):

    def __init__(self):
        gr.top_block.__init__(self, "BPSK, QPSK y 8-PSK con el mismo ruido", catch_exceptions=True)
        Qt.QWidget.__init__(self)
        self.setWindowTitle("BPSK, QPSK y 8-PSK con el mismo ruido")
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

        self.settings = Qt.QSettings("gnuradio/flowgraphs", "comparador_modulaciones")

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
        self.samp_rate = samp_rate = 32000
        self.ntaps = ntaps = span*sps + 1
        self.noise_amp = noise_amp = 0.447
        self.alpha = alpha = 0.35

        ##################################################
        # Blocks
        ##################################################

        self._noise_amp_range = qtgui.Range(0.1, 1.0, 0.01, 0.447, 200)
        self._noise_amp_win = qtgui.RangeWidget(self._noise_amp_range, self.set_noise_amp, "Amplitud del ruido, igual para las tres (0,447 = Es/N0 7 dB)", "counter_slider", float, QtCore.Qt.Horizontal)
        self.top_grid_layout.addWidget(self._noise_amp_win, 1, 0, 1, 3)
        for r in range(1, 2):
            self.top_grid_layout.setRowStretch(r, 1)
        for c in range(0, 3):
            self.top_grid_layout.setColumnStretch(c, 1)
        self.thr_qpsk = blocks.throttle(gr.sizeof_char*1, (samp_rate/sps),True)
        self.thr_bpsk = blocks.throttle(gr.sizeof_char*1, (samp_rate/sps),True)
        self.thr_8psk = blocks.throttle(gr.sizeof_char*1, (samp_rate/sps),True)
        self.src_qpsk = blocks.vector_source_b(list(map(int, numpy.random.randint(0, 4, 10000))), True)
        self.src_bpsk = blocks.vector_source_b(list(map(int, numpy.random.randint(0, 2, 10000))), True)
        self.src_8psk = blocks.vector_source_b(list(map(int, numpy.random.randint(0, 8, 10000))), True)
        self.ruido_qpsk = analog.noise_source_c(analog.GR_GAUSSIAN, noise_amp, 2)
        self.ruido_bpsk = analog.noise_source_c(analog.GR_GAUSSIAN, noise_amp, 1)
        self.ruido_8psk = analog.noise_source_c(analog.GR_GAUSSIAN, noise_amp, 3)
        self.rrc_tx_qpsk = filter.interp_fir_filter_ccf(
            sps,
            firdes.root_raised_cosine(
                (sps**0.5),
                samp_rate,
                (samp_rate/sps),
                alpha,
                ntaps))
        self.rrc_tx_bpsk = filter.interp_fir_filter_ccf(
            sps,
            firdes.root_raised_cosine(
                (sps**0.5),
                samp_rate,
                (samp_rate/sps),
                alpha,
                ntaps))
        self.rrc_tx_8psk = filter.interp_fir_filter_ccf(
            sps,
            firdes.root_raised_cosine(
                (sps**0.5),
                samp_rate,
                (samp_rate/sps),
                alpha,
                ntaps))
        self.rrc_rx_qpsk = filter.fir_filter_ccf(
            sps,
            firdes.root_raised_cosine(
                (sps**0.5),
                samp_rate,
                (samp_rate/sps),
                alpha,
                ntaps))
        self.rrc_rx_bpsk = filter.fir_filter_ccf(
            sps,
            firdes.root_raised_cosine(
                (sps**0.5),
                samp_rate,
                (samp_rate/sps),
                alpha,
                ntaps))
        self.rrc_rx_8psk = filter.fir_filter_ccf(
            sps,
            firdes.root_raised_cosine(
                (sps**0.5),
                samp_rate,
                (samp_rate/sps),
                alpha,
                ntaps))
        self.map_qpsk = digital.chunks_to_symbols_bc([(0.7071067811865476+0.7071067811865475j), (-0.7071067811865475+0.7071067811865476j), (0.7071067811865474-0.7071067811865477j), (-0.7071067811865477-0.7071067811865475j)], 1)
        self.map_bpsk = digital.chunks_to_symbols_bc([(-1+0j), (1+0j)], 1)
        self.map_8psk = digital.chunks_to_symbols_bc([(1+0j), (0.7071067811865476+0.7071067811865475j), (-0.7071067811865475+0.7071067811865476j), (6.123233995736766e-17+1j), (0.7071067811865474-0.7071067811865477j), (-1.83697019872103e-16-1j), (-1+1.224646799147353e-16j), (-0.7071067811865477-0.7071067811865475j)], 1)
        self.const_qpsk = qtgui.const_sink_c(
            1024, #size
            "QPSK (4 simbolos)", #name
            1, #number of inputs
            None # parent
        )
        self.const_qpsk.set_update_time(0.10)
        self.const_qpsk.set_y_axis((-2), 2)
        self.const_qpsk.set_x_axis((-2), 2)
        self.const_qpsk.set_trigger_mode(qtgui.TRIG_MODE_FREE, qtgui.TRIG_SLOPE_POS, 0.0, 0, "")
        self.const_qpsk.enable_autoscale(False)
        self.const_qpsk.enable_grid(True)
        self.const_qpsk.enable_axis_labels(True)

        self.const_qpsk.disable_legend()

        labels = ["QPSK (4 simbolos)", '', '', '', '',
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
                self.const_qpsk.set_line_label(i, "Data {0}".format(i))
            else:
                self.const_qpsk.set_line_label(i, labels[i])
            self.const_qpsk.set_line_width(i, widths[i])
            self.const_qpsk.set_line_color(i, colors[i])
            self.const_qpsk.set_line_style(i, styles[i])
            self.const_qpsk.set_line_marker(i, markers[i])
            self.const_qpsk.set_line_alpha(i, alphas[i])

        self._const_qpsk_win = sip.wrapinstance(self.const_qpsk.qwidget(), Qt.QWidget)
        self.top_grid_layout.addWidget(self._const_qpsk_win, 0, 1, 1, 1)
        for r in range(0, 1):
            self.top_grid_layout.setRowStretch(r, 1)
        for c in range(1, 2):
            self.top_grid_layout.setColumnStretch(c, 1)
        self.const_bpsk = qtgui.const_sink_c(
            1024, #size
            "BPSK (2 simbolos)", #name
            1, #number of inputs
            None # parent
        )
        self.const_bpsk.set_update_time(0.10)
        self.const_bpsk.set_y_axis((-2), 2)
        self.const_bpsk.set_x_axis((-2), 2)
        self.const_bpsk.set_trigger_mode(qtgui.TRIG_MODE_FREE, qtgui.TRIG_SLOPE_POS, 0.0, 0, "")
        self.const_bpsk.enable_autoscale(False)
        self.const_bpsk.enable_grid(True)
        self.const_bpsk.enable_axis_labels(True)

        self.const_bpsk.disable_legend()

        labels = ["BPSK (2 simbolos)", '', '', '', '',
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
                self.const_bpsk.set_line_label(i, "Data {0}".format(i))
            else:
                self.const_bpsk.set_line_label(i, labels[i])
            self.const_bpsk.set_line_width(i, widths[i])
            self.const_bpsk.set_line_color(i, colors[i])
            self.const_bpsk.set_line_style(i, styles[i])
            self.const_bpsk.set_line_marker(i, markers[i])
            self.const_bpsk.set_line_alpha(i, alphas[i])

        self._const_bpsk_win = sip.wrapinstance(self.const_bpsk.qwidget(), Qt.QWidget)
        self.top_grid_layout.addWidget(self._const_bpsk_win, 0, 0, 1, 1)
        for r in range(0, 1):
            self.top_grid_layout.setRowStretch(r, 1)
        for c in range(0, 1):
            self.top_grid_layout.setColumnStretch(c, 1)
        self.const_8psk = qtgui.const_sink_c(
            1024, #size
            "8-PSK (8 simbolos)", #name
            1, #number of inputs
            None # parent
        )
        self.const_8psk.set_update_time(0.10)
        self.const_8psk.set_y_axis((-2), 2)
        self.const_8psk.set_x_axis((-2), 2)
        self.const_8psk.set_trigger_mode(qtgui.TRIG_MODE_FREE, qtgui.TRIG_SLOPE_POS, 0.0, 0, "")
        self.const_8psk.enable_autoscale(False)
        self.const_8psk.enable_grid(True)
        self.const_8psk.enable_axis_labels(True)

        self.const_8psk.disable_legend()

        labels = ["8-PSK (8 simbolos)", '', '', '', '',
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
                self.const_8psk.set_line_label(i, "Data {0}".format(i))
            else:
                self.const_8psk.set_line_label(i, labels[i])
            self.const_8psk.set_line_width(i, widths[i])
            self.const_8psk.set_line_color(i, colors[i])
            self.const_8psk.set_line_style(i, styles[i])
            self.const_8psk.set_line_marker(i, markers[i])
            self.const_8psk.set_line_alpha(i, alphas[i])

        self._const_8psk_win = sip.wrapinstance(self.const_8psk.qwidget(), Qt.QWidget)
        self.top_grid_layout.addWidget(self._const_8psk_win, 0, 2, 1, 1)
        for r in range(0, 1):
            self.top_grid_layout.setRowStretch(r, 1)
        for c in range(2, 3):
            self.top_grid_layout.setColumnStretch(c, 1)
        self.canal_qpsk = blocks.add_vcc(1)
        self.canal_bpsk = blocks.add_vcc(1)
        self.canal_8psk = blocks.add_vcc(1)


        ##################################################
        # Connections
        ##################################################
        self.connect((self.canal_8psk, 0), (self.rrc_rx_8psk, 0))
        self.connect((self.canal_bpsk, 0), (self.rrc_rx_bpsk, 0))
        self.connect((self.canal_qpsk, 0), (self.rrc_rx_qpsk, 0))
        self.connect((self.map_8psk, 0), (self.rrc_tx_8psk, 0))
        self.connect((self.map_bpsk, 0), (self.rrc_tx_bpsk, 0))
        self.connect((self.map_qpsk, 0), (self.rrc_tx_qpsk, 0))
        self.connect((self.rrc_rx_8psk, 0), (self.const_8psk, 0))
        self.connect((self.rrc_rx_bpsk, 0), (self.const_bpsk, 0))
        self.connect((self.rrc_rx_qpsk, 0), (self.const_qpsk, 0))
        self.connect((self.rrc_tx_8psk, 0), (self.canal_8psk, 0))
        self.connect((self.rrc_tx_bpsk, 0), (self.canal_bpsk, 0))
        self.connect((self.rrc_tx_qpsk, 0), (self.canal_qpsk, 0))
        self.connect((self.ruido_8psk, 0), (self.canal_8psk, 1))
        self.connect((self.ruido_bpsk, 0), (self.canal_bpsk, 1))
        self.connect((self.ruido_qpsk, 0), (self.canal_qpsk, 1))
        self.connect((self.src_8psk, 0), (self.thr_8psk, 0))
        self.connect((self.src_bpsk, 0), (self.thr_bpsk, 0))
        self.connect((self.src_qpsk, 0), (self.thr_qpsk, 0))
        self.connect((self.thr_8psk, 0), (self.map_8psk, 0))
        self.connect((self.thr_bpsk, 0), (self.map_bpsk, 0))
        self.connect((self.thr_qpsk, 0), (self.map_qpsk, 0))


    def closeEvent(self, event):
        self.settings = Qt.QSettings("gnuradio/flowgraphs", "comparador_modulaciones")
        self.settings.setValue("geometry", self.saveGeometry())
        self.stop()
        self.wait()

        event.accept()

    def get_sps(self):
        return self.sps

    def set_sps(self, sps):
        self.sps = sps
        self.set_ntaps(self.span*self.sps + 1)
        self.rrc_rx_8psk.set_taps(firdes.root_raised_cosine((self.sps**0.5), self.samp_rate, (self.samp_rate/self.sps), self.alpha, self.ntaps))
        self.rrc_rx_bpsk.set_taps(firdes.root_raised_cosine((self.sps**0.5), self.samp_rate, (self.samp_rate/self.sps), self.alpha, self.ntaps))
        self.rrc_rx_qpsk.set_taps(firdes.root_raised_cosine((self.sps**0.5), self.samp_rate, (self.samp_rate/self.sps), self.alpha, self.ntaps))
        self.rrc_tx_8psk.set_taps(firdes.root_raised_cosine((self.sps**0.5), self.samp_rate, (self.samp_rate/self.sps), self.alpha, self.ntaps))
        self.rrc_tx_bpsk.set_taps(firdes.root_raised_cosine((self.sps**0.5), self.samp_rate, (self.samp_rate/self.sps), self.alpha, self.ntaps))
        self.rrc_tx_qpsk.set_taps(firdes.root_raised_cosine((self.sps**0.5), self.samp_rate, (self.samp_rate/self.sps), self.alpha, self.ntaps))
        self.thr_8psk.set_sample_rate((self.samp_rate/self.sps))
        self.thr_bpsk.set_sample_rate((self.samp_rate/self.sps))
        self.thr_qpsk.set_sample_rate((self.samp_rate/self.sps))

    def get_span(self):
        return self.span

    def set_span(self, span):
        self.span = span
        self.set_ntaps(self.span*self.sps + 1)

    def get_samp_rate(self):
        return self.samp_rate

    def set_samp_rate(self, samp_rate):
        self.samp_rate = samp_rate
        self.rrc_rx_8psk.set_taps(firdes.root_raised_cosine((self.sps**0.5), self.samp_rate, (self.samp_rate/self.sps), self.alpha, self.ntaps))
        self.rrc_rx_bpsk.set_taps(firdes.root_raised_cosine((self.sps**0.5), self.samp_rate, (self.samp_rate/self.sps), self.alpha, self.ntaps))
        self.rrc_rx_qpsk.set_taps(firdes.root_raised_cosine((self.sps**0.5), self.samp_rate, (self.samp_rate/self.sps), self.alpha, self.ntaps))
        self.rrc_tx_8psk.set_taps(firdes.root_raised_cosine((self.sps**0.5), self.samp_rate, (self.samp_rate/self.sps), self.alpha, self.ntaps))
        self.rrc_tx_bpsk.set_taps(firdes.root_raised_cosine((self.sps**0.5), self.samp_rate, (self.samp_rate/self.sps), self.alpha, self.ntaps))
        self.rrc_tx_qpsk.set_taps(firdes.root_raised_cosine((self.sps**0.5), self.samp_rate, (self.samp_rate/self.sps), self.alpha, self.ntaps))
        self.thr_8psk.set_sample_rate((self.samp_rate/self.sps))
        self.thr_bpsk.set_sample_rate((self.samp_rate/self.sps))
        self.thr_qpsk.set_sample_rate((self.samp_rate/self.sps))

    def get_ntaps(self):
        return self.ntaps

    def set_ntaps(self, ntaps):
        self.ntaps = ntaps
        self.rrc_rx_8psk.set_taps(firdes.root_raised_cosine((self.sps**0.5), self.samp_rate, (self.samp_rate/self.sps), self.alpha, self.ntaps))
        self.rrc_rx_bpsk.set_taps(firdes.root_raised_cosine((self.sps**0.5), self.samp_rate, (self.samp_rate/self.sps), self.alpha, self.ntaps))
        self.rrc_rx_qpsk.set_taps(firdes.root_raised_cosine((self.sps**0.5), self.samp_rate, (self.samp_rate/self.sps), self.alpha, self.ntaps))
        self.rrc_tx_8psk.set_taps(firdes.root_raised_cosine((self.sps**0.5), self.samp_rate, (self.samp_rate/self.sps), self.alpha, self.ntaps))
        self.rrc_tx_bpsk.set_taps(firdes.root_raised_cosine((self.sps**0.5), self.samp_rate, (self.samp_rate/self.sps), self.alpha, self.ntaps))
        self.rrc_tx_qpsk.set_taps(firdes.root_raised_cosine((self.sps**0.5), self.samp_rate, (self.samp_rate/self.sps), self.alpha, self.ntaps))

    def get_noise_amp(self):
        return self.noise_amp

    def set_noise_amp(self, noise_amp):
        self.noise_amp = noise_amp
        self.ruido_8psk.set_amplitude(self.noise_amp)
        self.ruido_bpsk.set_amplitude(self.noise_amp)
        self.ruido_qpsk.set_amplitude(self.noise_amp)

    def get_alpha(self):
        return self.alpha

    def set_alpha(self, alpha):
        self.alpha = alpha
        self.rrc_rx_8psk.set_taps(firdes.root_raised_cosine((self.sps**0.5), self.samp_rate, (self.samp_rate/self.sps), self.alpha, self.ntaps))
        self.rrc_rx_bpsk.set_taps(firdes.root_raised_cosine((self.sps**0.5), self.samp_rate, (self.samp_rate/self.sps), self.alpha, self.ntaps))
        self.rrc_rx_qpsk.set_taps(firdes.root_raised_cosine((self.sps**0.5), self.samp_rate, (self.samp_rate/self.sps), self.alpha, self.ntaps))
        self.rrc_tx_8psk.set_taps(firdes.root_raised_cosine((self.sps**0.5), self.samp_rate, (self.samp_rate/self.sps), self.alpha, self.ntaps))
        self.rrc_tx_bpsk.set_taps(firdes.root_raised_cosine((self.sps**0.5), self.samp_rate, (self.samp_rate/self.sps), self.alpha, self.ntaps))
        self.rrc_tx_qpsk.set_taps(firdes.root_raised_cosine((self.sps**0.5), self.samp_rate, (self.samp_rate/self.sps), self.alpha, self.ntaps))




def main(top_block_cls=comparador_modulaciones, options=None):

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
