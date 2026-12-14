"""Bounded malformed-capture and UBSan checks of project-owned Linux fixtures."""

from __future__ import annotations

import argparse
import copy
import json
import platform
import shutil
import subprocess
import tempfile
from pathlib import Path

from qnx_contract_gate.contracts import CaptureError, compare, load_capture, sha256_file
from qnx_contract_gate.workflow import ROOT, new_directory, run, write_json


def mutation_checks(destination: Path) -> dict:
    base = load_capture(ROOT / "evidence/review-20261211/demo/v1/capture.json")
    mutations = []

    def walk(value, path=()):
        if isinstance(value, dict):
            for key, item in value.items():
                walk(item, path + (key,))
        elif isinstance(value, list):
            for index, item in enumerate(value):
                walk(item, path + (index,))
        if isinstance(value, str):
            replacements = [None, True, 0, [], {}]
        elif type(value) in (int, bool):
            replacements = [None, "invalid", [], {}]
        elif isinstance(value, (dict, list)):
            replacements = [None, True, 0, "invalid"]
        else:
            replacements = []
        for replacement in replacements:
            if type(replacement) is type(value):
                continue
            changed = copy.deepcopy(base)
            if not path:
                changed = replacement
            else:
                parent = changed
                for part in path[:-1]:
                    parent = parent[part]
                parent[path[-1]] = replacement
            mutations.append((path, replacement, changed))

    walk(base)
    rejected = 0
    missing_units = []
    path = destination / "mutation.json"
    for location, replacement, changed in mutations:
        path.write_text(json.dumps(changed), encoding="utf-8")
        try:
            capture = load_capture(path)
        except CaptureError:
            rejected += 1
        else:
            if not (len(location) == 4 and location[:2] == ("layout", "fields")
                    and location[-1] == "unit" and replacement is None):
                raise RuntimeError(f"Unexpected accepted mutation: {location}")
            if compare(base, capture, require_qnx=False).verdict != "unknown":
                raise RuntimeError("Missing unit metadata must not pass")
            missing_units.append(list(location))
    path.unlink()
    return {"cases": len(mutations), "invalid_shapes_rejected": rejected,
            "supported_missing_units_return_unknown": missing_units,
            "unexpected_exceptions": 0}


def sanitizer_checks(destination: Path) -> dict:
    compiler = shutil.which("gcc")
    if not compiler:
        raise RuntimeError("GCC is required; no sanitizer check has been performed")
    flags = ["-std=c11", "-Wall", "-Wextra", "-Werror", "-DQCG_FIXTURE=1",
             "-fsanitize=undefined", "-fno-sanitize-recover=all"]
    cases = []
    for name in ("v1", "reordered", "repaired", "signed", "units", "unknown"):
        header = ROOT / "fixtures" / name / "protocol.h"
        folder = new_directory(destination / name)
        commands = []
        for source_name in ("probe.c", "roundtrip.c"):
            source = ROOT / "native" / source_name
            command = [compiler, *flags, "-I", str(header.parent), str(source),
                       "-o", str(folder / source.stem)]
            run(command, timeout=60)
            commands.append(command)
        capture_path = folder / "raw.json"
        capture_path.write_text(run([str(folder / "probe")]), encoding="utf-8")
        if load_capture(capture_path)["target"]["qnx"]:
            raise RuntimeError("Host sanitizer probe cannot claim native evidence")
        binary = str(folder / "roundtrip")
        emitted = run([binary, "emit"]).strip()
        decoded = json.loads(run([binary, "decode", emitted]))
        if decoded != {"channel": 2, "setpoint": 7}:
            raise RuntimeError("Self roundtrip changed intended values")
        valid = [emitted, "0" * 16, "F" * 16, "0000008000000080", "0200000007000000"]
        for wire in valid:
            json.loads(run([binary, "decode", wire]))
        malformed = ["", "0" * 14, "0" * 18, "g" * 16, "00" * 7 + "zz"]
        for wire in malformed:
            result = subprocess.run([binary, "decode", wire], capture_output=True,
                                    text=True, timeout=5)
            if result.returncode != 2 or "runtime error:" in result.stderr:
                raise RuntimeError(f"Malformed hex failed closed incorrectly: {name}")
        cases.append({"fixture": name, "commands": commands,
                      "header_sha256": sha256_file(header),
                      "valid_decode_cases": len(valid), "malformed_hex_rejected": len(malformed)})
    return {"compiler_version": run([compiler, "--version"]).splitlines()[0],
            "source_sha256": {name: sha256_file(ROOT / "native" / name)
                              for name in ("probe.c", "roundtrip.c")},
            "instrumentation": flags, "cases": cases,
            "scope": "No UBSan diagnostics in this bounded host corpus; not proof of absence of undefined behavior."}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    destination = new_directory(args.out)
    with tempfile.TemporaryDirectory() as temporary:
        workspace = Path(temporary)
        result = {"schema_version": 1, "system": platform.system(),
                  "python": platform.python_version(), "native_qnx_verified": False,
                  "mutations": mutation_checks(workspace),
                  "ubsan": sanitizer_checks(workspace)}
    write_json(destination / "summary.json", result)
    print(json.dumps({"mutation_cases": result["mutations"]["cases"],
                      "invalid_shapes_rejected": result["mutations"]["invalid_shapes_rejected"],
                      "missing_unit_cases_unknown": len(result["mutations"]["supported_missing_units_return_unknown"]),
                      "ubsan_fixtures": len(result["ubsan"]["cases"]),
                      "native_qnx_verified": False}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
