# Devpost submission copy

Prepared 14 December 2026. Draft only; no completed submission or public video exists.

**Name:** QNX Contract Gate. **Category:** Developer Tooling & Host Tools.

**Tagline:** Catch declared message-layout changes before independently releasing a client and a QNX resource manager.

## Inspiration

An eight-byte payload can remain eight bytes while its meaning changes. If a client and resource manager disagree about field order, the receiver can interpret valid bytes as a different operation. Checking only total size misses that case.

We wanted a small release check that explains which combinations disagree, keeps a repaired release as a positive control, and refuses to invent evidence when metadata or target captures are missing.

## What it does

QNX Contract Gate compares declared fixed-payload contracts across client and resource-manager releases. It checks compiler-observed field offsets, widths, integer types, alignment, byte order, declared units, and command/direction metadata. It produces JSON and an offline HTML report explaining each changed field.

Its Linux demonstration compiles separate sender and receiver programs. The old sender intends channel 2 and setpoint 7; a reordered receiver observes channel 7 and setpoint 2 despite the unchanged eight-byte size. Restoring the layout restores the intended values. Signedness, declared-unit changes and missing metadata have separate controls.

This is a host memory experiment, not IPC, a device incident or a QNX runtime demonstration.

## How we built it

The host implementation uses Python's standard library and C11 compiler probes. There is no hosted service or Python package dependency. A 16-by-16 matrix supports independently released clients and resource managers. Exit codes distinguish declared compatibility, incompatibility, insufficient evidence and operational failure.

The QNX branch uses `qcc` and the genuine `<devctl.h>`. Its probe has a QNX compiler guard and records runtime metadata. Hashes link local primary source, adapter and binary files to a build record. Records are operator-supplied, not remote attestation or a full SDK inventory.

GitHub Actions verifies source fingerprints and runs host tests, matrix controls, malformed-input checks and C fixture checks on each revision.

## QNX connection reviewers can inspect

- `native/probe.c`: `QCG_EXPECT_QNX`, genuine `<devctl.h>` and `QCG_DCMD` capture.
- `fixtures/v1/protocol.h`: payload, explicit field declarations and `__DIOTF` command.
- `qnx_contract_gate/workflow.py`: `qcc` build branch and build-record checks.
- `qnx_contract_gate/contracts.py`: fixed-payload devctl size/direction validation and conservative evidence handling.
- `docs/evidence-rationale.md`: official references and prior art.

These establish the intended QNX integration, **not a successful QNX build or target run**. The default release gate returns unknown for host fixtures, including matching layouts.

## Challenges and lessons

We reproduced and corrected process-output and descendant-cleanup failures, an alternate-encoding nesting bypass, nonfinite-number acceptance, and dependence on Python's global integer conversion setting. The latest suite has 55 tests, including every permutation of a five-field contract.

The bounded audit rejects 167 malformed shapes and retains two supported missing-unit cases as unknown. Six project-owned C fixtures completed the defined undefined-behavior-instrumented corpus without diagnostics. These results cover this host implementation; they do not certify safety or prove all defects have been found.

## Current limitations

QNX compilation, target execution and live `devctl` integration remain unverified. Account access currently prevents completing the licensed SDK setup. Native instructions are implemented paths awaiting execution.

Only explicitly declared fixed integer payloads are supported. Omitted declarations and full behavioral semantics cannot be inferred. Compilers, headers and operators are trusted. Windows/macOS are unvalidated.

Customer adoption, willingness to pay, time saved and uniqueness have not been established. ABI checking is prior art. Our proposed distinction is the focused client/resource-manager release matrix with declared-unit checks and visible evidence levels.

## What's next

Obtain genuine QNX 8 captures; reproduce the mismatch through a project-owned client/resource manager; then integrate one external adapter and compare effort and coverage with existing ABI tooling. Continue the standalone tool only if those results justify maintaining it.

## Form assets

Repository: https://github.com/EdwinJdevops/qnx-contract-gate

Build/run instructions: `README.md`. Tested host: Linux, Python 3.12 and GCC; documented minimum Python 3.10. Intended native target: QNX 8.0 x86_64 using qcc variant `gcc_ntox86_64`, not yet executed. AArch64 is exposed but unvalidated.

Public YouTube URL: **not available**. Use `docs/demo-recording.md`; never enter a fabricated or unrelated link.

Bonus: `docs/codelab.md` is a host exercise with unexecuted native steps. Do not call it a demonstrated QNX-native tutorial.

Do not claim submission until a confirmation page is visible. If asked about development assistance, disclose it accurately; do not claim this was built without AI assistance.
