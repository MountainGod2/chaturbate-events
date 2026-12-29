# /// script
# requires-python = ">=3.11"
# dependencies = ["packaging==26.4"]
# ///

"""Check release contents against the checkout. Never import or execute artifact code."""

import argparse
import base64
import csv
import hashlib
import io
import re
import stat
import tarfile
import tomllib
import zipfile
from collections import Counter
from email.parser import BytesParser
from pathlib import Path

from packaging.requirements import Requirement
from packaging.specifiers import SpecifierSet
from release import python_version

ROOT = Path(__file__).resolve().parents[1]
PROJECT = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]
VERSION = python_version(
    tomllib.loads((ROOT / "Cargo.toml").read_text())["package"]["version"]
)
STEM = f"chaturbate_events-{VERSION}"
INFO = f"{STEM}.dist-info"
PLATFORMS = {
    "manylinux_x86_64",
    "manylinux_aarch64",
    "musllinux_x86_64",
    "musllinux_aarch64",
    "macosx_x86_64",
    "macosx_arm64",
    "win_amd64",
    "win_arm64",
}
PACKAGE = ROOT / "python"
PYTHON_FILES = {
    p.relative_to(PACKAGE).as_posix(): p
    for pattern in ("*.py", "*.pyi", "py.typed", "models/*.py")
    for p in (PACKAGE / "chaturbate_events").glob(pattern)
}
SOURCE_FILES = {
    **{"python/" + key: path for key, path in PYTHON_FILES.items()},
    **{"src/" + p.name: p for p in (ROOT / "src").glob("*.rs")},
    **{
        name: ROOT / name
        for name in ("README.md", "LICENSE", "Cargo.lock", "pyproject.toml")
    },
}
SIZE_LIMIT = 128 * 1024 * 1024


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def check_metadata(data: bytes) -> None:
    meta = BytesParser().parsebytes(data)
    require(
        meta.get_all("Name") == ["chaturbate-events"]
        and meta.get_all("Version") == [VERSION],
        "Unexpected project or version",
    )
    require(
        len(meta.get_all("Requires-Python", [])) == 1
        and SpecifierSet(meta["Requires-Python"])
        == SpecifierSet(PROJECT["requires-python"]),
        "Unexpected Python requirement",
    )
    require(
        Counter(Requirement(r) for r in meta.get_all("Requires-Dist", []))
        == Counter(Requirement(r) for r in PROJECT["dependencies"]),
        "Unexpected runtime dependencies",
    )


def read_source(path: Path) -> dict[str, bytes]:
    files: dict[str, bytes] = {}
    total = 0
    with tarfile.open(path, "r|gz") as archive:
        for member in archive:
            total += member.size
            require(
                total <= SIZE_LIMIT and len(files) < 100, "Oversized source archive"
            )
            require(
                member.isfile() and member.name.startswith(STEM + "/"),
                "Invalid source entry",
            )
            key = member.name[len(STEM) + 1 :]
            require(
                key not in files
                and (key in SOURCE_FILES or key in {"Cargo.toml", "PKG-INFO"}),
                "Unexpected or duplicate source entry",
            )
            handle = archive.extractfile(member)
            if handle is None:
                raise ValueError("Unreadable source entry")
            files[key] = handle.read()
    require(
        files.keys() == SOURCE_FILES.keys() | {"Cargo.toml", "PKG-INFO"},
        "Incomplete source archive",
    )
    for key, source in SOURCE_FILES.items():
        require(files[key] == source.read_bytes(), "Source differs from checkout")
    manifest = tomllib.loads(files["Cargo.toml"].decode())
    expected = tomllib.loads((ROOT / "Cargo.toml").read_text())
    expected["package"].setdefault("readme", "README.md")
    require(manifest == expected, "Unexpected Cargo manifest")
    check_metadata(files["PKG-INFO"])
    return files


def platform_tag(tag: str) -> str:
    if tag in {"win_amd64", "win_arm64"}:
        return tag
    match = re.fullmatch(
        r"(manylinux|musllinux|macosx)(?:_\d+_\d+|2014|2010|1)_(x86_64|aarch64|arm64)",
        tag,
    )
    if not match:
        raise ValueError("Invalid platform tag")
    return f"{match[1]}_{match[2]}"


