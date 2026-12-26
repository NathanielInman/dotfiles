#!/usr/bin/env bash
# Nightly (Switchyard's platform-sweep task): runs each app's own pre-push
# check, the build for every platform its suite.toml claims, so a break that
# got pushed past the hook (or came in with a dependency) shows up the next
# morning as a red lamp and a Waybill alarm, not on the next CI run.
#
# Repos are the ones beside dot-files with a suite.toml, plus the shared
# crates. Each is checked as committed: its HEAD in a throwaway worktree, so
# another session's uncommitted work neither breaks nor passes the sweep.
# The hook hands its checks to lowprio, a `yard exec` each, which a repo
# with [remote] in .yard.toml runs on a place (hoarfrost). The task is not
# heavy, so YARD_TASK is dropped for the hooks: their execs then queue like
# any other instead of running here inside this task. One repo at a time, so
# the place is not full and nothing spills onto this desktop.
# Prints one `error:` line per broken repo and exits 1.
set -uo pipefail
SITES="${BAR_APPS:-$HOME/Sites}"
WORK="${PLATFORM_SWEEP_WORK:-/tmp/platform-sweep}"
repos=()
for m in "$SITES"/*/docs/assets/suite.toml "$SITES"/*/artwork/hero/suite.toml; do
  [[ -f $m ]] && repos+=("$(git -C "$(dirname "$m")" rev-parse --show-toplevel)")
done
[[ -d $SITES/bar-anchor ]] && repos+=("$SITES/bar-anchor")

trees=()
cleanup() {
  local t
  for t in ${trees[@]+"${trees[@]}"}; do
    git -C "${t%%|*}" worktree remove --force "${t#*|}" >/dev/null 2>&1 || true
  done
  rm -rf "$WORK"
}
trap cleanup EXIT
rm -rf "$WORK"
mkdir -p "$WORK"

failed=()
for r in "${repos[@]}"; do
  name="$(basename "$r")"
  if [[ ! -x $r/.githooks/pre-push ]]; then
    failed+=("$name has no .githooks/pre-push")
    continue
  fi
  tree="$WORK/$name"
  if ! git -C "$r" worktree add -q --detach "$tree" HEAD; then
    failed+=("$name: could not check out HEAD into $tree")
    continue
  fi
  trees+=("$r|$tree")
  echo "== $name $(git -C "$tree" rev-parse --short HEAD)"
  if ! (cd "$tree" && env -u YARD_TASK .githooks/pre-push </dev/null); then
    failed+=("$name: a claimed platform does not build; run .githooks/pre-push there")
  fi
  git -C "$r" worktree remove --force "$tree" >/dev/null 2>&1 || true
done
for f in ${failed[@]+"${failed[@]}"}; do echo "error: $f"; done
echo "checked ${#repos[@]} repos, ${#failed[@]} broken"
(( ${#failed[@]} == 0 ))
