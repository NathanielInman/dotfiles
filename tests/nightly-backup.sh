#!/usr/bin/env bash
# Runs scripts/cron-sites-nightly-backup.sh against throw-away repos and
# remotes. Each case is a way the backup once reported green over work that
# never left the disk.
set -uo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
script="$root/scripts/cron-sites-nightly-backup.sh"
bad=0
ok() { printf 'ok   %s\n' "$1"; }
no() { printf 'FAIL %s\n' "$1"; bad=1; }
check() { local d="$1"; shift; if "$@"; then ok "$d"; else no "$d"; sed 's/^/     /' "$T/out"; fi; }

export GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_SYSTEM=/dev/null
export GIT_AUTHOR_NAME=t GIT_AUTHOR_EMAIL=t@example.com GIT_COMMITTER_NAME=t GIT_COMMITTER_EMAIL=t@example.com

fresh() {
  T="$(mktemp -d)"
  export HOME="$T/home"
  mkdir -p "$HOME/Sites" "$T/nas" "$T/remotes"
  : >"$T/out"
}
# repo <name> <owner>: a clone with one pushed commit
repo() {
  git init -q --bare -b master "$T/remotes/$1.git"
  git init -q -b master "$HOME/Sites/$1"
  R="$HOME/Sites/$1"
  # repo_owner reads the first path segment after the host
  git -C "$R" config "url.$T/remotes/.pushInsteadOf" "https://example.test/$2/"
  git -C "$R" config "url.$T/remotes/.insteadOf" "https://example.test/$2/"
  git -C "$R" remote add origin "https://example.test/$2/$1.git"
  echo one >"$R/a"
  git -C "$R" add a
  git -C "$R" commit -qm one
  git -C "$R" push -qu origin master
  git -C "$R" remote set-head origin master >/dev/null
}
run() { # extra env as args
  env NAS_DIR="$T/nas" NAS_MOUNT="$T/nas" NAS_ANY=1 OWNERS="$OWN" "$@" bash "$script" >"$T/out" 2>&1
}
green() { run "$@"; }
red() { ! run "$@"; }
done_() { chmod -R u+rwX "$T"; rm -rf "$T"; }
remote_has() { git -C "$T/remotes/$1.git" show "$2:$3" >/dev/null 2>&1; }
snap="backup/auto/$(uname -n | tr -d '\n' | tr 'A-Z' 'a-z' | tr -c 'a-z0-9._-' '-')/master"
# restored <name> <ref> <file>: the file comes back from the bundle on a fresh clone
restored() {
  git clone -q "$T/remotes/$1.git" "$T/restore-$1" 2>/dev/null &&
    git -C "$T/restore-$1" fetch -q "$T/nas/bundles/$1.bundle" '+refs/*:refs/restored/*' &&
    git -C "$T/restore-$1" show "refs/restored/$2:$3" >/dev/null 2>&1
}
# The insteadOf rewrite makes git report the local path, so its first segment
# is the owner.
own() { OWN="$(printf %s "${T#/}" | cut -d/ -f1 | tr 'A-Z' 'a-z')"; }

fresh; own; repo owned me; echo two >"$R/b"
check "owned dirty checkout is committed and pushed" green
check "  and is on the remote" remote_has owned master b; done_

fresh; repo work corp; echo two >"$R/b"; OWN=nobody
check "work checkout is snapshotted" green
check "  onto the backup ref" remote_has work "$snap" b
check "  leaving the checkout alone" test "$(git -C "$R" status --porcelain)" = "?? b"; done_

fresh; repo r me; own; echo two >"$R/b"; : >"$R/.git/index.lock"
check "stale index.lock still backs up" green
check "  as a snapshot" remote_has r "$snap" b; done_

fresh; repo r me; own; echo two >"$R/b"; echo x >"$R/c"; chmod 000 "$R/c"
check "unreadable file fails the run" red
check "  but the rest is backed up" remote_has r "$snap" b; done_

fresh; repo w corp; OWN=nobody; echo two >"$R/b"; git init -q "$R/nested"; echo n >"$R/nested/n"
check "nested repo with no commits fails the run" red
check "  but the rest is backed up" remote_has w "$snap" b; done_

fresh; repo r me; OWN=nobody; echo two >"$R/b"; echo junk >"$R/.git/index"
check "corrupt index is not clean" red; done_

fresh; repo r me; OWN=nobody; echo junk >"$R/.git/refs/heads/master"
check "corrupt HEAD is not 'no commits yet'" red; done_

fresh; mkdir -p "$HOME/Sites/new"; git init -q "$HOME/Sites/new"
check "empty new repo is fine" green
echo x >"$HOME/Sites/new/f"; check "files in a repo with no commits fail" red; done_

fresh; repo r me; own; git -C "$R" checkout -qb other; echo o >"$R/a"; git -C "$R" commit -qam o
git -C "$R" checkout -q master; echo m >"$R/a"; git -C "$R" commit -qam m; git -C "$R" push -q
git -C "$R" merge -q other >/dev/null 2>&1; echo new >"$R/b"
check "interrupted merge is snapshotted, not skipped" green
check "  onto the backup ref" remote_has r "$snap" b
check "  and is still in progress" test -e "$R/.git/MERGE_HEAD"; done_

fresh; repo r me; own; echo two >"$R/b"; git -C "$R" add b; git -C "$R" commit -qm local
check "unpushed commit on a clean tree is bundled" green
check "  and restores" restored r heads/master b
before="$(stat -c %Y%s "$T/nas/bundles/r.bundle")"; check "second night changes nothing" green
check "  same bundle" test "$before" = "$(stat -c %Y%s "$T/nas/bundles/r.bundle")"
check "no temp refs left behind" test -z "$(git -C "$R" for-each-ref refs/nightly-backup)"
rm -rf "$T/nas"; check "unpushed commit with no NAS fails" red NAS_ANY=0; done_

fresh; repo r me; own; echo two >"$R/b"; mv "$T/remotes/r.git" "$T/remotes/gone"
check "both pushes failing is red" red
mv "$T/nas" "$T/nas-gone"
check "  and stays red the next night" red NAS_ANY=0; done_

fresh; repo r me; own; echo s >"$R/a"; git -C "$R" stash -q; echo s2 >"$R/a"; git -C "$R" stash -q
check "stashes are bundled" green
check "  both of them" restored r nightly-backup/stash/1 a; done_

fresh; repo r me; own; git -C "$R" worktree add -q -b wt "$T/elsewhere"; echo w >"$T/elsewhere/w"
check "dirty linked worktree is bundled" green
check "  wherever it is" restored r "nightly-backup/worktree/$(printf '%s' "$T/elsewhere" | tr -c 'A-Za-z0-9_-' '-' | sed 's/^-//')" w
check "  and left dirty" test "$(git -C "$T/elsewhere" status --porcelain)" = "?? w"; done_

fresh; repo r me; own; git -C "$R" worktree add -q --detach "$T/d"; echo w >"$T/d/w"
git -C "$T/d" add w; git -C "$T/d" commit -qm detached
check "commit on a detached worktree is bundled" green
check "  and restores" restored r "nightly-backup/head/$(printf '%s' "$T/d" | tr -c 'A-Za-z0-9_-' '-' | sed 's/^-//')" w; done_

fresh; repo r me; own; echo s >"$R/phone.token"; echo s >"$R/ok"
check "a token is held out and fails the run" red
check "  while the rest is pushed" remote_has r master ok
if remote_has r master phone.token; then no "  and never reaches the remote"; else ok "  and never reaches the remote"; fi
check "  ALLOW_RISKY overrides" green ALLOW_RISKY=1; done_

fresh; repo r me; own; for f in secret_store.rs tokenizer.py .env.example; do echo x >"$R/$f"; done
check "source that mentions secrets is not held out" green
check "  and is pushed" remote_has r master secret_store.rs; done_

fresh; repo dot-files me; own; echo app >"$R/state.json"; echo two >>"$R/a"
check "tracked-only repo is committed" green
check "  with its tracked change" test "$(git -C "$T/remotes/dot-files.git" show master:a | wc -l)" = 2
if remote_has dot-files master state.json; then no "  without untracked files"; else ok "  without untracked files"; fi
check "  which are in the bundle" restored dot-files "nightly-backup/worktree/$(printf '%s' "$R" | tr -c 'A-Za-z0-9_-' '-' | sed 's/^-//')" state.json; done_

fresh; repo dot-files me; own; git -C "$R" checkout -q --detach; echo app >"$R/state.json"; echo two >>"$R/a"
check "tracked-only repo on a detached head is snapshotted" green
if remote_has dot-files "${snap%master}detached" state.json; then no "  without untracked files"; else ok "  without untracked files"; fi; done_

fresh; mkdir -p "$HOME/Sites/loose/sub"; echo x >"$HOME/Sites/loose/sub/f"
check "loose folder is archived" green
check "  with its files" bash -c "tar --zstd -tf '$T/nas/loose/loose.tzst' | grep -qx loose/sub/f"; done_

fresh; rm -rf "$HOME/Sites"; mkdir "$HOME/Sites"
check "an unmounted ~/Sites fails" red; done_

fresh; repo r me; own; echo two >"$R/b"
check "dry run succeeds" green DRY_RUN=1
if remote_has r master b; then no "  and pushes nothing"; else ok "  and pushes nothing"; fi; done_

fresh; repo r me; own; echo two >"$R/b"
check "BUNDLE_ONLY succeeds" green BUNDLE_ONLY=1
if remote_has r master b; then no "  and pushes nothing"; else ok "  and pushes nothing"; fi
check "  but bundles the dirty checkout" restored r "nightly-backup/worktree/$(printf '%s' "$R" | tr -c 'A-Za-z0-9_-' '-' | sed 's/^-//')" b; done_

exit $bad
