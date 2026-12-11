from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import __version__
from .contracts import CaptureError, EXITS, compare, load_capture, sha256_file
from .report import render
from .workflow import VARIANTS, build, demo, doctor, new_directory, record_capture, write_json


def parser() -> argparse.ArgumentParser:
    result = argparse.ArgumentParser(prog="qnx-contract-gate", description="Compare declared fixed-payload contracts with explicit evidence limits.")
    result.add_argument("--version", action="version", version=__version__)
    commands = result.add_subparsers(dest="command", required=True)
    commands.add_parser("doctor", help="inspect prerequisites without installing anything")
    command = commands.add_parser("demo", help="compile and execute host-only memory-layout fixtures")
    command.add_argument("--out", required=True, type=Path)
    command.add_argument("--compiler", default="gcc")
    command = commands.add_parser("build", help="compile a capture probe using a real compiler")
    command.add_argument("--header", required=True, type=Path)
    command.add_argument("--out", required=True, type=Path)
    command.add_argument("--mode", required=True, choices=("fixture", "qnx"))
    command.add_argument("--compiler")
    command.add_argument("--variant", choices=VARIANTS, default=VARIANTS[0])
    command = commands.add_parser("record", help="link raw runtime capture to a verified local build record")
    command.add_argument("--raw", required=True, type=Path)
    command.add_argument("--build-dir", required=True, type=Path)
    command.add_argument("--out", required=True, type=Path)
    command = commands.add_parser("compare", help="compare captures; require QNX evidence unless fixtures are explicitly allowed")
    command.add_argument("sender", type=Path)
    command.add_argument("receiver", type=Path)
    command.add_argument("--out", required=True, type=Path)
    command.add_argument("--allow-fixture", action="store_true")
    command = commands.add_parser("matrix", help="check every declared client/driver release combination")
    command.add_argument("--client", action="append", required=True, metavar="LABEL=PATH")
    command.add_argument("--driver", action="append", required=True, metavar="LABEL=PATH")
    command.add_argument("--out", required=True, type=Path)
    command.add_argument("--allow-fixture", action="store_true")
    return result


def labelled_captures(values: list[str]) -> dict:
    if len(values) > 16:
        raise CaptureError("at most sixteen clients or drivers per matrix")
    result = {}
    for value in values:
        label, separator, filename = value.partition("=")
        if not separator or not filename or not 1 <= len(label) <= 80 or any(ord(c) < 32 for c in label):
            raise CaptureError("matrix inputs must use nonempty LABEL=PATH pairs")
        if label in result:
            raise CaptureError(f"duplicate matrix label: {label}")
        path = Path(filename)
        result[label] = {"capture": load_capture(path), "sha256": sha256_file(path)}
    return result


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    try:
        if args.command == "doctor":
            result = doctor()
            print(json.dumps(result, indent=2))
            return 0 if result["qcc"] else 2
        if args.command == "build":
            folder = build(args.header, args.out, mode=args.mode, compiler=args.compiler, variant=args.variant)
            print(json.dumps({"build_directory": str(folder), "mode": args.mode, "executed_on_target": False}))
            return 0
        if args.command == "record":
            capture = record_capture(args.raw, args.build_dir, args.out)
            print(json.dumps({"capture": str(args.out.resolve()), "native": capture["target"]["qnx"]}))
            return 0
        if args.command == "demo":
            result = demo(args.out, compiler=args.compiler)
            render(result, args.out / "report.html")
            print(json.dumps({"expectations_met": result["expectations_met"], "native_qnx_verified": False,
                              "report": str((args.out / "report.html").resolve())}, indent=2))
            return 0
        if args.command == "matrix":
            clients, drivers = labelled_captures(args.client), labelled_captures(args.driver)
            comparisons = [compare(left["capture"], right["capture"], require_qnx=not args.allow_fixture,
                                   sender_name=client, receiver_name=driver).as_dict()
                           for client, left in clients.items() for driver, right in drivers.items()]
            result = {"schema_version": 1, "title": "Client / driver release compatibility matrix",
                      "scope": "Declared fixed-payload contracts only; no behavioral or runtime compatibility guarantee.",
                      "comparisons": comparisons,
                      "inputs": [{"role": role, "label": label, "sha256": item["sha256"]}
                                 for role, group in (("client", clients), ("driver", drivers))
                                 for label, item in group.items()]}
            out = new_directory(args.out)
            write_json(out / "results.json", result)
            render(result, out / "report.html")
            verdicts = {item["verdict"] for item in comparisons}
            verdict = "unknown" if "unknown" in verdicts else "incompatible" if "incompatible" in verdicts else "compatible"
            print(json.dumps({"verdict": verdict, "pairs": len(comparisons), "report": str(out / "report.html")}))
            return EXITS[verdict]
        sender, receiver = load_capture(args.sender), load_capture(args.receiver)
        comparison = compare(sender, receiver, require_qnx=not args.allow_fixture,
                             sender_name=args.sender.stem, receiver_name=args.receiver.stem)
        out = new_directory(args.out)
        result = {"schema_version": 1, "title": "Declared payload compatibility",
                  "scope": "Declared contract comparison only; inspect evidence level and limitations.",
                  "comparisons": [comparison.as_dict()],
                  "inputs": [{"role": role, "label": path.stem, "sha256": sha256_file(path)}
                             for role, path in (("sender", args.sender), ("receiver", args.receiver))]}
        write_json(out / "results.json", result)
        render(result, out / "report.html")
        print(json.dumps(comparison.as_dict(), indent=2))
        return EXITS[comparison.verdict]
    except (CaptureError, OSError, KeyError, UnicodeError) as exc:
        print(f"qnx-contract-gate: {exc}", file=sys.stderr)
        return 2
