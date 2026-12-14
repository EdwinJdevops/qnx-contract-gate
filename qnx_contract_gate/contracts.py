"""Strict capture validation and conservative, directional compatibility checks."""

from __future__ import annotations

import hashlib
import json
import math
import re
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

MAX_BYTES = 1_048_576
MAX_FIELDS = 128
MAX_DEPTH = 16
MAX_INTEGER_DIGITS = 64
TYPES = {f"{kind}{bits}": bits // 8 for kind in ("u", "i") for bits in (8, 16, 32, 64)}
EXITS = {"compatible": 0, "incompatible": 3, "unknown": 4}


class CaptureError(ValueError):
    """An input cannot support a compatibility decision."""


def _pairs(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise CaptureError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def read_json(path: Path) -> dict[str, Any]:
    try:
        with path.open("rb") as stream:
            data = stream.read(MAX_BYTES + 1)
        if len(data) > MAX_BYTES:
            raise CaptureError(f"input exceeds {MAX_BYTES} bytes")
        # Use one encoding and one text representation for the depth scan and
        # JSON parser. json.loads(bytes) otherwise also accepts UTF-16/32,
        # whose escaped quotes can be interpreted differently by a byte scan.
        source = data.decode("utf-8-sig")
        depth, quoted, escaped = 0, False, False
        for char in source:
            if quoted:
                if escaped:
                    escaped = False
                elif char == "\\":
                    escaped = True
                elif char == '"':
                    quoted = False
            elif char == '"':
                quoted = True
            elif char in "[{":
                depth += 1
                if depth > MAX_DEPTH:
                    raise CaptureError(f"JSON nesting exceeds {MAX_DEPTH} levels")
            elif char in "]}":
                depth -= 1
        obj = json.loads(source, object_pairs_hook=_pairs, parse_int=_bounded_integer, parse_float=_finite_float,
                         parse_constant=_invalid_constant)
        if type(obj) is not dict:
            raise CaptureError("top-level JSON value must be an object")
        return obj
    except CaptureError:
        raise
    except (OSError, UnicodeError, ValueError, RecursionError) as exc:
        raise CaptureError(f"cannot read capture {path.name}: {exc}") from exc


def _invalid_constant(token: str) -> None:
    raise CaptureError(f"non-finite JSON number: {token}")


def _bounded_integer(token: str) -> int:
    # Bound work before decimal conversion, independently of an operator's
    # Python-wide int_max_str_digits setting. All schema integers fit well
    # below this limit; field-specific range checks still apply afterward.
    if len(token.removeprefix("-")) > MAX_INTEGER_DIGITS:
        raise CaptureError(f"JSON integer exceeds {MAX_INTEGER_DIGITS} decimal digits")
    return int(token)


def _finite_float(token: str) -> float:
    number = float(token)
    if not math.isfinite(number):
        raise CaptureError("JSON number exceeds finite floating-point range")
    return number


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _keys(obj: Any, required: set[str], optional: set[str], label: str) -> None:
    if type(obj) is not dict:
        raise CaptureError(f"{label} must be an object")
    missing, extra = required - obj.keys(), obj.keys() - required - optional
    if missing or extra:
        raise CaptureError(f"{label}: missing={sorted(missing)}, unknown={sorted(extra)}")


def _text(value: Any, label: str, limit: int = 160) -> str:
    if not isinstance(value, str) or not 1 <= len(value) <= limit:
        raise CaptureError(f"{label} must be a nonempty string of at most {limit} characters")
    if any(ord(char) < 32 or ord(char) == 127 for char in value):
        raise CaptureError(f"{label} contains control characters")
    return value


def _integer(value: Any, label: str, low: int, high: int) -> int:
    if type(value) is not int or not low <= value <= high:
        raise CaptureError(f"{label} must be an integer in [{low}, {high}]")
    return value


def validate(obj: dict[str, Any]) -> dict[str, Any]:
    _keys(obj, {"schema_version", "contract", "revision", "transport", "target", "layout", "compiler"},
          {"build"}, "capture")
    _integer(obj["schema_version"], "schema_version", 1, 1)
    _text(obj["contract"], "contract")
    _text(obj["revision"], "revision", 80)
    _text(obj["compiler"], "compiler", 512)
    target = obj["target"]
    _keys(target, {"os", "release", "machine", "byte_order", "qnx"}, set(), "target")
    for key in ("os", "release", "machine"):
        _text(target[key], f"target.{key}")
    if type(target["qnx"]) is not bool or target["byte_order"] not in ("little", "big"):
        raise CaptureError("target.qnx or target.byte_order is invalid")
    if target["qnx"] and (target["os"] != "QNX" or not re.fullmatch(r"8\.0(?:\..*)?", target["release"])):
        raise CaptureError("QNX capture must report a QNX 8.0 runtime")
    if not target["qnx"] and target["os"] == "QNX":
        raise CaptureError("contradictory target OS and qnx flag")

    transport = obj["transport"]
    _keys(transport, {"kind", "operation", "direction", "dcmd"}, set(), "transport")
    _text(transport["operation"], "transport.operation", 80)
    if transport["kind"] not in ("qnx-devctl", "memory-fixture"):
        raise CaptureError("unsupported transport kind")
    directions = {"none": 0, "from": 1, "to": 2, "tofrom": 3}
    if not isinstance(transport["direction"], str) or transport["direction"] not in directions:
        raise CaptureError("unsupported transport direction")
    layout = obj["layout"]
    _keys(layout, {"size", "alignment", "fields"}, set(), "layout")
    size = _integer(layout["size"], "layout.size", 1, 65536)
    alignment = _integer(layout["alignment"], "layout.alignment", 1, 4096)
    if alignment & (alignment - 1) or size % alignment:
        raise CaptureError("invalid payload alignment or size/alignment combination")
    if transport["kind"] == "qnx-devctl":
        if not target["qnx"]:
            raise CaptureError("devctl capture must come from a QNX target")
        command = _integer(transport["dcmd"], "transport.dcmd", 0, 2**32 - 1)
        if size >= 16384 or (command >> 16) & 0x3FFF != size:
            raise CaptureError("devctl command size hint disagrees with this fixed-payload contract")
        if command >> 30 != directions[transport["direction"]]:
            raise CaptureError("devctl command direction disagrees with contract")
    elif transport["dcmd"] is not None or target["qnx"]:
        raise CaptureError("fixture captures cannot carry native devctl claims")

    fields = layout["fields"]
    if not isinstance(fields, list) or not 1 <= len(fields) <= MAX_FIELDS:
        raise CaptureError(f"layout.fields must contain 1 to {MAX_FIELDS} fields")
    occupied: list[tuple[int, int]] = []
    names: set[str] = set()
    for field in fields:
        _keys(field, {"name", "offset", "size", "type", "unit"}, set(), "field")
        name = _text(field["name"], "field.name", 64)
        if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", name) or name in names:
            raise CaptureError("invalid or duplicate field name")
        names.add(name)
        offset = _integer(field["offset"], f"{name}.offset", 0, size - 1)
        width = _integer(field["size"], f"{name}.size", 1, size)
        if offset + width > size:
            raise CaptureError(f"{name} exceeds payload bounds")
        if any(offset < end and start < offset + width for start, end in occupied):
            raise CaptureError("overlapping fields/unions are outside supported scope")
        occupied.append((offset, offset + width))
        if not isinstance(field["type"], str) or (field["type"] not in TYPES and field["type"] != "opaque"):
            raise CaptureError(f"unsupported field type for {name}")
        if field["type"] in TYPES and width != TYPES[field["type"]]:
            raise CaptureError(f"type size disagrees for {name}")
        if field["unit"] is not None:
            _text(field["unit"], f"{name}.unit", 80)
    if "build" in obj:
        _keys(obj["build"], {"mode", "binary_sha256", "header_sha256", "source_sha256", "variant", "compiler_version"},
              set(), "build")
        build = obj["build"]
        if build["mode"] not in ("qnx", "fixture") or (build["mode"] == "qnx") != target["qnx"]:
            raise CaptureError("build mode disagrees with runtime capture")
        for key in ("binary_sha256", "header_sha256", "source_sha256"):
            if not isinstance(build[key], str) or not re.fullmatch(r"[0-9a-f]{64}", build[key]):
                raise CaptureError(f"invalid build.{key}")
        _text(build["compiler_version"], "build.compiler_version", 4096)
        if build["variant"] is not None:
            _text(build["variant"], "build.variant", 80)
    return obj


def load_capture(path: Path) -> dict[str, Any]:
    return validate(read_json(path))


@dataclass(frozen=True)
class Finding:
    severity: str
    code: str
    location: str
    sender: Any
    receiver: Any
    reason: str


@dataclass(frozen=True)
class Comparison:
    sender: str
    receiver: str
    verdict: str
    evidence: str
    findings: tuple[Finding, ...]

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)


def compare(sender: dict[str, Any], receiver: dict[str, Any], *, require_qnx: bool = True,
            sender_name: str = "sender", receiver_name: str = "receiver") -> Comparison:
    validate(sender)
    validate(receiver)
    findings: list[Finding] = []

    def add(severity: str, code: str, location: str, left: Any, right: Any, reason: str) -> None:
        findings.append(Finding(severity, code, location, left, right, reason))

    qnx = sender["target"]["qnx"] and receiver["target"]["qnx"]
    if require_qnx and not qnx:
        add("unknown", "native_evidence_missing", "target.qnx", sender["target"]["qnx"],
            receiver["target"]["qnx"], "Release gating requires native QNX captures; fixtures are not native evidence.")
    if require_qnx and any("build" not in obj for obj in (sender, receiver)):
        add("unknown", "build_record_missing", "build", "build" in sender, "build" in receiver,
            "Release gating requires linked compiler, source, header and binary records.")
    comparable = True
    for key in ("os", "machine"):
        if sender["target"][key] != receiver["target"][key]:
            comparable = False
            add("unknown", "target_mismatch", f"target.{key}", sender["target"][key], receiver["target"][key],
                "These target environments have not been established as comparable.")
    for key in ("kind",):
        if sender["transport"][key] != receiver["transport"][key]:
            comparable = False
            add("unknown", "transport_mismatch", f"transport.{key}", sender["transport"][key],
                receiver["transport"][key], "Different transport kinds cannot establish compatibility.")
    if comparable:
        for location, left, right in (
            ("contract", sender["contract"], receiver["contract"]),
            ("target.byte_order", sender["target"]["byte_order"], receiver["target"]["byte_order"]),
            *((f"transport.{key}", sender["transport"][key], receiver["transport"][key])
              for key in ("operation", "direction", "dcmd")),
            *((f"layout.{key}", sender["layout"][key], receiver["layout"][key]) for key in ("size", "alignment")),
        ):
            if left != right:
                add("incompatible", "contract_changed", location, left, right,
                    "Strict fixed-payload contract changed; no adapter is declared.")
        left_fields = {field["name"]: field for field in sender["layout"]["fields"]}
        right_fields = {field["name"]: field for field in receiver["layout"]["fields"]}
        for name in sorted(left_fields.keys() | right_fields.keys()):
            if name not in left_fields or name not in right_fields:
                add("incompatible", "field_set_changed", f"fields.{name}", name in left_fields, name in right_fields,
                    "Field sets differ; no extension/optional-field rule is declared.")
                continue
            for key in ("offset", "size", "type", "unit"):
                left, right = left_fields[name][key], right_fields[name][key]
                location = f"fields.{name}.{key}"
                if left is None or right is None or (key == "type" and "opaque" in (left, right)):
                    add("unknown", "field_metadata_missing", location, left, right,
                        "Missing semantic/type metadata cannot establish compatibility.")
                elif left != right:
                    add("incompatible", "field_changed", location, left, right,
                        "This field has a different declared representation or unit.")
    # Evidence/target uncertainty must never be upgraded to an authoritative rejection or pass.
    uncertain_context = not comparable or (require_qnx and (not qnx or any("build" not in obj for obj in (sender, receiver))))
    if uncertain_context:
        verdict = "unknown"
    elif any(item.severity == "incompatible" for item in findings):
        verdict = "incompatible"
    elif findings:
        verdict = "unknown"
    else:
        verdict = "compatible"
    return Comparison(sender_name, receiver_name, verdict,
                      "native-qnx-declared-capture" if qnx else "host-memory-fixture", tuple(findings))
