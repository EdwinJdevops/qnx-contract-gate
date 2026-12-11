"""Compiler-backed capture workflows. No SDK downloads, network calls or shell execution."""

from __future__ import annotations

import json
import math
import os
import platform
import selectors
import shutil
import signal
import subprocess
import time
from pathlib import Path
from typing import Any

from .contracts import CaptureError, compare, read_json, sha256_file, validate

ROOT = Path(__file__).resolve().parents[1]
VARIANTS = ("gcc_ntox86_64", "gcc_ntoaarch64le")


def new_directory(path: Path) -> Path:
    path = path.resolve()
    path.mkdir(parents=True, exist_ok=False)
    return path


def write_json(path: Path, value: Any) -> None:
    with path.open("x", encoding="utf-8") as stream:
        json.dump(value, stream, indent=2, sort_keys=True, allow_nan=False)
        stream.write("\n")


def run(args: list[str], *, timeout: float = 30, limit: int = 65536) -> str:
    if os.name != "posix":
        raise CaptureError("the process runner requires a POSIX host; Linux is tested")
    if not math.isfinite(timeout) or timeout <= 0:
        raise CaptureError("command timeout must be finite and positive")
    if type(limit) is not int or limit < 0:
        raise CaptureError("command output limit must be a nonnegative integer")
    name = Path(args[0]).name
    deadline = time.monotonic() + timeout
    try:
        process = subprocess.Popen(args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                   stdin=subprocess.DEVNULL, start_new_session=True)
    except OSError as exc:
        raise CaptureError(f"cannot run {name}: {exc}") from exc
    output = bytearray()
    try:
        assert process.stdout is not None
        with selectors.DefaultSelector() as selector:
            selector.register(process.stdout, selectors.EVENT_READ)
            while selector.get_map():
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise subprocess.TimeoutExpired(args, timeout)
                for key, _ in selector.select(remaining):
                    # Read at most one byte beyond the limit so output cannot
                    # consume an unbounded temporary file or in-memory buffer.
                    chunk = os.read(key.fd, min(65536, limit + 1 - len(output)))
                    if not chunk:
                        selector.unregister(key.fileobj)
                        continue
                    output.extend(chunk)
                    if len(output) > limit:
                        raise CaptureError(f"{name} output exceeds {limit} bytes")
        code = process.wait(timeout=max(0, deadline - time.monotonic()))
    except subprocess.TimeoutExpired as exc:
        raise CaptureError(f"{name} exceeded {timeout:g}s") from exc
    finally:
        # The command owns a fresh process group. Clean up remaining children
        # on success as well as failure; a parent exiting is not full cleanup.
        # A child that deliberately starts another session is outside this
        # best-effort boundary. This is not a sandbox.
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        process.wait()
        if process.stdout is not None:
            process.stdout.close()
    text = output.decode("utf-8", errors="replace")
    if code:
        raise CaptureError(f"{name} exited {code}: {text.strip()}")
    return text


def build(header: Path, out: Path, *, mode: str, compiler: str | None = None,
          variant: str = "gcc_ntox86_64", include_roundtrip: bool = False) -> Path:
    if mode not in ("fixture", "qnx"):
        raise CaptureError("build mode must be fixture or qnx")
    if mode == "qnx" and variant not in VARIANTS:
        raise CaptureError("unsupported QNX compiler variant")
    header = header.resolve(strict=True)
    if not header.is_file() or header.stat().st_size > 65536:
        raise CaptureError("adapter must be a regular header no larger than 64 KiB")
    selected = compiler or ("qcc" if mode == "qnx" else "gcc")
    found = shutil.which(selected)
    if not found:
        raise CaptureError(f"compiler unavailable: {selected}; no native build has been performed")
    executable = str(Path(found).resolve())
    version_output = run([executable, "--version"], limit=4096).strip()
    if not version_output:
        raise CaptureError("compiler did not identify its version")
    version = version_output.splitlines()[0]
    out = new_directory(out)
    (out / "compiler-version.txt").write_text(version_output + "\n", encoding="utf-8")
    shutil.copyfile(header, out / "protocol.h")
    source = ROOT / "native" / "probe.c"
    shutil.copyfile(source, out / "probe.c")
    args = [executable]
    if mode == "qnx":
        args.extend([f"-V{variant}", "-D_QNX_SOURCE", "-DQCG_EXPECT_QNX=1"])
    else:
        args.append("-DQCG_FIXTURE=1")
    args.extend(["-std=c11", "-Wall", "-Wextra", "-Werror", "-I", str(out), "-I", str(header.parent)])
    command = args + [str(out / "probe.c"), "-o", str(out / "probe")]
    compiler_log = run(command, timeout=60)
    (out / "compiler.log").write_text(compiler_log, encoding="utf-8")
    if include_roundtrip:
        shutil.copyfile(ROOT / "native" / "roundtrip.c", out / "roundtrip.c")
        run(args + [str(out / "roundtrip.c"), "-o", str(out / "roundtrip")], timeout=60)
    record = {
        "schema_version": 1, "mode": mode, "variant": variant if mode == "qnx" else None,
        "compiler_path": executable, "compiler_version": version, "command": command,
        "binary_sha256": sha256_file(out / "probe"),
        "header_sha256": sha256_file(out / "protocol.h"),
        "source_sha256": sha256_file(out / "probe.c"),
        "record_scope": "Primary probe and adapter hashes only; SDK/transitive includes are not attested.",
    }
    write_json(out / "build.json", record)
    return out


