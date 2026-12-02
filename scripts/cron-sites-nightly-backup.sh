#!/bin/bash
#
# cron-sites-nightly-backup.sh
#
# Nightly safety net so a dead disk can never again eat days of work. Walks
# every git repo under ~/Sites and gets everything in it off this disk:
#
#   * Dirty checkout, owned repo (nathanielinman | theoestudio | ion-cloud |
#     twinspear-games)
#       -> commit on the branch you're on, then push. A local commit alone
#          wouldn't survive a dead disk.
#
#   * Dirty checkout, everything else (e.g. work repos)
#       -> NON-DESTRUCTIVE snapshot: a commit of the dirty tree built in a
#          throw-away index and pushed to backup/auto/<host>/<branch>, WITHOUT
#          touching your checkout, index, HEAD or working tree.
#
#   * Everything git alone would lose: commits on no remote, stashes, linked
#     worktrees wherever they are, and folders that are not repos
#       -> a verified git bundle (or tar) on the NAS. Private on purpose: an
#          unpushed branch may be unpushed for a reason, and a bundle cannot
#          publish it or undo a history rewrite.
#
# Every git command's exit status is checked. Anything that did not leave the
# disk is named on the last line and fails the run; nothing is "clean" because
# git could not say otherwise.
#
# Deliberately calls no network LLM: the backup must succeed unattended at 3am
# even when rate-limited, so commit messages are deterministic. See
# docs/sites-nightly-backup.md.
#
# Runs:     the Switchyard task sites-nightly-backup at 03:00 (tasks.d/cron.toml)
# Dry run:  DRY_RUN=1 scripts/cron-sites-nightly-backup.sh
# NAS only: BUNDLE_ONLY=1 bundles dirty checkouts too and pushes nothing
# Tests:    tests/nightly-backup.sh

set -uo pipefail

# --- environment -------------------------------------------------------------
# The scheduler gives almost no env, so be explicit about HOME and PATH (the
# latter must reach git plus the gh/glab credential helpers).
export HOME="${HOME:-/home/nate}"
export PATH="/usr/local/bin:/usr/bin:/bin:$HOME/.local/bin:$HOME/bin:$HOME/.cargo/bin:$HOME/.npm-global/bin"
export GIT_TERMINAL_PROMPT=0

# --- configuration -----------------------------------------------------------
SITES_DIR="${SITES_DIR:-$HOME/Sites}"
NAS_DIR="${NAS_DIR:-$HOME/Rime/backups/sites-nightly}"
# The mount that must be up before NAS_DIR means anything.
NAS_MOUNT="${NAS_MOUNT:-$HOME/Rime}"

# Owners whose dirty checkouts are committed straight onto the current branch.
# Matched case-insensitively against the first path segment of the remote URL.
read -ra OWNERS <<< "${OWNERS:-nathanielinman theoestudio ion-cloud twinspear-games}"

# Public repos that apps can write into (stow once folded whole config
# directories into dot-files, and an app's token went out with a backup).
# Only tracked files are committed here; untracked ones go in the bundle.
read -ra TRACKED_ONLY <<< "${TRACKED_ONLY:-dot-files}"

# Untracked files that look like credentials are held out of every push and
# bundle and fail the run until they are ignored (.gitignore, or
# .git/info/exclude in a repo that is not yours) or committed by hand.
# ALLOW_RISKY=1 backs them up anyway.
SECRET_NAMES=('.env' '*.env' '.env.*' '.dev.vars*' '*.pem' '*.key' '*.p12' '*.pfx'
              'id_rsa*' '*id_ed25519*' '*.kdbx' '*.token' 'token' 'token.txt'
              '*token.json' '.npmrc' '.netrc' '.git-credentials'
              '*service-account*.json' 'wrangler-account.json')
# Words that also turn up in ordinary source, so source files are exempt.
SECRET_WORDS=('*credentials*' '*secret*')
SOURCE_EXT='@(c|cc|cpp|cs|css|def|gd|go|h|html|java|js|jsx|kt|lua|md|mdx|png|py|rs|scss|sh|svg|swift|tf|ts|tsx|webp)'
SAMPLE='@(*.example|*.sample|*.template)'
ALLOW_RISKY="${ALLOW_RISKY:-0}"

