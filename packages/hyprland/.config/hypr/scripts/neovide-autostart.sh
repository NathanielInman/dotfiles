#!/bin/bash

# Launch neovide at login, relaunching it if no window maps. At boot neovide
# sometimes connects to Wayland and nvim but never opens a window (likely a race
# with the G9 links settling), leaving a headless process behind.
# Usage: neovide-autostart.sh [--dir <dir>] [neovide-args...]

dir=""
if [[ "${1:-}" == "--dir" || "${1:-}" == "--chdir" ]]; then
  if [[ $# -lt 2 ]]; then
    echo "neovide-autostart.sh: $1 requires a directory argument" >&2
    exit 2
  fi
  dir="$2"
  shift 2
fi

# Change cwd before spawning neovide so nvim inherits the project directory
# before VimEnter and auto-session restores its session (no file arg, so
# auto_save stays enabled and missing sessions fall back cleanly to
# Snacks.dashboard). If the directory does not exist yet (e.g. fresh install
# before cloning private repos), stay in $HOME and still launch neovide.
if [[ -n "$dir" && -d "$dir" ]]; then
  cd "$dir" || exit 1
fi

attempts=3
timeout=15

sleep 5

for ((attempt = 1; attempt <= attempts; attempt++)); do
  neovide --no-fork "$@" &
  pid=$!

  for ((i = 0; i < timeout * 2; i++)); do
    sleep 0.5
    kill -0 "$pid" 2>/dev/null || break
    if hyprctl clients -j | jq -e --argjson pid "$pid" 'any(.[]; .pid == $pid)' >/dev/null; then
      exit 0
    fi
  done

  kill "$pid" 2>/dev/null
  wait "$pid" 2>/dev/null
done

notify-send "Neovide autostart" "No window after $attempts attempts" 2>/dev/null
