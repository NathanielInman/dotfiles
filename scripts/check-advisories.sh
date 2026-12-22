#!/usr/bin/env bash
# Weekly (Switchyard's lamproom-advisories task): runs `cargo deny check advisories`
# across every local repo under ~/Sites that carries a deny.toml.
# Prints one `error:` line per repo with an advisory and exits non-zero.
set -uo pipefail
SITES="${BAR_APPS:-$HOME/Sites}"

if ! command -v cargo-deny >/dev/null 2>&1; then
  echo "error: cargo-deny is not installed (sudo pacman -S cargo-deny)"
  exit 1
fi

run=()
command -v lowprio >/dev/null 2>&1 && run=(env LOWPRIO_HERE=1 lowprio)

checked=0
failed=()
for cfg in "$SITES"/*/deny.toml; do
  [[ -f $cfg ]] || continue
  repo="$(dirname "$cfg")"
  name="$(basename "$repo")"
  checked=$((checked + 1))
  echo "== $name"
  if ! (cd "$repo" && ${run[@]+"${run[@]}"} cargo deny check advisories); then
    failed+=("$name: cargo deny check advisories failed")
  fi
done

for f in "${failed[@]}"; do echo "error: $f"; done
echo "checked $checked repos, ${#failed[@]} failed"
(( ${#failed[@]} == 0 ))
