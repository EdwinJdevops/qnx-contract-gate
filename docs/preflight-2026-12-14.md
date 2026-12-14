# Preflight review, 14 December 2026

## Results

Recovered revision `8ee1b6a96ec8fbe88dd41e943b7faa9f58074b2a` matched all 108 recorded fingerprints. Its public Actions run was successful. All 53 existing tests passed on this Linux host before the change.

The generic JSON reader depended on Python's global integer conversion guard. With `-X int_max_str_digits=0`, it accepted a 5,000-digit decimal integer. The 1 MiB input limit remained active; schema ranges still prevented that number from becoming a valid size or command. This is parser hardening, not a demonstrated compatibility-pass bypass, code execution or vendor vulnerability.

Version 0.1.3 adds a 64-digit limit before conversion. Both new tests fail before the fix and pass afterward. All 55 tests pass. Positive/negative 64-digit integers pass the generic reader; 65 digits fail. Schema ranges remain stricter.

`experiments/preflight_audit.py` performs 169 deterministic shape mutations: 167 malformed captures rejected, two supported null-unit inputs correctly unknown, zero unexpected exceptions in the corpus.

The experiment compiles probe and byte programs for six own fixtures with GCC undefined-behavior instrumentation. Thirty valid decodes and thirty malformed-hex invocations, plus probe runs and self-roundtrips, produce no UBSan diagnostics in this corpus. This is not proof for other inputs or targets.

The compiler-backed host demo still meets all 12 expected comparisons. Historical permutations and matrices remain explicitly schema/host evidence. Logs: `evidence/preflight-20261214`.

## Unresolved boundaries

- No QNX compiler, runtime or live devctl result. The dashboard requires sign-in; the previous secure sign-in was rejected. Current credentials must be supplied through the secure form.
- Compilers and headers execute trusted local code. Time/output limits are not isolation.
- Operator-supplied build records/captures are forgeable. Hashes do not authenticate a remote target or prove which binary emitted JSON.
- Loading and report fingerprinting use separate file reads. Keep captures immutable during runs. Atomic read-and-fingerprint snapshots remain future hardening. This is a code-review observation, not a reproduced exploit.
- Omitted fields and full behavioral semantics cannot be inferred. A compatible declaration is not deployment authorization for a safety-critical system.
- No customer interview, external QNX reproduction, adoption or willingness-to-pay evidence. Commercial validation and uniqueness remain open.

## Submission position

The public MIT repository, Linux workflow, instructions and English copy are prepared. Genuine QNX evidence, public YouTube video and completed Devpost entry remain open. The stricter native gate is our evidence decision, not a universal requirement for all host-tool entries.

The [official rules](https://qnx.devpost.com/rules), rechecked today, set the deadline at 15 December 2026, 2 p.m. EST / 8 p.m. Africa/Lagos. Developer Tooling & Host Tools permits meaningful host support for QNX; identify the relevant source and functionality. Required assets include a public licensed repository, build/run instructions, English description, one category and public YouTube demonstration under three minutes. Implementation, design, impact and innovation have equal weight. Maintain evaluation access through 29 January 2027. Organizers decide eligibility and scores.

Prepared [form copy](submission.md) and [recording sequence](demo-recording.md) do not constitute a submission or native validation.
