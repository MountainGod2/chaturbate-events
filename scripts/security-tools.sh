#!/usr/bin/env bash
# Install digest-verified scanners for the Linux x86-64 security jobs.
set -euo pipefail
dest="${1:?pass a tools directory}"
mkdir -p "$dest"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
install_scanner() {
    local name="$1" url="$2" digest="$3"
    curl --fail --silent --show-error --location --retry 3 --proto '=https' "$url" -o "$tmp/$name.tgz"
    echo "$digest  $tmp/$name.tgz" | sha256sum --check -
    tar -xzf "$tmp/$name.tgz" -C "$tmp"
    install -m 755 "$(find "$tmp" -type f -name "$name" -print -quit)" "$dest/$name"
}
install_scanner gitleaks \
    https://github.com/gitleaks/gitleaks/releases/download/v8.30.1/gitleaks_8.30.1_linux_x64.tar.gz \
    551f6fc83ea457d62a0d98237cbad105af8d557003051f41f3e7ca7b3f2470eb
install_scanner cargo-deny \
    https://github.com/EmbarkStudios/cargo-deny/releases/download/0.22.3/cargo-deny-0.22.3-x86_64-unknown-linux-musl.tar.gz \
    f035cdae94653ba549241b4ef9e442b35649e9f7f5c1ee462381571763a9ff8c
