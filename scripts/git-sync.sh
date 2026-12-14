#!/usr/bin/env bash
# Pull and push a repo that several machines write to (notes, tasks):
#   git-sync.sh <repo>
# Runs hourly from Switchyard. Every way it can leave work unsynced exits
# non-zero with an error: line, so the task turns red.
set -uo pipefail

repo="${1:?usage: git-sync.sh <repo>}"
fail() { echo "error: $* ($repo)" >&2; exit 1; }
cd "$repo" || fail "no such directory"

g="$(git rev-parse --git-dir)" || fail "not a git repo"
if [[ -d $g/rebase-merge || -d $g/rebase-apply || -f $g/MERGE_HEAD ]]; then
  fail "a rebase or merge is in progress; finish it by hand"
fi
# A conflict from an earlier run must never be committed as it stands.
unmerged() { [[ -n "$(git ls-files -u)" ]]; }
unmerged && fail "unresolved conflicts; resolve them by hand"

branch="$(git symbolic-ref --quiet --short HEAD)" || fail "HEAD is detached"
upstream="$(git rev-parse --abbrev-ref --symbolic-full-name '@{u}' 2>/dev/null)" \
  || fail "branch $branch has no upstream"
main="$(git symbolic-ref --quiet --short refs/remotes/origin/HEAD)" || main=origin/master
[[ $upstream == "$main" ]] || fail "on branch $branch, which syncs to $upstream rather than $main"
push() { git push origin "HEAD:${upstream#origin/}" || fail "push failed"; }

git fetch origin || fail "could not reach origin"

local_at="$(git rev-parse @)" && remote_at="$(git rev-parse '@{u}')" && base="$(git merge-base @ '@{u}')" \
  || fail "cannot read history"

if [[ $local_at == "$remote_at" ]]; then
  echo "up-to-date"
elif [[ $local_at == "$base" ]]; then
  # With --autostash a pull exits 0 even when local edits conflict with what
  # came in: the files get conflict markers, or stay in the stash if binary.
  stashes="$(git stash list | wc -l)"
  git pull --rebase --autostash || fail "pull --rebase failed"
  unmerged && fail "local edits conflict with origin; resolve them by hand (they are in git stash too)"
  [[ "$(git stash list | wc -l)" == "$stashes" ]] \
    || fail "local edits did not reapply after the pull; they are in git stash"
elif [[ $remote_at == "$base" ]]; then
  push
else
  fail "$branch and $upstream have diverged; rebase by hand"
fi

if [[ -n "$(git status --porcelain)" ]]; then
  # A file written while git hashes it ("confused by unstable object source
  # data") fails the add. Waybill writes the tasks DB at any moment, e.g.
  # Switchyard's on-finish hook filing an alarm for a job that failed in the
  # same minute (2026-12-14), so try again once the writer is done.
  for try in 1 2 3 4 5; do
    git add -A && break
    ((try == 5)) && fail "git add failed"
    sleep 2
  done
  # All three markers in one file: a lone ======= is a Markdown heading.
  while IFS= read -r -d '' f; do
    grep -qE '^<{7} ' -- "$f" 2>/dev/null && grep -qE '^={7}$' -- "$f" && grep -qE '^>{7} ' -- "$f" \
      && fail "$f has conflict markers in it"
  done < <(git diff --cached --name-only --diff-filter=AM -z)
  git commit -qm "cron auto-update $(date)" || fail "commit failed"
  push
fi
