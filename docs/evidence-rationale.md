# Evidence and decision rationale

Read on 4 December 2026. The distinction between a documented problem class, our experiment, and market demand is intentional.

1. [QNX 8.0: Handling devctl messages](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.resmgr/topic/messages_HANDLING_devctl.html) documents command class/code, direction and payload-size hints. A matching total size does not encode field identities. This supports the same-size field-change hypothesis; it does not establish a vendor defect.
2. [QNX 8.0: DCMD_FSYS_STATVFS](https://qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.devctl/topic/fsys/dcmd_fsys_statvfs.html) explicitly uses a message structure for compatibility between 32-bit and 64-bit programs. It demonstrates why native layout and wire representation deserve separate treatment. It does not mean our tool supports QNX 8 targets running 32-bit applications.
3. [QNX 6.3/6.2.1 compatibility note](https://get.qnx.com/developers/docs/6.3.2/momentics/compatibility/about.html), edition 17 August 2007, records a historical alignment change that could make structures exchanged between old and new binaries incompatible. This is historical evidence only, not a current QNX 8 incident or frequency estimate.
4. [QNX qcc reference](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.utilities/topic/q/qcc.html) documents compiler variants, version reporting and standard-selection options. The native build path uses this interface but has not run without a licensed SDK.
5. [QNX uname reference](https://qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.lib_ref/topic/u/uname.html) supports the target metadata capture. A platform string alone is not trusted attestation.

Our current experiment: GCC compiled separate versions of an eight-byte message and independent sender/receiver programs. Reordered layouts produce a different receiver interpretation. Restored layouts recover the intended values. Signedness and unit differences are checked separately; a single positive-value sample cannot prove complete behavior equivalence.

We have not measured failure frequency, deployment cost, engineering hours saved, production incident counts, adoption or willingness to pay. Do not invent these metrics. Next validation is a genuine QNX run followed by one external reproduction and adapter integration.

Prior art includes [ABI Compliance Checker](https://github.com/lvc/abi-compliance-checker), [Deadline Lab](https://github.com/Whyme-Labs/deadline-lab), [qshim](https://devpost.com/software/qshim) and QNX's own recovery/analysis tooling. We have not independently reproduced those projects. No claim of being the first ABI checker or first QNX testing tool is justified.

Continuation after the hackathon should depend on evidence: establish a useful external adapter, measure integration effort, compare coverage with existing ABI tools, then choose either integration with existing tooling or a small maintained standalone tool. Avoid adding a hosted service, AI component or cloud dependency without a demonstrated need.
