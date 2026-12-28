# Development

Install rustup and uv. The repository pins Rust 1.100.1 with rustfmt and Clippy. The checked-in
`.python-version` selects CPython 3.12 for development. The library supports
standard CPython 3.11 and later. Keep Cargo.lock and uv.lock under version control.

Rust tests link to the Python development library. The commands below use
the project interpreter. If the system Python lacks libpython, install
a managed interpreter with `uv python install 3.12` and use
`uv sync --managed-python --locked --group docs`. For standalone Cargo
commands, put that interpreter on PATH or set `PYO3_PYTHON` to its executable.

```bash
uv sync --locked --group docs
uv run --locked --group docs zensical build --strict
uv run --locked maturin develop
uv run scripts/release.py check
cargo fmt --check
uv run --no-sync cargo clippy --locked --all-targets -- -D warnings
uv run --no-sync cargo test --locked
uv run --locked ruff check
uv run --locked ruff format --check
uv run --locked pyrefly check
uv run --locked pytest --cov=chaturbate_events --cov-fail-under=90
```

Run `uv run --locked --group docs zensical serve` to browse the API reference locally.
After editing Rust, run `uv run --locked maturin develop` again.
Build and verify a local source archive and wheel in fresh directories.

```bash
uv build --out-dir dist/local
uv run scripts/verify_distributions.py dist/local dist/checked --local
```

Use empty output directories for each check. Only local mode accepts uv's
generated .gitignore and native Linux wheel tags. CI uses maturin directly
to build portable distributions and verifies the release platform matrix.

The maintenance scripts use inline Python metadata (PEP 723). Running them
with `uv run` skips project installation and native compilation. The audit
script launches a pinned pip-audit tool through uv.

Tests use synthetic loopback HTTPS traffic and a sanitized tip sample.
No credentials are required.
When adding methods, update the union, method set, public exports, fixtures
and README. Never include real feed URLs or private messages in issues.

## Testing and documentation

The Zensical configuration lives in `zensical.toml`. The API pages use
mkdocstrings to render the Python source. Keep public annotations and
docstrings current and inspect the generated reference after model changes.

Hypothesis generates synthetic payloads and sequences of client operations.
Run `uv run --locked pytest tests/test_properties.py --hypothesis-show-statistics`
to inspect the generated cases. To reproduce a failure, use the minimized
example from pytest and add a regression test. The local example database
is ignored by Git.

Rust pacing tests use Tokio's paused clock. Keep tests of durations separate
from network integration tests, which use real loopback sockets. The
`test-util` feature is enabled only for development.

## Release process

Choose versions manually. Keep changes under the first `## Unreleased`
heading in CHANGELOG.md. Use Markdown bullets or third-level headings.
Write the notes as you want them to appear on GitHub. Each tag uses only
its own entry. For a stable release after a candidate, include a summary
for users upgrading from the last stable version.

### Prepare locally