# Loose folders over this size fail the run instead of filling the NAS.
LOOSE_MAX_MB="${LOOSE_MAX_MB:-4096}"
KEEP_DAYS="${KEEP_DAYS:-30}"
DRY_RUN="${DRY_RUN:-0}"
BUNDLE_ONLY="${BUNDLE_ONLY:-0}"

# --- logging -----------------------------------------------------------------
LOG_DIR="${LOG_DIR:-$HOME/.local/state/sites-nightly-backup}"
mkdir -p "$LOG_DIR"
LOG_FILE="$LOG_DIR/backup-$(date +%F).log"
TS="$(date '+%Y-%m-%dT%H:%M:%S%z')"
HOST="$(uname -n | tr -d '\n' | tr 'A-Z' 'a-z' | tr -c 'a-z0-9._-' '-')"
WORK="$(mktemp -d)" || { echo "error: no temp directory" >&2; exit 1; }
trap 'rm -rf "$WORK"' EXIT

log() { printf '%s %s\n' "$(date '+%H:%M:%S')" "$*" | tee -a "$LOG_FILE"; }

failed=() # what did not leave the disk
fail() { log "  !!! $1"; failed+=("$1"); }

# --- helpers -----------------------------------------------------------------

# Backup pushes must never start CI. "[skip ci]" is honored by GitLab and
# GitHub Actions; GitLab also gets the ci.skip push option so no pipeline is
# created at all (GitHub rejects push options).
SKIP_CI_TAG='[skip ci]'
push() {
  local repo="$1" opts=()
  shift
  [[ "${URL,,}" == *gitlab* ]] && opts=(-o ci.skip)
  git -C "$repo" push --no-verify "${opts[@]}" "$@" >>"$LOG_FILE" 2>&1
}

# Lowercased first path segment of a remote URL (the github org / gitlab top
# group). Handles https://, ssh:// and scp-style git@host:owner/repo forms.
repo_owner() {
  local url="$1" path
  url="${url#*://}"
  url="${url#*@}"
  url="${url/://}"
  path="${url#*/}"
  path="${path%%/*}"
  printf '%s' "${path,,}"
}

in_list() {
  local want="$1" a
  shift
  for a in "$@"; do [[ "$want" == "$a" ]] && return 0; done
  return 1
}

# True if a merge/rebase/cherry-pick/revert is mid-flight: committing then
# would corrupt it, so such a checkout is snapshotted instead.
op_in_progress() {
  local gitdir
  gitdir="$(git -C "$1" rev-parse --absolute-git-dir 2>/dev/null)" || return 1
  [[ -e "$gitdir/MERGE_HEAD" || -e "$gitdir/CHERRY_PICK_HEAD" || -e "$gitdir/REVERT_HEAD" \
     || -d "$gitdir/rebase-merge" || -d "$gitdir/rebase-apply" ]]
}

is_risky() {
  local base="${1##*/}" pat
  # shellcheck disable=SC2053
  [[ "$base" == $SAMPLE ]] && return 1
  for pat in "${SECRET_NAMES[@]}"; do
    # shellcheck disable=SC2053
    [[ "$base" == $pat ]] && return 0
  done
  # shellcheck disable=SC2053
  [[ "$base" == *.$SOURCE_EXT ]] && return 1
  for pat in "${SECRET_WORDS[@]}"; do
    # shellcheck disable=SC2053
    [[ "$base" == $pat ]] && return 0
  done
  return 1
}

# Fills EXCLUDES with pathspecs for risky untracked files. $2 names the
# checkout in the failure.
scan_risky() {
  local repo="$1" what="$2" f list="$WORK/untracked"
  EXCLUDES=()
  if ! git -C "$repo" ls-files -z --others --exclude-standard >"$list" 2>>"$LOG_FILE"; then
    fail "$what (cannot list untracked files)"
    return
  fi
  while IFS= read -r -d '' f; do
    is_risky "$f" || continue
    if [[ "$ALLOW_RISKY" == 1 ]]; then
      log "  ! risky untracked file backed up (ALLOW_RISKY=1): $f"
    else
      EXCLUDES+=(":(exclude,literal,top)$f")
      fail "$what (held out $f, which looks like a credential; ignore it or commit it by hand)"
    fi
  done <"$list"
}

