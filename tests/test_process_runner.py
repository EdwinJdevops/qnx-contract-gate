from __future__ import annotations

import os
import signal
import sys
import tempfile
import time
import unittest
from pathlib import Path

from qnx_contract_gate.contracts import CaptureError
from qnx_contract_gate.workflow import run


@unittest.skipUnless(sys.platform.startswith("linux"), "Linux process-group regression tests")
class ProcessRunnerTests(unittest.TestCase):
    def test_output_limit_interrupts_a_command_before_its_timeout(self):
        script = "import os, time; os.write(1, b'x' * 131072); time.sleep(30)"
        with self.assertRaisesRegex(CaptureError, "output exceeds 4096 bytes"):
            run([sys.executable, "-c", script], limit=4096, timeout=2)

    def assert_child_stopped(self, pid: int) -> None:
        # A dead orphan may remain a zombie until the container's init reaps it.
        deadline = time.monotonic() + 2
        while True:
            try:
                state = Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()[0]
            except FileNotFoundError:
                return
            if state == "Z":
                return
            if time.monotonic() >= deadline:
                self.fail(f"child process {pid} is still running")
            time.sleep(0.01)

    def check_child_cleanup(self, *, inherit_output: bool) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            pidfile = Path(temporary) / "child.pid"
            output_options = "" if inherit_output else ", stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL"
            script = (
                "import pathlib, subprocess, sys; "
                "child = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(30)']"
                + output_options + "); "
                "pathlib.Path(sys.argv[1]).write_text(str(child.pid))"
            )
            try:
                command = [sys.executable, "-c", script, str(pidfile)]
                if inherit_output:
                    with self.assertRaisesRegex(CaptureError, "exceeded 1s"):
                        run(command, timeout=1)
                else:
                    self.assertEqual(run(command, timeout=2), "")
                self.assertTrue(pidfile.is_file(), "child was not created")
                self.assert_child_stopped(int(pidfile.read_text()))
            finally:
                # Clean up leaked children when exercising the pre-fix runner too.
                if pidfile.is_file():
                    try:
                        os.kill(int(pidfile.read_text()), signal.SIGKILL)
                    except ProcessLookupError:
                        pass

    def test_timeout_covers_descendant_that_keeps_output_open(self):
        self.check_child_cleanup(inherit_output=True)

    def test_success_cleans_up_descendants_that_closed_output(self):
        self.check_child_cleanup(inherit_output=False)


if __name__ == "__main__":
    unittest.main()
