# Security

Report vulnerabilities privately using GitHub private vulnerability reporting.
If it is unavailable, ask a maintainer for a private channel without posting
sensitive details. Include a minimal synthetic reproduction and the affected version.

Only use URLs supplied by your own account. Store the full URL as a secret.
Revoke any exposed token in account settings and generate a replacement.
Avoid traceback tools that capture local variables or request data. Never
share screenshots containing the URL or private event data.

## Maintainer response

The project is pre-release. Security fixes currently target the main branch.
Acknowledge reports privately, assess impact, prepare regression tests with
synthetic inputs and coordinate disclosure with affected maintainers. If a
release is compromised, suspend publishing, review workflow runs and trusted
publisher settings, revoke exposed credentials and coordinate with PyPI.

See [consumer safeguards](docs/security.md) and the
[repository protection checklist](CONTRIBUTING.md#repository-protections).
