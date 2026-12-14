# Security and evidence boundary

This project is a development tool, not an enforcement component or safety system.

Untrusted JSON inputs have a 1 MiB limit, sixteen-level nesting limit and explicit layout validation. Generated HTML escapes supplied text, contains no scripts, and has no external assets. Files are created exclusively; selecting an existing output fails.

Capture and build-record JSON must use UTF-8; an optional UTF-8 byte-order mark is accepted. UTF-16/32 input is unsupported. The size check counts original file bytes, then depth scanning and JSON decoding use the same decoded text. Explicit non-finite constants and numeric literals that overflow Python's finite floating-point range are rejected. These requirements close the alternate-encoding depth bypass and numeric-overflow acceptance reproduced in the 0.1.1 input parser.

Decimal integer tokens have a project-owned limit of 64 digits, excluding a minus sign, checked before conversion. This remains active when Python's process-wide integer conversion limit is disabled. Schema-specific numeric ranges still apply. Version 0.1.2 relied on the interpreter configuration for this conversion guard; a 5,000-digit token was accepted by its generic JSON reader when that guard was disabled. This was unnecessary parsing work, not a demonstrated compatibility-gate bypass or remote exploit. The overall 1 MiB input limit already applied.

Compilers, adapter headers, target operators and build records are trusted. Compilation and the demonstration execute local code. Time/output limits do not form a resource sandbox, and compiler output may contain local paths. The C byte experiment exchanges only fixed-size initialized object bytes and never touches a device.

The POSIX process runner reads merged stdout/stderr through a pipe and stops when captured output exceeds its configured byte limit. It retains at most that limit plus one byte; it no longer spools unbounded output to a temporary file. A monotonic deadline covers the parent and inherited output descriptors. Remaining members of the command's fresh process group are killed on return or failure. A process that creates a separate session can escape this cleanup. CPU, address space, file writes and network access are not restricted. Linux process-group regressions are tested; Windows support is not provided by this runner.

SHA-256 links local primary inputs and binaries to a record. It does not attest the compiler, cover the full SDK dependency closure, authenticate a remote target or prove which executable produced submitted JSON. A forged capture and record can defeat an operator who treats them as proof.

The schema is intentionally narrow. Pointers, unions, arbitrary serialized structures, incomplete declarations, and behavioral equivalence are not certified. Never use a compatible declaration result as permission to deploy into a safety-critical system without its normal engineering process.

No credentials, QNX runtime images or vendor SDK files belong in this repository. Public exposure and vendor licence rights must be checked before publishing native artifacts.
