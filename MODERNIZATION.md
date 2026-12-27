# Repository modernization

## Scope and baseline

Reviewed the 96 tracked files at 9df6866. This includes all Python and Rust
modules, type stubs, examples, tests, maintenance scripts, packaging rules,
workflows, repository settings, contributor and user docs, templates and
license. Reviewed fixture shapes and round trips, environment variable names,
and parsed both locks for versions, sources and resolution policy. No manual
inspection of every generated checksum, ignored build output, vendored code,
private settings or remote repository controls. Gitleaks found no secrets in
history or the tracked tree. No live account, publishing or deployment needed.

The public API is a single-reader asyncio library. Python validates options
and decodes JSON pages through Pydantic. A private PyO3 ABI3 extension owns
the pooled HTTPS client, cursor, request pacing and retry state. Only after
page and cursor validation can events reach poll, iteration or the optional
sequential router. There is no persistent client data. The other external
contract is the release format checked against the source tree.

On Linux x86-64 with CPython 3.12 and Rust 1.91.1 the existing environment
passed locked sync, native build, both formatters and linters, Pyrefly,
release metadata, strict docs, loopback tests, local wheel and sdist verification.
A separate clean export failed cargo check because .cargo/config.toml forces
a missing .venv/bin/python even with Python on PATH. The Rust CI job has
no uv sync step. No known advisories from cargo-deny or pip-audit across
runtime, development and docs. Duplicate crate warnings for base64, getrandom,
syn, windows-link and windows-sys. Zizmor 1.33.1 had no reportable findings
at the CI threshold (2 ignored, 25 suppressed).

## Priorities

1. Capture URL, retry, event ownership and routing contracts with tests.
2. Reject ambiguous authority and path inputs, replace encoded timeout keys
   without rewriting opaque cursors and bound oversized numeric Retry-After.
   Keep rejection atomic and diagnostic messages private.
3. Restore clean Rust builds and align dependency age gates. Review upstream
   migrations and update compatible native bindings and jitter dependencies.
4. Remove redundant per-page and per-dispatch copies. Benchmark synthetic
   large batches. Preserve cancellation, ordering and unknown payloads.
5. Align setup docs and examples with pre-release status and safe diagnostics.
   Verify clean builds, security checks and installed wheel workflows.

Keep the public Python surface, single-consumer contract and transport split.
No application service, UI, database, standalone container or authorization
store to migrate. Keep the separate release approval and platform checks.
