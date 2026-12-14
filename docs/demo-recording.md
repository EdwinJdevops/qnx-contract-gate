# Record the working host demonstration

Target length: about two minutes. Record the actual Linux workflow and report. Exclude account pages, private paths, vendor logos, unrelated tabs, music and third-party assets. Do not depict a QNX target that has not run.

From the repository root, using a new directory:

```bash
python3 -m qnx_contract_gate demo --out artifacts/recording-demo
```

Open `artifacts/recording-demo/report.html`. This is a shot list, not an existing recording.

| Time | Show | Narration / caption |
| --- | --- | --- |
| 0:00–0:15 | Actual demo command and result | “An eight-byte message can stay eight bytes while its fields change meaning. This demonstration of QNX Contract Gate runs on Linux.” |
| 0:15–0:45 | `v1 → reordered`, then C observations | “These separately compiled C programs disagree. Channel 2 and setpoint 7 become channel 7 and setpoint 2. The checker identifies both changed offsets.” |
| 0:45–1:05 | `v1 → repaired`, signed/unit/unknown rows | “Restoring the layout passes the positive control. Signedness and declared units are separate checks. Missing metadata remains unknown.” |
| 1:05–1:30 | Default compare below, actual exit code | “A matching Linux layout cannot substitute for native evidence. The default QNX release gate returns unknown.” |
| 1:30–1:50 | Actual tests and own source | “Host tests and negative controls run in public CI. The native probe uses the real devctl header and qcc path. Native steps remain unverified.” |
| 1:50–2:05 | Report footer and limitations | “This covers declared fixed payloads, not behavioral or safety certification. Next is genuine QNX capture and live client/resource-manager validation.” |

Default gate command, expected exit 4:

```bash
python3 -m qnx_contract_gate compare artifacts/recording-demo/v1/capture.json artifacts/recording-demo/repaired/capture.json --out artifacts/recording-gate
echo $?
```

Show the actual result and keep the host-only notice readable. If native evidence is obtained before recording, show that real run and retain its logs. The video still needs recording, review and public YouTube upload; neither this script nor a local report is a public video URL.
