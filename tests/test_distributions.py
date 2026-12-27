"""Exercise the release verifier with small, non-executable archives."""

import base64
import hashlib
import io
import tarfile
import zipfile
from pathlib import Path

import pytest
import verify_distributions as verify


def metadata(requirement: str = "Pydantic <3, >=2.11") -> bytes:
    return (
        f"Name: chaturbate-events\nVersion: {verify.VERSION}\n"
        f"Requires-Python: >=3.11\nRequires-Dist: {requirement}\n\n"
    ).encode()


def test_equivalent_metadata() -> None:
    verify.check_metadata(metadata())


@pytest.mark.parametrize(
    "requirement",
    [
        "pydantic>=2",
        "pydantic>=2.11,<3\nRequires-Dist: extra",
        "pydantic>=2.11,<3\nRequires-Dist: Pydantic<3,>=2.11",
    ],
)
def test_changed_or_duplicate_dependencies(requirement: str) -> None:
    with pytest.raises(ValueError, match="runtime dependencies"):
        verify.check_metadata(metadata(requirement))


def test_source_traversal(tmp_path: Path) -> None:
    path = tmp_path / f"{verify.STEM}.tar.gz"
    with tarfile.open(path, "w:gz") as archive:
        member = tarfile.TarInfo(f"{verify.STEM}/../outside")
        member.size = 1
        archive.addfile(member, io.BytesIO(b"x"))
    with pytest.raises(ValueError, match="Unexpected or duplicate"):
        verify.read_source(path)
    assert not (tmp_path / "outside").exists()


def wheel(tmp_path: Path, *, tamper: bool = False, extra: bool = False) -> Path:
    tag = "cp311-abi3-manylinux_2_28_x86_64"
    path = tmp_path / f"{verify.STEM}-{tag}.whl"
    info = verify.INFO
    extension = "chaturbate_events/_native.abi3.so"
    files = {name: source.read_bytes() for name, source in verify.PYTHON_FILES.items()}
    files[extension] = b"synthetic"
    files[f"{info}/METADATA"] = metadata()
    files[f"{info}/WHEEL"] = f"Tag: {tag}\n".encode()
    files[f"{info}/licenses/LICENSE"] = (verify.ROOT / "LICENSE").read_bytes()
    rows = []
    for name, body in files.items():
        digest = (
            base64.urlsafe_b64encode(hashlib.sha256(body).digest())
            .rstrip(b"=")
            .decode()
        )
        rows.append(f"{name},sha256={digest},{len(body)}")
    rows.append(f"{info}/RECORD,,")
    files[f"{info}/RECORD"] = "\n".join(rows).encode()
    if tamper:
        files[extension] = b"modified!"
    if extra:
        files["unexpected.py"] = b""
    with zipfile.ZipFile(path, "w") as archive:
        for name, body in files.items():
            archive.writestr(name, body)
    return path


def test_wheel_is_checked_without_import(tmp_path: Path) -> None:
    target, _ = verify.read_wheel(wheel(tmp_path))
    assert target == "manylinux_x86_64"


def test_tampered_extension(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="RECORD mismatch"):
        verify.read_wheel(wheel(tmp_path, tamper=True))


def test_unexpected_wheel_entry(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="Unexpected or missing"):
        verify.read_wheel(wheel(tmp_path, extra=True))
