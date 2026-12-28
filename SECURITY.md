# Security policy

## Supported versions

Security fixes target the latest published release. Upgrade to the latest
version when a fix becomes available. Older versions may receive backports
at the maintainers' discretion. Before the first release, fixes land on
`main`.

## Report a vulnerability

[Submit a private vulnerability report](https://github.com/MountainGod2/chaturbate-events/security/advisories/new).
If private reporting is unavailable, request a private channel from a
maintainer without posting details publicly.

Include the affected package version or commit, Python version, operating
system, impact and a minimal reproduction with synthetic data. Never include
real feed URLs, tokens, private messages or identifying information.
Keep reports out of public issues, discussions and pull requests.

## Exposed credentials

The complete feed URL grants account access to events. Revoke a leaked token
in account settings and generate a replacement. Avoid diagnostics that capture
request URLs or local variables. Review the [consumer safeguards](docs/security.md).

## Maintainer response

Acknowledge reports privately, assess impact, add regression tests with
synthetic data and coordinate disclosure. For a compromised release, suspend
publication, review workflow runs and trusted publisher settings, revoke
exposed credentials and coordinate with PyPI. Follow the
[repository protection checklist](CONTRIBUTING.md#repository-protections).
