#!/usr/bin/env bash
# Nightly encrypted backup of this machine to Rime: everything in $HOME that a
# rebuild can't reinstall, ~/Sites included, plus dirty git worktrees that live
# outside home. 40-first-boot.sh restores from it.
#
#   home-backup.sh           back up (Switchyard, tasks.d/cron.toml, 03:10)
#   home-backup.sh init      once: make the repository and its password
#   home-backup.sh verify    restore a sample and compare it (Sundays)
#   home-backup.sh <args>    anything else goes to restic (snapshots, find...)
#
# It is a restic repository, so it is encrypted and authenticated with a random
# password. The password sits in ~/.config/home-backup/password, and on Rime
# encrypted to the YubiKey, so a blank machine needs one touch. config.sh pins
# the password's SHA-256: whoever can write to the share can encrypt a
# password of their own to the public YubiKey recipient, but not one with that
# hash, so a swapped repository is refused before anything is restored.
#
# A rebuild restores the newest snapshot tagged nightly, so a snapshot only
# gets that tag when it looks whole: CANARIES are there, and it did not shrink
# by half.

set -uo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=config.sh
source "$HERE/config.sh"
EXCLUDE_FILE="${HOME_BACKUP_EXCLUDE:-$HERE/home-backup.exclude}"

# The sqlite copies carry secrets, and everything here is mine alone.
umask 077
export RESTIC_REPOSITORY="$RESTORE_REPO"
export RESTIC_PASSWORD_FILE="${HOME_BACKUP_PASSWORD:-$HOME/.config/home-backup/password}"
STATE="$HOME/.local/state/home-backup"
SITES_LOCK="$HOME/.local/state/sites-nightly-backup/lock"
bad=0
err() { printf 'error: %s\n' "$*" >&2; bad=1; }
die() { printf 'error: %s\n' "$*" >&2; exit 1; }

