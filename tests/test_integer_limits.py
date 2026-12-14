from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from qnx_contract_gate.contracts import CaptureError, read_json


class IntegerLimitTests(unittest.TestCase):
    def test_exact_decimal_integer_boundary(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "input.json"
            for sign in ("", "-"):
                with self.subTest(sign=sign):
                    path.write_text('{"number":' + sign + "9" * 64 + "}")
                    self.assertEqual(read_json(path)["number"], int(sign + "9" * 64))
                    path.write_text('{"number":' + sign + "9" * 65 + "}")
                    with self.assertRaises(CaptureError):
                        read_json(path)

    def test_disabled_interpreter_limit_cannot_remove_project_limit(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "input.json"
            path.write_text('{"number":' + "1" * 5000 + "}")
            program = "\n".join([
                "from pathlib import Path",
                "from qnx_contract_gate.contracts import CaptureError, read_json",
                "try:",
                "    read_json(Path(" + repr(str(path)) + "))",
                "except CaptureError:",
                "    print('rejected')",
                "else:",
                "    print('accepted')",
            ])
            result = subprocess.run(
                [sys.executable, "-X", "int_max_str_digits=0", "-c", program],
                cwd=Path(__file__).resolve().parents[1], capture_output=True,
                text=True, timeout=5,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout.strip(), "rejected")


if __name__ == "__main__":
    unittest.main()
