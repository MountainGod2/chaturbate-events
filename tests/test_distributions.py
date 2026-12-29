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


def wheel(
    tmp_path: Path,
    *,
    platform: str = "manylinux_2_28_x86_64",
    runtime: str | None = None,
    libraries: tuple[str, ...] = (),
    tamper: bool = False,
    extra: bool = False,
) -> Path:
    tag = f"cp311-abi3-{platform}"
    path = tmp_path / f"{verify.STEM}-{tag}.whl"
    info = verify.INFO
    extension = "chaturbate_events/_native.abi3.so"
    files = {name: source.read_bytes() for name, source in verify.PYTHON_FILES.items()}
    files[extension] = b"synthetic"
    if runtime:
        files[extension] += b"\0" + runtime.encode() + b"\0"
    for name in libraries:
        files[f"chaturbate_events.libs/{name}"] = b"runtime"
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


@pytest.mark.parametrize("arch", ["aarch64", "x86_64"])
def test_musllinux_bundled_runtime(tmp_path: Path, arch: str) -> None:
    library = "libgcc_s-0bf60adc.so.1"
    path = wheel(
        tmp_path,
        platform=f"musllinux_1_2_{arch}",
        runtime=library,
        libraries=(library,),
    )
    target, files = verify.read_wheel(path)
    assert target == f"musllinux_{arch}"
    assert files[f"chaturbate_events.libs/{library}"] == b"runtime"


@pytest.mark.parametrize(
    ("platform", "libraries"),
    [
        ("manylinux_2_28_x86_64", ("libgcc_s-0bf60adc.so.1",)),
        ("musllinux_1_2_aarch64", ("libother-0bf60adc.so.1",)),
        ("musllinux_1_2_aarch64", ("libgcc_s-0bf60adc.so.1.py",)),
        ("musllinux_1_2_aarch64", ("../libgcc_s-0bf60adc.so.1",)),
        ("musllinux_1_2_aarch64", ("libgcc_s-0bf60adc.so.1", "libgcc_s-f685abf1.so.1")),
    ],
)
def test_unexpected_bundled_libraries(
    tmp_path: Path, platform: str, libraries: tuple[str, ...]
) -> None:
    path = wheel(tmp_path, platform=platform, runtime=libraries[0], libraries=libraries)
    with pytest.raises(ValueError, match="Unexpected or missing"):
        verify.read_wheel(path)


@pytest.mark.parametrize("libraries", [(), ("libgcc_s-f685abf1.so.1",)])
def test_missing_or_mismatched_runtime(
    tmp_path: Path, libraries: tuple[str, ...]
) -> None:
    path = wheel(
        tmp_path,
        platform="musllinux_1_2_aarch64",
        runtime="libgcc_s-0bf60adc.so.1",
        libraries=libraries,
    )
    with pytest.raises(ValueError, match="missing runtime"):
        verify.read_wheel(path)


def test_unreferenced_runtime(tmp_path: Path) -> None:
    path = wheel(
        tmp_path,
        platform="musllinux_1_2_aarch64",
        libraries=("libgcc_s-0bf60adc.so.1",),
    )
    with pytest.raises(ValueError, match="Unexpected or missing"):
        verify.read_wheel(path)


def test_tampered_extension(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="RECORD mismatch"):
        verify.read_wheel(wheel(tmp_path, tamper=True))


def test_unexpected_wheel_entry(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="Unexpected or missing"):
        verify.read_wheel(wheel(tmp_path, extra=True))