Complete [repository protections](#repository-protections) and the
[first publication checklist](#first-publication) before the first tag.
From the repository root, preview the chosen version and notes.

```bash
uv run scripts/release.py prepare 0.1.0 --dry-run
```

When the notes are ready, run the preparation command once.

```bash
uv run scripts/release.py prepare 0.1.0
```

The command updates the package entry in Cargo.toml and Cargo.lock, dates
the release in UTC and opens a fresh Unreleased section. Python reads its
version through maturin. The editable root entry in uv.lock has no version.
The command makes no commits, tags or network requests. Review the diff,
run the development checks and merge the preparation change through a PR.

| Release | Preparation argument | Git tag | PyPI version |
| --- | --- | --- | --- |
| Alpha | 0.1.0-alpha.1 | v0.1.0-alpha.1 | 0.1.0a1 |
| Beta | 0.1.0-beta.1 | v0.1.0-beta.1 | 0.1.0b1 |
| Candidate | 0.1.0-rc.1 | v0.1.0-rc.1 | 0.1.0rc1 |
| Stable | 0.1.0 | v0.1.0 | 0.1.0 |

Use the same command with the desired argument for each release. Prereleases
go to the real PyPI project and are marked as prereleases on GitHub. Use
the dry run for rehearsals. Never reuse a published version.

### Trigger publication

From the reviewed commit on main, verify the proposed tag before pushing it.
The following example publishes the first stable version once approved.

```bash
uv run scripts/release.py check --tag v0.1.0
git tag -a v0.1.0 -m "Release v0.1.0"
git push origin refs/tags/v0.1.0
```

The workflow checks ancestry, tag, versions and changelog before building.
Review the verified artifacts in Actions before approving the pypi environment.
Within the release workflow, only the PyPI job can request a publishing identity. Once it succeeds, a
separate job uses the existing tag and extracted notes to create the GitHub
release. Only that job receives repository write access. It never checks out
the project or executes the Markdown.

If GitHub release creation fails after PyPI succeeds, check whether the
GitHub release already exists. If absent, rerun only the failed job while
its notes artifact is available. If the artifact expired, extract the notes
from the tagged checkout with `uv run scripts/release.py check --tag v0.1.0
--notes notes.md` and create the GitHub release against that existing tag.
Do not repeat a successful PyPI upload. Verify both public listings and
install the exact published version in a fresh environment.

## Local security checks

On x86-64 Linux, install the two digest-verified scanners in a private
temporary directory. On other hosts install equivalent upstream binaries.
Run from a clean checkout with Git history.

```bash
tools_dir="$(mktemp -d)"
bash scripts/security-tools.sh "$tools_dir"
export PATH="$tools_dir:$PATH"
gitleaks git --redact=100 --config .gitleaks.toml --log-opts="--all"
cargo-deny --locked check
uv run scripts/audit_python.py
uvx zizmor==1.33.1 --offline --min-severity medium .github/workflows
```

For optional local secret checks, install Gitleaks on your persistent PATH
and run `git config --local core.hooksPath .githooks` after reviewing
any existing hooks. This changes the hook directory for this clone.
The hook scans staged changes. CI also checks the working tree and history.
Use synthetic values in tests. Never bypass a real finding by expanding
an allowlist. Rotate exposed tokens before removing them from history.

The uv resolver and Renovate wait 14 days for new releases.
For an urgent patch review the upstream advisory and introduce a narrowly
scoped, documented exception for the affected package, regenerate the lock,
test and remove the exception when eligible. Review scanner versions and
upstream digests together. Check all duplicate crate warnings from cargo-deny.
The verifier compares normalized runtime requirements and Python constraints
with pyproject.toml. Review changes to that file as changes to release policy.
The project name, ABI, supported platforms and allowed archive layout remain
independent checks. Update the verifier and its tests when these change.

The release verifier requires one source distribution and eight ABI3 wheels.
Local --partial checks accept a source archive and at least one wheel.
The verifier checks paths, metadata, source consistency and wheel RECORD
hashes. Gitleaks scans the unpacked contents. These checks cannot establish
that compiled binaries are free of malicious code. Only the artifact ID from
the verification job is passed to the separate publishing job.

## Compatibility and CI

The `minimum-rust` job reads `package.rust-version` from `Cargo.toml` and
runs `cargo check --locked --lib` on that toolchain. The full Rust tests,
formatting, Clippy and releases use the toolchain in `rust-toolchain.toml`.

CI checks Python quality, Rust, documentation and packaging independently.
The Linux test matrix installs the same ABI3 wheel on Python 3.11 through 3.15. A separate
Python 3.11 job exercises Pydantic 2.11.0. Windows and macOS build from source.
Cargo caching applies to ordinary CI only. Release tags bypass that cache.

Pytest applies a 30-second deadline to each test. The integration suite uses
a local TLS server and needs no account. See [fixture guidance](tests/fixtures/README.md)
before adding responses. Run `uv run --locked pytest tests/test_distributions.py`
to exercise the verifier with synthetic archives.

## Repository protections

Complete these steps on GitHub before the first tag. The workflow checks
commit ancestry. Review enforcement depends on repository rules.

1. Give @MountainGod2 write access and verify GitHub recognizes the entries
   in .github/CODEOWNERS. Protect main against deletion and force pushes.
   Require CI, security policy checks and reviewed pull requests. Require
   code-owner approval when an independent eligible reviewer is available.
   A sole maintainer cannot approve their own PR. Arrange a second trusted
   reviewer before enforcing a rule that would lock out the maintainer.
2. Restrict creation of v* tags to release maintainers and block tag updates
   and deletion. Set Actions permissions to read-only by default and limit
   allowed actions. Enable two-factor authentication for maintainers.
3. Restrict the pypi environment to release tags. Require an independent
   reviewer where available and restrict administrator bypass. Bind the
   PyPI publisher to this exact environment, repository and release.yml.
   Check the target commit and verified artifact before approving. Never
   run arbitrary project code in the OIDC publishing job.
4. Enable private reporting, dependency graph, Dependabot alerts, secret
   scanning, push protection and code scanning where supported. Use the
   included CodeQL advanced workflow instead of simultaneous default setup.
   Review Python, Rust and Actions alerts. Enable Renovate. Run Scorecard
   manually on the public repository when desired. Its report stays in
   Actions artifacts. It does not publish a public score.
5. Confirm the URLs in pyproject.toml, zensical.toml, README.md and SECURITY.md
   match the repository. Use the public description from pyproject.toml and
   consider the topics `python`, `rust`, `asyncio`, `pyo3`, `chaturbate` and `events-api`.
   Confirm all expected runner labels and protections in the hosted repository.
   Check these controls after any transfer or repository rename.

## First publication

- In Settings → Pages, select **GitHub Actions**. Restrict the
  `github-pages` environment to `main`. Run the Documentation workflow
  on `main` and check the [published guide](https://mountaingod2.github.io/chaturbate-events/)
  before tagging. The deployment job requests a separate identity for Pages.
  This site tracks `main` and may include unreleased changes.
- In PyPI, configure a pending Trusted Publisher for `chaturbate-events`
  with owner `MountainGod2`, repository `chaturbate-events`, workflow
  `release.yml` and environment `pypi`. Confirm the project name is available.
- Preview the changelog and check links in the built package description.
  The PyPI install commands and dynamic badges become usable after publication.
- Follow the [release process](#release-process). Once published, check
  the PyPI page, badges, documentation links and installation in a clean project.
