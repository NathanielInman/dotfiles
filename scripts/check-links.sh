#!/usr/bin/env bash
# Is what this repo says the machine has, what the machine has? Every package
# in packages/ that is stowed here must have every tracked file linked, with
# no directory folded into the repo and nothing replaced by a real file, and
# the installed copies of etc/ and usr/ must match. Runs nightly from
# Switchyard (tasks.d/checks.toml); prints error: lines and exits 1 on drift.
#
#   ./install.sh -r <package>   fixes an unlinked file
set -uo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
home="${1:-$HOME}"
bad=0
err() { printf 'error: %s\n' "$*" >&2; bad=1; }

# Stow skips what its ignore list names; with no list of its own a package
# gets stow's default, which skips README*, LICENSE* and .gitignore.
ignored() {
  [[ ${1##*/} == .stow-local-ignore ]] && return 0
  [[ $1 == README* || $1 == LICENSE* || $1 == COPYING ]] && return 0
  [[ ${1##*/} == .gitignore && ! -e $root/packages/$2/.stow-local-ignore ]]
}

cd "$root" || exit 1
for pkg in packages/*/; do
  pkg="${pkg#packages/}"
  pkg="${pkg%/}"
  linked=() missing=()
  while IFS= read -r -d '' f; do
    f="${f#packages/"$pkg"/}"
    ignored "$f" "$pkg" && continue
    if [[ "$(readlink -f "$home/$f")" == "$root/packages/$pkg/$f" ]]; then
      linked+=("$f")
      [[ -L "$home/$f" ]] || err "$pkg: a directory above ~/$f is folded into the repo"
    elif [[ -e "$home/$f" ]]; then
      missing+=("~/$f is not the repo's file")
    else
      missing+=("~/$f is not linked")
    fi
  done < <(git ls-files -z "packages/$pkg")
  # Nothing linked at all means the package is not for this machine.
  (( ${#linked[@]} )) || continue
  for f in "${missing[@]}"; do err "$pkg: $f"; done
done

while IFS= read -r -d '' f; do
  [[ -e "/$f" ]] || continue # optional; install.sh -s offers it
  cmp -s "$f" "/$f" || err "/$f differs from the repo's copy (./install.sh -s)"
done < <(git ls-files -z etc usr)

exit $bad
