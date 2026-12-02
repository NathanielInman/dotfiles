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
mkdir -p "$HOME" "$T/run" "$T/nas" "$T/bin" "$T/outside"
: >"$T/out"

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
mkdir -p "$HOME"/{.ssh,.gnupg,.config/broker,.local/share/broker,.claude/projects/p,.t3/userdata,.local/share/atuin}
for i in $(seq 400); do echo "key $i" >"$HOME/.ssh/k$i"; done
for f in .ssh/id_ed25519 .gnupg/k .git-credentials .gitconfig .config/broker/c .local/share/broker/v .claude/projects/p/log .claude/settings.json; do echo x >"$HOME/$f"; done
for r in dot-files tasks app .hidden; do mkdir -p "$HOME/Sites"; gitrepo "$HOME/Sites/$r"; done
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
check "backup" run backup
check "  keeps home" inside "$HOME/.ssh/k1"
check "  and ~/Sites, hidden and loose too" inside "$HOME/Sites/.hidden/a"
check "  and a dirty worktree outside home" inside "$T/outside/dirty/wip"
hidden "  not a clean one" inside "$T/outside/clean/a"
hidden "  nor its own password" inside "$HOME/.config/home-backup/password"
check "  and copies of the databases" inside "$HOME/.local/state/home-backup/sqlite/.t3/userdata/state.sqlite"
check "  Taskwarrior's too" inside "$HOME/.local/state/home-backup/sqlite/Sites/tasks/taskchampion.sqlite3"
check "verify" run verify
check "  proves something" says "identical"
check "a second backup" run backup
check "  has a parent, so it reads only what changed" test "$(r snapshots --tag nightly --json | jq '[.[] | select(.parent)] | length')" -ge 1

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

( exec 8>"$HOME/.local/state/home-backup/lock"; flock 8; check "two at once is red" red backup; exit $bad ) || bad=1
r forget -q "$(newest)"
check "a snapshot someone deleted is red" red backup
check "  and named" says "is gone from"
check "  once" run backup
mv "$T/nas/repo.password.age" "$T/pw"; check "a missing password file is red" red backup; mv "$T/pw" "$T/nas/repo.password.age"
mv "$T/nas/repo" "$T/nas/gone"; check "a missing repository is red" red backup; mv "$T/nas/gone" "$T/nas/repo"
check "backup before the restore" run backup

# --- restoring ---------------------------------------------------------------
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
step_() { # <function>: as lib.sh runs it
  ( set +u; source "$root/rebuild/40-first-boot.sh"; rb_init test "$RB_LOG_DIR"; set -Eeuo pipefail; RB_STEP=t; "$1" ) >"$T/out" 2>&1
}
nostep() { ! step_ "$1"; }
same() { cmp -s "$T/was/$1" "$HOME/$1"; }

new_home
cp "$T/nas/repo.password.age" "$T/pw"; echo other >"$T/nas/repo.password.age"
check "a swapped password file is refused" nostep do_restore_ready
cp "$T/pw" "$T/nas/repo.password.age"
check "restore_ready" step_ do_restore_ready
check "  picks the newest good snapshot" test "$(cat "$RB_LOG_DIR/restore-snapshot")" = "$taken"
check "secrets" step_ do_secrets
check "  are back" same .ssh/k9
check "  and only those" test ! -e "$HOME/.claude"

# The run was cut short: right size, wrong contents, in the staging folder.
stage="$HOME/Sites/.restore-${taken:0:8}"
mkdir -p "$stage/app"; truncate -s 3000000 "$stage/app/pack"
# And a repo that outlived the OS disk, ahead of the backup.
gitrepo "$HOME/Sites/tasks"; echo two >"$HOME/Sites/tasks/a"; git -C "$HOME/Sites/tasks" commit -qam two
git -C "$HOME/Sites/tasks" pack-refs --all; kept="$(git -C "$HOME/Sites/tasks" rev-parse HEAD)"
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
check "home" step_ do_home
check "  is back" same .claude/projects/p/log
check "  from the snapshot picked at the start" test "$(cat "$RB_LOG_DIR/restore-snapshot")" = "$taken"
truncate -s 2 "$HOME/.claude/projects/p/log"
check "  and a rerun repairs a short file" step_ do_home
check "  for real" same .claude/projects/p/log

new_home
rm -rf "$RB_LOG_DIR"
check "without a picked snapshot nothing is restored" nostep do_sites

exit $bad