def read_wheel(path: Path, *, local: bool = False) -> tuple[str, dict[str, bytes]]:
    prefix = f"{STEM}-cp311-abi3-"
    require(path.name.startswith(prefix), "Unexpected wheel name or ABI")
    tags = path.name[len(prefix) : -4].split(".")
    if local and len(tags) == 1 and tags[0] in {"linux_x86_64", "linux_aarch64"}:
        target = tags[0]
    else:
        targets = {platform_tag(t) for t in tags}
        require(len(targets) == 1 and targets <= PLATFORMS, "Unexpected wheel target")
        target = targets.pop()
    extension = "chaturbate_events/_native" + (
        ".pyd" if target.startswith("win") else ".abi3.so"
    )
    record = INFO + "/RECORD"
    required = set(PYTHON_FILES) | {
        extension,
        record,
        INFO + "/METADATA",
        INFO + "/WHEEL",
        INFO + "/licenses/LICENSE",
    }
    with zipfile.ZipFile(path) as wheel:
        entries = wheel.infolist()
        names = set(wheel.namelist())
        extras = names - required - {INFO + "/sboms/chaturbate-events.cyclonedx.json"}
        require(
            len(names) == len(entries) and required <= names and len(extras) <= 1,
            f"Unexpected or missing wheel entries in {path.name}",
        )
        require(sum(e.file_size for e in entries) <= SIZE_LIMIT, "Oversized wheel")
        require(
            all(not stat.S_ISLNK(e.external_attr >> 16) for e in entries),
            "Wheel contains links",
        )
        files = {e.filename: wheel.read(e) for e in entries}
    # Maturin repairs musllinux wheels by bundling the renamed GCC runtime.
    if target.startswith("musllinux_"):
        runtime = re.search(rb"(libgcc_s-[0-9a-f]{8}\.so\.1)\x00", files[extension])
        if runtime:
            name = "chaturbate_events.libs/" + runtime[1].decode("ascii")
            require(
                bool(files.get(name)), f"Unexpected or missing runtime in {path.name}"
            )
            extras.remove(name)
    require(not extras, f"Unexpected or missing wheel entries in {path.name}")
    for key, source in PYTHON_FILES.items():
        require(files[key] == source.read_bytes(), "Wheel source differs from checkout")
    require(
        files[INFO + "/licenses/LICENSE"] == (ROOT / "LICENSE").read_bytes(),
        "Unexpected license",
    )
    require(bool(files[extension]), "Empty native extension")
    check_metadata(files[INFO + "/METADATA"])
    internal = BytesParser().parsebytes(files[INFO + "/WHEEL"])
    require(
        set(internal.get_all("Tag", [])) == {"cp311-abi3-" + t for t in tags},
        "Wheel tag mismatch",
    )
    pending = set(files)
    for key, digest, size in csv.reader(io.StringIO(files[record].decode())):
        require(key in pending, "Duplicate or unexpected RECORD entry")
        pending.remove(key)
        if key == record:
            require(not digest and not size, "Malformed RECORD")
            continue
        content = files[key]
        actual = (
            base64.urlsafe_b64encode(hashlib.sha256(content).digest())
            .rstrip(b"=")
            .decode()
        )
        require(
            digest == "sha256=" + actual and size == str(len(content)),
            "Wheel RECORD mismatch",
        )
    require(not pending, "Incomplete wheel RECORD")
    return target, files


def verify(directory: Path, scan: Path, partial: bool, *, local: bool = False) -> None:
    seen: set[str] = set()
    for path in directory.iterdir():
        require(not path.is_symlink() and path.is_file(), "Unexpected release path")
        if local and path.name == ".gitignore" and path.read_bytes() in {b"*", b"*\n"}:
            continue
        if path.name == STEM + ".tar.gz":
            target = "source"
            files = read_source(path)
        elif path.suffix == ".whl":
            target, files = read_wheel(path, local=local)
        else:
            raise ValueError("Unexpected release file")
        require(target not in seen, "Duplicate release target")
        seen.add(target)
        for name, blob in files.items():
            # Names were checked against the exact package layout before writing.
            destination = scan / target / name
            destination.parent.mkdir(parents=True, exist_ok=True)
            with destination.open("xb") as output:
                output.write(blob)
    require("source" in seen and len(seen) > 1, "Need both source and wheel")
    require(
        local or partial or seen == PLATFORMS | {"source"}, "Incomplete release matrix"
    )
    print("Verified", *sorted(seen))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("scan", type=Path, help="Fresh destination for secret scanning")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--local",
        action="store_true",
        help="Check local uv build output, including native Linux wheels",
    )
    mode.add_argument(
        "--partial",
        action="store_true",
        help="Allow a local subset of target platforms",
    )
    args = parser.parse_args()
    verify(args.directory, args.scan, args.partial, local=args.local)
