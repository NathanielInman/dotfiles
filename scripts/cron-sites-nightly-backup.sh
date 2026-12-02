#!/bin/bash
#
# cron-sites-nightly-backup.sh
#
# Puts the uncommitted work in every checkout directly under ~/Sites on that
# repo's own remote, every night:
#
#   * owned repo (nathanielinman | theoestudio | ion-cloud | twinspear-games)
#       -> commit on the branch you're on, then push. A local commit alone
#          wouldn't survive a dead disk.
#
#   * owned and public
#       -> the same, with tracked files only: a new file may be an app's, or
#          not meant for everyone. In dot-files, which stow points apps at,
#          only the generated files in COMMIT_ONLY.
#
#   * everything else (e.g. work repos)
#       -> NON-DESTRUCTIVE snapshot: a commit of the dirty tree built in a
#          throw-away index and pushed to backup/auto/<host>/<branch>, WITHOUT
#          touching your checkout, index, HEAD or working tree.
#
# That is all it does. Unpushed commits, stashes, linked worktrees, nested
# repos, submodules, ignored files and folders that are not repos are the home
# backup's (rebuild/home-backup.sh, 03:10): everything in ~/Sites, encrypted.
#
# Every git command's exit status is checked, and whatever should have reached
# a remote and did not is named on the last line and fails the run.
#
# Deliberately calls no network LLM: the backup must succeed unattended at 3am
# even when rate-limited, so commit messages are deterministic. See
# docs/sites-nightly-backup.md.
#
# Runs:     the Switchyard task sites-nightly-backup at 03:00 (tasks.d/cron.toml)
# Dry run:  DRY_RUN=1 scripts/cron-sites-nightly-backup.sh
# Tests:    tests/nightly-backup.sh

set -uo pipefail
shopt -s nullglob extglob

# --- environment -------------------------------------------------------------
# The scheduler gives almost no env, so be explicit about HOME and PATH (the
# latter must reach git plus the gh/glab credential helpers).
export HOME="${HOME:-/home/nate}"
export PATH="/usr/local/bin:/usr/bin:/bin:$HOME/.local/bin:$HOME/bin:$HOME/.cargo/bin:$HOME/.npm-global/bin"
export GIT_TERMINAL_PROMPT=0

# --- configuration -----------------------------------------------------------
SITES_DIR="${SITES_DIR:-$HOME/Sites}"

# Owners whose dirty checkouts are committed straight onto the current branch.
# Matched case-insensitively against the first path segment of the remote URL.
read -ra OWNERS <<< "${OWNERS:-nathanielinman theoestudio ion-cloud twinspear-games}"

# Repos (by the name in their remote URL) where only these paths are committed.
# Stow points apps' config at dot-files, so an edit there may be an app's.
declare -A COMMIT_ONLY=(
  [dotfiles]="pkglist packages/nvim/.config/nvim/lazy-lock.json"
)

# New files with names like these are held out of every push and fail the run
# until they are ignored (.gitignore, or .git/info/exclude in a repo that is
# not yours) or committed by hand. Matched against the lowercased base name.
# ALLOW_RISKY=1 backs them up anyway.
SECRET_NAMES='@(.env|.env.*|*.env|*.env.*|.envrc|.dev.vars*|*.pem|*.key|*.p8|*.p12|*.pfx|*.jks|*.keystore|*.kdbx|*.ovpn|*.tfvars|id_rsa*|id_dsa*|id_ecdsa*|id_ed25519*|*.token|token|token.txt|token.json|*[_-]token.json|.npmrc|.pypirc|.netrc|_netrc|.pgpass|.htpasswd|.git-credentials|credentials|credentials.*|secrets.*|*service-account*.json|kubeconfig|*.kubeconfig|cookies.txt|*.har|hosts.yml|wrangler-account.json)'
# Words that also turn up in ordinary source, anywhere in the path. Source
# files are exempt from these, but not from the names above.
SECRET_WORDS='*@(secret|credential|password)*'
SOURCE_EXT='*.@(c|cc|cpp|cs|css|def|gd|go|h|html|java|js|jsx|kt|lua|md|mdx|png|py|rs|scss|sh|svg|swift|tf|ts|tsx|webp)'
SAMPLE='*.@(example|sample|template|dist)'
ALLOW_RISKY="${ALLOW_RISKY:-0}"
# And lines like these, wherever they are added.
SECRET_TEXT='glpat-[A-Za-z0-9_-]{20}|gh[pousr]_[A-Za-z0-9]{36}|github_pat_[A-Za-z0-9_]{50}|AKIA[0-9A-Z]{16}|AIza[A-Za-z0-9_-]{35}|xox[abprs]-[A-Za-z0-9-]{20}|sk-ant-[A-Za-z0-9_-]{20}|sk_live_[A-Za-z0-9]{20}|npm_[A-Za-z0-9]{36}|-----BEGIN [A-Z ]*PRIVATE KEY-----|//[^/ :@]+:[^/ @]{12,}@[a-z0-9.-]+\.[a-z]+'

