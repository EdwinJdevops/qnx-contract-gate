# QNX Contract Gate

Detect declared payload incompatibility before independently updating a client and a QNX resource manager.

An eight-byte command can still be wrong: exchanging two four-byte fields preserves total size while changing the operation a receiver observes. This project compiles actual layout probes, compares field/type/unit declarations, and reports the client/driver combinations a release policy should refuse or investigate.

**Current validation: host Linux fixtures only. QNX compilation, QNX target execution and live `devctl` integration have not been verified.** The host experiment exchanges bytes between separately compiled programs using command-line input. It does not communicate with a real driver or perform IPC. This project is not endorsed by QNX.

## Run the working demonstration

Use Python 3.10 or newer and GCC on Linux. No Python dependencies, account, network service or API key is needed for the host workflow. Run from this directory, using new output directories:

```bash
python3 -m qnx_contract_gate demo --out artifacts/demo
python3 -m unittest discover -s tests -v
```

The `Host contracts` GitHub Actions workflow runs these checks on a standard Ubuntu runner. It checks out the exact event revision and verifies the source manifest. It uses no QNX account secrets, vendor SDK archive, caches or uploaded Actions artifacts. Its results are explicitly host-only. This keeps routine project checks off a user's laptop; native QNX compilation still requires a separately licensed SDK setup.

The demonstration compiles six adapters and two C programs per adapter, records their actual layouts, evaluates nine old/new/repaired combinations, and checks three additional signedness, unit and missing-metadata cases. It produces `artifacts/demo/report.html`, `results.json`, raw captures and local build records.

For the deliberately reordered case, the sender intends channel 2 / setpoint 7 and the compiled receiver observes channel 7 / setpoint 2. The repaired layout restores the intended values. Both values are within the example's intended channel/setpoint domain; this fixture demonstrates silent reinterpretation, not an actual device incident.

## Compare releases

```bash
python3 -m qnx_contract_gate compare artifacts/demo/v1/capture.json artifacts/demo/reordered/capture.json --allow-fixture --out artifacts/reordered-check
```

That command deliberately returns exit 3. For a release matrix:

```bash
python3 -m qnx_contract_gate matrix --client old=artifacts/demo/v1/capture.json --driver broken=artifacts/demo/reordered/capture.json --driver repaired=artifacts/demo/repaired/capture.json --allow-fixture --out artifacts/release-matrix
```

It retains both the incompatible upgrade and the positive repaired control. Omit `--allow-fixture` for the normal QNX release gate. Host fixtures then return unknown, even if their declarations match.

| Exit | Meaning |
| --- | --- |
| 0 | Supported declared contracts match at the requested evidence level. |
| 2 | Invalid input, unavailable compiler, build failure or operational error. |
| 3 | A supported contract change was detected. |
| 4 | Evidence, target comparability or required metadata is insufficient. |

A matrix with any unknown cell returns 4; otherwise any incompatible cell returns 3. Output directories must be new. Existing files are never silently overwritten.

## QNX build path

This is implemented but **not executed here**, because `qcc` and a licensed QNX target are unavailable. Use your own properly licensed QNX SDP 8 installation. Load its environment script using its actual installation location before running these commands:

```bash
python3 -m qnx_contract_gate doctor
python3 -m qnx_contract_gate build --mode qnx --header fixtures/v1/protocol.h --variant gcc_ntox86_64 --out artifacts/qnx-v1
python3 -m qnx_contract_gate build --mode qnx --header fixtures/reordered/protocol.h --variant gcc_ntox86_64 --out artifacts/qnx-reordered
```

These compile the probe against the genuine `<devctl.h>` and produce QNX target executables; they do not execute those binaries on Linux. A non-QNX compiler cannot compile the native probe successfully. The AArch64 build variant is exposed as an option but has not been validated.

Deploy each produced `probe` to the licensed QNX target through your existing supported transfer method. Execute `./probe` on that target and retain stdout as that build's `raw.json`. Transfer the raw files back beside their corresponding host build records. Then:

