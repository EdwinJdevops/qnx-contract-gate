# Reproduce a same-size message incompatibility

This codelab's executed portion runs on Linux. It is not evidence that the software has run on QNX.

From the source root:

```bash
python3 -m qnx_contract_gate demo --out artifacts/codelab
```

Open `artifacts/codelab/report.html`. Locate `v1 → reordered`. The actual sender and receiver binaries agree on eight total bytes but assign different offsets to `channel` and `setpoint`. The intended channel is 2; the receiver observes 7. The corresponding setpoint changes from intended 7 to observed 2.

Inspect `artifacts/codelab/v1/raw.json` and `artifacts/codelab/reordered/raw.json`. These values were emitted by compiled probes using `offsetof`; the comparison engine does not assign offsets from header text.

Now locate `v1 → repaired`. The new release label remains distinct, but restoring the actual layout restores the intended operation. The checker allows this declared contract. A checker that simply rejected every new release would fail this positive control.

Next inspect `v1 → signed`, `v1 → units`, and `v1 → unknown`. They respectively show a representation change, a declared semantic-unit change, and insufficient metadata. Units are declarations, not facts inferred by the compiler.

Try the normal gate against a matching host fixture:

```bash
python3 -m qnx_contract_gate compare artifacts/codelab/v1/capture.json artifacts/codelab/repaired/capture.json --out artifacts/codelab-native-gate
```

It returns exit 4, because Linux fixture captures cannot satisfy the native QNX evidence gate. Only use `--allow-fixture` when intentionally exploring host fixtures.

For the genuine QNX workflow, follow the README's native build and record steps with an appropriately licensed SDK and target. Those steps have not yet been executed by this project. Do not submit this host codelab as a demonstrated QNX-native tutorial until its native steps have been validated.
