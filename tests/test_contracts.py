from __future__ import annotations

import copy
import json
import tempfile
import unittest
from pathlib import Path

from qnx_contract_gate.contracts import MAX_BYTES, CaptureError, compare, read_json, validate


def fixture() -> dict:
    return {"schema_version": 1, "contract": "test.apply", "revision": "v1", "compiler": "test compiler",
            "target": {"os": "Linux", "release": "test", "machine": "x86_64", "byte_order": "little", "qnx": False},
            "transport": {"kind": "memory-fixture", "operation": "apply", "direction": "tofrom", "dcmd": None},
            "layout": {"size": 8, "alignment": 4, "fields": [
                {"name": "channel", "offset": 0, "size": 4, "type": "u32", "unit": "channel-id"},
                {"name": "setpoint", "offset": 4, "size": 4, "type": "u32", "unit": "raw"}]}}


class CompatibilityTests(unittest.TestCase):
    def setUp(self):
        self.left, self.right = fixture(), fixture()

    def result(self):
        return compare(self.left, self.right, require_qnx=False)

    def test_identical_contract_passes_with_explicit_fixture_mode(self):
        self.assertEqual(self.result().verdict, "compatible")

    def test_default_gate_never_passes_host_fixtures(self):
        self.assertEqual(compare(self.left, self.right).verdict, "unknown")

    def test_same_size_field_swap_is_incompatible(self):
        self.right["layout"]["fields"][0]["offset"] = 4
        self.right["layout"]["fields"][1]["offset"] = 0
        result = self.result()
        self.assertEqual(result.verdict, "incompatible")
        self.assertEqual({f.location for f in result.findings}, {"fields.channel.offset", "fields.setpoint.offset"})

    def test_default_gate_keeps_missing_native_evidence_unknown_even_for_known_fixture_defect(self):
        self.right["layout"]["fields"][1]["type"] = "i32"
        self.assertEqual(compare(self.left, self.right).verdict, "unknown")

    def test_signedness_change_is_incompatible(self):
        self.right["layout"]["fields"][1]["type"] = "i32"
        self.assertEqual(self.result().verdict, "incompatible")

    def test_units_change_is_incompatible(self):
        self.right["layout"]["fields"][1]["unit"] = "millivolts"
        self.assertEqual(self.result().verdict, "incompatible")

    def test_missing_unit_never_passes_even_when_both_are_missing(self):
        for obj in (self.left, self.right):
            obj["layout"]["fields"][1]["unit"] = None
        self.assertEqual(self.result().verdict, "unknown")

    def test_opaque_field_never_passes(self):
        self.right["layout"]["fields"][1]["type"] = "opaque"
        self.assertEqual(self.result().verdict, "unknown")

    def test_revision_label_alone_does_not_break_compatible_layout(self):
        self.right["revision"] = "new-release"
        self.assertEqual(self.result().verdict, "compatible")

    def test_machine_difference_is_unknown(self):
        self.right["target"]["machine"] = "aarch64"
        self.assertEqual(self.result().verdict, "unknown")

    def test_byte_order_difference_is_incompatible(self):
        self.right["target"]["byte_order"] = "big"
        self.assertEqual(self.result().verdict, "incompatible")

    def test_field_names_matter(self):
        self.right["layout"]["fields"][0]["name"] = "different_channel"
        self.assertEqual(self.result().verdict, "incompatible")

    def test_record_order_does_not_matter(self):
        self.right["layout"]["fields"].reverse()
        self.assertEqual(self.result().verdict, "compatible")

    def test_operation_change_is_incompatible(self):
        self.right["transport"]["operation"] = "reset"
        self.assertEqual(self.result().verdict, "incompatible")

    def test_native_claim_requires_matching_qnx_runtime(self):
        self.right["target"]["qnx"] = True
        with self.assertRaises(CaptureError):
            validate(self.right)

    def test_known_layout_mismatch_remains_detectable_with_missing_units(self):
        self.right["layout"]["fields"][0]["offset"] = 4
        self.right["layout"]["fields"][1]["offset"] = 0
        self.right["layout"]["fields"][1]["unit"] = None
        self.assertEqual(self.result().verdict, "incompatible")


