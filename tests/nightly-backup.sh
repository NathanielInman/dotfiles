#!/usr/bin/env bash
# Runs scripts/cron-sites-nightly-backup.sh against throw-away repos and
# remotes. Each case is a way the backup once went green over work that never
# reached a remote, or published something it should not have.
set -uo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
script="$root/scripts/cron-sites-nightly-backup.sh"
bad=0
ok() { printf 'ok   %s\n' "$1"; }
no() { printf 'FAIL %s\n' "$1"; sed 's/^/     /' "$T/out"; bad=1; }
check() { local d="$1"; shift; if "$@"; then ok "$d"; else no "$d"; fi; }
hidden() { local d="$1"; shift; if "$@"; then no "$d"; else ok "$d"; fi; }

export GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_SYSTEM=/dev/null
export GIT_AUTHOR_NAME=t GIT_AUTHOR_EMAIL=t@example.com GIT_COMMITTER_NAME=t GIT_COMMITTER_EMAIL=t@example.com
host="$(uname -n | tr -d '\n' | tr 'A-Z' 'a-z' | tr -c 'a-z0-9._-' '-')"
snap="backup/auto/$host/master"

fresh() {
  T="$(mktemp -d)"
  export HOME="$T/home"
  mkdir -p "$HOME/Sites" "$T/remotes"
  : >"$T/out"
  PUB=""
  own
}
# A remote is a path here, so its "owner" is the path's first folder.
own() { OWN="$(printf %s "${T#/}" | cut -d/ -f1 | tr 'A-Z' 'a-z')"; }
work() { OWN=nobody; }
repo() { # repo <name> [remote name]
  local r="${2:-$1}"
  [[ -d "$T/remotes/$r.git" ]] || git init -q --bare -b master "$T/remotes/$r.git"
  git init -q -b master "$HOME/Sites/$1"
  R="$HOME/Sites/$1"
  git -C "$R" remote add origin "$T/remotes/$r.git"
  if git -C "$R" fetch -q origin master 2>/dev/null; then
    git -C "$R" reset -q --hard FETCH_HEAD
  else
    echo one >"$R/a"
    git -C "$R" add a
    git -C "$R" commit -qm one
    git -C "$R" push -qu origin master
  fi
}
run() { env OWNERS="$OWN" PUBLIC_REPOS="$PUB" "$@" bash "$script" >"$T/out" 2>&1; }
green() { run "$@"; }
red() { ! run "$@"; }
done_() { chmod -R u+rwX "$T"; rm -rf "$T"; }
has() { git -C "$T/remotes/$1.git" show "$2:$3" >/dev/null 2>&1; }
says() { grep -q -- "$1" "$T/out"; }

# --- work reaches a remote ---------------------------------------------------
fresh; repo r; echo two >"$R/b"
check "owned checkout is committed and pushed" green
check "  and is on the remote" has r master b
check "  and the next night is clean" green
check "  for real" says "r: clean"; done_

fresh; work; repo r; echo two >"$R/b"
check "work checkout is snapshotted" green
check "  onto the backup ref" has r "$snap" b
check "  leaving the checkout alone" test "$(git -C "$R" status --porcelain)" = "?? b"
tip="$(git -C "$T/remotes/r.git" rev-parse "$snap")"; run
check "  the same commit every night" test "$tip" = "$(git -C "$T/remotes/r.git" rev-parse "$snap")"; done_

fresh; work; repo one shared; echo x >"$R/only-one"; repo two shared; echo x >"$R/only-two"
check "two clones of one remote" green
check "  keep a snapshot each" has shared "$snap@one" only-one
check "  not over each other" has shared "$snap@two" only-two; done_

fresh; repo r; echo two >"$R/b"; : >"$R/.git/index.lock"
check "stale index.lock still backs up" green
check "  as a snapshot" has r "$snap" b; done_

fresh; repo r; git -C "$R" checkout -q -b other; echo o >"$R/a"; git -C "$R" commit -qam o
git -C "$R" checkout -q master; echo m >"$R/a"; git -C "$R" commit -qam m; git -C "$R" push -q
git -C "$R" merge -q other >/dev/null 2>&1; echo new >"$R/b"
check "interrupted merge is snapshotted" green
check "  onto the backup ref" has r "$snap" b
check "  and is still in progress" test -e "$R/.git/MERGE_HEAD"; done_

fresh; repo r; git -C "$R" checkout -q --detach; echo new >"$R/b"
check "detached head is snapshotted" green
check "  onto its own ref" has r "backup/auto/$host/detached" b; done_

fresh; repo r; git clone -q "$T/remotes/r.git" "$T/other"; echo x >"$T/other/z"; git -C "$T/other" add z
git -C "$T/other" commit -qm z; git -C "$T/other" push -q; echo two >"$R/b"
check "rejected push falls back" green
check "  to the backup ref" has r "$snap" b; done_

fresh; repo r; mkdir -p "$R/sub dir"; printf x >"$R/sub dir/ü [1]*"
check "odd file names" green; check "  arrive" has r master "sub dir/ü [1]*"; done_

# --- a problem is red --------------------------------------------------------
fresh; repo r; echo two >"$R/b"; echo x >"$R/c"; chmod 000 "$R/c"
check "unreadable file fails the run" red
check "  but the rest is backed up" has r "$snap" b; done_

fresh; work; repo r; echo two >"$R/b"; echo junk >"$R/.git/index"
check "corrupt index is not clean" red; done_

fresh; work; repo r; echo junk >"$R/.git/refs/heads/master"
check "corrupt HEAD is not 'no commits yet'" red; done_

fresh; mkdir "$HOME/Sites/new"; git init -q "$HOME/Sites/new"
check "empty new repo is fine" green
echo x >"$HOME/Sites/new/f"; check "  files in it are not" red; done_

fresh; repo r; echo two >"$R/b"; mv "$T/remotes/r.git" "$T/remotes/gone"
check "both pushes failing is red" red; done_

fresh; repo r; git -C "$R" remote remove origin; echo two >"$R/b"
check "dirty with no origin is red" red; done_

fresh; check "an unmounted ~/Sites is red" red; done_

fresh; repo a; echo two >"$R/b"; repo b; echo two >"$R/b"; mv "$T/remotes/a.git" "$T/remotes/gone"
check "one failing repo is red" red
check "  and the others still go" has b master b; done_

fresh; repo r; echo two >"$R/b"; git -C "$R" config status.showUntrackedFiles no
check "hidden untracked files are still seen" green; check "  and pushed" has r master b; done_

fresh; repo r; echo two >"$R/b"
git -C "$R" config remote.origin.uploadpack true; git -C "$R" config remote.origin.receivepack "sleep 60;"
SECONDS=0; check "a push that hangs is red" red PUSH_TIMEOUT=1
check "  within its timeout" test "$SECONDS" -lt 30; done_

fresh; repo r; mkdir -p "$HOME/.local/state/sites-nightly-backup"
( exec 9>"$HOME/.local/state/sites-nightly-backup/lock"; flock 9; check "a second run at once is red" red; exit $bad ) || bad=1; done_

# --- nothing is published that should not be ---------------------------------
glpat="glpat""-abcdefghijklmnopqrst"
for f in phone.token .ENV .envrc release.jks AuthKey_X.p8 work.ovpn .pgpass id_ecdsa kubeconfig prod.tfvars Token.json \
         secrets/prod.json Secrets.yaml secrets.py config.env.local cookies.txt deep/dir/.npmrc my-credentials.txt; do
  fresh; repo r; mkdir -p "$R/$(dirname "$f")"; echo x >"$R/$f"; echo x >"$R/ok"
  check "untracked $f fails the run" red
  hidden "  and stays here" has r master "$f"
  check "  while the rest goes" has r master ok; done_
done
fresh; repo r; for f in secret_store.rs tokenizer.py .env.example password-field.tsx design-tokens.json; do echo x >"$R/$f"; done
check "source that mentions secrets is not held out" green
check "  and goes" has r master password-field.tsx; done_

fresh; repo r; echo x >"$R/.env"; git -C "$R" add -f .env; echo two >"$R/b"
check "a staged .env fails the run" red
hidden "  and stays here" has r master .env
hidden "  on the backup ref too" has r "$snap" .env
check "  while the rest goes" has r "$snap" b
check "  and stays staged" test -n "$(git -C "$R" diff --cached --name-only)"; done_

fresh; repo r; echo x >"$R/.env"; git -C "$R" add -N .env
check "an intent-to-add .env fails the run" red; hidden "  and stays here" has r master .env; done_

fresh; repo r; echo "token = $glpat" >"$R/config.toml"
check "a new file with a token in it fails the run" red; hidden "  and stays here" has r master config.toml; done_

fresh; repo r; echo "token = $glpat" >>"$R/a"; echo two >"$R/b"
check "a token added to a tracked file fails the run" red
check "  and stays here" test "$(git -C "$T/remotes/r.git" show master:a)" = one
check "  while the rest goes" has r master b; done_

fresh; repo r; echo "token = $glpat" >>"$R/a"; git -C "$R" add a; echo two >"$R/b"
check "a staged one too" red
check "  stays here" test "$(git -C "$T/remotes/r.git" show "$snap:a")" = one; done_

fresh; work; repo r; echo x >"$R/.env"; echo two >"$R/b"
check "work repos hold credentials out too" red; hidden "  for real" has r "$snap" .env; done_

fresh; repo r; echo s >"$R/phone.token"; check "ALLOW_RISKY overrides" green ALLOW_RISKY=1
check "  and it goes" has r master phone.token; done_

fresh; PUB=r; repo r; echo new >"$R/new"; echo two >>"$R/a"
check "public repo is committed" green
check "  with its tracked changes" test "$(git -C "$T/remotes/r.git" show master:a | wc -l)" = 2
hidden "  without untracked files" has r master new; done_

fresh; PUB=r; repo r; echo new >"$R/new"; git -C "$R" add new
check "public repo with a half-made commit" green
hidden "  is left for me to finish" has r master new; done_

fresh; PUB=r; repo r; git -C "$R" checkout -q --detach; echo new >"$R/new"; echo two >>"$R/a"
check "public detached head" green
hidden "  without untracked files" has r "backup/auto/$host/detached" new; done_

fresh; PUB=dotfiles; repo anything dotfiles; mkdir -p "$R/pkglist"; echo p >"$R/pkglist/l"; git -C "$R" add .; git -C "$R" commit -qm p
git -C "$R" push -q; echo q >>"$R/pkglist/l"; echo edit >>"$R/a"; echo app >"$R/state.json"
check "dot-files commits only its generated files" green
check "  the package list goes" test "$(git -C "$T/remotes/dotfiles.git" show master:pkglist/l | wc -l)" = 2
check "  an edit stays" test "$(git -C "$T/remotes/dotfiles.git" show master:a)" = one
hidden "  and so does a new file" has dotfiles master state.json
check "  whatever the folder is called" says "anything: dirty"; done_

fresh; PUB=dotfiles; repo dot-files dotfiles; echo edit >>"$R/a"; git -C "$R" checkout -q --detach
check "dot-files on a detached head" green
hidden "  pushes no snapshot" has dotfiles "backup/auto/$host/detached@dot-files" a; done_

fresh; repo r; git init -q "$R/nested"; echo n >"$R/nested/n"; git -C "$R/nested" add n; git -C "$R/nested" commit -qm n; echo two >"$R/b"
check "nested repo" green
hidden "  is not pushed as a bare commit id" test -n "$(git -C "$T/remotes/r.git" ls-tree master nested)"
check "  while the rest goes" has r master b; done_

fresh; repo r; echo two >"$R/b"; check "dry run succeeds" green DRY_RUN=1
hidden "  and pushes nothing" has r master b; done_

exit $bad