# Builds a commit of a checkout's whole tree in a throw-away index and prints
# its hash. Never touches the real index, HEAD, branch or files. Dates come
# from HEAD so an unchanged tree gives the same commit every night. Returns 2
# when the commit is missing files git could not read. $3 is -u for tracked
# files only.
snapshot() {
  local repo="$1" msg="$2" what="${3:--A}" idx="$WORK/index" tree when rc=0
  rm -f "$idx" "$idx.lock"
  GIT_INDEX_FILE="$idx" git -C "$repo" read-tree HEAD 2>>"$LOG_FILE" || return 1
  GIT_INDEX_FILE="$idx" git -C "$repo" add "$what" --ignore-errors -- "$(git -C "$repo" rev-parse --show-toplevel)" \
    "${EXCLUDES[@]}" >>"$LOG_FILE" 2>&1 || rc=2
  tree="$(GIT_INDEX_FILE="$idx" git -C "$repo" write-tree 2>>"$LOG_FILE")" || return 1
  when="$(git -C "$repo" show -s --format=%cI HEAD)" || return 1
  # An add that failed and staged nothing has captured nothing.
  if (( rc == 2 )) && [[ "$tree" == "$(git -C "$repo" rev-parse 'HEAD^{tree}')" ]]; then return 1; fi
  GIT_AUTHOR_DATE="$when" GIT_COMMITTER_DATE="$when" \
    git -C "$repo" commit-tree "$tree" -p HEAD -m "$msg" 2>>"$LOG_FILE" || return 1
  return "$rc"
}

# Work repos, detached heads and interrupted operations: push a snapshot.
snapshot_and_push() {
  local repo="$1" branch="$2" name="$3" commit rc what=-A
  in_list "$name" "${TRACKED_ONLY[@]}" && what=-u
  local ref="refs/heads/backup/auto/$HOST/${branch:-detached}"
  if [[ "$DRY_RUN" == 1 ]]; then log "  [dry-run] would snapshot -> $ref"; return; fi

  commit="$(snapshot "$repo" "chore(backup): nightly snapshot $SKIP_CI_TAG" "$what")"
  rc=$?
  if (( rc == 1 )); then fail "$name (could not build a snapshot)"; return; fi
  if push "$repo" --force origin "$commit:$ref"; then
    log "  snapshot pushed -> $ref"
  else
    fail "$name (snapshot push to $ref failed)"
  fi
  (( rc == 2 )) && fail "$name (some files could not be read, see the log)"
}

# Owned repos: commit on the current branch and push it. If that push is
# rejected (diverged), force-push a backup ref so the work still leaves the
# disk.
commit_and_push() {
  local repo="$1" branch="$2" name="$3" add=(-A)
  in_list "$name" "${TRACKED_ONLY[@]}" && add=(-u)
  if [[ "$DRY_RUN" == 1 ]]; then log "  [dry-run] would commit on '$branch' and push"; return; fi

  if ! git -C "$repo" add "${add[@]}" -- . "${EXCLUDES[@]}" >>"$LOG_FILE" 2>&1; then
    log "  ! git add failed; taking a snapshot instead"
    snapshot_and_push "$repo" "$branch" "$name"
    return
  fi
  git -C "$repo" diff --cached --quiet 2>>"$LOG_FILE"
  case $? in
    0) log "  nothing to commit"; return ;;
    1) ;;
    *) fail "$name (git diff failed)"; return ;;
  esac
  if ! git -C "$repo" commit --no-verify -m "chore: nightly backup $TS $SKIP_CI_TAG" >>"$LOG_FILE" 2>&1; then
    fail "$name (commit failed)"
    return
  fi
  if push "$repo" origin "HEAD:refs/heads/$branch"; then
    log "  committed + pushed on '$branch'"
  elif push "$repo" --force origin "HEAD:refs/heads/backup/auto/$HOST/$branch"; then
    log "  upstream push rejected; committed locally + pushed -> backup/auto/$HOST/$branch"
  else
    fail "$name (committed locally but both pushes failed)"
  fi
}

