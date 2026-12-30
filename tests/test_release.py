"""Exercise the maintainer command without changing the actual package version."""

import shutil
import sys
from pathlib import Path

import pytest
import release
from release import ROOT, check, parse_changelog, prepare, python_version, version_key


@pytest.fixture
def project(tmp_path: Path) -> Path:
    for name in ("Cargo.toml", "Cargo.lock", "pyproject.toml", "uv.lock"):
        shutil.copyfile(ROOT / name, tmp_path / name)
    (tmp_path / "CHANGELOG.md").write_text(
        "# Changelog\n\n## Unreleased\n\n- First change.\n", encoding="utf-8"
    )
    return tmp_path


def write_toolchain_files(
    root: Path,
    rust: str = "1.101.0",
    requirement: str = "maturin==1.20.3",
    locked: str = "1.20.3",
) -> None:
    (root / "rust-toolchain.toml").write_text(f'[toolchain]\nchannel = "{rust}"\n')
    (root / "pyproject.toml").write_text(
        f'[build-system]\nrequires = ["{requirement}"]\n'
    )
    (root / "uv.lock").write_text(
        f'[[package]]\nname = "maturin"\nversion = "{locked}"\n'
    )


def test_wheel_versions_follow_project_pins(tmp_path: Path) -> None:
    write_toolchain_files(tmp_path)
    assert release.toolchain_versions(tmp_path) == ("1.101.0", "v1.20.3")


def test_check_appends_wheel_versions(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    output = tmp_path / "outputs"
    output.write_text("existing=value\n")
    monkeypatch.setattr(
        sys, "argv", ["release.py", "check", "--toolchain-output", str(output)]
    )
    release.main()
    rust, maturin = release.toolchain_versions(ROOT)
    assert output.read_text() == f"existing=value\nrust={rust}\nmaturin={maturin}\n"


@pytest.mark.parametrize("channel", ["stable", "1.101", r"1.101.0\nextra=1"])
def test_reject_unpinned_rust(tmp_path: Path, channel: str) -> None:
    write_toolchain_files(tmp_path, rust=channel)
    with pytest.raises(ValueError, match="Rust"):
        release.toolchain_versions(tmp_path)


@pytest.mark.parametrize(
    "requirement", ["maturin>=1.20.3", "maturin==1.20.3rc1", "maturin==1.20.4"]
)
def test_reject_unpinned_or_stale_maturin(tmp_path: Path, requirement: str) -> None:
    write_toolchain_files(tmp_path, requirement=requirement)
    with pytest.raises(ValueError, match="maturin"):
        release.toolchain_versions(tmp_path)


def test_stale_lock_emits_no_versions(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    write_toolchain_files(tmp_path, locked="1.20.2")
    output = tmp_path / "outputs"
    monkeypatch.setattr(release, "ROOT", tmp_path)
    monkeypatch.setattr(
        sys, "argv", ["release.py", "check", "--toolchain-output", str(output)]
    )
    with pytest.raises(SystemExit) as error:
        release.main()
    assert error.value.code == 2
    assert not output.exists()


@pytest.mark.parametrize(
    ("version", "expected"),
    [
        ("1.2.3", "1.2.3"),
        ("1.2.3-alpha.1", "1.2.3a1"),
        ("1.2.3-beta.10", "1.2.3b10"),
        ("1.2.3-rc.2", "1.2.3rc2"),
    ],
)
def test_version_formats(version: str, expected: str) -> None:
    assert python_version(version) == expected


@pytest.mark.parametrize(
    "value",
    [
        "v1.0.0",
        "0.1",
        "01.1.0",
        "1.0.0rc1",
        "0.1.0-preview.1",
        "0.1.0-rc.01",
        "0.1.0+local",
        "1.2.3\n",
    ],
)
def test_invalid_versions(value: str) -> None:
    with pytest.raises(ValueError):
        python_version(value)


def test_preview_and_first_release(project: Path) -> None:
    current, _ = check(project)
    before = {p: p.read_bytes() for p in project.iterdir()}
    with pytest.raises(ValueError, match="Tag requires"):
        check(project, "v" + current)
    assert prepare(project, current, dry_run=True) == "- First change."
    assert all(p.read_bytes() == content for p, content in before.items())
    prepare(project, current)
    version, log = check(project, "v" + current)
    assert version == current
    assert log.releases == {current: "- First change."}
    assert not log.pending
    with pytest.raises(ValueError, match="Add release notes"):
        prepare(project, current)
    with pytest.raises(ValueError, match="Tag requires"):
        check(project, "v99.0.0")


def test_promote_candidate_without_copying_old_notes(project: Path) -> None:
    major, minor, patch, _, _ = version_key(check(project)[0])
    base = f"{major}.{minor}.{patch + 1}"
    candidate = base + "-rc.1"
    prepare(project, candidate)
    log = project / "CHANGELOG.md"
    log.write_text(
        log.read_text().replace("## Unreleased", "## Unreleased\n\n- Final fix.")
    )
    with pytest.raises(ValueError, match="newer"):
        prepare(project, base + "-beta.2")
    with pytest.raises(ValueError, match="Tag requires"):
        check(project, "v" + candidate)
    prepare(project, base)
    _, history = check(project, "v" + base)
    assert history.releases == {base: "- Final fix.", candidate: "- First change."}


@pytest.mark.parametrize(
    "section",
    [
        "## 1.0.0 - 2025-02-29\n- Bad date",
        "## 1.0.0 - 2025-01-02\n",
        "## 1.0.0 - 2025-01-02\nOne\n## 1.0.0 - 2025-01-01\nTwo",
        "## Unreleased\nDuplicate",
    ],
)
def test_invalid_history(section: str) -> None:
    with pytest.raises(ValueError):
        parse_changelog("# Changelog\n\n## Unreleased\n\n" + section)


def test_stale_lock_stops_preparation(project: Path) -> None:
    lock = project / "Cargo.lock"
    version, _ = check(project)
    lock.write_text(
        lock.read_text().replace(f'version = "{version}"', 'version = "99.0.0"')
    )
    with pytest.raises(ValueError, match="Stale version"):
        prepare(project, version)
