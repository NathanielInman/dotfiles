#!/usr/bin/env bash
# Is what this repo says the machine has, what the machine has? Every package
# in packages/, but for STOW_SKIP in rebuild/config.sh, must have every tracked file linked, with
# no directory folded into the repo and nothing replaced by a real file, and
# the installed copies of etc/ and usr/ must match. Runs nightly from
# Switchyard (tasks.d/checks.toml); prints error: lines and exits 1 on drift.
#
#   ./install.sh -r <package>   fixes an unlinked file
set -uo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
home="${1:-$HOME}"
# shellcheck source=../rebuild/config.sh
source "$root/rebuild/config.sh"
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
  [[ " $STOW_SKIP " == *" $pkg "* ]] && continue
  while IFS= read -r -d '' f; do
    f="${f#packages/"$pkg"/}"
    ignored "$f" "$pkg" && continue
    if [[ "$(readlink -f "$home/$f")" == "$root/packages/$pkg/$f" ]]; then
      [[ -L "$home/$f" ]] || err "$pkg: a directory above $home/$f is folded into the repo"
    elif [[ -e "$home/$f" ]]; then
      err "$pkg: $home/$f is not the repo's file"
    else
      err "$pkg: $home/$f is not linked"
    fi
  done < <(git ls-files -z "packages/$pkg")
done

while IFS= read -r -d '' f; do
  [[ -e "/$f" ]] || continue # optional; install.sh -s offers it
  if [[ "$f" == etc/systemd/system/dictation-release@.service ]]; then
    sed "s/__USER__/${USER:-$(id -un)}/g" "$f" | cmp -s - "/$f" || err "/$f differs from the repo's copy (./install.sh -s)"
  else
    cmp -s "$f" "/$f" || err "/$f differs from the repo's copy (./install.sh -s)"
  fi
done < <(git ls-files -z etc usr)

for s in niri-launch openvpn3-tun-dns; do
  [[ -e "/usr/local/bin/$s" ]] || continue
  cmp -s "scripts/$s" "/usr/local/bin/$s" || err "/usr/local/bin/$s differs from scripts/$s"
done

exit $bad
