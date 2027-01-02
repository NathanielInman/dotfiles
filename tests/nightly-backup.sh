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
run() { env OWNERS="$OWN" PUBLIC_REPOS="$PUB" BUSY_MTIME_MINS=0 WAYBILL_CLAIMS_DIR="$T/no-claims" YARD_CMD=false "$@" bash "$script" >"$T/out" 2>&1; }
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
check "public repo is left alone" green
check "  without tracked edits pushed" test "$(git -C "$T/remotes/r.git" show master:a | wc -l)" = 1
hidden "  and without untracked files" has r master new; done_

fresh; PUB=r; repo r; echo new >"$R/new"; git -C "$R" add new; echo two >>"$R/a"
check "public repo with staged files is left alone" green
hidden "  and stays off the remote" has r master new
check "  and keeps tracked edits local" test "$(git -C "$T/remotes/r.git" show master:a | wc -l)" = 1; done_

fresh; PUB=r; repo r; git -C "$R" checkout -q --detach; echo new >"$R/new"; echo two >>"$R/a"
check "public detached head is left alone" green
hidden "  without pushing a backup ref" has r "backup/auto/$host/detached" a; done_

fresh; work; PUB=r; repo r; echo new >"$R/new"; echo two >>"$R/a"
check "non-owned public repo is left alone" green
hidden "  without pushing a backup ref" has r "$snap" a; done_

fresh; PUB=dotfiles; repo anything dotfiles; mkdir -p "$R/pkglist"; echo p >"$R/pkglist/l"; git -C "$R" add .; git -C "$R" commit -qm p
git -C "$R" push -q; echo q >>"$R/pkglist/l"; echo edit >>"$R/a"; echo app >"$R/state.json"
check "dot-files commits only its generated files" green
check "  the package list goes" test "$(git -C "$T/remotes/dotfiles.git" show master:pkglist/l | wc -l)" = 2
check "  an edit stays" test "$(git -C "$T/remotes/dotfiles.git" show master:a)" = one
hidden "  and so does a new file" has dotfiles master state.json
check "  whatever the folder is called" says "anything: dirty"; done_

fresh; PUB=dotfiles; repo dot-files dotfiles; mkdir -p "$R/pkglist"; echo p >"$R/pkglist/l"; git -C "$R" add .; git -C "$R" commit -qm p
git -C "$R" push -q; echo local >"$R/local"; git -C "$R" add local; git -C "$R" commit -qm local; echo q >>"$R/pkglist/l"
check "dot-files with unpushed commits skips committing" green
check "  leaving pkglist unpushed" test "$(git -C "$T/remotes/dotfiles.git" show master:pkglist/l | wc -l)" = 1
hidden "  and local commits unpushed" has dotfiles master local; done_

fresh; PUB=dotfiles; repo dot-files dotfiles; mkdir -p "$R/pkglist"; echo p >"$R/pkglist/l"; git -C "$R" add .; git -C "$R" commit -qm p
git -C "$R" push -q; git -C "$R" checkout -qb local-only; echo q >>"$R/pkglist/l"
check "dot-files on a local branch skips committing" green
hidden "  leaving branch local" git -C "$T/remotes/dotfiles.git" show-ref --verify --quiet refs/heads/local-only; done_

fresh; PUB=dotfiles; repo dot-files dotfiles; echo edit >>"$R/a"; git -C "$R" checkout -q --detach
check "dot-files on a detached head" green
hidden "  pushes no snapshot" has dotfiles "backup/auto/$host/detached@dot-files" a; done_

# --- regression guards -------------------------------------------------------
fresh; repo r
{ echo "token = $glpat"; python3 -c 'print("\n".join(f"line {i} padding padding padding" for i in range(6000)))'; } >>"$R/a"
echo two >"$R/b"
check "token before 200KB tracked diff fails the run" red
check "  and does not push the token" test "$(git -C "$T/remotes/r.git" show master:a)" = one
check "  while the rest goes" has r master b; done_

