# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///

"""Prepare a reviewed release locally or validate a tag in CI. No network access."""

import argparse
import os
import re
import shutil
import subprocess
import tomllib
from dataclasses import dataclass
from datetime import UTC, date, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NUMBER = r"(?:0|[1-9][0-9]*)"
TOOL_VERSION = re.compile(rf"{NUMBER}\.{NUMBER}\.{NUMBER}")
VERSION = re.compile(
    rf"({NUMBER})\.({NUMBER})\.({NUMBER})(?:-(alpha|beta|rc)\.({NUMBER}))?"
)
STAGES = ("alpha", "beta", "rc", None)


def toolchain_versions(root: Path) -> tuple[str, str]:
    """Validate exact pins before passing them to the wheel build action."""
    toolchain = tomllib.loads((root / "rust-toolchain.toml").read_text())
    rust = toolchain["toolchain"]["channel"]
    if not isinstance(rust, str) or not TOOL_VERSION.fullmatch(rust):
        raise ValueError("Pin Rust to a stable X.Y.Z version in rust-toolchain.toml")

    project = tomllib.loads((root / "pyproject.toml").read_text())
    requirements = project["build-system"]["requires"]
    pins = [
        s.removeprefix("maturin==") for s in requirements if s.startswith("maturin==")
    ]
    if len(pins) != 1 or not TOOL_VERSION.fullmatch(pins[0]):
        raise ValueError(
            "Pin maturin to a stable X.Y.Z version in build-system.requires"
        )
    maturin = pins[0]

    lock = tomllib.loads((root / "uv.lock").read_text())
    versions = [p["version"] for p in lock["package"] if p["name"] == "maturin"]
    if versions != [maturin]:
        raise ValueError(f"Update uv.lock to match maturin=={maturin}")
    return rust, f"v{maturin}"


def version_key(value: str) -> tuple[int, int, int, int, int]:
    """Order supported Cargo versions, including prereleases before stable."""
    match = VERSION.fullmatch(value)
    if not match:
        raise ValueError(
            "Use MAJOR.MINOR.PATCH with optional -alpha.N, -beta.N or -rc.N"
        )
    major, minor, patch, stage, number = match.groups()
    return int(major), int(minor), int(patch), STAGES.index(stage), int(number or 0)


def python_version(value: str) -> str:
    """Map Cargo's prerelease notation to the version emitted by maturin."""
    major, minor, patch, stage, number = version_key(value)
    suffix = ("a", "b", "rc", "")[stage]
    return f"{major}.{minor}.{patch}" + (f"{suffix}{number}" if suffix else "")


@dataclass(frozen=True)
class Changelog:
    pending: str
    releases: dict[str, str]


def parse_changelog(text: str) -> Changelog:
    """Require a pending section followed by distinct, newest-first dated releases."""
    title, *sections = re.split(r"^## ", text, flags=re.MULTILINE)
    if title.strip() != "# Changelog" or not sections:
        raise ValueError("Expected # Changelog and ## Unreleased")
    heading, _, pending = sections[0].partition("\n")
    if heading != "Unreleased":
        raise ValueError("The first section must be ## Unreleased")
    releases: dict[str, str] = {}
    previous = None
    for section in sections[1:]:
        heading, _, notes = section.partition("\n")
        version, _, stamp = heading.partition(" - ")
        key = version_key(version)
        if date.fromisoformat(stamp).isoformat() != stamp:
            raise ValueError("Release dates must use YYYY-MM-DD")
        if previous is not None and key >= previous:
            raise ValueError("Changelog versions must be unique and newest first")
        if not notes.strip():
            raise ValueError("Released versions require notes")
        releases[version] = notes.strip()
        previous = key
    return Changelog(pending.strip(), releases)


def check(root: Path, tag: str | None = None) -> tuple[str, Changelog]:
    """Check project metadata, local lock entries, changelog and optional tag."""
    package = tomllib.loads((root / "Cargo.toml").read_text())["package"]
    project = tomllib.loads((root / "pyproject.toml").read_text())["project"]
    version = str(package["version"])
    version_key(version)
    if package["name"] != "chaturbate-events" or project["name"] != package["name"]:
        raise ValueError("Project names must agree")
    if "version" in project or "version" not in project.get("dynamic", []):
        raise ValueError("Cargo.toml must be the single source of the version")
    for filename, expected in (
        ("Cargo.lock", version),
        ("uv.lock", python_version(version)),
    ):
        packages = tomllib.loads((root / filename).read_text())["package"]
        local = [p for p in packages if p["name"] == package["name"]]
        if len(local) != 1:
            raise ValueError(f"Expected one chaturbate-events entry in {filename}")
        entry = local[0]
        if filename == "uv.lock" and entry.get("source") != {"editable": "."}:
            raise ValueError("Expected an editable project in uv.lock")
        if entry.get("version") != expected and not (
            filename == "uv.lock" and "version" not in entry
        ):
            raise ValueError(f"Stale version in {filename}")
    log = parse_changelog((root / "CHANGELOG.md").read_text(encoding="utf-8"))
    if log.releases and next(iter(log.releases)) != version:
        raise ValueError("Latest changelog version differs from Cargo.toml")
    if not log.releases and not log.pending:
        raise ValueError("Write initial release notes under ## Unreleased")
    if tag is not None:
        if tag != f"v{version}" or version not in log.releases or log.pending:
            raise ValueError(
                "Tag requires the current dated release and an empty Unreleased section"
            )
    return version, log


