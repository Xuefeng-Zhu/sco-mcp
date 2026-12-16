#!/usr/bin/env bash
# Development only. Transfer tracked files or a complete local git bundle.
set -euo pipefail
cd "$(dirname "$0")/.."
dest=${1:-dev}
[[ $dest =~ ^[a-z]+$ ]]
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
if [[ ${2:-} == bundle ]]; then
  git bundle create "$tmp/data" --all
  unpack="git clone /root/$dest.bin $dest"
else
  git ls-files -z | tar czf "$tmp/data" --null -T -
  unpack="mkdir -p $dest && tar xzf $dest.bin -C $dest"
fi
base64 < "$tmp/data" | tr -d '\n' | split -b 48000 - "$tmp/part"
op='>'
for part in "$tmp"/part*; do
  ../sx.sh "echo $(cat "$part") | base64 -d $op $dest.bin" | grep -q 'exit 0'
  op='>>'
done
../sx.sh "$unpack"
