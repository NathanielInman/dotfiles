#!/usr/bin/env python3
"""Watch Niri's EventStream to mirror Hyprland's rules.lua window.open hook for
The Merciful Thing.

Every launch opens silently on workspace 10 via config.kdl window-rule.
When a new window with app_id "The Merciful Thing" appears:
- If /proc/<pid>/cmdline lacks shot:, profile:, and --write-movie, it is an
  interactive play session: move it to the focused workspace and focus it.
- Unless shot: is present, switch the window to fullscreen.
"""

from __future__ import annotations

import json
import os
import signal
import socket
import sys
from typing import Any, Callable

APP_ID = "The Merciful Thing"


def classify_cmdline(cmdline: bytes) -> tuple[bool, bool]:
    """Return (move_to_focused, set_fullscreen) for raw NUL-separated cmdline."""
    # Match Hyprland's cmd:find("\0" .. arg, 1, true) check on argv[1:].
    args = [part.decode("utf-8", errors="ignore") for part in cmdline.split(b"\0")][1:]
    has_prefix = lambda needle: any(arg.startswith(needle) for arg in args)
    is_capture = has_prefix("shot:") or has_prefix("profile:") or has_prefix("--write-movie")
    move_to_focused = not is_capture
    set_fullscreen = not has_prefix("shot:")
    return move_to_focused, set_fullscreen


def read_cmdline(pid: int | None) -> bytes | None:
    if not pid or pid <= 0:
        return None
    try:
        with open(f"/proc/{pid}/cmdline", "rb") as f:
            return f.read()
    except OSError:
        return None


def niri_request(sock_path: str, payload: Any) -> dict[str, Any]:
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as s:
        s.settimeout(3.0)
        s.connect(sock_path)
        s.sendall((json.dumps(payload) + "\n").encode("utf-8"))
        buf = bytearray()
        while True:
            chunk = s.recv(65536)
            if not chunk:
                break
            nl = chunk.find(b"\n")
            if nl != -1:
                buf.extend(chunk[:nl])
                break
            buf.extend(chunk)
    return json.loads(buf.decode("utf-8")) if buf else {}


def handle_window(
    window: dict[str, Any],
    seen: set[int],
    request_fn: Callable[[Any], dict[str, Any]],
    cmdline_fn: Callable[[int | None], bytes | None] = read_cmdline,
) -> None:
    win_id = window.get("id")
    if not isinstance(win_id, int) or win_id in seen:
        return
    seen.add(win_id)
    if window.get("app_id") != APP_ID:
        return
    cmdline = cmdline_fn(window.get("pid"))
    if cmdline is None:
        return
    move_to_focused, set_fullscreen = classify_cmdline(cmdline)
    if move_to_focused:
        ws_reply = request_fn("Workspaces")
        workspaces = ws_reply.get("Ok", {}).get("Workspaces", [])
        focused = next((w for w in workspaces if w.get("is_focused")), None)
        if focused and isinstance(focused.get("id"), int):
            request_fn(
                {
                    "Action": {
                        "MoveWindowToWorkspace": {
                            "window_id": win_id,
                            "reference": {"Id": focused["id"]},
                            "focus": True,
                        }
                    }
                }
            )
            request_fn({"Action": {"FocusWindow": {"id": win_id}}})
    if set_fullscreen:
        request_fn({"Action": {"FullscreenWindow": {"id": win_id}}})


def run() -> int:
    sock_path = os.environ.get("NIRI_SOCKET", "")
    if not sock_path:
        print("merciful-watcher: NIRI_SOCKET is not set", file=sys.stderr)
        return 1

    stop = False

    def _stop(_signum: int, _frame: Any) -> None:
        nonlocal stop
        stop = True

    signal.signal(signal.SIGTERM, _stop)
    signal.signal(signal.SIGINT, _stop)

    seen: set[int] = set()
    req = lambda payload: niri_request(sock_path, payload)

    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as stream:
        stream.connect(sock_path)
        stream.sendall(b'"EventStream"\n')
        with stream.makefile("r", encoding="utf-8") as reader:
            for line in reader:
                if stop:
                    break
                line = line.strip()
                if not line:
                    continue
                try:
                    event = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if "WindowsChanged" in event:
                    for win in event["WindowsChanged"].get("windows", []):
                        if isinstance(win, dict) and isinstance(win.get("id"), int):
                            seen.add(win["id"])
                elif "WindowOpenedOrChanged" in event:
                    win = event["WindowOpenedOrChanged"].get("window")
                    if isinstance(win, dict):
                        try:
                            handle_window(win, seen, req)
                        except (OSError, ValueError) as exc:
                            print(f"merciful-watcher: {exc}", file=sys.stderr)
                elif "WindowClosed" in event:
                    win_id = event["WindowClosed"].get("id")
                    if isinstance(win_id, int):
                        seen.discard(win_id)
    return 0


if __name__ == "__main__":
    raise SystemExit(run())
