# Adapter interface, schema 1

The tool needs an adapter header because it cannot infer application-level units or the meaning of every driver message. Existing fixture headers are complete runnable examples. They are not vendor headers or native test results.

The header must define `qcg_payload`, `QCG_CONTRACT`, `QCG_REVISION`, `QCG_OPERATION`, `QCG_DIRECTION`, `QCG_DCMD` and `QCG_FIELDS(X)`.

| Item | Meaning |
| --- | --- |
| `qcg_payload` | The C structure being sent or received. |
| `QCG_CONTRACT` | A stable, manually assigned identity shared by client/driver builds. |
| `QCG_REVISION` | A descriptive release label; changing the label alone does not imply incompatibility. |
| `QCG_OPERATION` | Logical operation identity. |
| `QCG_DIRECTION` | The declared native direction: `to`, `from` or `tofrom` for supported payloads. |
| `QCG_DCMD` | The real command macro from the interface header, evaluated only in QNX mode. |
| `QCG_FIELDS(X)` | Calls `X(field_name, unit_string)` for each supported field. Use a null unit only to explicitly report missing metadata. |

The probe obtains the actual C field type with `_Generic` and computes `sizeof`, `_Alignof` and `offsetof`. Adapter order does not substitute for actual field offsets. Fixed-width signed/unsigned 8/16/32/64-bit integer fields are supported. Other field types are opaque and cannot produce a compatibility pass. A native capture's command size hint must equal the fixed payload size. Variable payloads and command formats that intentionally use a different size hint are outside this version's scope.

Headers and compiler executables are trusted build inputs. Build records hash the primary adapter and probe; they do not capture a complete dependency closure. A lying adapter, forged capture, compromised compiler or forged build record is not detected by these hashes. Semantic equivalence beyond declared field names and units is not proven.

Capture schema validation rejects unknown keys, duplicate field names, overlapping fields, impossible widths, out-of-bounds offsets, inconsistent command hints and contradictory platform claims. Extra bytes used for structure padding are permitted and not interpreted as additional fields.

Write JSON captures as UTF-8. An optional UTF-8 byte-order mark is supported. Other encodings and non-finite numeric results are rejected before schema validation.
