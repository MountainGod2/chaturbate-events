"""Guard the project settings that Renovate relies on during lockfile refreshes."""

import json
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_lockfile_maintenance_keeps_release_age() -> None:
    config = json.loads((ROOT / "renovate.json").read_text())
    project = tomllib.loads((ROOT / "pyproject.toml").read_text())
    assert config["minimumReleaseAge"] == "14 days"
    assert config["cargo"]["minimumReleaseAgePackageManagerSync"] is True
    # uv enforces the cooldown when a refresh has no release timestamp.
    assert project["tool"]["uv"]["exclude-newer"] == "2 weeks"
    assert config["pep621"]["lockFileMaintenance"]["minimumReleaseAge"] is None
    assert (
        config["cargo"]["lockFileMaintenance"]["branchTopic"]
        != config["pep621"]["lockFileMaintenance"]["branchTopic"]
    )


def test_uv_upgrade_cannot_move_maturin_past_the_build_pin() -> None:
    project = tomllib.loads((ROOT / "pyproject.toml").read_text())
    pin = next(
        dep
        for dep in project["build-system"]["requires"]
        if dep.startswith("maturin==")
    )
    assert pin in project["dependency-groups"]["dev"]
