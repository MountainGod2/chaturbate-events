# Contributing

## Development

Install [rustup](https://rustup.rs/) and [uv](https://docs.astral.sh/uv/).
Run the commands below from the repository root. Rustup reads
[`rust-toolchain.toml`](rust-toolchain.toml) and uv reads
[`.python-version`](.python-version). Keep `Cargo.lock` and `uv.lock` under
version control. See [compatibility](docs/compatibility.md) for supported platforms.

Rust tests link to the Python development library. The commands below use
the project interpreter. If the system Python lacks libpython, install
a managed interpreter with `uv python install 3.12` and use
`uv sync --managed-python --locked --group docs`. For standalone Cargo
commands, put that interpreter on PATH or set `PYO3_PYTHON` to its executable.

```bash
uv sync --locked --group docs
uv run --no-sync zensical build --strict
uv run --no-sync maturin develop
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
Build and verify a local source archive and wheel in a fresh directory.

```bash
build_dir="$(mktemp -d)"
uv build --out-dir "$build_dir/dist"
uv run scripts/verify_distributions.py "$build_dir/dist" "$build_dir/checked" --local
```

Only local mode accepts uv's generated `.gitignore` and native Linux wheel
tags. CI uses maturin directly to build portable distributions.

The maintenance scripts use inline Python metadata (PEP 723). Running them
with `uv run` skips project installation and native compilation. The audit
script launches a pinned pip-audit tool through uv.

## Testing and documentation

Run `uv run --locked pytest` without credentials. Pytest enforces a 30-second
deadline per test. Integration tests use a loopback HTTPS server. Follow the
[fixture guidance](tests/fixtures/README.md) when adding responses.
Never include real feed URLs or private messages in issues.

When adding an event method, update the union, method set, public exports,
fixtures, [event table](docs/events.md) and [model reference](docs/api/models.md).
Document public changes in the [changelog](CHANGELOG.md).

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

Keep the package version at the latest release during development. Add
user-facing changes under `## Unreleased` in [CHANGELOG.md](CHANGELOG.md).
Use bullets or third-level headings. GitHub publishes only the notes for
the tagged version. When promoting a release candidate, summarize all
changes since the previous stable release.

### Prepare locally

On a branch from current `main`, choose a version newer than the one in
`Cargo.toml`. The examples below illustrate the accepted formats.

| Release | Preparation argument | Git tag | PyPI version |
| --- | --- | --- | --- |
| Alpha | `1.2.3-alpha.1` | `v1.2.3-alpha.1` | `1.2.3a1` |
| Beta | `1.2.3-beta.1` | `v1.2.3-beta.1` | `1.2.3b1` |
| Candidate | `1.2.3-rc.1` | `v1.2.3-rc.1` | `1.2.3rc1` |
| Stable | `1.2.3` | `v1.2.3` | `1.2.3` |

Preview the notes and both version formats. Prerelease tags also publish
to the real PyPI project after approval. Use the dry run for rehearsals.

```bash
read -r -p "Release version without the v prefix: " version
uv run scripts/release.py prepare "$version" --dry-run
```

Once the preview is correct, run the preparation command in the same shell.

```bash
uv run scripts/release.py prepare "$version"
git diff -- Cargo.toml Cargo.lock CHANGELOG.md
```

The script updates the package version in `Cargo.toml` and `Cargo.lock`,
dates the notes in UTC and leaves an empty `Unreleased` section. Maturin
reads the version from Cargo. Run the [development checks](#development)
and merge the changes through a release preparation PR.

### Trigger publication

Switch to a clean, up-to-date `main` and confirm that `HEAD` is the reviewed
release commit. Enter the same version used for preparation. The following
commands validate the release, create a signed tag and push just that tag.
Never move a published tag or reuse a published version.

```bash
read -r -p "Release version without the v prefix: " version
tag="v$version"
uv run scripts/release.py check --tag "$tag" &&
  git tag -s "$tag" -m "Release $tag" &&
  git verify-tag "$tag" &&
  git push --no-follow-tags origin "refs/tags/$tag"
```

The [release workflow](.github/workflows/release.yml) verifies tag ancestry,
versions and notes, runs CI and security checks, then builds the distributions.
Before approving the `pypi` deployment in Actions, confirm the commit and
inspect the verified bundle for one source archive and eight wheels.
Only the PyPI job requests a publishing identity. After it succeeds, a
separate job creates the GitHub release from the tag and extracted notes.

### Verify publication

Compare the [published files](https://pypi.org/project/chaturbate-events/#files)
with the verified bundle and the [GitHub release](https://github.com/MountainGod2/chaturbate-events/releases)
with the changelog. Check the README badges and [installation guide](https://mountaingod2.github.io/chaturbate-events/installation/).
Test the exact PyPI version in isolation. The package-specific cutoff lets
uv install the new release today while retaining the repository's 14-day
minimum age for dependencies.

```bash
read -r -p "Published PyPI version: " pypi_version
uv run --no-project --isolated \
  --exclude-newer-package "chaturbate-events=$(date -u +%Y-%m-%d)" \
  --with "chaturbate-events==$pypi_version" \
  python -I -c 'from chaturbate_events import EventClient'
```

If GitHub release creation fails after PyPI succeeds, check for an existing
release before retrying only the failed job. If the notes artifact has
expired, check out the existing tag and extract the notes with
`uv run scripts/release.py check --tag "$tag" --notes notes.md`.
Create the missing release against that tag. Never repeat a successful PyPI upload.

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

## Dependency updates

Approve major updates in the [Renovate dashboard](https://github.com/MountainGod2/chaturbate-events/issues/4)
when ready to review them. Renovate opens up to two routine PRs per hour
and keeps up to three open at once. PR creation triggers CI. Dashboard
approval starts the update and leaves merging to maintainers.

Renovate waits 14 days for new releases. Weekly lockfile refreshes run in
separate PRs because a refresh has no single release date. Renovate passes
the age limit to Cargo using the Rust version in `rust-toolchain.toml`
(1.100.0 or newer). For `uv.lock` maintenance only, uv enforces the same
limit through `tool.uv.exclude-newer` in `pyproject.toml`. Keep these
settings in sync.

For an urgent patch review the upstream advisory and introduce a narrowly
scoped, documented exception for the affected package, regenerate the lock,
test and remove the exception when eligible. Check all duplicate crate
warnings from cargo-deny.

Renovate tracks pip-audit, zizmor and Twine in the scripts, workflows and
examples above. For Gitleaks and cargo-deny, keep each repository, release
tag and SHA-256 digest together on one `install_scanner` line. Verify the
digest against the upstream Linux x86-64 archive before merging. The
installer checks the digest before unpacking either scanner.

The [distribution verifier](scripts/verify_distributions.py) compares Python
requirements and dependencies with `pyproject.toml`. It also checks archive
paths, source consistency, project name, ABI, platforms and wheel `RECORD`
hashes. Update its tests when changing the package layout or release policy.
Gitleaks scans unpacked contents. These checks cannot establish that compiled
binaries are free of malicious code. The publishing job downloads the verified
bundle by artifact ID. Use `--partial` to check a source archive and a subset
of portable wheels locally. Run
`uv run --locked pytest tests/test_distributions.py` for synthetic archives.

## Compatibility and CI

- Update Rust in `rust-toolchain.toml`. The [CI workflow](.github/workflows/ci.yml)
  tests the minimum supported Rust version from `Cargo.toml` separately.
- Pin the same maturin version in `build-system.requires` and the `dev`
  group in `pyproject.toml` so a lockfile refresh cannot upgrade just one.
  Renovate groups both pins. For manual changes, update both, run `uv lock`
  and commit the lockfile.
  The release check rejects a mismatched lockfile and passes the Rust and
  maturin versions to every wheel build.
- Linux tests install one ABI3 wheel across the supported Python versions.
  A separate job tests the minimum Pydantic version on the oldest supported
  Python. Windows and macOS CI build from source. Release tags bypass CI's
  Cargo cache.
- The [documentation site](https://mountaingod2.github.io/chaturbate-events/)
  follows `main` and may describe unreleased changes. Check the
  [Pages workflow](.github/workflows/pages.yml) when changing site inputs.

## Repository protections

Review these settings after changes to maintainers, repository ownership,
workflows or publishing permissions.

- Protect `main` against deletion and force pushes. Require signed commits,
  pull requests, CI, security checks and code scanning. Keep
  [CODEOWNERS](.github/CODEOWNERS) current. Require independent review
  when another eligible maintainer is available.
- Limit `v*` tag creation to release maintainers and protect tags from updates
  and deletion. Keep Actions permissions read-only by default, restrict
  allowed actions and review bypass permissions.
- Restrict `github-pages` deployments to `main` and `pypi` deployments to
  release tags. Keep the PyPI Trusted Publisher bound to
  `MountainGod2/chaturbate-events`, `release.yml` and the `pypi` environment.
  Require deployment review and keep project code out of the publishing job.
- Maintain two-factor authentication, private vulnerability reporting,
  dependency alerts, secret scanning and push protection. Review Renovate
  updates and CodeQL alerts for Python, Rust and Actions. Use the
  [advanced CodeQL workflow](.github/workflows/codeql.yml) alone.
  The optional [Scorecard workflow](.github/workflows/scorecard.yml)
  stores its report in Actions artifacts.
- After a rename or transfer, verify project links in `pyproject.toml`,
  `zensical.toml`, the README and the [security policy](SECURITY.md).
