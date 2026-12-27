# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///

"""Audit locked dependencies in each group without installing the project."""

import shutil
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    uv = shutil.which("uv")
    if uv is None:
        raise SystemExit("Install uv before running the dependency audit.")
    with TemporaryDirectory() as directory:
        for label, options in (
            ("runtime", ["--no-dev"]),
            ("development-and-build", ["--only-group", "dev"]),
            ("documentation", ["--only-group", "docs"]),
        ):
            print(f"Auditing {label}", flush=True)
            requirements = str(Path(directory) / f"{label}.txt")
            subprocess.run(  # noqa: S603 - fixed options, no shell
                [
                    uv,
                    "export",
                    "--locked",
                    "--no-emit-project",
                    "--format",
                    "requirements-txt",
                    *options,
                    "--output-file",
                    requirements,
                ],
                cwd=ROOT,
                check=True,
                stdout=subprocess.DEVNULL,
            )
            subprocess.run(  # noqa: S603 - pinned tool, no shell
                [
                    uv,
                    "tool",
                    "run",
                    "--from",
                    "pip-audit==2.10.1",
                    "pip-audit",
                    "--require-hashes",
                    "--disable-pip",
                    "-r",
                    requirements,
                ],
                cwd=ROOT,
                check=True,
            )


if __name__ == "__main__":
    main()