def prepare(root: Path, target: str, *, dry_run: bool = False) -> str:
    """Move curated notes into a dated release. Never commit, tag or publish."""
    current, log = check(root)
    key = version_key(target)
    if not log.pending:
        raise ValueError("Add release notes under ## Unreleased first")
    previous = version_key(current)
    if key[:3] < previous[:3] or (log.releases and key <= previous):
        raise ValueError("Choose a newer version")
    files = ("Cargo.toml", "Cargo.lock", "CHANGELOG.md")
    original = {name: (root / name).read_text(encoding="utf-8") for name in files}
    changes = {}
    for name, section in (("Cargo.toml", "[package]"), ("Cargo.lock", "[[package]]")):
        header = f'{section}\nname = "chaturbate-events"\nversion = '
        old = f'{header}"{current}"'
        if original[name].count(old) != 1:
            raise ValueError(f"Unexpected version layout in {name}")
        changes[name] = original[name].replace(old, f'{header}"{target}"')
    stamp = datetime.now(UTC).date().isoformat()
    changes["CHANGELOG.md"] = original["CHANGELOG.md"].replace(
        "## Unreleased\n", f"## Unreleased\n\n## {target} - {stamp}\n", 1
    )
    if not dry_run:
        try:
            for name, content in changes.items():
                if content != original[name]:
                    (root / name).write_text(content, encoding="utf-8", newline="\n")
            check(root, f"v{target}")
        except Exception:
            for name, content in original.items():
                (root / name).write_text(content, encoding="utf-8", newline="\n")
            raise
    return log.pending


def check_github_tag(tag: str) -> None:
    """Ensure the validated release tag points at HEAD on main's history."""
    if os.getenv("GITHUB_REF_TYPE") != "tag" or os.getenv("GITHUB_REF_NAME") != tag:
        raise ValueError("Expected a matching GitHub tag push")
    git = shutil.which("git")
    if git is None:
        raise ValueError("Git is required to validate the release checkout")

    def run_git(*args: str) -> str:
        return subprocess.run(  # noqa: S603 - validated version and fixed Git commands
            [git, *args], cwd=ROOT, check=True, text=True, stdout=subprocess.PIPE
        ).stdout.strip()

    if run_git("rev-parse", "HEAD") != run_git(
        "rev-parse", f"refs/tags/{tag}^{{commit}}"
    ):
        raise ValueError("Release tag does not point at HEAD")
    try:
        run_git("merge-base", "--is-ancestor", "HEAD", "refs/remotes/origin/main")
    except subprocess.CalledProcessError as exc:
        raise ValueError(
            "Cannot verify the tagged commit belongs to main history"
        ) from exc


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    draft = commands.add_parser("prepare", help="Prepare a manually selected version")
    draft.add_argument("version")
    draft.add_argument("--dry-run", action="store_true")
    verify = commands.add_parser("check", help="Validate versions and release notes")
    verify.add_argument("--tag")
    verify.add_argument("--notes", type=Path)
    verify.add_argument(
        "--toolchain-output",
        type=Path,
        help="Append wheel tool versions to GitHub step outputs",
    )
    verify.add_argument(
        "--github", action="store_true", help="Verify the GitHub tag and main history"
    )
    args = parser.parse_args()
    try:
        rust, maturin = toolchain_versions(ROOT)
        if args.command == "prepare":
            notes = prepare(ROOT, args.version, dry_run=args.dry_run)
            print(
                "Preview" if args.dry_run else "Prepared",
                f"v{args.version}",
                f"(PyPI {python_version(args.version)})",
            )
            print(notes)
        else:
            version, log = check(ROOT, args.tag)
            if args.github:
                if not args.tag:
                    parser.error("--github requires --tag")
                check_github_tag(args.tag)
            if args.notes:
                if not args.tag:
                    parser.error("--notes requires --tag")
                with args.notes.open("x", encoding="utf-8") as output:
                    print(log.releases[version], file=output)
            if args.toolchain_output:
                with args.toolchain_output.open("a", encoding="utf-8") as output:
                    print(f"rust={rust}", file=output)
                    print(f"maturin={maturin}", file=output)
            print(f"Validated {version} (PyPI {python_version(version)})")
    except (ValueError, OSError, KeyError, subprocess.CalledProcessError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
