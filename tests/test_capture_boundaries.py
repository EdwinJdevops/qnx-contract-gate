from __future__ import annotations

import copy
import itertools
import json
import tempfile
import unittest
from pathlib import Path

from qnx_contract_gate.contracts import MAX_BYTES, MAX_DEPTH, CaptureError, compare, read_json


class CaptureBoundaryTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.path = Path(self.directory.name) / "capture.json"

    @staticmethod
    def nested(levels: int):
        value = 0
        for _ in range(levels):
            value = [value]
        return {'quoted"key': value}

    def test_alternate_encodings_cannot_bypass_the_depth_limit(self):
        text = json.dumps(self.nested(MAX_DEPTH + 8))
        for encoding in ("utf-16", "utf-16-le", "utf-16-be", "utf-32", "utf-32-le", "utf-32-be"):
            with self.subTest(encoding=encoding):
                self.path.write_bytes(text.encode(encoding))
                with self.assertRaises(CaptureError):
                    read_json(self.path)

    def test_numeric_overflow_cannot_enter_as_infinity(self):
        for number in ("1e309", "-1e309"):
            with self.subTest(number=number):
                self.path.write_text('{"number":' + number + '}')
                with self.assertRaises(CaptureError):
                    read_json(self.path)

    def test_utf8_bom_unicode_and_escaped_syntax_are_preserved(self):
        value = {'quoted"key': '[ { " \\ } ] café 中文'}
        self.path.write_bytes(b"\xef\xbb\xbf" + json.dumps(value, ensure_ascii=False).encode("utf-8"))
        self.assertEqual(read_json(self.path), value)

    def test_exact_depth_boundary(self):
        # The root object itself consumes one nesting level.
        value = self.nested(MAX_DEPTH - 1)
        self.path.write_text(json.dumps(value))
        self.assertEqual(read_json(self.path), value)
        self.path.write_text(json.dumps(self.nested(MAX_DEPTH)))
        with self.assertRaises(CaptureError):
            read_json(self.path)

    def test_exact_byte_boundary(self):
        prefix, suffix = b'{"text":"', b'"}'
        value = b"a" * (MAX_BYTES - len(prefix) - len(suffix))
        self.path.write_bytes(prefix + value + suffix)
        self.assertEqual(len(read_json(self.path)["text"]), len(value))
        self.path.write_bytes(prefix + value + b"a" + suffix)
        with self.assertRaises(CaptureError):
            read_json(self.path)

    def test_five_field_permutations_agree_with_independent_byte_decoder(self):
        sender = {
            "schema_version": 1, "contract": "schema.permutation", "revision": "test",
            "compiler": "schema-only test; no compiler or native capture claimed",
            "target": {"os": "Linux", "release": "schema-only", "machine": "x86_64",
                       "byte_order": "little", "qnx": False},
            "transport": {"kind": "memory-fixture", "operation": "apply", "direction": "tofrom", "dcmd": None},
            "layout": {"size": 5, "alignment": 1, "fields": [
                {"name": f"field_{i}", "offset": i, "size": 1, "type": "u8", "unit": "raw"}
                for i in range(5)]},
        }
        wire = bytes(range(11, 16))
        intended = {f"field_{i}": wire[i] for i in range(5)}
        for offsets in itertools.permutations(range(5)):
            with self.subTest(offsets=offsets):
                receiver = copy.deepcopy(sender)
                for field, offset in zip(receiver["layout"]["fields"], offsets):
                    field["offset"] = offset
                decoded = {field["name"]: wire[field["offset"]] for field in receiver["layout"]["fields"]}
                expected = "compatible" if decoded == intended else "incompatible"
                self.assertEqual(compare(sender, receiver, require_qnx=False).verdict, expected)
                self.assertEqual(compare(sender, receiver).verdict, "unknown")


if __name__ == "__main__":
    unittest.main()
