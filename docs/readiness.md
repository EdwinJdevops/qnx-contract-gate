# Submission readiness, 14 December 2026

This file records evidence status, not a promise of eligibility or an award.

| Gate / criterion | Current evidence | Status |
| --- | --- | --- |
| Developer Tooling & Host Tools fit | Implemented declared payload checker with a QNX build mode. | Scope fits the proposed category; organizer assessment remains external. |
| Technological Implementation | Compiler-backed Linux memory fixture, release matrix, negative controls and input tests. | Host portion verified; native portion open. |
| Design | CLI from capture/build to matrix and offline HTML report. | Working host workflow. |
| Potential Impact | Official compatibility documentation and a reproducible mismatch. | Problem class evidenced; customer demand not verified. |
| Innovation & AI Creativity | Focused QNX message-contract workflow; prior art documented. | Differentiation proposed; uniqueness not verified. |
| QNX 8.0 evidence | Licence was accepted and deployed on 4 December. The recovered workspace has no QNX compiler or target. | Open. No QNX compilation or runtime claimed. |
| Public repository | [EdwinJdevops/qnx-contract-gate](https://github.com/EdwinJdevops/qnx-contract-gate) created on 11 December. | Source publication and hosted test results are checked separately from native proof. |
| Open-source licence | MIT `LICENSE` at repository root. | Prepared. |
| Reproducible instructions | README, codelab, tests, raw host captures. | Host reproduction verified. Native instructions unexecuted. |
| English submission | Documentation in English. | Prepared material; Devpost form not completed. |
| Public YouTube video under three minutes | No video recorded or uploaded. | Open. |
| Selected category and completed form | No signed-in Devpost form inspected this turn. | Open. |
| Bonus codelab | Host codelab included. | Native QNX tutorial validation still needed before bonus claim. |

The [official rules](https://qnx.devpost.com/rules) remain authoritative. The previously recorded submission-update URL could not be fetched on 14 December; do not rely on it as newly verified guidance. The public repository is available, but native proof, public video and final submission remain open. See the [current preflight](preflight-2026-12-14.md), [form copy](submission.md) and [recording sequence](demo-recording.md).

The official deadline rechecked on 11 December is **15 December 2026, 2 p.m. EST / 8 p.m. Africa/Lagos**. This is not an 11 December submission deadline.

The rules explicitly permit host-based tools that meaningfully support QNX software. A native runtime is therefore not a universal requirement for every host-tool entry. Our stricter native-evidence gate is a project quality decision: compiler-observed QNX layouts and a live client/resource-manager experiment would make this project's specific claims more defensible. Current host results must remain labeled as host fixtures. The organizers retain eligibility decisions.

Immediate native gate: install/activate SDP 8, establish a permitted target path, build probes with the actual SDK, run and capture on QNX 8.0, then reproduce the mismatch through a project-owned resource manager and `devctl` client. That client/resource-manager integration has not been implemented in this checkpoint; it must be compiled and tested against actual SDK headers rather than mocked.

Host reliability review: 47 tests pass after reproducing and fixing three process-runner failures. This does not close the native, commercial, video or submission gates. Historical evidence under `host-20261204` remains the 0.1.0 checkpoint; current review evidence is under `review-20261211`.

The subsequent 0.1.2 boundary review has 53 passing tests and closes two reproduced input-parser defects. It additionally checks every permutation of a five-byte test contract and three 256-pair, 128-field schema matrices. See [the bounded scope and raw evidence](bonus-validation.md). These results do not close the QNX SDK/runtime or external-customer gates.

After the native gate, prioritize one useful external adapter and a real QNX engineer's reproduction over extra dashboards or speculative features. Do not send outreach or publish unreviewed claims without the user's authorization.
