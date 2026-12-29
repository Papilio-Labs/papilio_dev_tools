#!/usr/bin/env python3
"""Tests for the pass/fail judgement in scripts/run_sim.py (python test_run_sim.py)."""

import shutil
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent / "scripts"))
import run_sim  # noqa: E402


class EvaluateOutput(unittest.TestCase):
    def test_clean_pass(self):
        self.assertTrue(run_sim.evaluate_output("PASS: all good\n", 0, True)[0])

    def test_nonzero_exit_fails(self):
        self.assertFalse(run_sim.evaluate_output("PASS\n", 1)[0])

    def test_error_line_fails_even_with_pass_lines(self):
        ok, reason = run_sim.evaluate_output("PASS: a\nERROR: b mismatch\nPASS: c\n", 0)
        self.assertFalse(ok)
        self.assertIn("ERROR", reason)

    def test_fail_words_fail(self):
        for text in ("[FAIL] x", "SOME TESTS FAILED", "TIMEOUT waiting", "MISMATCH at 3"):
            self.assertFalse(run_sim.evaluate_output(text, 0)[0], text)

    def test_zero_failure_counters_are_not_failures(self):
        for text in ("PASS=14 FAIL=0", "PASSED: 5 FAILED: 0", "ERRORS = 0\nPASS"):
            self.assertTrue(run_sim.evaluate_output(text, 0, True)[0], text)

    def test_plural_counters_with_nonzero_values_fail(self):
        for text in ("PASS=3 ERRORS=2", "PASS=3 FAILURES=2", "FAILED: 1"):
            self.assertFalse(run_sim.evaluate_output(text, 0, True)[0], text)

    def test_message_starting_with_zero_still_fails(self):
        self.assertFalse(run_sim.evaluate_output("PASS: first assertion\nERROR: 0 returned; expected 1", 0, True)[0])

    def test_nonzero_counter_fails(self):
        self.assertFalse(run_sim.evaluate_output("PASS=3 FAIL=2", 0)[0])

    def test_silent_testbench_needs_a_pass_line(self):
        self.assertTrue(run_sim.evaluate_output("nothing here", 0, False)[0])
        self.assertFalse(run_sim.evaluate_output("nothing here", 0, True)[0])

    def test_lower_case_words_in_prose_do_not_fail(self):
        self.assertTrue(run_sim.evaluate_output("Tests failed: 0\nerror handling ok\nPASS", 0, True)[0])


class StreamJoin(unittest.TestCase):
    def test_stderr_error_after_unterminated_stdout_is_seen(self):
        # run_simulation joins the streams with a newline; the joined text must keep the ERROR word apart
        self.assertFalse(run_sim.evaluate_output("PASS: good" + "\n" + "ERROR: bad", 0, True)[0])


@unittest.skipUnless(shutil.which("iverilog") and shutil.which("vvp"), "iverilog not on PATH")
class EndToEnd(unittest.TestCase):
    def run_tb(self, body):
        with tempfile.TemporaryDirectory() as tmp:
            tb = Path(tmp) / "tb.v"
            tb.write_text(f"module tb; initial begin {body} $finish; end endmodule\n")
            out = str(Path(tmp) / "tb.vvp")
            self.assertTrue(run_sim.compile_verilog([str(tb)], out))
            return run_sim.run_simulation(out, require_pass=True)

    def test_failing_testbench_is_reported_even_though_vvp_exits_zero(self):
        self.assertFalse(self.run_tb('$display("ERROR: bad value");'))

    def test_passing_testbench(self):
        self.assertTrue(self.run_tb('$display("PASS: fine");'))


if __name__ == "__main__":
    unittest.main()
