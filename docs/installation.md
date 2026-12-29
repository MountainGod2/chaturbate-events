# Installation

Use standard CPython 3.11 or later. The distribution name uses a hyphen
(`chaturbate-events`) and the Python import uses an underscore (`chaturbate_events`).

## Install from a checkout

Before the first PyPI release, install Rust with [rustup](https://rustup.rs/)
and run `uv sync --locked` from the repository root. Run the examples
with `uv run` in that directory. See the [contributor guide](https://github.com/MountainGod2/chaturbate-events/blob/main/CONTRIBUTING.md)
for development setup.

To use a checkout in your own uv project, run
`uv add /path/to/chaturbate-events` from that project. Replace the path with
the directory containing this library's `pyproject.toml`.

## Install a published release with uv

In an existing project, run `uv add chaturbate-events`. For a new project, run

```bash
uv init --bare --python 3.12 event-listener
cd event-listener
uv add chaturbate-events
uv run python -c "from chaturbate_events import EventClient"
```

## Install a published release with pip

In an activated virtual environment, run

```bash
python -m pip install chaturbate-events
python -c "from chaturbate_events import EventClient"
```

The import check needs no credentials and makes no requests. Continue to
[Getting started](getting-started.md).

## Wheels and source builds

A compatible wheel includes the native transport. See the [platform
matrix](compatibility.md) to check your system. If your installer selects
a source archive, you need a Rust toolchain with Cargo, a platform linker
and Python development files. Rust 1.91.1 is the minimum for 0.1.0.
The build backend is maturin.

## Troubleshooting

| Symptom | What to check |
| --- | --- |
| No matching distribution | Check the package index, Python version and CPU architecture. Use a standard CPython build. |
| Cargo or linker missing | Check whether your platform has a wheel. For a source build, run `rustc --version` and `cargo --version` and install the system build tools. |
| Import fails | Use the same interpreter for installation and execution. Check for a local file named `chaturbate_events.py` shadowing the package. |
| Missing `CB_EVENTS_URL` | Set the variable in the process that launches your program. Do not print it to diagnose the issue. |
