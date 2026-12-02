#!/usr/bin/env bash
# Runs scripts/git-sync.sh against throw-away clones.
set -uo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
export GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_SYSTEM=/dev/null
export GIT_AUTHOR_NAME=t GIT_AUTHOR_EMAIL=t@example.com GIT_COMMITTER_NAME=t GIT_COMMITTER_EMAIL=t@example.com
bad=0
check() { local d="$1"; shift; if "$@"; then echo "ok   $d"; else echo "FAIL $d"; cat "$T/out"; bad=1; fi; }
fresh() {
  T="$(mktemp -d)"; : >"$T/out"
  git init -q --bare -b master "$T/r.git"
  git clone -q "$T/r.git" "$T/a" 2>/dev/null
  git -C "$T/a" checkout -q -B master
  echo one >"$T/a/f"; git -C "$T/a" add f; git -C "$T/a" commit -qm one; git -C "$T/a" push -qu origin master
  git -C "$T/a" remote set-head origin master >/dev/null
  git clone -q "$T/r.git" "$T/b"
}
sync() { "$root/scripts/git-sync.sh" "$T/a" >"$T/out" 2>&1; }
red() { ! sync; }
theirs() { echo "$1" >"$T/b/f"; git -C "$T/b" commit -qam theirs; git -C "$T/b" push -q; }
at_remote() { git -C "$T/r.git" show master:"$1" 2>/dev/null; }
done_() { rm -rf "$T"; }

fresh; check "nothing to do" sync; done_
fresh; echo two >"$T/a/g"; check "a local edit is pushed" sync; check "  and arrives" test "$(at_remote g)" = two; done_
fresh; theirs two; check "a remote commit is pulled" sync; check "  and arrives" grep -q two "$T/a/f"; done_
fresh; theirs two; echo three >"$T/a/g"; check "both at once" sync; check "  pushed too" test "$(at_remote g)" = three; done_
fresh; theirs two; echo mine >"$T/a/f"; check "a conflicting edit fails" red
check "  and stays red the next hour" red
check "  with no markers on the remote" test "$(at_remote f)" = two
check "  and the edit is kept" test -n "$(git -C "$T/a" stash list)"; done_
fresh; printf '\0a' >"$T/a/f"; git -C "$T/a" commit -qam bin; git -C "$T/a" push -q; git -C "$T/b" pull -q
printf '\0theirs' >"$T/b/f"; git -C "$T/b" commit -qam t; git -C "$T/b" push -q; printf '\0mine' >"$T/a/f"
check "a conflicting binary fails" red; check "  and its edit is kept" test -n "$(git -C "$T/a" stash list)"; done_
fresh; git -C "$T/a" checkout -q -b draft; echo x >"$T/a/g"; check "another branch fails" red; done_
fresh; git -C "$T/a" checkout -q -b draft --track origin/master; git -C "$T/a" push -q origin HEAD:draft
git -C "$T/a" branch -q -u origin/draft; echo x >"$T/a/g"; check "a tracked other branch fails" red; done_
fresh; git -C "$T/a" checkout -q --detach; check "a detached head fails" red; done_
fresh; theirs two; echo x >"$T/a/g"; git -C "$T/a" add g; git -C "$T/a" commit -qm x; check "diverged fails" red; done_
fresh; mv "$T/r.git" "$T/x.git"; check "no remote fails" red; done_
fresh; printf '<<<<<<< a\nx\n=======\ny\n>>>>>>> b\n' >"$T/a/f"; check "leftover markers fail" red; done_
fresh; git -C "$T/a" remote set-head origin -d; echo two >"$T/a/g"; check "no origin/HEAD still syncs" sync; done_
fresh; printf 'Heading\n=======\n' >"$T/a/f"; check "a Markdown heading is not a marker" sync; done_
exit $bad