PUSH_TIMEOUT="${PUSH_TIMEOUT:-900}"
DRY_RUN="${DRY_RUN:-0}"

# --- logging -----------------------------------------------------------------
LOG_DIR="${LOG_DIR:-$HOME/.local/state/sites-nightly-backup}"
mkdir -p "$LOG_DIR"
LOG_FILE="$LOG_DIR/backup-$(date +%F).log"
TS="$(date '+%Y-%m-%dT%H:%M:%S%z')"
HOST="$(uname -n | tr -d '\n' | tr 'A-Z' 'a-z' | tr -c 'a-z0-9._-' '-')"
WORK="$(mktemp -d)" || { echo "error: no temp directory" >&2; exit 1; }
trap 'rm -rf "$WORK"' EXIT

log() { printf '%s %s\n' "$(date '+%H:%M:%S')" "$*" | tee -a "$LOG_FILE"; }

failed=() # what should have reached a remote and did not
fail() { log "  !!! $1"; failed+=("$1"); }

# One at a time; the home backup waits for this lock too.
exec 9>"$LOG_DIR/lock"
flock -n 9 || { echo "error: another run is still going" >&2; exit 1; }

# --- helpers -----------------------------------------------------------------

# Backup pushes must never start CI. "[skip ci]" is honored by GitLab and
# GitHub Actions; GitLab also gets the ci.skip push option so no pipeline is
# created at all (GitHub rejects push options).
SKIP_CI_TAG='[skip ci]'
push() {
  local repo="$1" opts=()
  shift
  [[ "${URL,,}" == *gitlab* ]] && opts=(-o ci.skip)
  # A remote that hangs must not hold up the rest of the night.
  timeout -k 10 "$PUSH_TIMEOUT" git -C "$repo" push --no-verify "${opts[@]}" "$@" >>"$LOG_FILE" 2>&1 9>&-
}

# Sets OWNER and REPO_NAME from a remote URL, lowercased: the first path
# segment (the github org or gitlab top group) and the last. Handles https://,
# ssh:// and scp-style git@host:owner/repo forms.
url_parts() {
  local url="${1,,}"
  url="${url#*://}"
  url="${url#*@}"
  url="${url/://}"
  url="${url%/}"
  url="${url%.git}"
  url="${url#*/}"
  OWNER="${url%%/*}"
  REPO_NAME="${url##*/}"
  : "${REPO_NAME:=unnamed}"
}

in_list() {
  local want="$1" a
  shift
  for a in "$@"; do [[ "$want" == "$a" ]] && return 0; done
  return 1
}

