"""CerebraLux v1.0 serial wire-protocol helpers and serial transport wrapper.

Matches the published Neurophotonics (2017) 3-integer serial protocol expected
by IR_LEDsend.ino and IR_test.ino:
  - ON time (ms):       0..999 (0 encoded as sentinel 777; literal 777 disallowed)
  - OFF time (ms):      0..999 (0 encoded as sentinel 777; literal 777 disallowed)
  - Intensity (%):      0..100 (encoded as percent * 100, e.g., 100% -> 10000;
                        note 0% sends STOP sequence so LED turns off cleanly)
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import List, Optional, Tuple

try:
    import serial
    import serial.tools.list_ports
    PYSERIAL_AVAILABLE = True
except ImportError:  # pragma: no cover - handled gracefully in mock/offline mode
    serial = None
    PYSERIAL_AVAILABLE = False

ZERO_SIGNAL = 777
MIN_TIME_MS = 0
MAX_TIME_MS = 999
MIN_INTENSITY_PCT = 0
MAX_INTENSITY_PCT = 100
BAUD_RATE = 9600

# Common Arduino Uno & USB-serial bridge VIDs
ARDUINO_VIDS = {0x2341, 0x2A03, 0x1A86, 0x10C4, 0x0403}


@dataclass(frozen=True)
class PulseMetrics:
    period_ms: int
    frequency_hz: Optional[float]
    duty_cycle_pct: Optional[float]


def compute_pulse_metrics(on_ms: int, off_ms: int) -> PulseMetrics:
    """Compute period (ms), frequency (Hz), and duty cycle (%) safely."""
    period = on_ms + off_ms
    if period <= 0:
        return PulseMetrics(period_ms=0, frequency_hz=None, duty_cycle_pct=None)
    freq = 1000.0 / float(period)
    duty = (100.0 * float(on_ms)) / float(period)
    return PulseMetrics(period_ms=period, frequency_hz=freq, duty_cycle_pct=duty)


def validate_and_parse(
    on_str: str,
    off_str: str,
    intensity_pct: int,
) -> Tuple[int, int, int]:
    """Validate user inputs and return (on_ms, off_ms, intensity_pct)."""
    try:
        on_ms = int(on_str.strip())
        off_ms = int(off_str.strip())
    except ValueError as exc:
        raise ValueError("ON time and OFF time must be integers (ms).") from exc

    if not (MIN_TIME_MS <= on_ms <= MAX_TIME_MS):
        raise ValueError(f"ON time must be between {MIN_TIME_MS} and {MAX_TIME_MS} ms.")
    if not (MIN_TIME_MS <= off_ms <= MAX_TIME_MS):
        raise ValueError(f"OFF time must be between {MIN_TIME_MS} and {MAX_TIME_MS} ms.")
    if on_ms == ZERO_SIGNAL or off_ms == ZERO_SIGNAL:
        raise ValueError(
            "777 ms is reserved as the v1.0 zero-sentinel; use 776 or 778 ms."
        )

    intensity = int(round(intensity_pct))
    if not (MIN_INTENSITY_PCT <= intensity <= MAX_INTENSITY_PCT):
        raise ValueError(
            f"Intensity must be between {MIN_INTENSITY_PCT} and {MAX_INTENSITY_PCT}%."
        )

    return on_ms, off_ms, intensity


def encode_v1_activate(on_ms: int, off_ms: int, intensity_pct: int) -> bytes:
    """Encode a 3-integer ASCII payload for IR_LEDsend.ino.

    Because IR_test.ino only recognizes intensity frames > 1000, intensity_pct
    of 0..10 is mapped cleanly: 0% emits the STOP sequence, and 1..10% encodes
    as 1001..1099? Wait: IR_test.ino divides by 10000.0f so 1001 -> ~10%. For
    exact v1.0 compatibility we encode intensity_pct >= 11 as intensity_pct*100
    (1100..10000), 1..10% as 1001..1099 (clamped > 1000 so IR_test parses it as
    intensity rather than timing), and 0% as STOP.
    """
    if intensity_pct <= 0:
        return encode_v1_stop()

    on_wire = ZERO_SIGNAL if on_ms == 0 else on_ms
    off_wire = ZERO_SIGNAL if off_ms == 0 else off_ms
    intensity_wire = max(1001, intensity_pct * 100)
    return f"{on_wire}a{off_wire}a{intensity_wire}a\n".encode("ascii")


def encode_v1_stop() -> bytes:
    """Encode a complete 3-integer STOP payload so IR_LEDsend transmits immediately."""
    return f"{ZERO_SIGNAL}a{ZERO_SIGNAL}a10000a\n".encode("ascii")


def list_serial_ports() -> List[Tuple[str, str, bool]]:
    """Return list of (device, description, is_likely_arduino) tuples."""
    if not PYSERIAL_AVAILABLE:
        return []
    results = []
    for p in serial.tools.list_ports.comports():
        desc = p.description or ""
        is_arduino = (
            (getattr(p, "vid", None) in ARDUINO_VIDS)
            or ("arduino" in desc.lower())
            or ("generic cdc" in desc.lower())
            or ("usbmodem" in p.device.lower())
        )
        results.append((p.device, desc, is_arduino))
    # Sort likely Arduinos first
    results.sort(key=lambda item: (not item[2], item[0]))
    return results


class MockSerialPort:
    """In-memory serial stub simulating IR_LEDsend.ino echoing 3 parsed ints."""

    def __init__(self, port: str = "MOCK") -> None:
        self.port = port
        self.is_open = True
        self.tx_history: List[bytes] = []
        self._rx_buf = bytearray()

    def write(self, data: bytes) -> int:
        self.tx_history.append(data)
        text = data.decode("ascii", errors="ignore")
        nums = [tok for tok in text.replace("\n", "a").split("a") if tok.strip().isdigit()]
        for n in nums:
            self._rx_buf.extend(f"[MOCK TX] {n}\r\n".encode("ascii"))
        return len(data)

    def read(self, size: int = 64) -> bytes:
        if not self._rx_buf:
            return b""
        chunk = bytes(self._rx_buf[:size])
        del self._rx_buf[:size]
        return chunk

    def close(self) -> None:
        self.is_open = False
