# Bonus boundary validation: 11 December 2026

Version 0.1.2. All evidence in this review is host-side. No QNX compilation, target execution, live `devctl`, customer demand or production certification is established by it.

## Reproduced parser defects

The 0.1.1 reader scanned raw bytes for nesting depth, then passed those bytes to Python's JSON decoder. The decoder also accepted UTF-16 and UTF-32. For a property name containing an escaped quote, that encoding difference caused the byte scanner to lose track of quoting. A document with 24 nested arrays was accepted in six UTF-16/32 encodings despite the configured sixteen-level limit. The same deeply nested UTF-8 document was correctly rejected.

The reader rejected literal non-finite constants, but `1e309` and `-1e309` were converted to floating-point infinities and accepted by `read_json`. This contradicted its finite-number policy. It did not establish that an invalid capture could pass the later schema or release gate.

Both defects are in Contract Gate's input reader. The pre-fix test log records eight failing subcases across these two defects. The other boundary and permutation checks already passed before the fix.

The reader now accepts UTF-8, optionally with a UTF-8 BOM, and uses the same decoded text for scanning and parsing. It rejects floating-point overflow and keeps the original byte-size limit. UTF-16/32 support is deliberately excluded. Unicode text and escaped syntax remain supported in UTF-8.

## Boundary and oracle results

The complete suite has 53 passing tests. The new tests cover:

- Six alternate encodings of the crafted over-depth document: rejected.
- Positive and negative exponent overflow: rejected.
- UTF-8 BOM, Unicode and escaped quote/bracket characters: preserved.
- Exactly sixteen nesting levels: accepted; seventeen: rejected.
- Exactly 1,048,576 bytes: accepted by the JSON reader; one additional byte: rejected. The capture schema still applies after reading.
- All 120 permutations of a five-byte, five-field `u8` schema fixture: verdicts matched an independent decoder indexing actual byte values. The identity permutation was compatible; the other 119 were incompatible in explicit fixture mode. The default release gate stayed unknown for every permutation because native evidence was absent.

This is exhaustive only for those 120 permutations, not for every possible message, type or input.

## Matrix experiment

`python3 -m experiments.bonus_stress --out artifacts/bonus-stress` runs three CLI experiments. Each has sixteen clients, sixteen drivers and 128 fields per contract. These are the tool's supported matrix/field limits exercised with schema fixtures. No compiler or hardware result is implied by their metadata.

| Case | Compatible | Incompatible | Unknown | CLI exit |
| --- | ---: | ---: | ---: | ---: |
| Matching contracts, fixture mode | 256 | 0 | 0 | 0 |
| One driver with a different declared unit | 240 | 16 | 0 | 3 |
| Same inputs, default native-evidence requirement | 0 | 0 | 256 | 4 |

The experiment checks exit status, every verdict's evidence label and the aggregate counts. It retains generated input files, actual commands, stdout/stderr, full result JSON and HTML reports. This is functional capacity testing at a bounded configuration; it does not measure performance, simulate a deployed fleet or validate QNX runtime behavior.

Raw local evidence is under `evidence/bonus-20261211`. The GitHub Actions workflow repeats the unit tests and matrix experiment on its Ubuntu runner. Use the relevant commit's actual run result before calling that hosted check successful.