```bash
python3 -m qnx_contract_gate record --raw artifacts/qnx-v1/raw.json --build-dir artifacts/qnx-v1 --out artifacts/qnx-v1/capture.json
python3 -m qnx_contract_gate record --raw artifacts/qnx-reordered/raw.json --build-dir artifacts/qnx-reordered --out artifacts/qnx-reordered/capture.json
python3 -m qnx_contract_gate compare artifacts/qnx-v1/capture.json artifacts/qnx-reordered/capture.json --out artifacts/qnx-upgrade-check
```

The record step checks local probe/source/header hashes against the build record. Captures and records remain operator-supplied; this is not remote attestation and cannot prove which binary generated a capture. Build hashing covers the primary source and adapter, not all transitive includes or the SDK.

See [the adapter interface](docs/adapter-interface.md), [readiness record](docs/readiness.md), [codelab](docs/codelab.md) and [evidence rationale](docs/evidence-rationale.md).

Version 0.1.1 fixes live output-limit enforcement and child-process cleanup. The three new regressions fail against 0.1.0 and pass after the fix. See the [11 December review](docs/review-2026-12-11.md) and the [commercial validation decision](docs/commercial-validation.md). This change does not establish native QNX validation or customer demand.

Version 0.1.2 fixes two input-parser defects found by the [bonus boundary tests](docs/bonus-validation.md). JSON inputs require UTF-8, with an optional UTF-8 BOM. The 53-test suite includes 120 field-permutation cases. Run the separate 16-by-16, 128-field schema experiment with:

```bash
python3 -m experiments.bonus_stress --out artifacts/bonus-stress
```

The experiment checks matching contracts, a declared-unit mismatch and the default rejection of insufficient native evidence. Its schema-only fixtures are not target measurements or a throughput benchmark.

Version 0.1.3 adds a 64-digit decimal integer parsing limit independent of Python's global setting. The current suite has 55 tests. The [14 December preflight](docs/preflight-2026-12-14.md) records the reproduced gap, 169 shape mutations and bounded UBSan checks of six host fixtures. Run `python3 -m experiments.preflight_audit --out artifacts/preflight`. [Submission copy](docs/submission.md) and a [recording sequence](docs/demo-recording.md) are prepared; neither is a completed entry or public video.

## Supported scope and limits

- One explicitly described fixed-layout payload per capture; initial focus is an in-place request/reply structure.
- Fixed-width integer fields with compiler-observed size, offset and type; explicit declared units.
- Strict comparison: changed fields, layouts, command values or units are incompatible. No implicit optional-field/extension policy is assumed.
- Missing units or opaque field types remain unknown. Field names and units do not establish complete semantic equivalence.
- Different target machines remain unknown. No cross-architecture compatibility is promised.
- No automatic header discovery, arbitrary C++ types, unions, pointers, flexible arrays, end-to-end behavior proof or safety certification.

The tool does not intercept traffic, deploy updates or alter device state. The included byte experiment only uses project-owned fixtures. Compiler commands are argv lists without a shell, with time and output limits; compiling untrusted code is still code execution, not a sandbox. The input parser bounds size and nesting and rejects duplicate keys, invalid layouts and nonfinite JSON. Reports escape operator-supplied text and load no scripts or remote resources. Linux is the tested host; Windows/macOS support is not claimed.

## Why QNX

QNX documents the `devctl` command's size/direction encoding and explicit responsibilities for message validation. Its current `DCMD_FSYS_STATVFS` documentation uses a separate message structure for compatibility. An older compatibility note also records structure-alignment incompatibility between historical compiler releases. Those sources support the problem class; they do not establish current customer demand or a QNX 8 defect. See [source details and dates](docs/evidence-rationale.md).

Library ABI checkers and existing QNX fault-testing tools are prior art. Our proposed contribution is the focused message-contract release matrix and its QNX evidence workflow. Novelty and adoption remain unverified.

MIT licensed. No QNX SDK, licence key, runtime image or vendor implementation is redistributed.