fresh; repo r; echo line1 >"$R/a"; git -C "$R" commit -qam line1; git -C "$R" push -q
echo stash-mine >"$R/a"; git -C "$R" stash push -q
echo upstream >"$R/a"; git -C "$R" commit -qam upstream; git -C "$R" push -q
git -C "$R" stash pop -q >/dev/null 2>&1 || true
check "conflicted stash pop fails the run" red
check "  without pushing conflict markers to master" test "$(git -C "$T/remotes/r.git" show master:a)" = upstream
check "  still keeps index unmerged" test -n "$(git -C "$R" ls-files -u)"
check "  and snapshots to backup ref" has r "$snap" a; done_

fresh; repo r; echo two >"$R/b"
mv "$T/remotes/r.git" "$T/remotes/gone"
check "failed push leaves stranded nightly commit red" red
mv "$T/remotes/gone" "$T/remotes/r.git"
mv "$T/remotes/r.git" "$T/remotes/gone"
check "  still red while remote is gone" red
mv "$T/remotes/gone" "$T/remotes/r.git"
check "  then retries and pushes when clean" green
check "  and arrives on master" has r master b; done_

fresh; repo r; ln -s target "$R/sym"; git -C "$R" add sym; git -C "$R" commit -qm sym; git -C "$R" push -q
rm "$R/sym"; echo "token = $glpat" >"$R/sym"; echo two >"$R/b"
check "symlink replaced by file with token fails" red
check "  and symlink stays on remote" test "$(git -C "$T/remotes/r.git" show master:sym)" = target
check "  while the rest goes" has r master b; done_

fresh; repo r; printf 'bin -diff\n' >"$R/.gitattributes"; printf 'a\x00b\n' >"$R/bin"
git -C "$R" add .gitattributes bin; git -C "$R" commit -qm bin; git -C "$R" push -q
printf 'c\x00\ntoken = %s\n' "$glpat" >>"$R/bin"; echo two >"$R/b"
check "token in -diff binary file fails" red
hidden "  and stays off remote" grep -qa "$glpat" <(git -C "$T/remotes/r.git" show master:bin)
check "  while the rest goes" has r master b; done_

fresh; work; repo r; echo orig1 >"$R/skp"; echo orig2 >"$R/ass"
git -C "$R" add skp ass; git -C "$R" commit -qm flags; git -C "$R" push -q
git -C "$R" update-index --skip-worktree skp
git -C "$R" update-index --assume-unchanged ass
echo "token = $glpat" >"$R/skp"; echo "token = $glpat" >"$R/ass"; echo two >"$R/b"
check "skip-worktree and assume-unchanged in snapshot" green
check "  keep skp at HEAD" test "$(git -C "$T/remotes/r.git" show "$snap:skp")" = orig1
check "  keep ass at HEAD" test "$(git -C "$T/remotes/r.git" show "$snap:ass")" = orig2
check "  while other edits go" has r "$snap" b; done_

pgp_hdr="-----BEGIN PGP ""PRIVATE KEY BLOCK-----"
age_key="AGE-SECRET-KEY-""1ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"
sk_proj="sk-proj-""abcdefghijklmnopqrstuvwxyz1234"
gocspx="GOCSPX-""abcdefghijklmnopqrstuvwxyz"
glrt="glrt-""abcdefghijklmnopqrst"
rklive="rk_live_""abcdefghijklmnopqrst"
hf_tok="hf_""abcdefghijklmnopqrstuvwxyz1234"
slack_hook="https://hooks.slack.com/services/T""12345678/B12345678/abcdefghijklmnop"
for pat in "$pgp_hdr" "$age_key" "$sk_proj" "$gocspx" "$glrt" "$rklive" "$hf_tok" "$slack_hook"; do
  fresh; repo r; printf 'v = %s\n' "$pat" >"$R/c.txt"
  check "widened secret pattern blocked (${pat:0:12})" red
  hidden "  and stays off remote" has r master c.txt; done_
done

fresh; repo r; echo two >"$R/b"
check "backup commit includes [skip ci]" green
check "  in commit subject" grep -qF '[skip ci]' <(git -C "$T/remotes/r.git" log -1 --format=%s master); done_

fresh
parsed="$(bash -c "$(sed -n '/^url_parts()/,/^}/p' "$script"); url_parts 'ssh://git@ssh.github.com:443/MyOwner/MyRepo.git'; printf '%s/%s' \"\$OWNER\" \"\$REPO_NAME\"")"
check "url_parts strips port on ssh:// URLs" test "$parsed" = "myowner/myrepo"; done_

