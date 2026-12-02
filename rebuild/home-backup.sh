#!/usr/bin/env bash
# Nightly encrypted backup of this machine to Rime: everything in $HOME that a
# rebuild can't reinstall, ~/Sites included. 40-first-boot.sh restores from it.
#
#   home-backup.sh           back up (Switchyard, tasks.d/cron.toml, 03:10)
#   home-backup.sh init      once: make the repository and its password
#   home-backup.sh verify    restore a sample and compare it
#   home-backup.sh <args>    anything else goes to restic (snapshots, find...)
#
# It is a restic repository, so it is encrypted and authenticated with a random
# password. The password sits in ~/.config/home-backup/password, and on Rime
# encrypted to the YubiKey, so a blank machine needs one touch. config.sh pins
# the password's SHA-256: whoever can write to the share can encrypt a
# password of their own to the public YubiKey recipient, but not one with that
# hash, so a swapped repository is refused before anything is restored.
set -uo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=config.sh
source "$HERE/config.sh"

# The sqlite copies carry secrets, and everything here is mine alone.
umask 077
export RESTIC_REPOSITORY="$RESTORE_REPO"
export RESTIC_PASSWORD_FILE="${HOME_BACKUP_PASSWORD:-$HOME/.config/home-backup/password}"
STAGE="$HOME/.local/state/home-backup"
bad=0
err() { printf 'error: %s\n' "$*" >&2; bad=1; }
die() { printf 'error: %s\n' "$*" >&2; exit 1; }

mounted() {
    # Listing it wakes the automount. Unmounted, ~/Rime is a directory on the
    # very disk this backs up.
    timeout 45 ls "$RESTORE_MOUNT" >/dev/null 2>&1
    [[ -n "${HOME_BACKUP_ANY_DIR:-}" ]] || mountpoint -q "$RESTORE_MOUNT" || die "$RESTORE_MOUNT is not mounted"
}

init() {
    [[ ! -e "$RESTIC_REPOSITORY/config" ]] || die "$RESTIC_REPOSITORY already exists"
    mkdir -p "$(dirname "$RESTIC_PASSWORD_FILE")" "$RESTIC_REPOSITORY" || exit 1
    chmod 700 "$(dirname "$RESTIC_PASSWORD_FILE")"
    [[ -s "$RESTIC_PASSWORD_FILE" ]] || head -c 32 /dev/urandom | base64 -w0 > "$RESTIC_PASSWORD_FILE"
    restic init || exit 1
    age -r "$AGE_RECIPIENT" -o "$RESTIC_REPOSITORY.password.age" "$RESTIC_PASSWORD_FILE" || exit 1
    echo "Pin this in config.sh as RESTORE_PASSWORD_SHA256:"
    sha256sum < "$RESTIC_PASSWORD_FILE" | cut -d' ' -f1
}

pinned() {
    [[ "$(sha256sum < "$1" | cut -d' ' -f1)" == "$RESTORE_PASSWORD_SHA256" ]]
}

# A consistent copy of each live database; the live files are excluded. One
# step over the whole file: sqlite3's .backup starts over whenever another
# process writes, and T3 writes all the time. Empty ones are lock files.
copy_databases() {
    local db out
    for db in "$HOME"/.t3/userdata/*.sqlite "$HOME"/.local/share/atuin/*.db; do
        [[ -s "$db" ]] || continue
        out="$STAGE/sqlite/${db#"$HOME"/}"
        mkdir -p "$(dirname "$out")"
        python3 - "$db" "$out.new" <<'PY' && mv -f -- "$out.new" "$out" || err "could not copy $db"
import os, sqlite3, sys
src, dst = sys.argv[1:]
if os.path.exists(dst):
    os.truncate(dst, 0)
a = sqlite3.connect(f"file:{src}?mode=ro", uri=True, timeout=60)
b = sqlite3.connect(dst)
# No journal beside the copy: one left by a killed run would be rolled back
# into the next copy when it is opened.
b.execute("pragma journal_mode=off")
a.backup(b, pages=-1)
b.close()
PY
    done
}

copy_bookmarks() {
    local f
    for f in "$HOME"/.config/google-chrome/*/Bookmarks; do
        [[ -e "$f" ]] && install -Dm600 "$f" "$STAGE/chrome/$(basename "$(dirname "$f")")/Bookmarks"
    done
    return 0
}

