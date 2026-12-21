#!/usr/bin/env bash
# One-off offline migration: move ~/.t3/userdata into a NOCOW nested Btrfs
# subvolume (so @home Snapper snapshots skip it and SQLite stops fragmenting)
# and run WAL checkpoint + VACUUM + ANALYZE on statev2.sqlite.
#
# Run from a regular terminal while T3 Code is closed and no agents are running.
set -euo pipefail

USERDATA="$HOME/.t3/userdata"
NEW="$HOME/.t3/userdata.new"
BAK="$HOME/.t3/userdata.bak"
DB="statev2.sqlite"

if [[ ! -d "$USERDATA" ]]; then
    echo "error: $USERDATA does not exist" >&2
    exit 1
fi
if sudo -n btrfs subvolume show "$USERDATA" >/dev/null 2>&1; then
    echo "$USERDATA is already a Btrfs subvolume; nothing to do."
    exit 0
fi
if [[ -e "$NEW" || -e "$BAK" ]]; then
    echo "error: $NEW or $BAK already exists; remove or inspect it first" >&2
    exit 1
fi

for pat in '^t3code$' 'antigravity acp' '^claude$'; do
    if pgrep -fa "$pat" >/dev/null 2>&1; then
        echo "error: active process matches '$pat'; close T3 Code and stop all agents first:" >&2
        pgrep -fa "$pat" >&2 || true
        exit 1
    fi
done
if command -v fuser >/dev/null 2>&1 && [[ -e "$USERDATA/$DB" ]]; then
    if fuser "$USERDATA/$DB" "$USERDATA/$DB-wal" "$USERDATA/$DB-shm" >/dev/null 2>&1; then
        echo "error: $USERDATA/$DB is still open by a process" >&2
        fuser -v "$USERDATA/$DB" "$USERDATA/$DB-wal" "$USERDATA/$DB-shm" >&2 || true
        exit 1
    fi
fi

echo "=== Before ==="
du -sh "$USERDATA"
if [[ -f "$USERDATA/$DB" ]]; then
    ls -lh "$USERDATA/$DB"
    filefrag "$USERDATA/$DB" || true
    python3 - "$USERDATA/$DB" <<'PY'
import sqlite3, sys
con = sqlite3.connect(f"file:{sys.argv[1]}?mode=ro", uri=True)
print("freelist_count:", con.execute("PRAGMA freelist_count").fetchone()[0])
print("page_count:", con.execute("PRAGMA page_count").fetchone()[0])
print("sqlite_stat1 rows:", con.execute("SELECT COUNT(*) FROM sqlite_stat1").fetchone()[0] if con.execute("SELECT COUNT(*) FROM sqlite_master WHERE type='table' AND name='sqlite_stat1'").fetchone()[0] else 0)
PY
fi

echo "=== Creating NOCOW nested subvolume $NEW ==="
btrfs subvolume create "$NEW"
chmod 700 "$NEW"
chattr +C "$NEW"

echo "=== Copying userdata contiguously (reflink=never so +C applies) ==="
cp -a --reflink=never "$USERDATA/." "$NEW/"

if [[ -f "$NEW/$DB" ]]; then
    echo "=== Running WAL checkpoint, VACUUM, and ANALYZE on $NEW/$DB ==="
    python3 - "$NEW/$DB" <<'PY'
import sqlite3, sys
con = sqlite3.connect(sys.argv[1])
con.execute("PRAGMA wal_checkpoint(TRUNCATE)")
con.execute("VACUUM")
con.execute("ANALYZE")
con.commit()
con.close()
PY
fi

echo "=== Swapping directories ==="
mv "$USERDATA" "$BAK"
mv "$NEW" "$USERDATA"

echo "=== After ==="
sudo -n btrfs subvolume show "$USERDATA" | head -n 5
lsattr -d "$USERDATA" "$USERDATA/$DB" 2>/dev/null || true
du -sh "$USERDATA"
if [[ -f "$USERDATA/$DB" ]]; then
    ls -lh "$USERDATA/$DB"
    filefrag "$USERDATA/$DB" || true
    python3 - "$USERDATA/$DB" <<'PY'
import sqlite3, sys
con = sqlite3.connect(f"file:{sys.argv[1]}?mode=ro", uri=True)
print("freelist_count:", con.execute("PRAGMA freelist_count").fetchone()[0])
print("page_count:", con.execute("PRAGMA page_count").fetchone()[0])
print("sqlite_stat1 rows:", con.execute("SELECT COUNT(*) FROM sqlite_stat1").fetchone()[0])
PY
fi

echo ""
echo "Done. Reopen T3 Code to confirm your threads load normally, then delete the backup:"
echo "  rm -rf $BAK"
