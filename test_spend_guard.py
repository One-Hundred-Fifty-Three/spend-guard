"""Tests for spend_guard. Run: python3 -m unittest -v test_spend_guard.py"""
import io
import os
import tempfile
import unittest
from contextlib import redirect_stdout

import spend_guard as sg


class StatusTests(unittest.TestCase):

    def test_ok_below_warning(self):
        state, _ = sg.status(10.0, 100.0)
        self.assertEqual(state, sg.OK)

    def test_warn_at_warning_share(self):
        state, _ = sg.status(80.0, 100.0)
        self.assertEqual(state, sg.WARN)

    def test_stop_at_cap(self):
        state, _ = sg.status(100.0, 100.0)
        self.assertEqual(state, sg.STOP)

    def test_stop_above_cap(self):
        state, _ = sg.status(150.0, 100.0)
        self.assertEqual(state, sg.STOP)

    def test_custom_warn_share(self):
        state, _ = sg.status(50.0, 100.0, warn_share=0.5)
        self.assertEqual(state, sg.WARN)

    def test_zero_cap_stops_immediately(self):
        state, _ = sg.status(0.0, 0.0)
        self.assertEqual(state, sg.STOP)

    def test_rejects_bad_warn_share(self):
        with self.assertRaises(ValueError):
            sg.status(1.0, 10.0, warn_share=1.5)

    def test_rejects_negative_cap(self):
        with self.assertRaises(ValueError):
            sg.status(1.0, -5.0)


class CheckTests(unittest.TestCase):

    def test_projection_warns_before_cap_is_reached(self):
        # spent 40 over 4 days at 10/day, 30-day month -> projects 300 against a cap of 200
        state, message = sg.check([10.0] * 4, 30, 200.0)
        self.assertEqual(state, sg.WARN)
        self.assertIn("month ends", message)

    def test_quiet_month_is_ok(self):
        state, _ = sg.check([1.0] * 4, 30, 200.0)
        self.assertEqual(state, sg.OK)

    def test_hard_stop_uses_actual_spend(self):
        state, _ = sg.check([30.0, 30.0, 30.0, 10.0], 30, 100.0)
        self.assertEqual(state, sg.STOP)


class CliTests(unittest.TestCase):

    def _run(self, amounts, *extra):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "spend.txt")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write("\n".join(amounts) + "\n")
            buf = io.StringIO()
            with redirect_stdout(buf):
                code = sg.main(["spend_guard.py", path, "--days-in-month", "30", *extra])
            return code, buf.getvalue()

    def test_exit_0_when_ok(self):
        code, out = self._run(["1", "1"], "--cap", "200")
        self.assertEqual(code, 0)
        self.assertTrue(out.startswith("ok:"))

    def test_exit_3_when_warning(self):
        code, _ = self._run(["10", "10", "10", "10"], "--cap", "200")
        self.assertEqual(code, 3)

    def test_exit_1_when_capped(self):
        code, out = self._run(["60", "60"], "--cap", "100")
        self.assertEqual(code, 1)
        self.assertTrue(out.startswith("stop:"))

    def test_exit_2_on_bad_input(self):
        code, _ = self._run(["not a number"], "--cap", "100")
        self.assertEqual(code, 2)

    def test_cap_is_required(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "spend.txt")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write("1\n")
            with self.assertRaises(SystemExit):
                with redirect_stdout(io.StringIO()):
                    sg.main(["spend_guard.py", path, "--days-in-month", "30"])


if __name__ == "__main__":
    unittest.main()
