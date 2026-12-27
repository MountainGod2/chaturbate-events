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

## Outcomes and migration

- Removed the platform-specific interpreter override. Maturin and PyO3 can
  now discover the interpreter selected by the build environment. Rust
  tests still require libpython. The system Python here lacked it, so the
  first standalone link failed. Selecting uv-managed CPython 3.12 fixed it.
  Follow CONTRIBUTING.md for setup and rebuild with `uv sync --locked`.
- Kept the public Python signatures and CPython 3.11 ABI floor. No stored
  data, credentials or configuration keys need migration. Stricter URL
  validation rejects empty userinfo and percent-encoded slashes or backslashes
  in account paths. Supply a canonical account URL. Do not unescape a token
  to work around a rejection. Initial timeout replacement now covers encoded
  keys while retaining opaque query values and server continuations.
- Digit-only Retry-After values beyond u64 now surface the HTTP error with
  a saturated delay instead of falling back to short automatic retries.
  Only unsigned decimal seconds and HTTP dates are recognized.
- Polling returns the freshly validated list directly. Only iteration needs
  the deque. Router dispatch uses a stable tuple, trading a copy per handler
  registration for no snapshot copy per event. This assumes registrations
  are infrequent. URL length checks avoid encoding oversized or ASCII strings.
- Updated setup, changelog, streamed diagnostics and error examples. The
  streaming example now prints categories without event identifiers.
  Added regression and integration tests, including a loopback TLS run from
  an empty page through typed and unknown events to an authentication error.

## Dependency decisions

Checked release dates against PyPI, the crates.io index and Rust distribution
manifests on 2026-12-27. Used a 14-day window for new selections. See the
[PyO3 changes](https://github.com/PyO3/pyo3/blob/v0.30.1/CHANGELOG.md),
[rand migration](https://rust-random.github.io/book/update-0.10.html) and
[reqwest release notes](https://github.com/seanmonstar/reqwest/blob/v0.13.5/CHANGELOG.md).

- Pinned development and release Rust to 1.100.1 and tested the existing
  1.91.1 minimum separately. Updated PyO3 and its async bridge to 0.30,
  sharing the existing rand 0.10 line for jitter. Removed the unused BSD
  two-clause license allowance after pruning the lock.
- Aligned uv and Renovate at 14 days. Re-resolved Python dependencies with
  CI's uv 0.13.15. Existing Hypothesis, Ruff and Zensical pins fell inside
  the window, so used earlier stable releases. Kept Pydantic 2.14.4 and
  maturin 1.16.0. Left unchanged Rust lock entries in place, including
  recent pre-existing releases. Cargo has no new age gate in this change.
- Kept reqwest 0.12.28. Version 0.13 changes the default Rustls provider
  and platform trust verification. Validate that transition across the
  release platforms before changing the transport's TLS behavior.

## Measurements

Linux x86-64, CPython 3.12.13. Timings are local observations.

| Measure | Original | Updated |
| --- | ---: | ---: |
| Python tests | 105 | 124 |
| Python package statement coverage | 97.70% | 100% |
| Rust tests | 8 | 8 |
| Cargo lock entries including root | 183 | 172 |
| cargo-deny duplicate warnings | 5 | 4 |
| Local ABI3 wheel, bytes | 2,041,468 | 2,038,161 |
| Poll with JSON decoding, ms | 11.99 | 11.81 |
| Isolated batch handoff, µs | 67.31 | 0.34 |
| Isolated batch peak, bytes | 155,856 | 1,784 |
| Router dispatch peak, bytes | 2,352 | 1,800 |
| Oversized URL rejection peak, bytes | 8,389,477 | 1,736 |

Used timeit medians of seven runs with an asyncio runner and a stub
transport. Each run used ten polls of 10,000 synthetic broadcastStart
events with string IDs. For isolated handoff, substituted a prebuilt
page of 10,000 references and ran 1,000 polls per sample. Tracemalloc
peaks cover a single operation after setup. Dispatch used 64 nonmatching
handlers. The rejected URL was a prebuilt string of 2²² two-byte characters.
These isolate allocation costs. JSON decoding dominates full-page time
and the small timing difference is within run-to-run noise. A trial of
in-place envelope flattening had little benefit and was discarded.

## Final verification and remaining work

- Rebuilt from tracked sources in fresh directories with empty build targets
  and new Python environments, reusing package download caches. Passed
  Cargo check on 1.91.1, standalone tests with managed Python on PATH,
  rustfmt, strict Clippy, native development build, Ruff lint and format,
  Pyrefly, pytest with coverage, strict Zensical and release checks including
  a local preparation dry run. No Rust coverage percentage was measured.
- Built the sdist and Linux x86-64 wheel from source. Verified both with
  the local archive verifier, Gitleaks and strict Twine. The same installed
  wheel passed all 124 tests on CPython 3.11 through 3.15 and again on
  3.11 with Pydantic 2.11.0. Ran all four examples with synthetic loopback
  TLS against both the editable install and installed wheel.
- Reviewed the branch diff and generated lock changes. The three Python
  audit groups and cargo-deny reported no known vulnerabilities. Remaining
  duplicate warnings are transitive base64, getrandom, windows-link and
  windows-sys versions. Keep warnings enabled until upstreams converge.
  Gitleaks reported no findings. Zizmor had no findings at the CI threshold.
- Hosted CodeQL, Scorecard, non-native platform builds, Alpine smoke tests,
  the eight-wheel release matrix and external service behavior remain
  unverified locally. No publication, remote changes or real feed requests.