mounted() {
    # Listing it wakes the automount. Unmounted, ~/Rime is a directory on the
    # very disk this backs up.
    timeout -k 5 45 ls "$RESTORE_MOUNT" >/dev/null 2>&1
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

# The newest snapshot that looked whole.
newest() { restic snapshots --tag nightly --latest 1 --json 2>/dev/null | jq -r 'max_by(.time) | .id // empty'; }

# A consistent copy of each live database, beside the live files. One step over
# the whole file: sqlite3's .backup starts over whenever another process
# writes, and T3 writes all the time. Empty ones are lock files.
copy_databases() {
    local db out
    for db in "$HOME"/.t3/userdata/*.sqlite "$HOME"/.local/share/atuin/*.db "$HOME"/Sites/tasks/taskchampion.sqlite3; do
        [[ -s "$db" ]] || continue
        out="$STATE/sqlite/${db#"$HOME"/}"
        mkdir -p "$(dirname "$out")"
        timeout 1800 python3 -I - "$db" "$out.new" <<'PY' && mv -f -- "$out.new" "$out" || err "could not copy $db"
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

# Chrome's profile is left out; these are what sign-in might not bring back.
copy_bookmarks() {
    local f n=0
    for f in "$HOME"/.config/google-chrome/*/*Bookmarks*; do
        [[ -f "$f" ]] || continue
        install -Dm600 "$f" "$STATE/chrome/$(basename "$(dirname "$f")")/$(basename "$f")" && n=$((n + 1))
    done
    [[ ! -d "$HOME/.config/google-chrome" ]] || (( n > 0 )) || err "found no Chrome bookmarks to copy"
}

# Worktrees outside home (agents put them in /tmp) with uncommitted work. Their
# commits are in the main repo, which is in ~/Sites.
outside_worktrees() {
    local git wt
    while IFS= read -r -d '' git; do
        while IFS= read -r -d '' wt; do
            [[ "$wt" == worktree\ * ]] || continue
            wt="${wt#worktree }"
            [[ "$wt" == "$HOME"/* || ! -e "$wt/.git" ]] && continue
            # Unreadable counts as dirty; ignore repo-local showUntrackedFiles=no.
            [[ -n "$(git -C "$wt" -c status.showUntrackedFiles=normal status --porcelain 2>&1)" ]] && printf '%s\0' "$wt"
        done < <(git -C "${git%/.git}" worktree list --porcelain -z 2>/dev/null)
    done < <(find "$HOME/Sites" -maxdepth 4 \( -name node_modules -o -name target -o -name .snapshots -o -name .git \) -prune -name .git -type d -print0 2>/dev/null)
}

backup() {
    local rc id out files before f wt=() prune=() log="$STATE/last-run.json"
    mkdir -p "$STATE"
    exec 8>"$STATE/lock"
    flock -n 8 || die "another home backup is still going"
    # After tonight's pushes, so the snapshot has their commits. A push run
    # that hangs must not cost the backup too.
    if [[ -e "$SITES_LOCK" ]]; then
        flock -w 3600 "$SITES_LOCK" true || err "the nightly ~/Sites push is still going after an hour"
    fi
    mounted
    [[ -s "$RESTIC_PASSWORD_FILE" ]] || die "no password at $RESTIC_PASSWORD_FILE (home-backup.sh init)"
    pinned "$RESTIC_PASSWORD_FILE" || die "the password does not match RESTORE_PASSWORD_SHA256 in config.sh"
    [[ -s "$RESTIC_REPOSITORY.password.age" ]] || err "$RESTIC_REPOSITORY.password.age is missing; a rebuild could not open the backup"
    # A half-restored home, or one with a disk missing, must not be what the
    # next rebuild restores.
    for f in "${CANARIES[@]}"; do
        [[ -e "$HOME/$f" ]] || die "\$HOME/$f is missing, so this home is not whole; not backing it up over a good one"
    done
    timeout -k 60 300 restic unlock -q # only stale locks, from a run the power cut short
    # Someone who can write to the share can delete snapshots.
    if [[ -s "$STATE/last" ]]; then
        restic snapshots --json "$(cut -d' ' -f1 "$STATE/last")" >/dev/null 2>&1 \
            || err "the last backup, $(cut -c1-8 "$STATE/last"), is gone from $RESTIC_REPOSITORY"
    fi

    copy_databases
    copy_bookmarks
    while IFS= read -r -d '' f; do wt+=("$f"); done < <(outside_worktrees)

    # --group-by host: the list of worktrees changes nightly, and grouping by
    # path would find no parent snapshot and read every file again.
    timeout -k 60 6h restic backup --exclude-file "$EXCLUDE_FILE" --exclude-caches \
        --exclude "$RESTIC_PASSWORD_FILE" --group-by host --no-scan --json "$HOME" "${wt[@]}" >"$log"
    rc=$?
    out="$(grep '"message_type":"summary"' "$log" | tail -1)"
    id="$(jq -r '.snapshot_id // empty' <<<"$out")"
    files="$(jq -r '.total_files_processed // 0' <<<"$out")"
    case $rc in
        0) ;;
        3) err "some files could not be read (above)" ;;
        124 | 137) die "restic backup was still going after 6 hours" ;;
        *) die "restic backup failed (exit $rc)" ;;
    esac
    [[ -n "$id" && -n "$files" ]] || die "restic made no snapshot"
    before="$(cut -d' ' -f2 "$STATE/last" 2>/dev/null)"
    if (( files * 2 < ${before:-0} )); then
        die "this snapshot has $files files and the last had $before; left untagged, so a rebuild will not use it"
    fi
    restic tag -q --add nightly "$id" || die "could not tag the snapshot"
    # Tagging rewrites the snapshot under a new id.
    id="$(newest)"
    [[ -n "$id" ]] || die "cannot find the snapshot that was just made"
    printf '%s %s\n' "$id" "$files" >"$STATE/last"

    [[ "$(date +%u)" == 7 ]] && prune=(--prune)
    timeout -k 60 3h restic forget -q --tag nightly --group-by host --keep-daily 7 --keep-weekly 5 --keep-monthly 12 "${prune[@]}" \
        || err "restic forget failed"
    # Untagged ones were refused above; a month is long enough to look.
    timeout -k 60 1h restic forget -q --tag '' --group-by host --keep-within 1m || err "restic forget failed for refused snapshots"
    if [[ "$(date +%u)" == 7 ]]; then
        timeout -k 60 3h restic check -q --read-data-subset=2% || err "restic check found damage"
    fi
    jq -r '"snapshot \(.snapshot_id[:8]): \(.total_files_processed) files, \(.data_added_packed / 1048576 | floor) MB new, \(.total_duration | floor) s"' <<<"$out"
    (( ${#wt[@]} == 0 )) || printf 'with worktree %s\n' "${wt[@]}"
    (( bad == 0 ))
}

# Restore a sample of each kind and compare it with the live files that have
# not changed since.
verify() {
    mounted
    local id t age f
    id="$(newest)"
    [[ -n "$id" ]] || die "there is no nightly snapshot"
    age=$(( ($(date +%s) - $(date -d "$(restic snapshots --json "$id" | jq -r '.[0].time')" +%s)) / 3600 ))
    (( age <= 48 )) || err "the newest snapshot is $age hours old"
    t="$(mktemp -d)" || die "no temp directory"
    # shellcheck disable=SC2064
    trap "rm -rf '$t' '$t.sites'" EXIT
    local include=()
    for f in "${CANARIES[@]}"; do
        # Claude's transcripts are 10 GB; one project's are enough.
        [[ "$f" == .claude/projects ]] && f=.claude/settings.json
        include+=(--include "/$f")
    done
    for f in "$HOME"/.t3/userdata/state*.sqlite; do
        [[ -s "$f" ]] && include+=(--include "/.local/state/home-backup/sqlite/.t3/userdata/$(basename "$f")")
    done
    restic ls -q "$id" "$HOME/Sites" \
        | awk -v d="$HOME/Sites/" 'index($0, d) == 1 && index(substr($0, length(d) + 1), "/") == 0 { print substr($0, length(d) + 1) }' \
        > "$t.sites" || err "could not list ~/Sites in the backup"
    timeout -k 60 2h restic restore -q "$id:$HOME" --target "$t" "${include[@]}" || err "the restore failed"
    python3 -I - "$HOME" "$t" "$(restic snapshots --json "$id" | jq -r '.[0].time')" "$EXCLUDE_FILE" "$t.sites" "${CANARIES[@]}" <<'PY' || bad=1
import datetime, fnmatch, os, re, sqlite3, stat, sys
home, got, when, exclude_path, sites_path, canaries = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5], sys.argv[6:]
taken = datetime.datetime.fromisoformat(when).timestamp()
bad = same = changed = dbs = 0
def fail(msg):
    global bad
    bad += 1
    print("error:", msg, file=sys.stderr)

def compile_glob(pat):
    out = []
    i, n = 0, len(pat)
    while i < n:
        if pat.startswith("**/", i):
            out.append("(?:.*/)?")
            i += 3
        elif pat.startswith("**", i):
            out.append(".*")
            i += 2
        elif pat[i] == "*":
            out.append("[^/]*")
            i += 1
        elif pat[i] == "?":
            out.append("[^/]")
            i += 1
        else:
            out.append(re.escape(pat[i]))
            i += 1
    return re.compile("^" + "".join(out) + "$")

ex_names, ex_paths = [], []
with open(exclude_path, encoding="utf-8") as fh:
    for line in fh:
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if "/" in line:
            ex_paths.append(compile_glob(line))
        else:
            ex_names.append(line)

def is_excluded(abs_path, name):
    if any(fnmatch.fnmatchcase(name, p) for p in ex_names):
        return True
    return any(rx.match(abs_path) for rx in ex_paths)

def has_cachedir_tag(dirpath):
    tag = os.path.join(dirpath, "CACHEDIR.TAG")
    try:
        with open(tag, "rb") as fh:
            return fh.read(43) == b"Signature: 8a477f597d28d172789f06886806bc55"
    except OSError:
        return False

for c in canaries:
    c = ".claude/settings.json" if c == ".claude/projects" else c
    if not os.path.lexists(os.path.join(got, c)):
        fail(f"~/{c} is not in the backup")
        continue
    live_c = os.path.join(home, c)
    if not os.path.lexists(live_c) or os.path.islink(live_c):
        continue
    if os.path.isfile(live_c):
        if is_excluded(live_c, os.path.basename(live_c)):
            continue
        st = os.lstat(live_c)
        if st.st_mtime < taken and st.st_ctime < taken and not os.path.lexists(os.path.join(got, c)):
            fail(f"~/{c} is missing from the backup")
        continue
    for root, dirs, files in os.walk(live_c, followlinks=False):
        if has_cachedir_tag(root):
            dirs[:] = []
            continue
        dirs[:] = [
            d for d in dirs
            if not os.path.islink(os.path.join(root, d)) and not is_excluded(os.path.join(root, d), d)
        ]
        for name in files:
            live_p = os.path.join(root, name)
            if os.path.islink(live_p) or is_excluded(live_p, name):
                continue
            try:
                st = os.lstat(live_p)
            except FileNotFoundError:
                continue
            # Restic skips Unix sockets (e.g. ~/.ssh/agent/s.*), and only regular files are checked below.
            if not stat.S_ISREG(st.st_mode):
                continue
            if st.st_mtime < taken and st.st_ctime < taken:
                rel = os.path.relpath(live_p, home)
                if not os.path.lexists(os.path.join(got, rel)):
                    fail(f"~/{rel} is missing from the backup")

with open(sites_path, encoding="utf-8") as fh:
    sites_snap = {line.rstrip("\n") for line in fh if line.strip()}
sites_dir = os.path.join(home, "Sites")
if os.path.isdir(sites_dir):
    with os.scandir(sites_dir) as it:
        for entry in it:
            if entry.name == ".snapshots" or entry.name.startswith(".restore-"):
                continue
            if is_excluded(entry.path, entry.name):
                continue
            st = os.lstat(entry.path)
            if st.st_mtime < taken and st.st_ctime < taken and entry.name not in sites_snap:
                fail(f"~/Sites/{entry.name} is missing from the backup")

for root, dirs, files in os.walk(got):
    for name in files:
        path = os.path.join(root, name)
        live = os.path.join(home, os.path.relpath(path, got))
        if os.path.islink(path) or not os.path.isfile(path):
            continue
        if "/home-backup/sqlite/" in path:
            if not path.endswith((".sqlite", ".db", ".sqlite3")):
                continue
            ok = sqlite3.connect(path).execute("pragma quick_check").fetchone()[0]
            dbs += 1
            if ok != "ok":
                fail(f"{name} is damaged in the backup: {ok}")
            continue
        try:
            st = os.lstat(live)
        except FileNotFoundError:
            changed += 1
            continue
        # Unchanged since the snapshot, by both clocks: it must be identical.
        if st.st_mtime < taken and st.st_ctime < taken:
            if open(path, "rb").read() != open(live, "rb").read():
                fail(f"{live} differs from the backup")
            same += 1
        else:
            changed += 1
print(f"{same} files identical, {changed} changed since, {dbs} databases sound")
if same < 100:
    fail("too few files to prove anything")
if dbs == 0:
    fail("no database in the sample")
sys.exit(bool(bad))
PY
    (( bad == 0 ))
}

# Its own idle-priority scope on two cores, rather than the builds' queue: a
# backup must not wait behind (or be starved by) whatever is building.
if [[ -z "${HOME_BACKUP_SCOPED:-}" && "${1:-backup}" =~ ^(backup|verify)$ ]]; then
    exec env HOME_BACKUP_SCOPED=1 GOMAXPROCS=2 systemd-run --user --scope --quiet --collect \
        -p CPUWeight=idle -p IOWeight=1 -p MemoryMax=8G -p MemorySwapMax=0 \
        nice -n 19 "$HERE/home-backup.sh" "$@"
fi

# In braces, so bash reads to the end before it starts: an edit or a pull
# during a long run would otherwise change the script under it.
{
    case "${1:-backup}" in
        init) mounted; init ;;
        backup) backup ;;
        verify) verify ;;
        *) exec restic "$@" ;;
    esac
    exit
}
