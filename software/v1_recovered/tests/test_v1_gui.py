"""Unit tests for CerebraLux v1.0 recovered protocol and GUI logic."""

import os
import sys
import unittest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from protocol import (
    MockSerialPort,
    compute_pulse_metrics,
    encode_v1_activate,
    encode_v1_stop,
    validate_and_parse,
)


class TestV1Protocol(unittest.TestCase):
    def test_standard_10hz_100pct(self):
        on_ms, off_ms, intensity = validate_and_parse("10", "90", 100)
        self.assertEqual((on_ms, off_ms, intensity), (10, 90, 100))
        self.assertEqual(encode_v1_activate(on_ms, off_ms, intensity), b"10a90a10000a\n")

        m = compute_pulse_metrics(on_ms, off_ms)
        self.assertEqual(m.period_ms, 100)
        self.assertAlmostEqual(m.frequency_hz, 10.0)
        self.assertAlmostEqual(m.duty_cycle_pct, 10.0)

    def test_continuous_on_encodes_zero_as_777(self):
        self.assertEqual(encode_v1_activate(25, 0, 60), b"25a777a6000a\n")

    def test_zero_intensity_emits_stop(self):
        self.assertEqual(encode_v1_activate(10, 90, 0), encode_v1_stop())
        self.assertEqual(encode_v1_stop(), b"777a777a10000a\n")

    def test_low_intensity_stays_above_1000_threshold(self):
        wire = encode_v1_activate(10, 90, 5)
        self.assertEqual(wire, b"10a90a1001a\n")

    def test_rejects_777_sentinel_and_bounds(self):
        with self.assertRaises(ValueError):
            validate_and_parse("777", "90", 100)
        with self.assertRaises(ValueError):
            validate_and_parse("10", "1000", 100)
        with self.assertRaises(ValueError):
            validate_and_parse("-5", "90", 100)
        with self.assertRaises(ValueError):
            validate_and_parse("abc", "90", 100)
        with self.assertRaises(ValueError):
            validate_and_parse("10", "90", 105)

    def test_zero_period_safe(self):
        m = compute_pulse_metrics(0, 0)
        self.assertEqual(m.period_ms, 0)
        self.assertIsNone(m.frequency_hz)
        self.assertIsNone(m.duty_cycle_pct)

    def test_mock_serial_echoes_all_three_ints(self):
        mock = MockSerialPort()
        payload = encode_v1_activate(10, 90, 100)
        mock.write(payload)
        echo = mock.read(256).decode("ascii")
        self.assertIn("10", echo)
        self.assertIn("90", echo)
        self.assertIn("10000", echo)
        mock.close()
        self.assertFalse(mock.is_open)


if __name__ == "__main__":
    unittest.main()
