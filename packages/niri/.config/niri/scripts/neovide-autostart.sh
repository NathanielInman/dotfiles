#!/bin/bash

# Launch neovide at login under Niri, relaunching it if no window maps. At boot
# neovide sometimes connects to Wayland and nvim but never opens a window
# (likely a race with the G9 links settling), leaving a headless process behind.
# Usage: neovide-autostart.sh [--dir <dir>] [--listen <name-or-path>] [neovide-args...]

dir=""
listen=""
while [[ $# -gt 0 ]]; do
  case "$1" in
    --dir|--chdir)
      if [[ $# -lt 2 ]]; then
        echo "neovide-autostart.sh: $1 requires a directory argument" >&2
        exit 2
      fi
      dir="$2"
      shift 2
      ;;
    --listen)
      if [[ $# -lt 2 ]]; then
        echo "neovide-autostart.sh: $1 requires a socket name or path" >&2
        exit 2
      fi
      listen="$2"
      shift 2
      ;;
    --)
      shift
      break
      ;;
    *)
      break
      ;;
  esac
done

sock=""
if [[ -n "$listen" ]]; then
  if [[ "$listen" == */* ]]; then
    sock="$listen"
  else
    sock="${XDG_RUNTIME_DIR:-/tmp}/$listen"
  fi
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

extra_args=("$@")
if [[ -n "$sock" ]]; then
  extra_args+=("--" "--listen" "$sock")
fi

ipc_bin=""
if command -v roadbed >/dev/null 2>&1; then
  ipc_bin="roadbed"
elif command -v niri >/dev/null 2>&1; then
  ipc_bin="niri"
fi

for ((attempt = 1; attempt <= attempts; attempt++)); do
  [[ -n "$sock" ]] && rm -f "$sock"
  neovide --no-fork "${extra_args[@]}" &
  pid=$!

  for ((i = 0; i < timeout * 2; i++)); do
    sleep 0.5
    kill -0 "$pid" 2>/dev/null || break
    if [[ -n "$ipc_bin" ]] && "$ipc_bin" msg -j windows | jq -e --argjson pid "$pid" 'any(.[]; .pid == $pid)' >/dev/null; then
      exit 0
    fi
  done

  kill "$pid" 2>/dev/null
  wait "$pid" 2>/dev/null
done

notify-send "Neovide autostart" "No window after $attempts attempts" 2>/dev/null