class ValidationTests(unittest.TestCase):
    @staticmethod
    def synthetic_native():
        """Schema-only data, never labelled as a measured target capture."""
        obj = fixture()
        obj["target"].update(os="QNX", release="8.0.0", qnx=True)
        obj["transport"].update(kind="qnx-devctl", dcmd=(3 << 30) | (8 << 16) | 84)
        return obj

    def test_native_schema_without_build_record_cannot_pass_release_gate(self):
        obj = self.synthetic_native()
        self.assertEqual(compare(obj, copy.deepcopy(obj)).verdict, "unknown")

    def test_native_schema_rejects_wrong_size_hint(self):
        obj = self.synthetic_native()
        obj["transport"]["dcmd"] ^= 1 << 16
        with self.assertRaises(CaptureError):
            validate(obj)

    def test_native_schema_rejects_wrong_direction_hint(self):
        obj = self.synthetic_native()
        obj["transport"]["direction"] = "from"
        with self.assertRaises(CaptureError):
            validate(obj)

    def test_native_schema_rejects_older_runtime(self):
        obj = self.synthetic_native()
        obj["target"]["release"] = "7.1.0"
        with self.assertRaises(CaptureError):
            validate(obj)

    def test_build_record_mode_must_match_runtime(self):
        obj = fixture()
        obj["build"] = {"mode": "qnx", "variant": "gcc_ntox86_64", "compiler_version": "synthetic test record",
                        "binary_sha256": "0" * 64, "header_sha256": "0" * 64, "source_sha256": "0" * 64}
        with self.assertRaises(CaptureError):
            validate(obj)

    def test_rejects_invalid_shapes_and_bounds(self):
        cases = []
        def case(change):
            obj = fixture()
            change(obj)
            cases.append(obj)
        case(lambda obj: obj.update(schema_version=True))
        case(lambda obj: obj.update(extra="unknown"))
        case(lambda obj: obj.update(contract=""))
        case(lambda obj: obj["layout"].update(size=True))
        case(lambda obj: obj["layout"].update(alignment=3))
        case(lambda obj: obj["layout"].update(fields=[]))
        case(lambda obj: obj["layout"]["fields"][0].update(offset=-1))
        case(lambda obj: obj["layout"]["fields"][0].update(offset=8))
        case(lambda obj: obj["layout"]["fields"][0].update(offset=4))
        case(lambda obj: obj["layout"]["fields"][0].update(size=8))
        case(lambda obj: obj["layout"]["fields"][0].update(type="u16"))
        case(lambda obj: obj["layout"]["fields"][0].update(type=[]))
        case(lambda obj: obj["layout"]["fields"][0].update(name="setpoint"))
        case(lambda obj: obj["layout"]["fields"][0].update(name="bad.name"))
        case(lambda obj: obj["layout"]["fields"][0].update(unit=""))
        case(lambda obj: obj["transport"].update(direction=[]))
        case(lambda obj: obj["transport"].update(dcmd=123))
        case(lambda obj: obj["target"].update(qnx="false"))
        case(lambda obj: obj["target"].update(os="QNX"))
        for obj in cases:
            with self.subTest(obj=obj):
                with self.assertRaises(CaptureError):
                    validate(obj)

    def test_duplicate_keys_are_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "capture.json"
            path.write_text('{"schema_version":1,"schema_version":1}')
            with self.assertRaises(CaptureError):
                read_json(path)

    def test_nonfinite_json_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "capture.json"
            path.write_text('{"value":NaN}')
            with self.assertRaises(CaptureError):
                read_json(path)

    def test_oversized_capture_is_rejected_before_parsing(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "capture.json"
            path.write_bytes(b" " * (MAX_BYTES + 1))
            with self.assertRaises(CaptureError):
                read_json(path)

    def test_deep_json_is_rejected_without_traceback(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "capture.json"
            path.write_text('{"x":' + '[' * 2000 + '0' + ']' * 2000 + '}')
            with self.assertRaises(CaptureError):
                read_json(path)

    def test_malformed_json_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "capture.json"
            path.write_text('{"missing":')
            with self.assertRaises(CaptureError):
                read_json(path)

    def test_depth_markers_in_strings_are_not_counted(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "capture.json"
            value = {"quoted": '[{\\"' * 100}
            path.write_text(json.dumps(value))
            self.assertEqual(read_json(path), value)

    def test_huge_integer_input_is_rejected_without_traceback(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "capture.json"
            path.write_text('{"x":' + '1' * 5000 + '}')
            with self.assertRaises(CaptureError):
                read_json(path)

    def test_all_single_field_type_mutations_do_not_pass(self):
        for name in ("channel", "setpoint"):
            left, right = fixture(), fixture()
            next(field for field in right["layout"]["fields"] if field["name"] == name)["type"] = "i32"
            with self.subTest(field=name):
                self.assertEqual(compare(left, right, require_qnx=False).verdict, "incompatible")


if __name__ == "__main__":
    unittest.main()
