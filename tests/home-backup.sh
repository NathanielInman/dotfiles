#!/usr/bin/env bash
# Runs rebuild/home-backup.sh and the restore half of rebuild/40-first-boot.sh
# against a throw-away home and restic repository. No YubiKey, NAS or session.
set -uo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
bad=0
ok() { printf 'ok   %s\n' "$1"; }
no() { printf 'FAIL %s\n' "$1"; sed 's/^/     /' "$T/out" | tail -15; bad=1; }
check() { local d="$1"; shift; if "$@"; then ok "$d"; else no "$d"; fi; }
hidden() { local d="$1"; shift; if "$@"; then no "$d"; else ok "$d"; fi; }
for tool in restic sqlite3 jq git; do
  command -v "$tool" >/dev/null || { echo "skipped: no $tool"; exit 0; }
done

T="$(mktemp -d)"
trap 'chmod -R u+rwX "$T"; rm -rf "$T"' EXIT
export GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_SYSTEM=/dev/null
export GIT_AUTHOR_NAME=t GIT_AUTHOR_EMAIL=t@example.com GIT_COMMITTER_NAME=t GIT_COMMITTER_EMAIL=t@example.com
export HOME="$T/home" XDG_RUNTIME_DIR="$T/run" RESTIC_CACHE_DIR="$T/cache" XDG_CACHE_HOME="$T/cache"
export RESTORE_MOUNT="$T/nas" RESTORE_REPO="$T/nas/repo" RB_LOG_DIR="$T/log"
export HOME_BACKUP_ANY_DIR=1 HOME_BACKUP_SCOPED=1
export HOME_BACKUP_EXCLUDE="$T/home-backup.exclude"
mkdir -p "$HOME" "$T/run" "$T/nas" "$T/bin" "$T/outside"
: >"$T/out"
sed "s|^/home/\*|$HOME|" "$root/rebuild/home-backup.exclude" >"$HOME_BACKUP_EXCLUDE"

