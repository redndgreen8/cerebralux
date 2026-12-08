#!/usr/bin/env python3
"""CerebraLux v1.0 Recovered Host Control GUI (Python 3).

Faithfully recovers the published Figure 3 interface from Dagnew et al.,
Neurophotonics 4(4), 045001 (2017):
  - Activate LED & STOP controls (sending complete 3-integer v1.0 frames)
  - ON time (ms), OFF time (ms), and Intensity (%) slider
  - Auto-calculated Period (ms) and Frequency (Hz) readouts
  - Dynamic PWM waveform preview canvas (no missing external PNG dependency)
  - Cross-platform serial port selector with Arduino auto-detection + --mock mode

Usage:
  python3 gui.py            # Auto-detect Arduino Uno or allow manual connect
  python3 gui.py --mock     # Run with built-in simulated Arduino (no hardware)
"""

from __future__ import annotations

import argparse
import sys
import tkinter as tk
from tkinter import ttk
from typing import Optional

from protocol import (
    BAUD_RATE,
    PYSERIAL_AVAILABLE,
    MockSerialPort,
    compute_pulse_metrics,
    encode_v1_activate,
    encode_v1_stop,
    list_serial_ports,
    validate_and_parse,
)

if PYSERIAL_AVAILABLE:
    import serial


