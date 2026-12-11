"""Exercise 16-by-16 release matrices with 128-field schema-only fixtures."""

from __future__ import annotations

import argparse
import copy
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

from qnx_contract_gate.contracts import MAX_FIELDS

ROOT = Path(__file__).resolve().parents[1]
RELEASES = 16


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    output = args.out.resolve()
    output.mkdir(parents=True, exist_ok=False)
    base = {
        "schema_version": 1, "contract": "schema.max-matrix", "revision": "test",
        "compiler": "schema-only stress fixture; no compilation claimed",
        "target": {"os": "Linux", "release": "schema-only", "machine": "x86_64",
                   "byte_order": "little", "qnx": False},
        "transport": {"kind": "memory-fixture", "operation": "apply", "direction": "tofrom", "dcmd": None},
        "layout": {"size": MAX_FIELDS, "alignment": 1, "fields": [
            {"name": f"field_{i}", "offset": i, "size": 1, "type": "u8", "unit": "raw"}
            for i in range(MAX_FIELDS)]},
    }
    changed = copy.deepcopy(base)
    changed["layout"]["fields"][-1]["unit"] = "millivolts"
    base_path, changed_path = output / "base.json", output / "changed.json"
    base_path.write_text(json.dumps(base, indent=2) + "\n")
    changed_path.write_text(json.dumps(changed, indent=2) + "\n")
    observations = []
    cases = (
        ("positive", False, True, 0, {"compatible": RELEASES * RELEASES}),
        ("unit-change", True, True, 3, {"compatible": RELEASES * (RELEASES - 1), "incompatible": RELEASES}),
        ("native-evidence-missing", True, False, 4, {"unknown": RELEASES * RELEASES}),
    )
    for name, use_change, allow_fixture, expected_exit, expected_counts in cases:
        destination = output / name
        command = [sys.executable, "-m", "qnx_contract_gate", "matrix", "--out", str(destination)]
        for index in range(RELEASES):
            command.extend(["--client", f"client_{index}={base_path}"])
            path = changed_path if use_change and index == RELEASES - 1 else base_path
            command.extend(["--driver", f"driver_{index}={path}"])
        if allow_fixture:
            command.append("--allow-fixture")
        result = subprocess.run(command, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                text=True, timeout=120)
        (output / f"{name}.stdout.txt").write_text(result.stdout)
        (output / f"{name}.stderr.txt").write_text(result.stderr)
        if result.returncode != expected_exit:
            raise RuntimeError(f"{name}: expected exit {expected_exit}, got {result.returncode}: {result.stderr}")
        report = json.loads((destination / "results.json").read_text())
        counts = dict(Counter(row["verdict"] for row in report["comparisons"]))
        if counts != expected_counts:
            raise RuntimeError(f"{name}: unexpected verdict counts: {counts}")
        if any(row["evidence"] != "host-memory-fixture" for row in report["comparisons"]):
            raise RuntimeError(f"{name}: fixture was mislabeled as native evidence")
        observations.append({"case": name, "exit_code": result.returncode, "verdict_counts": counts,
                             "command": command})
    summary = {"schema_version": 1, "schema_fixtures_only": True, "native_qnx_verified": False,
               "fields_per_contract": MAX_FIELDS, "clients": RELEASES, "drivers": RELEASES,
               "pairs_per_case": RELEASES * RELEASES, "cases": observations}
    (output / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    display = dict(summary)
    display["cases"] = [{key: value for key, value in case.items() if key != "command"}
                        for case in observations]
    print(json.dumps(display, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
