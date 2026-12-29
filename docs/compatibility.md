# Compatibility

## Python and platforms

The package requires standard CPython 3.11 or later and Pydantic
`>=2.11,<3`. CI tests Python 3.11 through 3.15 on Linux. A separate job
checks the minimum Pydantic version on Python 3.11.

The release workflow targets eight wheels with the CPython 3.11 stable ABI
(`cp311-abi3`). A compatible Python version can use the same wheel on the
same platform. The installer also checks OS and C library compatibility.

| Platform | Architectures |
| --- | --- |
| Linux with glibc (manylinux) | x86-64, AArch64 |
| Linux with musl (musllinux) | x86-64, AArch64 |
| macOS | Intel x86-64, Apple silicon |
| Windows | x86-64, ARM64 |

Check the [PyPI files](https://pypi.org/project/chaturbate-events/#files)
for the exact tags of a published release. PyPy and free-threaded Python
builds are outside the tested support matrix.

## API stability

During the 0.x series, minor versions may include breaking changes. Patch
versions aim to preserve compatibility. Review the [changelog](https://github.com/MountainGod2/chaturbate-events/blob/main/CHANGELOG.md)
before upgrading. For incompatible public changes, the project aims to give
advance notice and document a migration path where practical.

Use documented top-level imports from `chaturbate_events`. Private modules,
the native extension interface and implementation details can change.
A new upstream method becomes an [UnknownEvent](events.md). Your code should
handle that case even if it already covers all known classes.