# Can anyone read this repo? Asked without credentials, of the host it is
# already on. Anything but a clear no counts as yes.
is_public() {
  local url="$1" path code
  if [[ -n "${PUBLIC_REPOS+set}" ]]; then # the tests' answer
    # shellcheck disable=SC2086
    in_list "$2" $PUBLIC_REPOS
    return
  fi
  path="${url#*://}"; path="${path#*@}"; path="${path/://}"; path="${path%.git}"
  [[ "$path" == @(github.com|gitlab.com)/* ]] || return 1
  code="$(curl -s -o /dev/null --max-time 20 -w '%{http_code}' "https://$path" </dev/null)"
  case "$path" in
    github.com/*) [[ "$code" != 404 ]] ;;
    *) [[ "$code" != @(302|404) ]] ;; # GitLab sends a private one to its sign-in
  esac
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
  local path="${1,,}" base
  base="${path##*/}"
  # shellcheck disable=SC2053
  [[ "$base" == $SAMPLE ]] && return 1
  # shellcheck disable=SC2053
  [[ "$base" == $SECRET_NAMES ]] && return 0
  # shellcheck disable=SC2053
  [[ "$path" == $SECRET_WORDS && "$base" != $SOURCE_EXT ]]
}

# Looks at everything this run could newly publish: files that are not in
# HEAD, staged or not, and added lines. Fills EXCLUDES with pathspecs to hold
# out, and sets STAGED_NEW when something not in HEAD is already staged and
# STAGED_RISKY when that something must not go.
scan() {
  local repo="$1" name="$2" f staged
  EXCLUDES=() STAGED_NEW=0 STAGED_RISKY=0
  # Added in the index relative to HEAD, then files git does not know.
  if ! git -C "$repo" diff --cached --no-renames --name-only --diff-filter=A -z HEAD >"$WORK/staged" 2>>"$LOG_FILE" \
     || ! git -C "$repo" diff --no-renames --name-only --diff-filter=A -z >>"$WORK/staged" 2>>"$LOG_FILE" \
     || ! git -C "$repo" ls-files -z --others --exclude-standard --full-name ":/" >"$WORK/others" 2>>"$LOG_FILE"; then
    fail "$name (cannot list its new files)"
    return 1
  fi
  local top
  top="$(git -C "$repo" rev-parse --show-toplevel)" || return 1
  for staged in 1 0; do
    while IFS= read -r -d '' f; do
      (( staged )) && STAGED_NEW=1
      # A repo inside this one would be pushed as a bare commit id, without
      # its files. The home backup has it.
      if [[ "$f" == */ ]]; then
        log "  nested repo left to the home backup: $f"
        EXCLUDES+=(":(exclude,literal,top)${f%/}")
        continue
      fi
      if is_risky "$f"; then
        hold "$name" "$f" "is named like a credential" || continue
      elif [[ -f "$top/$f" && ! -L "$top/$f" ]] && grep -qIE -e "$SECRET_TEXT" -- "$top/$f" 2>/dev/null; then
        hold "$name" "$f" "has a line that looks like a credential" || continue
      else
        continue
      fi
      (( staged )) && STAGED_RISKY=1
    done < <(cat "$WORK/$([[ $staged == 1 ]] && echo staged || echo others)")
  done
  # Lines added to files that are already tracked.
  while IFS= read -r -d '' f; do
    git -C "$top" diff HEAD -U0 --no-color --no-ext-diff --no-textconv -- ":(literal,top)$f" 2>/dev/null \
      | grep -E '^\+' | grep -qIE -e "$SECRET_TEXT" || continue
    hold "$name" "$f" "adds a line that looks like a credential" || continue
    git -C "$repo" diff --cached --quiet -- ":(literal,top)$f" 2>/dev/null || STAGED_RISKY=1
  done < <(git -C "$repo" diff HEAD --no-renames --name-only --diff-filter=M -z 2>>"$LOG_FILE")
  return 0
}

# hold <repo> <file> <why>: hold it out and fail, or with ALLOW_RISKY let it go
# (returns 1).
hold() {
  if [[ "$ALLOW_RISKY" == 1 ]]; then
    log "  ! backed up anyway (ALLOW_RISKY=1): $2 $3"
    return 1
  fi
  EXCLUDES+=(":(exclude,literal,top)$2")
  fail "$1 (held out $2, which $3; ignore it or commit it by hand)"
}

# Builds a commit of a checkout's tree in a throw-away index and prints its
# hash; $3 is -A, or -u for tracked files only. Never touches the real index,
# HEAD, branch or files. Dates come from HEAD so an unchanged tree gives the
# same commit every night. Returns 2 when the commit is missing files git
# could not read.
snapshot() {
  local repo="$1" msg="$2" what="$3" idx="$WORK/index" tree when rc=0 top
  rm -f "$idx" "$idx.lock"
  top="$(git -C "$repo" rev-parse --show-toplevel 2>>"$LOG_FILE")" || return 1
  GIT_INDEX_FILE="$idx" git -C "$top" read-tree HEAD 2>>"$LOG_FILE" || return 1
  GIT_INDEX_FILE="$idx" git -C "$top" add "$what" --ignore-errors -- . "${EXCLUDES[@]}" >>"$LOG_FILE" 2>&1 || rc=2
  tree="$(GIT_INDEX_FILE="$idx" git -C "$top" write-tree 2>>"$LOG_FILE")" || return 1
  when="$(git -C "$top" show -s --format=%cI HEAD)" || return 1
  # An add that failed and staged nothing has captured nothing.
  if [[ "$tree" == "$(git -C "$top" rev-parse 'HEAD^{tree}')" ]]; then return $(( rc == 2 ? 1 : 3 )); fi
  GIT_AUTHOR_DATE="$when" GIT_COMMITTER_DATE="$when" \
    git -C "$top" commit-tree "$tree" -p HEAD -m "$msg" 2>>"$LOG_FILE" || return 1
  return "$rc"
}

# Work repos, detached heads and interrupted operations: push a snapshot.
snapshot_and_push() {
  local repo="$1" branch="$2" name="$3" what="$4" commit rc ref
  ref="refs/heads/backup/auto/$HOST/${branch:-detached}"
  # A second clone of the same remote needs a ref of its own.
  [[ "${name,,}" == "$REPO_NAME" ]] || ref+="@$name"
  # A snapshot of dot-files would carry the edits COMMIT_ONLY keeps back.
  if [[ -n "${COMMIT_ONLY[$REPO_NAME]:-}" ]]; then log "  left to the home backup"; return; fi
  if [[ "$DRY_RUN" == 1 ]]; then log "  [dry-run] would snapshot -> $ref"; return; fi

  commit="$(snapshot "$repo" "chore(backup): nightly snapshot $SKIP_CI_TAG" "$what")"
  rc=$?
  case $rc in
    1) fail "$name (could not build a snapshot)"; return ;;
    3) log "  nothing here to push"; return ;;
  esac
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
  local repo="$1" branch="$2" name="$3" what="$4" paths=(.) ref
  # A credential somebody already staged would ride along in a commit. A
  # snapshot starts from HEAD, so it can leave it out.
  if (( STAGED_RISKY )); then
    log "  ! a held-out file is staged; taking a snapshot without it"
    snapshot_and_push "$repo" "$branch" "$name" "$what"
    return
  fi
  # Half a commit: a hook that refused it, or someone mid-commit.
  if [[ "$what" == -u ]] && (( STAGED_NEW )); then
    log "  new files are staged in a public repo; left as they are for you to commit"
    return
  fi
  if [[ -n "${COMMIT_ONLY[$REPO_NAME]:-}" ]]; then
    read -ra paths <<< "${COMMIT_ONLY[$REPO_NAME]}"
    if ! git -C "$repo" diff --cached --quiet 2>>"$LOG_FILE"; then
      log "  something is staged; left as it is for you to commit"
      return
    fi
    # Pathspecs must exist, or git add refuses them all.
    local p have=()
    for p in "${paths[@]}"; do [[ -n "$(git -C "$repo" ls-files -- "$p" 2>/dev/null)" ]] && have+=("$p"); done
    (( ${#have[@]} )) || { log "  nothing to commit"; return; }
    paths=("${have[@]}")
  fi
  if [[ "$DRY_RUN" == 1 ]]; then log "  [dry-run] would commit on '$branch' and push"; return; fi

  if ! git -C "$repo" add "$what" -- "${paths[@]}" "${EXCLUDES[@]}" >>"$LOG_FILE" 2>&1; then
    if [[ -n "${COMMIT_ONLY[$REPO_NAME]:-}" ]]; then fail "$name (git add failed)"; return; fi
    log "  ! git add failed; taking a snapshot instead"
    snapshot_and_push "$repo" "$branch" "$name" "$what"
    return
  fi
  git -C "$repo" diff --cached --quiet 2>>"$LOG_FILE"
  case $? in
    0) log "  nothing to commit"; return ;;
    1) ;;
    *) fail "$name (git diff failed)"; return ;;
  esac
  if ! git -C "$repo" commit --no-verify -m "chore: nightly backup $TS $SKIP_CI_TAG" >>"$LOG_FILE" 2>&1 9>&-; then
    fail "$name (commit failed)"
    return
  fi
  ref="refs/heads/backup/auto/$HOST/$branch"
  if push "$repo" origin "HEAD:refs/heads/$branch"; then
    log "  committed + pushed on '$branch'"
  elif push "$repo" --force origin "HEAD:$ref"; then
    log "  upstream push rejected; committed locally + pushed -> $ref"
  else
    fail "$name (committed locally but both pushes failed)"
  fi
}