# age and the YubiKey plugin, replaced: "encryption" is a copy.
cat >"$T/bin/age" <<'A'
#!/bin/bash
while [[ $# -gt 1 ]]; do [[ $1 == -o ]] && out=$2; shift; done
cp "$1" "$out"
A
printf '#!/bin/bash\necho identity\n' >"$T/bin/age-plugin-yubikey"
printf '#!/bin/bash\nexit 1\n' >"$T/bin/pgrep"
printf '#!/bin/bash\nexit 0\n' >"$T/bin/systemctl"
chmod +x "$T"/bin/*
export PATH="$T/bin:$PATH"

gitrepo() {
  git init -q -b master "$1"
  echo one >"$1/a"
  git -C "$1" add a
  git -C "$1" commit -qm one
}
mkdir -p "$HOME"/{.ssh/agent,.gnupg,.config/broker,.local/share/broker,.claude/projects/p,.t3/userdata,.local/share/atuin,.cache}
for i in $(seq 400); do echo "key $i" >"$HOME/.ssh/k$i"; done
for f in .ssh/id_ed25519 .gnupg/k .gitconfig .gitconfig-work .config/broker/c .local/share/broker/v .claude/projects/p/log .claude/settings.json .claude/.credentials.json .cache/junk; do echo x >"$HOME/$f"; done
python3 - "$HOME/.ssh/agent/s.test" "$HOME/.ssh/test.sock" <<'PY'
import os, socket, sys
for p in sys.argv[1:]:
    s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    s.bind(p)
    s.close()
    os.utime(p, (1000000, 1000000))
PY
printf '{"projects":{"/old":1},"oauthAccount":{"email":"old@example.com"},"userID":"old-uid"}\n' >"$HOME/.claude.json"
for r in dot-files tasks app .hidden; do mkdir -p "$HOME/Sites"; gitrepo "$HOME/Sites/$r"; done
echo local-only >"$HOME/Sites/dot-files/local.txt"; git -C "$HOME/Sites/dot-files" add local.txt; git -C "$HOME/Sites/dot-files" commit -qm local-only
mkdir -p "$HOME/Sites/tasks/notes"; echo n >"$HOME/Sites/tasks/notes/n"
mkdir -p "$HOME/Sites/loose"; echo l >"$HOME/Sites/loose/l"
head -c 3000000 /dev/urandom >"$HOME/Sites/app/pack"
sqlite3 "$HOME/.t3/userdata/state.sqlite" 'create table t(x); insert into t values(1)'
: >"$HOME/.t3/userdata/server-owner.sqlite"
sqlite3 "$HOME/Sites/tasks/taskchampion.sqlite3" 'create table t(x); insert into t values(1)'

run() { "$root/rebuild/home-backup.sh" "$@" >"$T/out" 2>&1; }
red() { ! run "$@"; }
says() { grep -q -- "$1" "$T/out"; }
r() { RESTIC_REPOSITORY="$RESTORE_REPO" RESTIC_PASSWORD_FILE="$HOME/.config/home-backup/password" restic "$@"; }
newest() { r snapshots --tag nightly --json | jq -r 'max_by(.time).id'; }
inside() { [[ -n "$(r ls -q "$(newest)" "$1" 2>/dev/null)" ]]; }

export RESTORE_PASSWORD_SHA256=none
check "init" run init
check "a password config.sh does not pin is refused" red backup
RESTORE_PASSWORD_SHA256="$(sha256sum <"$HOME/.config/home-backup/password" | cut -d' ' -f1)"; export RESTORE_PASSWORD_SHA256

# --- backing up --------------------------------------------------------------
git -C "$HOME/Sites/app" worktree add -q -b dirty "$T/outside/dirty"; echo wip >"$T/outside/dirty/wip"
git -C "$HOME/Sites/app" worktree add -q -b clean "$T/outside/clean"
git -C "$HOME/Sites/.hidden" worktree add -q -b hwt "$T/outside/hidden-wt"; echo hwip >"$T/outside/hidden-wt/wip"
git -C "$HOME/Sites/app" worktree add -q -b su "$T/outside/hidden-untracked"
git -C "$T/outside/hidden-untracked" config status.showUntrackedFiles no; echo uwip >"$T/outside/hidden-untracked/wip"
check "backup" run backup
check "  keeps home" inside "$HOME/.ssh/k1"
check "  and ~/Sites, hidden and loose too" inside "$HOME/Sites/.hidden/a"
check "  and a dirty worktree outside home" inside "$T/outside/dirty/wip"
check "  and a hidden repo's dirty worktree" inside "$T/outside/hidden-wt/wip"
check "  and one with showUntrackedFiles=no" inside "$T/outside/hidden-untracked/wip"
hidden "  not a clean one" inside "$T/outside/clean/a"
hidden "  nor its own password" inside "$HOME/.config/home-backup/password"
hidden "  nor .claude/.credentials.json" inside "$HOME/.claude/.credentials.json"
hidden "  nor ~/.cache" inside "$HOME/.cache/junk"
hidden "  nor live T3 sqlite" inside "$HOME/.t3/userdata/state.sqlite"
check "  and copies of the databases" inside "$HOME/.local/state/home-backup/sqlite/.t3/userdata/state.sqlite"
check "  Taskwarrior's too" inside "$HOME/.local/state/home-backup/sqlite/Sites/tasks/taskchampion.sqlite3"
check "verify" run verify
check "  ignores Unix sockets under canary dirs" test -S "$HOME/.ssh/test.sock" -a -S "$HOME/.ssh/agent/s.test"
check "  proves something" says "identical"
check "a second backup" run backup
check "  has a parent, so it reads only what changed" test "$(r snapshots --tag nightly --json | jq '[.[] | select(.parent)] | length')" -ge 1

mkdir -p "$HOME/.local/state/sites-nightly-backup"
( flock 9; sleep 1 ) 9>"$HOME/.local/state/sites-nightly-backup/lock" &
wait_pid=$!
check "waits for sites-nightly-backup lock before backing up" run backup
wait "$wait_pid" 2>/dev/null || true

# Retention: nightly snapshots on different days stay; month-old untagged ones go.
r backup -q --tag nightly --time "2020-01-01 03:00:00" "$HOME" >/dev/null
r backup -q --tag nightly --time "2020-01-02 03:00:00" "$HOME" >/dev/null
r backup -q --tag nightly --time "2020-01-03 03:00:00" "$HOME" >/dev/null
old_untagged="$(r backup -q --json --time "2020-01-04 03:00:00" "$HOME" | tail -1 | jq -r '.snapshot_id')"
new_untagged="$(r backup -q --json "$HOME" | tail -1 | jq -r '.snapshot_id')"
check "retention keeps nightly history and drops old untagged" run backup
check "  keeps backdated nightly snapshots" test "$(r snapshots --tag nightly --json | jq 'length')" -ge 4
hidden "  forgets month-old untagged snapshot" test -n "$(r snapshots --json "$old_untagged" 2>/dev/null | jq -r '.[0].id // empty')"
r forget -q "$new_untagged"

good="$(newest)"
mv "$HOME/.claude/projects" "$T/projects"
check "a home with a piece missing is refused" red backup
check "  and the good snapshot stays newest" test "$(newest)" = "$good"
mv "$T/projects" "$HOME/.claude/projects"

mkdir "$T/aside"; mv "$HOME"/.ssh/k* "$T/aside/"
check "a home that shrank by half is refused" red backup
check "  and the good snapshot stays newest" test "$(newest)" = "$good"
mv "$T"/aside/* "$HOME/.ssh/"

chmod 000 "$HOME/.ssh/k5"
check "an unreadable file is red" red backup
chmod 600 "$HOME/.ssh/k5"
check "and green again after" run backup

# A file that has not changed on disk but comes back different.
sed 's/for c in canaries:/open(os.path.join(got, ".ssh\/k7"), "w").write("bad")\nfor c in canaries:/' "$root/rebuild/home-backup.sh" >"$T/hb.sh"
cp "$root/rebuild/config.sh" "$root/rebuild/home-backup.exclude" "$T/"
check "verify fails on a file that came back different" bash -c '! bash "$0" verify' "$T/hb.sh" >"$T/out" 2>&1

# Missing files or top-level ~/Sites folders or damaged DB in snapshot fail verify.
r backup -q --tag nightly --exclude "$HOME/.ssh/k1*" "$HOME" >/dev/null
check "verify fails when a live canary file is missing from backup" red verify
r forget -q "$(newest)"

r backup -q --tag nightly --exclude "$HOME/Sites/app" "$HOME" >/dev/null
check "verify fails when a ~/Sites folder is missing from backup" red verify
r forget -q "$(newest)"

cp "$HOME/.local/state/home-backup/sqlite/.t3/userdata/state.sqlite" "$T/good-db"
printf 'not a sqlite db' >"$HOME/.local/state/home-backup/sqlite/.t3/userdata/state.sqlite"
r backup -q --tag nightly "$HOME" >/dev/null
check "verify fails on a damaged sqlite database" red verify
r forget -q "$(newest)"
mv "$T/good-db" "$HOME/.local/state/home-backup/sqlite/.t3/userdata/state.sqlite"
run backup >/dev/null

( exec 8>"$HOME/.local/state/home-backup/lock"; flock 8; check "two at once is red" red backup; exit $bad ) || bad=1
r forget -q "$(newest)"
check "a snapshot someone deleted is red" red backup
check "  and named" says "is gone from"
check "  once" run backup
mv "$T/nas/repo.password.age" "$T/pw"; check "a missing password file is red" red backup; mv "$T/pw" "$T/nas/repo.password.age"
mv "$T/nas/repo" "$T/nas/gone"; check "a missing repository is red" red backup; mv "$T/nas/gone" "$T/nas/repo"
check "backup before the restore" run backup

# --- restoring ---------------------------------------------------------------
no_notes_id="$(r backup -q --json --exclude "$HOME/Sites/tasks/notes" "$HOME" | tail -1 | jq -r '.snapshot_id')"
OLD="$HOME"
taken="$(newest)"
new_home() { # a fresh machine: the same path, nothing in it
  rm -rf "$T/was"
  mv "$OLD" "$T/was"
  mkdir -p "$OLD/Sites"
  gitrepo "$OLD/Sites/dot-files"
  rm -rf "$T/run" "$T/log"
  mkdir -p "$T/run"
}
reset_fresh_home() { # wipe $OLD without overwriting the saved $T/was reference
  rm -rf "$OLD" "$T/run" "$T/log"
  mkdir -p "$OLD/Sites" "$T/run"
  gitrepo "$OLD/Sites/dot-files"
}
step_() { # <function>: as lib.sh runs it
  ( set +u; source "$root/rebuild/40-first-boot.sh"; rb_init test "$RB_LOG_DIR"; set -Eeuo pipefail; RB_STEP=t; "$1" ) >"$T/out" 2>&1
}
nostep() { ! step_ "$1"; }
same() { cmp -s "$T/was/$1" "$HOME/$1"; }

new_home
cp "$T/nas/repo.password.age" "$T/pw"; echo other >"$T/nas/repo.password.age"
check "a swapped password file is refused" nostep do_restore_ready
cp "$T/pw" "$T/nas/repo.password.age"

RESTORE_SNAPSHOT="$no_notes_id" check "restore_ready refuses a snapshot missing a canary" nostep do_restore_ready
RESTIC_REPOSITORY="$RESTORE_REPO" RESTIC_PASSWORD_FILE="$T/was/.config/home-backup/password" restic forget -q "$no_notes_id"

RESTORE_SNAPSHOT=latest check "restore_ready resolves 'latest' to the full ID" step_ do_restore_ready
check "  pins full 64-char snapshot ID" test "$(cat "$RB_LOG_DIR/restore-snapshot")" = "$taken"
check "  never literal 'latest'" test "$(cat "$RB_LOG_DIR/restore-snapshot")" != "latest"

check "check_pinned_snapshot blocks switching snapshot after restore_ready" bash -c '
  source "$1"; rb_init test "$RB_LOG_DIR"
  printf "restore_ready done 1\n" >>"$RB_STATE"
  ! RESTORE_SNAPSHOT=latest check_pinned_snapshot && ! RESTORE_SNAPSHOT=deadbeef check_pinned_snapshot
' _ "$root/rebuild/40-first-boot.sh"

check "secrets" step_ do_secrets
check "  are back" same .ssh/k9
check "  and password file is reinstalled 600" test "$(stat -c %a "$HOME/.config/home-backup/password")" = "600"
check "  and .gitconfig-work is reinstalled 600" test "$(stat -c %a "$HOME/.gitconfig-work")" = "600"
check "  and only those" test ! -e "$HOME/.claude"

# Blank data disk: only fresh dot-files exists -> backup copy goes to dot-files.from-backup.
touch "$RB_LOG_DIR/fresh-dotfiles"
check "sites on fresh data disk" step_ do_sites
check "  restores dot-files.from-backup" test -d "$HOME/Sites/dot-files.from-backup"
check "  with backup's local commits" test -f "$HOME/Sites/dot-files.from-backup/local.txt"
check "  and writes a followup" grep -q "dot-files.from-backup" "$RB_LOG_DIR/followups.md"
check "  and restores outside worktrees" test -f "$HOME/restored-worktrees${T}/outside/dirty/wip"
check "  hidden-wt too" test -f "$HOME/restored-worktrees${T}/outside/hidden-wt/wip"
check "  and showUntrackedFiles=no wt too" test -f "$HOME/restored-worktrees${T}/outside/hidden-untracked/wip"
check "  and writes worktree followup" grep -q "restored-worktrees" "$RB_LOG_DIR/followups.md"

# Interrupted stage repair and leaving an existing repo untouched:
reset_fresh_home
check "restore_ready after new_home" step_ do_restore_ready
check "secrets after new_home" step_ do_secrets
stage="$HOME/Sites/.restore-${taken:0:8}"
mkdir -p "$stage/app"; truncate -s 3000000 "$stage/app/pack"
# And a repo that outlived the OS disk, ahead of the backup.
gitrepo "$HOME/Sites/tasks"; echo two >"$HOME/Sites/tasks/a"; git -C "$HOME/Sites/tasks" commit -qam two
git -C "$HOME/Sites/tasks" pack-refs --all; kept="$(git -C "$HOME/Sites/tasks" rev-parse HEAD)"
sqlite3 "$HOME/Sites/tasks/taskchampion.sqlite3" 'create table t(x); insert into t values(99)'
check "sites" step_ do_sites
check "  repairs what an earlier try left broken" same Sites/app/pack
check "  brings back hidden and loose folders" same Sites/.hidden/a
check "  for real" same Sites/loose/l
check "  leaves a repo that was already here alone" test "$(git -C "$HOME/Sites/tasks" rev-parse HEAD)" = "$kept"
check "  and its files" test ! -e "$HOME/Sites/tasks/notes/n"
check "  and the fresh dot-files" test "$(git -C "$HOME/Sites/dot-files" log --oneline | wc -l)" = 1
check "  and no staging folder" test ! -e "$stage"
check "  and again, it changes nothing" step_ do_sites
check "  for real" same Sites/app/pack

# A backup of this half-restored machine must not become what it restores.
check "this half-restored home is not backed up" red backup
r backup -q --tag nightly "$HOME" >/dev/null # and if one is made anyway, it is not used

# T3 Code running blocks do_home.
printf '#!/bin/bash\nexit 0\n' >"$T/bin/pgrep"; chmod +x "$T/bin/pgrep"
check "do_home refuses while T3 Code is running" nostep do_home
printf '#!/bin/bash\nexit 1\n' >"$T/bin/pgrep"; chmod +x "$T/bin/pgrep"

# Seed current machine's new .claude.json login fields before do_home merge.
printf '{"projects":{"/new":2},"oauthAccount":{"email":"new@example.com"},"userID":"new-uid"}\n' >"$HOME/.claude.json"
check "home" step_ do_home
check "  is back" same .claude/projects/p/log
check "  merges backup projects with new account" test "$(jq -r '"\(.projects["/old"]) \(.oauthAccount.email) \(.userID)"' "$HOME/.claude.json")" = "1 new@example.com new-uid"
check "  from the snapshot picked at the start" test "$(cat "$RB_LOG_DIR/restore-snapshot")" = "$taken"
truncate -s 2 "$HOME/.claude/projects/p/log"
check "  and a rerun repairs a short file" step_ do_home
check "  for real" same .claude/projects/p/log

# do_databases: restores from pinned snapshot (ignoring poisoned local state),
# refuses when T3 runs, preserves healthy kept ~/Sites DB, and skips already-restored on retry.
printf '#!/bin/bash\nexit 0\n' >"$T/bin/pgrep"; chmod +x "$T/bin/pgrep"
check "do_databases refuses while T3 Code is running" nostep do_databases
printf '#!/bin/bash\nexit 1\n' >"$T/bin/pgrep"; chmod +x "$T/bin/pgrep"

mkdir -p "$HOME/.local/state/home-backup/sqlite/.t3/userdata"
rm -f "$HOME/.local/state/home-backup/sqlite/.t3/userdata/state.sqlite"
sqlite3 "$HOME/.local/state/home-backup/sqlite/.t3/userdata/state.sqlite" 'create table t(x); insert into t values(777)'
check "databases" step_ do_databases
check "  restored T3 DB from pinned snapshot, not local state" test "$(sqlite3 "$HOME/.t3/userdata/state.sqlite" 'select x from t')" = "1"
check "  left kept ~/Sites taskchampion DB untouched" test "$(sqlite3 "$HOME/Sites/tasks/taskchampion.sqlite3" 'select x from t')" = "99"

sqlite3 "$HOME/.t3/userdata/state.sqlite" 'insert into t values(2)'
check "  retry skips already-restored DB" step_ do_databases
check "  keeping post-restore row" test "$(sqlite3 "$HOME/.t3/userdata/state.sqlite" 'select count(*) from t')" = "2"

new_home
rm -rf "$RB_LOG_DIR"
check "without a picked snapshot nothing is restored" nostep do_sites

exit $bad