backup() {
    mounted
    [[ -s "$RESTIC_PASSWORD_FILE" ]] || die "no password at $RESTIC_PASSWORD_FILE (home-backup.sh init)"
    pinned "$RESTIC_PASSWORD_FILE" || die "the password does not match RESTORE_PASSWORD_SHA256 in config.sh"
    [[ -s "$RESTIC_REPOSITORY.password.age" ]] || err "$RESTIC_REPOSITORY.password.age is missing; a rebuild could not open the backup"
    # A snapshot without ~/Sites would be the newest one, and look whole.
    [[ -d "$HOME/Sites/dot-files" ]] || die "$HOME/Sites is empty or not mounted"
    copy_databases
    copy_bookmarks
    local rc
    restic unlock -q # only stale locks, from a run the power cut short
    restic backup --exclude-file "$HERE/home-backup.exclude" --exclude-caches \
        --exclude "$RESTIC_PASSWORD_FILE" --no-scan --quiet --tag nightly "$HOME"
    rc=$?
    case $rc in
        0) ;;
        3) err "some files could not be read (above)" ;;
        *) die "restic backup failed (exit $rc)" ;;
    esac
    local prune=()
    [[ "$(date +%u)" == 7 ]] && prune=(--prune)
    restic forget -q --tag nightly --group-by host --keep-daily 7 --keep-weekly 5 --keep-monthly 12 "${prune[@]}" \
        || err "restic forget failed"
    if [[ "$(date +%u)" == 7 ]]; then
        restic check -q --read-data-subset=2% || err "restic check found damage"
    fi
    restic snapshots --latest 1 --compact
    (( bad == 0 ))
}

# Restore a few files of each kind and compare them with the live ones.
verify() {
    mounted
    local t f n=0
    t="$(mktemp -d)"
    # shellcheck disable=SC2064
    trap "rm -rf '$t'" EXIT
    for f in .ssh .git-credentials .config/waybill Sites/tasks/notes Sites/notes/.git/HEAD .claude/settings.json; do
        [[ -e "$HOME/$f" ]] || continue
        restic restore -q latest --target "$t" --include "$HOME/$f" || { err "could not restore $f"; continue; }
        n=$((n + 1))
        diff -rq "$HOME/$f" "$t$HOME/$f" >/dev/null 2>&1 || echo "changed since the snapshot: $f"
        [[ -e "$t$HOME/$f" ]] || err "$f is not in the backup"
    done
    local db
    for db in statev2.sqlite state.sqlite; do
        [[ -e "$HOME/.t3/userdata/$db" ]] || continue
        restic restore -q latest --target "$t" --include "$STAGE/sqlite/.t3/userdata/$db" \
            && [[ "$(sqlite3 "$t$STAGE/sqlite/.t3/userdata/$db" 'pragma quick_check' 2>&1)" == ok ]] \
            || err "T3's $db is missing or damaged in the backup"
    done
    echo "restored $n samples"
    (( bad == 0 ))
}

# Its own idle-priority scope on two cores, rather than the builds' queue: a
# backup must not wait behind (or be starved by) whatever is building.
if [[ -z "${HOME_BACKUP_SCOPED:-}" && "${1:-backup}" =~ ^(backup|verify)$ ]]; then
    exec env HOME_BACKUP_SCOPED=1 GOMAXPROCS=2 systemd-run --user --scope --quiet --collect \
        -p CPUWeight=idle -p IOWeight=1 -p MemoryMax=8G -p MemorySwapMax=0 \
        nice -n 19 "$HERE/home-backup.sh" "$@"
fi

case "${1:-backup}" in
    init) mounted; init ;;
    backup) backup ;;
    verify) verify ;;
    *) exec restic "$@" ;;
esac