# --- one repo ----------------------------------------------------------------
backup_repo() {
  local repo="$1" name="$2" branch owner state what=-A
  if ! git -C "$repo" rev-parse -q --verify 'HEAD^{commit}' >/dev/null 2>&1; then
    # A brand new repo has nothing to push only while it is empty.
    if [[ -z "$(find "$repo" -mindepth 1 -maxdepth 1 ! -name .git -print -quit)" ]] \
       && [[ -z "$(git -C "$repo" rev-list --all -n1 2>/dev/null)" ]]; then
      log "$name: empty, no commits yet"
    else
      fail "$name (no commits yet, or HEAD is unreadable)"
    fi
    return
  fi
  if ! state="$(git -C "$repo" -c status.showUntrackedFiles=normal status --porcelain 2>>"$LOG_FILE")"; then
    fail "$name (git status failed)"
    return
  fi
  if [[ -z "$state" ]]; then log "$name: clean"; return; fi
  URL="$(git -C "$repo" remote get-url origin 2>/dev/null)"
  if [[ -z "$URL" ]]; then
    fail "$name (dirty, and it has no origin to push to)"
    return
  fi
  url_parts "$URL"
  owner="$OWNER"
  branch="$(git -C "$repo" symbolic-ref --quiet --short HEAD 2>/dev/null)"
  if in_list "$owner" "${OWNERS[@]}" && is_public "$URL" "$REPO_NAME"; then what=-u; fi
  log "$name: dirty (owner=$owner branch=${branch:-<detached>}$([[ $what == -u ]] && echo ' public'))"
  scan "$repo" "$name" || return
  if op_in_progress "$repo"; then
    log "  merge or rebase in progress -> snapshot"
  elif in_list "$owner" "${OWNERS[@]}" && [[ -n "$branch" ]]; then
    commit_and_push "$repo" "$branch" "$name" "$what"
    return
  fi
  snapshot_and_push "$repo" "$branch" "$name" "$what"
}

# --- main --------------------------------------------------------------------
log "=== nightly ~/Sites backup ($TS) host=$HOST dry_run=$DRY_RUN ==="

seen=0
for dir in "$SITES_DIR"/*/; do
  dir="${dir%/}"
  if [[ -d "$dir/.git" ]]; then
    seen=$((seen + 1))
    backup_repo "$dir" "${dir##*/}"
  fi
done
(( seen > 0 )) || fail "$SITES_DIR (no repos: empty, or not mounted)"
find "$LOG_DIR" -name 'backup-*.log' -mtime +90 -delete

# Anything that should be on a remote and isn't fails the run, so Switchyard
# turns the task red instead of showing a green lamp over it.
if (( ${#failed[@]} )); then
  log "=== done: ${#failed[@]} problem(s) ==="
  list="$(printf '%s, ' "${failed[@]}")"
  printf 'error: not backed up: %s\n' "${list%, }" >&2
  exit 1
fi
log "=== done ==="
