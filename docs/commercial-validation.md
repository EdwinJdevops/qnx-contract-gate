# Commercial decision: evidence before a product claim

Reviewed on 11 December 2026. **Commercial validation is open.** No customer interview, external adoption, paid pilot or willingness to pay has been verified for this project. Public documentation supports a problem class; it cannot substitute for a buyer's evidence.

## What is established

QNX documents that a `devctl` command packs class, subtype, direction and a payload-size hint. These bits do not encode field identities or units. QNX's `DCMD_FSYS_STATVFS` documentation also describes a separate message structure to preserve representation compatibility. Our separately compiled Linux fixtures demonstrate the narrower mechanism: an unchanged eight-byte size can accompany a field reorder that changes the receiver's interpretation.

This does not establish a QNX defect, current incident frequency, financial loss, or an unmet commercial need.

## Strongest objection

ABI Compliance Checker already documents detection of field order, size and type changes. Libabigail's `abidiff` analyzes ELF ABI differences using available debug information. Detecting reordered fields is established prior art. We have not run a comparative benchmark against either tool and must not claim they fail on our example.

The proposed distinction is the explicit client/resource-manager release matrix, `devctl` command checks, declared units and conservative unknown results when evidence is missing. That is a workflow hypothesis, not a proven unique invention. Units require maintained declarations; this tool cannot infer that unchanged code now means a different physical quantity. A small script, existing ABI tool or explicitly versioned wire protocol may be sufficient for a team.

## Narrow buyer hypothesis

A QNX team independently releases a resource manager and one or more clients, retains native fixed-layout payloads, and must review several deployed version combinations. The relevant user would be the engineer who owns that compatibility decision. We have not identified a willing buyer or established that this release pattern creates significant unserved work in a particular organization.

The tool remains an offline check and review report. Do not add accounts, a hosted control plane, billing, AI calls or fleet deployment until this hypothesis is supported. An explicit versioned/serialized protocol may be the better engineering fix; this checker must not discourage one.

## Evidence required to continue commercially

Obtain a consenting engineer's real, shareable contract or a sanitized reproduction. Identify their existing review process, the change it missed or the work it requires, and the alternative they would otherwise use. Evaluate the same change set with the current approach, an existing ABI tool where applicable, and Contract Gate. Record actual setup/review effort and false positives without inventing ROI.

A meaningful next signal is that the engineer independently reproduces the result and chooses to integrate it into an actual release review. A commercial signal additionally requires an explicit buying discussion or pilot commitment from someone able to make that decision. Interest, praise and a hackathon score are weaker signals. No outreach has been sent as part of this checkpoint.

Continue only if the comparison exposes a useful gap that justifies maintaining another tool. Otherwise integrate a small adapter with existing tooling or stop the standalone product effort. Do not claim first-of-its-kind status or a defensible business before this evidence exists.

## Competition and licensing boundary

The selected category is Developer Tooling & Host Tools. The rules allow host tools with a meaningful QNX connection and require a public, open-source repository, reproducible instructions and a public YouTube demonstration under three minutes. The deadline is 15 December 2026 at 8 p.m. Nigeria time. QNX-specific build/runtime evidence and the final submission remain open.

Our MIT licence covers our own source. It does not grant rights to redistribute the QNX SDK, licence material or runtime, and it does not convert the user's non-commercial QNX licence into a commercial licence. Commercial use must be checked against the applicable vendor terms before proceeding.

## Primary references checked

- [QNX 8.0: Handling devctl messages](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.resmgr/topic/messages_HANDLING_devctl.html)
- [QNX 8.0: DCMD_FSYS_STATVFS](https://qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.devctl/topic/fsys/dcmd_fsys_statvfs.html)
- [ABI Compliance Checker: detectable compatibility changes](https://lvc.github.io/abi-compliance-checker/)
- [Libabigail: abidiff](https://sourceware.org/libabigail/manual/abidiff.html)
- [Official QNX Global Hackathon rules](https://qnx.devpost.com/rules)
- [QNX non-commercial development agreement landing page](https://www.qnx.com/nc_qdl)
