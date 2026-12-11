"""Offline HTML; all capture-supplied text is escaped, and no scripts are loaded."""

from __future__ import annotations

from collections import Counter
from html import escape
from pathlib import Path
from typing import Any


def render(report: dict[str, Any], destination: Path) -> None:
    results = report["comparisons"]
    counts = Counter(result["verdict"] for result in results)
    cards = "".join(f'<div class="card"><strong>{counts[key]}</strong><span>{key}</span></div>'
                    for key in ("compatible", "incompatible", "unknown"))
    rows = []
    for result in results:
        name = f'{result["sender"]} → {result["receiver"]}'
        notes = "".join(
            f'<li><code>{escape(item["location"])}</code>: '
            f'{escape(str(item["sender"]))} → {escape(str(item["receiver"]))}. '
            f'{escape(item["reason"])}</li>' for item in result["findings"])
        rows.append(f'<tr><td>{escape(name)}</td><td>{escape(result["verdict"])}</td>'
                    f'<td>{escape(result["evidence"])}</td><td><ul>{notes}</ul></td></tr>')
    observed_rows = []
    for item in report.get("observations", []):
        name = f'{item["sender"]} → {item["receiver"]}'
        observed_rows.append(f'<tr><td>{escape(name)}</td><td><code>{escape(item["wire_hex"])}</code></td>'
                             f'<td>{escape(str(item["intended"]))}</td><td>{escape(str(item["observed"]))}</td></tr>')
    observation_table = ""
    if observed_rows:
        observation_table = ('<h2>Separately compiled C sender and receiver observations</h2>'
                             '<p>Raw bytes are exchanged as hexadecimal command-line input. This is a memory experiment, not IPC.</p>'
                             '<div class="scroll"><table><thead><tr><th>Pair</th><th>Bytes</th><th>Intended</th><th>Observed</th>'
                             '</tr></thead><tbody>' + "".join(observed_rows) + '</tbody></table></div>')
    input_table = ""
    if report.get("inputs"):
        input_rows = "".join(f'<tr><td>{escape(item["role"])}</td><td>{escape(item["label"])}</td>'
                             f'<td><code>{escape(item["sha256"])}</code></td></tr>' for item in report["inputs"])
        input_table = ('<h2>Input capture fingerprints</h2><div class="scroll"><table><thead><tr>'
                       '<th>Role</th><th>Label</th><th>SHA-256</th></tr></thead><tbody>' + input_rows + '</tbody></table></div>')
    document = '''<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>''' + escape(report["title"]) + '''</title><style>
:root{color-scheme:light;--ink:#172b34;--muted:#4c626e;--accent:#08715e}
*{box-sizing:border-box}body{margin:0;background:#f2f5f6;color:var(--ink);font:16px/1.55 system-ui,sans-serif}
main{max-width:1200px;margin:auto;padding:40px 24px}h1{font-size:clamp(1.7rem,4vw,2.7rem);line-height:1.15;max-width:900px}
.eyebrow{color:var(--accent);font-weight:700;letter-spacing:.08em;font-size:.8rem;text-transform:uppercase}
.notice{padding:16px 20px;background:#fff3cf;border-left:4px solid #bf8700;max-width:950px}
.cards{display:flex;gap:16px;flex-wrap:wrap;margin:28px 0}.card{padding:18px 24px;background:white;min-width:180px;border:1px solid #d9e1e5;border-radius:8px}
.card strong{display:block;font-size:2rem}.card span{color:var(--muted)}.scroll{overflow:auto;background:white;border:1px solid #d9e1e5;border-radius:8px}
table{width:100%;border-collapse:collapse;font-size:.9rem}th,td{text-align:left;vertical-align:top;padding:14px;border-bottom:1px solid #e3e9ec}
th{background:#e7eff0}code{font: .85rem ui-monospace,monospace;overflow-wrap:anywhere}ul{margin:0;padding-left:18px}li+li{margin-top:8px}
footer{margin-top:32px;color:var(--muted);max-width:900px}h2{margin-top:36px;font-size:1.25rem}@media(max-width:600px){main{padding:24px 14px}.card{min-width:0;flex:1;padding:12px}.card span{font-size:.8rem}}
</style><main><p class="eyebrow">QNX Contract Gate · Evidence report</p><h1>''' + escape(report["title"]) + '''</h1>
<p class="notice">''' + escape(report["scope"]) + '''</p><div class="cards">''' + cards + '''</div>
<h2>Declared contract comparisons</h2><div class="scroll"><table><thead><tr><th>Sender → receiver</th><th>Verdict</th><th>Evidence</th><th>Explanation</th></tr></thead><tbody>''' + "".join(rows) + '''</tbody></table></div>''' + observation_table + '''
''' + input_table + '''<footer>A compatible result covers only the declared, supported fixed-payload contract. It is not runtime, behavioral or safety certification. Captures and build records are operator-supplied evidence, not remote attestation. The evidence label remains visible even when all declarations match.</footer></main></html>'''
    with destination.open("x", encoding="utf-8") as stream:
        stream.write(document)
