#!/usr/bin/env bash
# Install digest-verified scanners for the Linux x86-64 security jobs.
set -euo pipefail
dest="${1:?pass a tools directory}"
mkdir -p "$dest"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
install_scanner() {
    local repo="$1" tag="$2" digest="$3"
    local name="${repo##*/}" asset
    case "$repo" in
        gitleaks/gitleaks) asset="gitleaks_${tag#v}_linux_x64.tar.gz" ;;
        EmbarkStudios/cargo-deny) asset="cargo-deny-$tag-x86_64-unknown-linux-musl.tar.gz" ;;
        *) return 1 ;;
    esac
    local url="https://github.com/$repo/releases/download/$tag/$asset"
    curl --fail --silent --show-error --location --retry 3 --proto '=https' "$url" -o "$tmp/$name.tgz"
    echo "$digest  $tmp/$name.tgz" | sha256sum --check -
    tar -xzf "$tmp/$name.tgz" -C "$tmp"
    install -m 755 "$(find "$tmp" -type f -name "$name" -print -quit)" "$dest/$name"
}
install_scanner gitleaks/gitleaks v8.30.1 551f6fc83ea457d62a0d98237cbad105af8d557003051f41f3e7ca7b3f2470eb
install_scanner EmbarkStudios/cargo-deny 0.22.3 f035cdae94653ba549241b4ef9e442b35649e9f7f5c1ee462381571763a9ff8c