# --- the NAS -----------------------------------------------------------------
nas_state=unknown
nas_ready() {
  if [[ $nas_state == unknown ]]; then
    nas_state=down
    # Listing it wakes the automount; a share that is not mounted is an
    # ordinary empty directory on this same disk, which must not count.
    if timeout 45 ls "$NAS_MOUNT" >/dev/null 2>&1 \
       && { [[ "${NAS_ANY:-0}" == 1 ]] || mountpoint -q "$NAS_MOUNT"; } \
       && timeout 45 mkdir -p "$NAS_DIR/bundles" "$NAS_DIR/loose"; then
      nas_state=up
    fi
  fi
  [[ $nas_state == up ]]
}

# put <local file> <NAS path>: rotate the old copy, copy, compare.
put() {
  local src="$1" dst="$2" old
  if [[ -e "$dst" ]]; then
    # Touched so that KEEP_DAYS counts from the day it was replaced.
    old="${dst%.*}.$(date +%F-%H%M%S).${dst##*.}"
    mv -f -- "$dst" "$old" && touch -- "$old" || return 1
  fi
  cp -- "$src" "$dst.part" && cmp -s -- "$src" "$dst.part" && mv -f -- "$dst.part" "$dst"
}

# What to leave out of a bundle: the default branch on the remote, which is
# never rewritten. Other remote-tracking refs can be stale (a merged branch
# deleted upstream), and a bundle that needs them would not restore.
bundle_base() {
  local r
  for r in refs/remotes/origin/HEAD refs/remotes/origin/main refs/remotes/origin/master; do
    git -C "$1" rev-parse -q --verify "$r^{commit}" >/dev/null 2>&1 && { printf '%s' "$r"; return; }
  done
}

TEMP_REFS=refs/nightly-backup
drop_temp_refs() {
  local r
  git -C "$1" for-each-ref --format='%(refname)' "$TEMP_REFS" 2>/dev/null |
    while read -r r; do git -C "$1" update-ref -d "$r"; done
}

# Bundles every commit that is not on the remote's default branch: local
# branches, stashes, detached heads, and snapshots of dirty linked worktrees.
# Skipped when nothing changed since the last bundle.
bundle_local() {
  local repo="$1" name="$2" base revs tips wt head commit rc i file
  local main_top list="$WORK/worktrees"
  drop_temp_refs "$repo"
  main_top="$(git -C "$repo" rev-parse --show-toplevel 2>/dev/null)"

  if ! git -C "$repo" worktree list --porcelain -z >"$list" 2>>"$LOG_FILE"; then
    fail "$name (cannot list worktrees)"
    return
  fi
  while IFS= read -r -d '' wt; do
    [[ "$wt" == worktree\ * ]] || continue
    wt="${wt#worktree }"
    [[ -e "$wt/.git" ]] || continue # deleted, waiting for git worktree prune
    i="$(printf '%s' "$wt" | tr -c 'A-Za-z0-9_-' '-')"
    i="${i#-}"
    if ! head="$(git -C "$wt" rev-parse -q --verify HEAD 2>>"$LOG_FILE")"; then
      fail "$name (worktree $wt has no readable HEAD)"
      continue
    fi
    git -C "$wt" symbolic-ref -q HEAD >/dev/null || git -C "$repo" update-ref "$TEMP_REFS/head/$i" "$head"
    # The main checkout is pushed above, unless only its tracked files were.
    if [[ "$wt" == "$main_top" && "$BUNDLE_ONLY" != 1 ]] && ! in_list "$name" "${TRACKED_ONLY[@]}"; then continue; fi
    if ! file="$(git -C "$wt" status --porcelain 2>>"$LOG_FILE")"; then
      fail "$name (cannot read worktree $wt)"
      continue
    fi
    [[ -z "$file" ]] && continue
    scan_risky "$wt" "$wt"
    commit="$(snapshot "$wt" "chore(backup): $wt")"
    rc=$?
    if (( rc == 1 )); then fail "$name (could not snapshot worktree $wt)"; continue; fi
    (( rc == 2 )) && fail "$name (some files in worktree $wt could not be read)"
    git -C "$repo" update-ref "$TEMP_REFS/worktree/$i" "$commit"
    log "$name: worktree $wt is dirty, snapshot goes in the bundle"
  done <"$list"
  i=0
  while read -r commit; do
    git -C "$repo" update-ref "$TEMP_REFS/stash/$i" "$commit"
    i=$((i + 1))
  done < <(git -C "$repo" reflog show --format=%H refs/stash 2>/dev/null)

  base="$(bundle_base "$repo")"
  revs=(--branches "--glob=$TEMP_REFS/*")
  [[ -n "$base" ]] && revs+=(--not "$base")
  if ! file="$(git -C "$repo" rev-list "${revs[@]}" 2>>"$LOG_FILE")"; then
    fail "$name (cannot read its history)"
    drop_temp_refs "$repo"
    return
  fi
  if [[ -z "$file" ]]; then
    drop_temp_refs "$repo"
    return
  fi
  tips="$(git -C "$repo" for-each-ref --format='%(objectname) %(refname)' refs/heads "$TEMP_REFS")"
  if [[ "$DRY_RUN" == 1 ]]; then
    log "$name: [dry-run] would bundle $(wc -l <<<"$file") local-only commit(s)"
    drop_temp_refs "$repo"
    return
  fi
  if ! nas_ready; then
    fail "$name ($(wc -l <<<"$file") local-only commits, and $NAS_MOUNT is not mounted)"
  elif [[ -e "$NAS_DIR/bundles/$name.bundle" && "$(cat "$NAS_DIR/bundles/$name.tips" 2>/dev/null)" == "$tips" ]]; then
    log "$name: bundle already current"
  elif ! git -C "$repo" bundle create -q "$WORK/b.bundle" "${revs[@]}" >>"$LOG_FILE" 2>&1 \
       || ! git -C "$repo" bundle verify -q "$WORK/b.bundle" >>"$LOG_FILE" 2>&1; then
    fail "$name (could not bundle its local-only commits)"
  elif put "$WORK/b.bundle" "$NAS_DIR/bundles/$name.bundle" \
       && printf '%s\n' "$tips" >"$NAS_DIR/bundles/$name.tips"; then
    log "$name: bundled $(wc -l <<<"$file") local-only commit(s) -> $NAS_DIR/bundles/$name.bundle"
  else
    fail "$name (could not copy its bundle to the NAS)"
  fi
  rm -f "$WORK/b.bundle"
  drop_temp_refs "$repo"
}