class CerebraLuxV1App:
    def __init__(self, root: tk.Tk, use_mock: bool = False) -> None:
        self.root = root
        self.root.title("Optogenetics LED Control — CerebraLux v1.0")
        self.root.resizable(False, False)

        self.use_mock = use_mock
        self.port_handle: Optional[object] = None

        self.port_var = tk.StringVar()
        self.on_var = tk.StringVar(value="10")
        self.off_var = tk.StringVar(value="90")
        self.intensity_var = tk.IntVar(value=100)
        self.period_var = tk.StringVar(value="100")
        self.freq_var = tk.StringVar(value="10.0")
        self.status_var = tk.StringVar(value="Ready.")

        self._build_ui()
        self._refresh_ports()
        if self.use_mock:
            self._connect_mock()
        else:
            self._try_auto_connect()

        self._update_preview()
        self.root.bind("<Return>", lambda _evt: self.activate_led())
        self.root.after(150, self._poll_serial)

    def _build_ui(self) -> None:
        outer = ttk.Frame(self.root, padding=12)
        outer.grid(row=0, column=0, sticky="nsew")

        # Connection bar
        conn = ttk.LabelFrame(outer, text="Transmitter Connection", padding=6)
        conn.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 10))

        self.port_combo = ttk.Combobox(conn, textvariable=self.port_var, width=28, state="readonly")
        self.port_combo.grid(row=0, column=0, padx=(0, 6))
        ttk.Button(conn, text="Refresh", command=self._refresh_ports).grid(row=0, column=1, padx=2)
        self.conn_btn = ttk.Button(conn, text="Connect", command=self._toggle_connect)
        self.conn_btn.grid(row=0, column=2, padx=2)
        ttk.Button(conn, text="Mock Mode", command=self._connect_mock).grid(row=0, column=3, padx=(6, 0))

        # Left column: Controls (matching Fig. 3)
        ctrl = ttk.Frame(outer)
        ctrl.grid(row=1, column=0, sticky="nw", padx=(0, 14))

        ttk.Button(ctrl, text="Activate LED", command=self.activate_led, width=18).grid(
            row=0, column=0, columnspan=2, pady=(0, 4)
        )
        ttk.Button(ctrl, text="STOP", command=self.stop_led, width=18).grid(
            row=1, column=0, columnspan=2, pady=(0, 10)
        )

        ttk.Label(ctrl, text="ON time (ms):").grid(row=2, column=0, sticky="e", padx=(0, 8), pady=3)
        on_entry = ttk.Entry(ctrl, textvariable=self.on_var, width=10)
        on_entry.grid(row=2, column=1, sticky="w", pady=3)
        on_entry.bind("<KeyRelease>", lambda _e: self._update_preview())

        ttk.Label(ctrl, text="OFF time (ms):").grid(row=3, column=0, sticky="e", padx=(0, 8), pady=3)
        off_entry = ttk.Entry(ctrl, textvariable=self.off_var, width=10)
        off_entry.grid(row=3, column=1, sticky="w", pady=3)
        off_entry.bind("<KeyRelease>", lambda _e: self._update_preview())

        ttk.Label(ctrl, text="Period (ms):").grid(row=4, column=0, sticky="e", padx=(0, 8), pady=3)
        ttk.Label(ctrl, textvariable=self.period_var, width=10, anchor="w").grid(
            row=4, column=1, sticky="w", pady=3
        )

        ttk.Label(ctrl, text="Frequency (Hz):").grid(row=5, column=0, sticky="e", padx=(0, 8), pady=3)
        ttk.Label(ctrl, textvariable=self.freq_var, width=10, anchor="w").grid(
            row=5, column=1, sticky="w", pady=3
        )

        ttk.Label(ctrl, text="Intensity (%):").grid(row=6, column=0, sticky="e", padx=(0, 8), pady=(8, 3))
        int_frame = ttk.Frame(ctrl)
        int_frame.grid(row=6, column=1, sticky="w", pady=(8, 3))
        self.int_scale = tk.Scale(
            int_frame,
            from_=0,
            to=100,
            orient="horizontal",
            variable=self.intensity_var,
            length=120,
            command=lambda _v: self._update_preview(),
        )
        self.int_scale.pack(side="left")

        # Right column: Live PWM Waveform Canvas (replaces missing pwm-waveform.png)
        wave_frame = ttk.LabelFrame(outer, text="PWM Waveform Preview", padding=6)
        wave_frame.grid(row=1, column=1, sticky="nsew")
        self.canvas = tk.Canvas(wave_frame, width=300, height=195, bg="white", highlightthickness=0)
        self.canvas.pack()

        # Bottom status & serial log
        status_frame = ttk.LabelFrame(outer, text="Status / Arduino Echo", padding=6)
        status_frame.grid(row=2, column=0, columnspan=2, sticky="ew", pady=(10, 0))
        ttk.Label(status_frame, textvariable=self.status_var, anchor="w").pack(fill="x")

    def _refresh_ports(self) -> None:
        ports = list_serial_ports()
        labels = [f"{dev} — {desc}" if desc else dev for dev, desc, _ in ports]
        self.port_combo["values"] = labels
        if labels:
            self.port_combo.current(0)
        else:
            self.port_var.set("No serial ports found" if PYSERIAL_AVAILABLE else "pyserial not installed")

    def _try_auto_connect(self) -> None:
        ports = list_serial_ports()
        for dev, _desc, is_arduino in ports:
            if is_arduino:
                self._open_serial(dev)
                return

    def _open_serial(self, device: str) -> None:
        if not PYSERIAL_AVAILABLE:
            self.status_var.set("pyserial not installed — click 'Mock Mode' or pip install pyserial.")
            return
        try:
            self._close_port()
            self.port_handle = serial.Serial(device, BAUD_RATE, timeout=0, write_timeout=0.5)
            self.conn_btn.configure(text="Disconnect")
            self.status_var.set(f"Connected to {device} @ {BAUD_RATE} baud.")
        except Exception as exc:
            self.port_handle = None
            self.status_var.set(f"Connection failed ({device}): {exc}")

    def _connect_mock(self) -> None:
        self._close_port()
        self.port_handle = MockSerialPort()
        self.port_var.set("MOCK (Simulated Arduino Uno)")
        self.conn_btn.configure(text="Disconnect")
        self.status_var.set("Connected to MOCK transmitter (no hardware required).")

    def _close_port(self) -> None:
        if self.port_handle is not None:
            try:
                self.port_handle.close()
            except Exception:
                pass
            self.port_handle = None
        self.conn_btn.configure(text="Connect")

    def _toggle_connect(self) -> None:
        if self.port_handle is not None:
            self._close_port()
            self.status_var.set("Disconnected.")
            return
        selected = self.port_var.get()
        device = selected.split(" — ")[0].strip()
        if not device or device.startswith("No serial") or device.startswith("pyserial"):
            self.status_var.set("Select a valid serial port or click 'Mock Mode'.")
            return
        self._open_serial(device)

    def _update_preview(self) -> None:
        try:
            on_ms, off_ms, intensity = validate_and_parse(
                self.on_var.get(), self.off_var.get(), self.intensity_var.get()
            )
            metrics = compute_pulse_metrics(on_ms, off_ms)
            self.period_var.set(str(metrics.period_ms) if metrics.period_ms > 0 else "n/a")
            self.freq_var.set(
                f"{metrics.frequency_hz:.2f}" if metrics.frequency_hz is not None else "n/a"
            )
            self._draw_waveform(on_ms, off_ms, intensity)
        except ValueError:
            self.period_var.set("n/a")
            self.freq_var.set("n/a")
            self._draw_waveform(0, 0, 0)

    def _draw_waveform(self, on_ms: int, off_ms: int, intensity: int) -> None:
        c = self.canvas
        c.delete("all")
        w, h = 300, 195
        y_base = 152
        y_max_high = 52
        amp = (y_base - y_max_high) * (max(0, min(100, intensity)) / 100.0)
        y_high = y_base - amp

        # Baseline axis
        c.create_line(15, y_base, w - 15, y_base, fill="#999999", width=1)

        period = on_ms + off_ms
        if period <= 0 or on_ms == 0 or intensity == 0:
            c.create_line(20, y_base, w - 20, y_base, fill="#1f77b4", width=2.5)
            c.create_text(w // 2, 95, text="LED OFF", fill="#666666", font=("Helvetica", 11, "bold"))
            return

        if off_ms == 0:
            c.create_line(20, y_high, w - 20, y_high, fill="#1f77b4", width=2.5)
            c.create_text(
                w // 2, 24, text=f"Continuous ON — {intensity}% Intensity", fill="#222222", font=("Helvetica", 10)
            )
            return

        # Draw 2 full periods scaled nicely
        x0 = 30.0
        cycle_w = 115.0
        on_w = max(6.0, min(cycle_w - 6.0, cycle_w * (on_ms / float(period))))
        off_w = cycle_w - on_w

        pts = [18.0, y_base, x0, y_base]
        x = x0
        for _ in range(2):
            pts.extend([x, y_high, x + on_w, y_high, x + on_w, y_base, x + cycle_w, y_base])
            x += cycle_w
        pts.extend([w - 15.0, y_base])
        c.create_line(*pts, fill="#1f77b4", width=2.5)

        # Period annotation
        c.create_line(x0, 26, x0, y_high - 4, fill="#888888", dash=(2, 2))
        c.create_line(x0 + cycle_w, 26, x0 + cycle_w, y_high - 4, fill="#888888", dash=(2, 2))
        c.create_line(x0, 32, x0 + cycle_w, 32, arrow="both", fill="#333333")
        c.create_text(
            x0 + cycle_w / 2,
            18,
            text=f"Period = {period} ms ({1000.0/period:.1f} Hz)",
            fill="#222222",
            font=("Helvetica", 9),
        )

        # On/Off time annotations
        c.create_line(x0, y_base + 14, x0 + on_w, y_base + 14, arrow="both", fill="#333333")
        c.create_text(x0 + on_w / 2, y_base + 28, text=f"On: {on_ms} ms", fill="#222222", font=("Helvetica", 8))

        c.create_line(x0 + on_w, y_base + 14, x0 + cycle_w, y_base + 14, arrow="both", fill="#333333")
        c.create_text(
            x0 + on_w + off_w / 2, y_base + 28, text=f"Off: {off_ms} ms", fill="#222222", font=("Helvetica", 8)
        )

    def activate_led(self) -> None:
        try:
            on_ms, off_ms, intensity = validate_and_parse(
                self.on_var.get(), self.off_var.get(), self.intensity_var.get()
            )
        except ValueError as exc:
            self.status_var.set(f"Invalid entry: {exc}")
            return

        self._update_preview()
        payload = encode_v1_activate(on_ms, off_ms, intensity)
        self._send_payload(payload, f"Sent ON={on_ms} ms, OFF={off_ms} ms, Intensity={intensity}%")

    def stop_led(self) -> None:
        payload = encode_v1_stop()
        self._send_payload(payload, "Sent STOP (LED OFF).")

    def _send_payload(self, payload: bytes, desc: str) -> None:
        if self.port_handle is None:
            self.status_var.set(f"Not connected. ({desc}; wire={payload.decode('ascii').strip()})")
            return
        try:
            self.port_handle.write(payload)
            self.status_var.set(f"{desc}  [wire: {payload.decode('ascii').strip()}]")
        except Exception as exc:
            self.status_var.set(f"Serial write error: {exc}")

    def _poll_serial(self) -> None:
        if self.port_handle is not None:
            try:
                raw = self.port_handle.read(128)
                if raw:
                    msg = raw.decode("ascii", errors="replace").strip().replace("\r\n", " | ")
                    if msg:
                        self.status_var.set(f"Arduino: {msg}")
            except Exception:
                pass
        self.root.after(150, self._poll_serial)


def main() -> int:
    parser = argparse.ArgumentParser(description="CerebraLux v1.0 LED Control GUI")
    parser.add_argument("--mock", action="store_true", help="Start connected to mock serial port")
    args = parser.parse_args()

    root = tk.Tk()
    CerebraLuxV1App(root, use_mock=args.mock)
    root.mainloop()
    return 0


if __name__ == "__main__":
    sys.exit(main())