fresh; repo r; git -C "$R" remote set-url origin "https://git.unknown.example:8443/$OWN/r.git"; echo two >"$R/b"
check "unknown host fails closed as public" green
check "  and is left to home backup" says "public, left to the home backup"; done_

fresh; PUB=pub; repo priv; git init -q --bare -b master "$T/remotes/pub.git"
git -C "$R" remote set-url --push origin "$T/remotes/pub.git"; echo two >"$R/b"
check "public pushurl overrides private fetch url" green
hidden "  and pushes nothing" has pub master b; done_

fresh; repo r; truncate -s 2048 "$R/big.bin"; echo ok >"$R/ok"
check "oversized new file fails the run" red MAX_FILE_BYTES=1024
hidden "  and stays off remote" has r master big.bin
check "  while smaller files go" has r master ok; done_

fresh; repo r; git init -q "$R/nested"; echo n >"$R/nested/n"; git -C "$R/nested" add n; git -C "$R/nested" commit -qm n; echo two >"$R/b"
check "nested repo" green
hidden "  is not pushed as a bare commit id" test -n "$(git -C "$T/remotes/r.git" ls-tree master nested)"
check "  while the rest goes" has r master b; done_

fresh; repo r; echo two >"$R/b"; check "dry run succeeds" green DRY_RUN=1
hidden "  and pushes nothing" has r master b; done_

# --- busy owned private repos fall back to snapshots -------------------------
fresh; repo r; echo two >"$R/b"
check "recently modified owned repo snapshots instead of committing" green BUSY_MTIME_MINS=15
check "  onto the backup ref" has r "$snap" b
hidden "  without committing to master" has r master b
check "  leaving the checkout dirty" test "$(git -C "$R" status --porcelain)" = "?? b"
check "  and logs why" says "busy (modified < 15m ago) -> snapshot"; done_

fresh; repo r; echo two >"$R/b"; touch -d '30 minutes ago' "$R/b"
check "idle owned repo past mtime cutoff commits directly" green BUSY_MTIME_MINS=15
check "  onto master" has r master b; done_

fresh; repo r; echo two >"$R/b"; mkdir -p "$T/claims"
printf '{"pid":%d,"cwd":"%s"}\n' "$$" "$R" >"$T/claims/live.json"
check "owned repo with live Waybill claim snapshots" green WAYBILL_CLAIMS_DIR="$T/claims"
check "  onto the backup ref" has r "$snap" b
hidden "  without committing to master" has r master b
check "  leaving the checkout dirty" test "$(git -C "$R" status --porcelain)" = "?? b"
check "  and logs why" says "busy (active Waybill claim) -> snapshot"; done_

fresh; repo r; echo two >"$R/b"; mkdir -p "$T/claims"
dead_pid="$(bash -c 'echo $$')"
printf '{"pid":%d,"cwd":"%s"}\n' "$dead_pid" "$R" >"$T/claims/stale.json"
check "owned repo with stale Waybill claim commits directly" green WAYBILL_CLAIMS_DIR="$T/claims"
check "  onto master" has r master b; done_

fresh; repo r; echo two >"$R/b"
printf '#!/usr/bin/env bash\nprintf '\''[{"id":"exec.r.test","phase":"building","dir":"%%s"}]\\n'\'' "%s"\n' "$R" >"$T/fake-yard"
chmod +x "$T/fake-yard"
check "owned repo with active Switchyard job snapshots" green YARD_CMD="$T/fake-yard"
check "  onto the backup ref" has r "$snap" b
hidden "  without committing to master" has r master b
check "  leaving the checkout dirty" test "$(git -C "$R" status --porcelain)" = "?? b"
check "  and logs why" says "busy (active Switchyard job) -> snapshot"; done_

fresh; repo r; echo two >"$R/b"
printf '#!/usr/bin/env bash\nprintf '\''[{"id":"sites-nightly-backup","phase":"building","dir":"%%s"}]\\n'\'' "%s"\n' "$R" >"$T/fake-yard"
chmod +x "$T/fake-yard"
check "sites-nightly-backup itself does not mark repo busy" green YARD_CMD="$T/fake-yard"
check "  and commits to master" has r master b; done_

exit $bad