# A folder that is not a repo: its files, minus any checkouts inside it.
backup_loose() {
  local dir="$1" name="$2" size sum args=() c
  while IFS= read -r c; do args+=("--exclude=$(printf '%s' "${c#"$SITES_DIR"/}" | sed 's/[][*?\\]/\\&/g')"); done \
    < <(find "$dir" -mindepth 2 -name .git -printf '%h\n' 2>/dev/null)
  args+=('--exclude=node_modules' '--exclude=__pycache__')
  sum="$(tar -C "$SITES_DIR" "${args[@]}" -cvf /dev/null --full-time --sort=name -- "$name" 2>>"$LOG_FILE" \
    | grep -v '/$')"
  [[ -z "$sum" ]] && { log "$name: not a repo, nothing in it"; return; }
  size="$(tar -C "$SITES_DIR" "${args[@]}" -cf - -- "$name" 2>/dev/null | wc -c)"
  size=$((size / 1048576))
  if [[ "$DRY_RUN" == 1 ]]; then log "$name: [dry-run] would archive ($size MB, not a repo)"; return; fi
  if (( size > LOOSE_MAX_MB )); then fail "$name (not a repo, $size MB is over LOOSE_MAX_MB)"; return; fi
  if ! nas_ready; then fail "$name (not a repo, and $NAS_MOUNT is not mounted)"; return; fi
  sum="$(cd "$SITES_DIR" && find "$name" -type f -printf '%p %s %T@\n' | sort | sha256sum)"
  if [[ -e "$NAS_DIR/loose/$name.tzst" && "$(cat "$NAS_DIR/loose/$name.sum" 2>/dev/null)" == "$sum" ]]; then
    log "$name: not a repo, archive already current"
  elif tar -C "$SITES_DIR" "${args[@]}" --zstd -cf "$WORK/l.tzst" -- "$name" 2>>"$LOG_FILE" \
       && put "$WORK/l.tzst" "$NAS_DIR/loose/$name.tzst" \
       && printf '%s\n' "$sum" >"$NAS_DIR/loose/$name.sum"; then
    log "$name: not a repo, archived -> $NAS_DIR/loose/$name.tzst ($size MB)"
  else
    fail "$name (not a repo, and archiving it failed)"
  fi
  rm -f "$WORK/l.tzst"
}

# --- one repo ----------------------------------------------------------------
backup_repo() {
  local repo="$1" name="$2" branch owner state
  if ! git -C "$repo" rev-parse -q --verify 'HEAD^{commit}' >/dev/null 2>&1; then
    # A brand new repo has nothing to lose only while it is empty.
    if [[ -z "$(find "$repo" -mindepth 1 -maxdepth 1 ! -name .git -print -quit)" ]] \
       && [[ -z "$(git -C "$repo" rev-list --all -n1 2>/dev/null)" ]]; then
      log "$name: empty, no commits yet"
    else
      fail "$name (no commits yet, or HEAD is unreadable)"
    fi
    return
  fi
  if ! state="$(git -C "$repo" status --porcelain 2>>"$LOG_FILE")"; then
    fail "$name (git status failed)"
    return
  fi
  URL="$(git -C "$repo" remote get-url origin 2>/dev/null)"
  if [[ -z "$state" ]]; then
    log "$name: clean"
  elif [[ "$BUNDLE_ONLY" == 1 ]]; then
    log "$name: dirty, not pushed (BUNDLE_ONLY)"
  elif [[ -z "$URL" ]]; then
    fail "$name (dirty, and it has no origin to push to)"
  else
    branch="$(git -C "$repo" symbolic-ref --quiet --short HEAD 2>/dev/null)"
    owner="$(repo_owner "$URL")"
    log "$name: dirty (owner=$owner branch=${branch:-<detached>})"
    scan_risky "$repo" "$name"
    if op_in_progress "$repo"; then
      log "  merge or rebase in progress -> snapshot"
      snapshot_and_push "$repo" "$branch" "$name"
    elif in_list "$owner" "${OWNERS[@]}" && [[ -n "$branch" ]]; then
      commit_and_push "$repo" "$branch" "$name"
    else
      snapshot_and_push "$repo" "$branch" "$name"
    fi
  fi
  bundle_local "$repo" "$name"
}

# --- main --------------------------------------------------------------------
shopt -s nullglob extglob
log "=== nightly ~/Sites backup ($TS) host=$HOST dry_run=$DRY_RUN ==="

seen=0
for dir in "$SITES_DIR"/*/; do
  dir="${dir%/}"
  seen=$((seen + 1))
  if [[ -d "$dir/.git" ]]; then
    backup_repo "$dir" "${dir##*/}"
  elif [[ -f "$dir/.git" ]]; then
    # A linked worktree: its repo's bundle covers it, if that repo is here.
    main="$(git -C "$dir" rev-parse --path-format=absolute --git-common-dir 2>/dev/null)"
    main="${main%/.git}"
    if [[ "${main%/*}" != "$SITES_DIR" ]]; then
      if [[ -d "$main/.git" ]]; then backup_repo "$main" "${main##*/}"; else fail "${dir##*/} (a worktree whose repo is gone)"; fi
    fi
  else
    for sub in "$dir"/*/; do
      [[ -d "$sub.git" ]] && backup_repo "${sub%/}" "${dir##*/}--$(basename "$sub")"
    done
    backup_loose "$dir" "${dir##*/}"
  fi
done
(( seen > 0 )) || fail "$SITES_DIR (empty or not mounted)"

[[ $nas_state == up ]] && find "$NAS_DIR/bundles" "$NAS_DIR/loose" -type f \
  -regex '.*\.[0-9]+-[0-9]+-[0-9]+-[0-9]+\.\(bundle\|tzst\)' -mtime "+$KEEP_DAYS" -delete
find "$LOG_DIR" -name 'backup-*.log' -mtime +90 -delete

# Anything left on this disk alone fails the run, so Switchyard turns the task
# red instead of showing a green lamp over lost work.
if (( ${#failed[@]} )); then
  log "=== done: ${#failed[@]} problem(s) ==="
  list="$(printf '%s, ' "${failed[@]}")"
  printf 'error: not backed up: %s\n' "${list%, }" >&2
  exit 1
fi
log "=== done ==="
