from __future__ import annotations

import copy
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from qnx_contract_gate.contracts import CaptureError, compare
from qnx_contract_gate.report import render
from qnx_contract_gate.workflow import ROOT, build, demo, record_capture, run


@unittest.skipUnless(shutil.which("gcc"), "GCC is required for real compiler integration tests")
class CompilerIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temporary = tempfile.TemporaryDirectory()
        cls.output = Path(cls.temporary.name) / "demo"
        cls.results = demo(cls.output)

    @classmethod
    def tearDownClass(cls):
        cls.temporary.cleanup()

    def test_complete_matrix_has_positive_negative_and_unknown_controls(self):
        self.assertEqual(self.results["expectations_met"], 12)
        verdicts = [result["verdict"] for result in self.results["comparisons"]]
        self.assertEqual(verdicts.count("compatible"), 5)
        self.assertEqual(verdicts.count("incompatible"), 6)
        self.assertEqual(verdicts.count("unknown"), 1)

    def test_real_compiled_receiver_observes_swapped_values(self):
        case = next(item for item in self.results["observations"] if item["sender"] == "v1" and item["receiver"] == "reordered")
        self.assertEqual(case["intended"], {"channel": 2, "setpoint": 7})
        self.assertEqual(case["observed"], {"channel": 7, "setpoint": 2})

    def test_repaired_receiver_restores_intended_operation(self):
        case = next(item for item in self.results["observations"] if item["sender"] == "v1" and item["receiver"] == "repaired")
        self.assertTrue(case["matches_intent"])

    def test_no_native_claims_in_host_results(self):
        self.assertFalse(self.results["native_qnx_verified"])
        self.assertTrue(all(item["evidence"] == "host-memory-fixture" for item in self.results["comparisons"]))

    def test_wrong_toolchain_cannot_produce_a_native_probe(self):
        output = Path(self.temporary.name) / "wrong-toolchain"
        with self.assertRaises(CaptureError):
            build(ROOT / "fixtures/v1/protocol.h", output, mode="qnx", compiler="gcc")

    def test_tampered_binary_cannot_be_linked_to_build_record(self):
        directory = Path(self.temporary.name) / "tampered"
        shutil.copytree(self.output / "v1", directory)
        with (directory / "probe").open("ab") as stream:
            stream.write(b"tampered")
        with self.assertRaises(CaptureError):
            record_capture(directory / "raw.json", directory, directory / "new-capture.json")

    def test_output_directory_is_not_silently_overwritten(self):
        with self.assertRaises(FileExistsError):
            demo(self.output)

    def test_invalid_hex_is_rejected_by_compiled_receiver(self):
        with self.assertRaises(CaptureError):
            run([str(self.output / "v1" / "roundtrip"), "decode", "zz00000000000000"])

    def test_default_cli_denies_fixture_release_gate(self):
        output = Path(self.temporary.name) / "default-gate"
        result = subprocess.run([sys.executable, "-m", "qnx_contract_gate", "compare",
                                 str(self.output / "v1/capture.json"), str(self.output / "repaired/capture.json"),
                                 "--out", str(output)], cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(result.returncode, 4, result.stderr)
        self.assertEqual(json.loads(result.stdout)["verdict"], "unknown")

    def test_explicit_fixture_cli_emits_incompatible_status(self):
        output = Path(self.temporary.name) / "fixture-gate"
        result = subprocess.run([sys.executable, "-m", "qnx_contract_gate", "compare",
                                 str(self.output / "v1/capture.json"), str(self.output / "reordered/capture.json"),
                                 "--allow-fixture", "--out", str(output)], cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(result.returncode, 3, result.stderr)
        self.assertEqual(json.loads(result.stdout)["verdict"], "incompatible")

    def test_html_escapes_capture_supplied_text(self):
        report = copy.deepcopy(self.results)
        report["comparisons"][0]["sender"] = '<script>alert("bad")</script>'
        report["title"] = '<img src=x onerror="alert(1)">'
        path = Path(self.temporary.name) / "escaped.html"
        render(report, path)
        document = path.read_text()
        self.assertNotIn("<script>", document)
        self.assertNotIn("<img", document)
        self.assertIn("&lt;script&gt;", document)
        self.assertIn("default-src 'none'", document)

    def test_compiler_timeout_stops_the_process(self):
        with self.assertRaises(CaptureError):
            run([sys.executable, "-c", "import time; time.sleep(5)"], timeout=0.1)

    def test_user_supplied_release_matrix_rejects_broken_upgrade_and_keeps_positive_control(self):
        output = Path(self.temporary.name) / "release-matrix"
        command = [sys.executable, "-m", "qnx_contract_gate", "matrix", "--allow-fixture",
                   "--client", f'old={self.output / "v1/capture.json"}',
                   "--driver", f'broken={self.output / "reordered/capture.json"}',
                   "--driver", f'repaired={self.output / "repaired/capture.json"}', "--out", str(output)]
        result = subprocess.run(command, cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(result.returncode, 3, result.stderr)
        matrix = json.loads((output / "results.json").read_text())
        self.assertEqual([item["verdict"] for item in matrix["comparisons"]], ["incompatible", "compatible"])
        self.assertEqual(len(matrix["inputs"]), 3)

    def test_duplicate_matrix_labels_are_rejected(self):
        from qnx_contract_gate.cli import labelled_captures
        value = f'old={self.output / "v1/capture.json"}'
        with self.assertRaises(CaptureError):
            labelled_captures([value, value])


if __name__ == "__main__":
    unittest.main()