def record_capture(raw: Path, build_dir: Path, out: Path) -> dict[str, Any]:
    capture = validate(read_json(raw))
    if "build" in capture:
        raise CaptureError("raw capture already contains a build record")
    record = read_json(build_dir / "build.json")
    if record.get("schema_version") != 1 or record.get("mode") not in ("fixture", "qnx"):
        raise CaptureError("unsupported build record")
    for name, key in (("probe", "binary_sha256"), ("probe.c", "source_sha256"), ("protocol.h", "header_sha256")):
        if sha256_file(build_dir / name) != record.get(key):
            raise CaptureError(f"{name} no longer matches its build record")
    capture["build"] = {key: record[key] for key in
                        ("mode", "variant", "compiler_version", "binary_sha256", "header_sha256", "source_sha256")}
    validate(capture)
    write_json(out, capture)
    return capture


def doctor() -> dict[str, Any]:
    return {"system": platform.system(), "machine": platform.machine(), "python": platform.python_version(),
            "host_compiler": shutil.which("gcc"), "qcc": shutil.which("qcc"),
            "qemu_x86_64": shutil.which("qemu-system-x86_64"),
            "qemu_aarch64": shutil.which("qemu-system-aarch64"),
            "kvm_available": os.path.exists("/dev/kvm") and os.access("/dev/kvm", os.R_OK | os.W_OK),
            "native_validation": "not established by this environment inspection"}


def demo(out: Path, *, compiler: str = "gcc") -> dict[str, Any]:
    out = new_directory(out)
    captures: dict[str, dict[str, Any]] = {}
    builds: dict[str, Path] = {}
    for name in ("v1", "reordered", "repaired", "signed", "units", "unknown"):
        builds[name] = build(ROOT / "fixtures" / name / "protocol.h", out / name,
                             mode="fixture", compiler=compiler, include_roundtrip=True)
        output = run([str(builds[name] / "probe")])
        raw = builds[name] / "raw.json"
        raw.write_text(output, encoding="utf-8")
        captures[name] = record_capture(raw, builds[name], builds[name] / "capture.json")
    comparisons = []
    observations = []
    for sender in ("v1", "reordered", "repaired"):
        wire_hex = run([str(builds[sender] / "roundtrip"), "emit"]).strip()
        for receiver in ("v1", "reordered", "repaired"):
            result = compare(captures[sender], captures[receiver], require_qnx=False,
                             sender_name=sender, receiver_name=receiver)
            expected = "compatible" if (sender == "reordered") == (receiver == "reordered") else "incompatible"
            observation = json.loads(run([str(builds[receiver] / "roundtrip"), "decode", wire_hex]))
            intended = {"channel": 2, "setpoint": 7}
            actual_matches = observation == intended
            if result.verdict != expected or actual_matches != (expected == "compatible"):
                raise CaptureError(f"demo expectation failed: {sender} -> {receiver}")
            comparisons.append(result.as_dict())
            observations.append({"sender": sender, "receiver": receiver, "wire_hex": wire_hex,
                                 "intended": intended, "observed": observation,
                                 "matches_intent": actual_matches})
    for receiver, expected in (("signed", "incompatible"), ("units", "incompatible"), ("unknown", "unknown")):
        result = compare(captures["v1"], captures[receiver], require_qnx=False,
                         sender_name="v1", receiver_name=receiver)
        if result.verdict != expected:
            raise CaptureError(f"demo expectation failed: v1 -> {receiver}")
        comparisons.append(result.as_dict())
    summary = {
        "schema_version": 1, "title": "QNX Contract Gate: host fixture evidence",
        "scope": "Host compiler and memory-layout fixtures only. No QNX compilation, IPC, driver or target execution.",
        "comparisons": comparisons, "observations": observations,
        "expectations_met": len(comparisons), "native_qnx_verified": False,
    }
    write_json(out / "results.json", summary)
    return summary
