# Installation

Use standard CPython 3.11 or later. Install
[`chaturbate-events`](https://pypi.org/project/chaturbate-events/) from PyPI
and import `chaturbate_events` in Python.

## Install with uv

In an existing project, run `uv add chaturbate-events`. For a new project, run

```bash
uv init --bare --python 3.12 event-listener
cd event-listener
uv add chaturbate-events
uv run python -c "from chaturbate_events import EventClient"
```

## Install with pip

In an activated virtual environment, run

```bash
python -m pip install chaturbate-events
python -c "from chaturbate_events import EventClient"
```

## Check the installed version

Run this command in your activated environment. In a uv project, prefix
the command with `uv run`.

```bash
python -c "from importlib.metadata import version; print(version('chaturbate-events'))"
```

The import and version checks need no credentials and make no requests to
the Events API. Continue to [Getting started](getting-started.md).

## Wheels and source builds

A compatible wheel includes the native transport. Check the
[platform matrix](compatibility.md) and [files on PyPI](https://pypi.org/project/chaturbate-events/#files)
for your system. If your installer selects a source archive, maturin builds
the extension locally. Install Rust 1.91.1 or later with Cargo, a platform
linker and Python development files. For builds from `main`, also install
the [C/C++ tools for AWS-LC](https://aws.github.io/aws-lc-rs/requirements/index.html).

## Install from a checkout

Install Rust with [rustup](https://rustup.rs/)
and run `uv sync --locked` from the repository root. Run the examples
with `uv run` in that directory. See the [contributor guide](https://github.com/MountainGod2/chaturbate-events/blob/main/CONTRIBUTING.md)
for development setup.

To use a checkout in your own uv project, run
`uv add /path/to/chaturbate-events` from that project. Replace the path with
the directory containing this library's `pyproject.toml`.

## Troubleshooting

| Symptom | What to check |
| --- | --- |
| No matching distribution | Check the package index, Python version and CPU architecture. Use a standard CPython build. |
| Cargo or linker missing | Check whether your platform has a wheel. For a source build, run `rustc --version` and `cargo --version` and install the system build tools. |
| Import fails | Use the same interpreter for installation and execution. Check for a local file named `chaturbate_events.py` shadowing the package. |
| Missing `CB_EVENTS_URL` | Set the variable in the process that launches your program. Do not print it to diagnose the issue. |
