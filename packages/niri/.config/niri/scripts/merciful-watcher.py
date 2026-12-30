#!/usr/bin/env python3
"""Watch Niri's EventStream and place watched Godot games by how they started.

Every launch of The Merciful Thing and DET-33 opens silently on workspace 10
via config.kdl window-rule. When a new watched window appears:
- XWayland windows report xwayland-satellite's PID in Niri, so the real PID is
  resolved through X11 (_NET_WM_PID matching WM_CLASS).
- For The Merciful Thing: if /proc/<pid>/cmdline lacks shot:, profile:, and
  --write-movie and WSRUN_WORKSPACE is unset, move it to the focused workspace
  and focus it. Fullscreen it unless shot: is present.
- For DET-33: keep automated runs (MovieWriter title, capture/headless flags,
  or WSRUN_WORKSPACE / DET33_ATTACH_CAPTURE / DET33_SHOT env vars) silently on
  workspace 10; move interactive launches to the focused workspace and focus
  them without toggling fullscreen (DET-33 already opens fullscreen).
"""

from __future__ import annotations

import ctypes as C
import json
import os
import signal
import socket
import sys
import time
from typing import Any, Callable

WATCHED_APPS = {"The Merciful Thing", "DET-33"}
MAX_RESOLVE_MISSES = 5
_X11_ERROR_HANDLER_TYPE = C.CFUNCTYPE(C.c_int, C.c_void_p, C.c_void_p)
_X11_IGNORE_ERROR = _X11_ERROR_HANDLER_TYPE(lambda _d, _e: 0)


def x11_windows_of_class(app_id: str) -> list[tuple[int, str]]:
    """Return (pid, title) for top-level X11 windows whose WM_CLASS holds app_id."""
    try:
        x = C.CDLL("libX11.so.6")
    except OSError:
        return []

    x.XOpenDisplay.argtypes = [C.c_char_p]
    x.XOpenDisplay.restype = C.c_void_p
    x.XCloseDisplay.argtypes = [C.c_void_p]
    x.XCloseDisplay.restype = C.c_int
    x.XDefaultRootWindow.argtypes = [C.c_void_p]
    x.XDefaultRootWindow.restype = C.c_ulong
    x.XInternAtom.argtypes = [C.c_void_p, C.c_char_p, C.c_int]
    x.XInternAtom.restype = C.c_ulong
    x.XGetWindowProperty.argtypes = [
        C.c_void_p,
        C.c_ulong,
        C.c_ulong,
        C.c_long,
        C.c_long,
        C.c_int,
        C.c_ulong,
        C.POINTER(C.c_ulong),
        C.POINTER(C.c_int),
        C.POINTER(C.c_ulong),
        C.POINTER(C.c_ulong),
        C.POINTER(C.c_void_p),
    ]
    x.XGetWindowProperty.restype = C.c_int
    x.XQueryTree.argtypes = [
        C.c_void_p,
        C.c_ulong,
        C.POINTER(C.c_ulong),
        C.POINTER(C.c_ulong),
        C.POINTER(C.POINTER(C.c_ulong)),
        C.POINTER(C.c_uint),
    ]
    x.XQueryTree.restype = C.c_int
    x.XFree.argtypes = [C.c_void_p]
    x.XFree.restype = C.c_int
    x.XSetErrorHandler.argtypes = [_X11_ERROR_HANDLER_TYPE]
    x.XSetErrorHandler.restype = C.c_void_p

    x.XSetErrorHandler(_X11_IGNORE_ERROR)
    raw = x.XOpenDisplay(None)
    if not raw:
        return []
    d = C.c_void_p(raw)
    kids = C.POINTER(C.c_ulong)()
    results: list[tuple[int, str]] = []
    try:
        pid_atom = x.XInternAtom(d, b"_NET_WM_PID", 0)
        class_atom = x.XInternAtom(d, b"WM_CLASS", 0)
        net_name_atom = x.XInternAtom(d, b"_NET_WM_NAME", 0)
        wm_name_atom = x.XInternAtom(d, b"WM_NAME", 0)

        def prop(win: int, atom: int) -> int | bytes | None:
            kind, fmt = C.c_ulong(), C.c_int()
            count, left, data = C.c_ulong(), C.c_ulong(), C.c_void_p()
            status = x.XGetWindowProperty(
                d,
                C.c_ulong(win),
                C.c_ulong(atom),
                C.c_long(0),
                C.c_long(1024),
                0,
                C.c_ulong(0),
                C.byref(kind),
                C.byref(fmt),
                C.byref(count),
                C.byref(left),
                C.byref(data),
            )
            if status != 0 or not data.value:
                return None
            try:
                if not count.value:
                    return None
                if fmt.value == 32:
                    return int(C.cast(data, C.POINTER(C.c_ulong))[0])
                if fmt.value == 8:
                    return C.string_at(data.value, count.value)
                return None
            finally:
                x.XFree(data)

        root, parent = C.c_ulong(), C.c_ulong()
        n = C.c_uint()
        ok = x.XQueryTree(
            d,
            C.c_ulong(x.XDefaultRootWindow(d)),
            C.byref(root),
            C.byref(parent),
            C.byref(kids),
            C.byref(n),
        )
        if not ok or not kids:
            return []

        want = app_id.encode("utf-8")
        for i in range(n.value):
            win = int(kids[i])
            names = prop(win, class_atom)
            if not isinstance(names, bytes) or want not in names.split(b"\0"):
                continue
            pid = prop(win, pid_atom)
            if not isinstance(pid, int) or pid <= 0:
                continue
            raw_title = prop(win, net_name_atom)
            if not isinstance(raw_title, bytes):
                raw_title = prop(win, wm_name_atom)
            title = raw_title.decode("utf-8", errors="ignore") if isinstance(raw_title, bytes) else ""
            results.append((pid, title))
    finally:
        if kids:
            x.XFree(kids)
        x.XCloseDisplay(d)
    return results


def read_comm(pid: int | None) -> str:
    if not isinstance(pid, int) or pid <= 0:
        return ""
    try:
        with open(f"/proc/{pid}/comm", "r", encoding="utf-8", errors="ignore") as f:
            return f.read().strip()
    except OSError:
        return ""


def read_cmdline(pid: int | None) -> bytes | None:
    if not isinstance(pid, int) or pid <= 0:
        return None
    try:
        with open(f"/proc/{pid}/cmdline", "rb") as f:
            return f.read()
    except OSError:
        return None


def read_environ(pid: int | None) -> dict[str, str]:
    if not isinstance(pid, int) or pid <= 0:
        return {}
    try:
        with open(f"/proc/{pid}/environ", "rb") as f:
            raw = f.read()
    except OSError:
        return {}
    env: dict[str, str] = {}
    for entry in raw.split(b"\0"):
        if not entry or b"=" not in entry:
            continue
        k, v = entry.split(b"=", 1)
        env[k.decode("utf-8", errors="ignore")] = v.decode("utf-8", errors="ignore")
    return env


def resolve_window_pid(
    window: dict[str, Any],
    win_to_pid: dict[int, int],
    comm_fn: Callable[[int | None], str] = read_comm,
    x11_fn: Callable[[str], list[tuple[int, str]]] = x11_windows_of_class,
) -> int | None:
    win_pid = window.get("pid")
    if isinstance(win_pid, int) and win_pid > 0:
        comm = comm_fn(win_pid)
        if not comm.startswith("xwayland-satel"):
            return win_pid

    app_id = window.get("app_id")
    if not isinstance(app_id, str) or not app_id:
        return None

    candidates = x11_fn(app_id)
    if not candidates:
        return None

    claimed = set(win_to_pid.values())
    unclaimed = [c for c in candidates if c[0] not in claimed]
    if unclaimed:
        candidates = unclaimed

    title = str(window.get("title") or "")
    if title:
        by_title = [c for c in candidates if c[1] == title]
        if by_title:
            candidates = by_title

    return max(pid for pid, _ in candidates)


def classify_merciful(cmdline: bytes, environ: dict[str, str]) -> tuple[bool, bool]:
    """Return (move_to_focused, set_fullscreen) for The Merciful Thing."""
    args = [part.decode("utf-8", errors="ignore") for part in cmdline.split(b"\0")][1:]
    has_prefix = lambda needle: any(arg.startswith(needle) for arg in args)
    is_capture = (
        has_prefix("shot:")
        or has_prefix("profile:")
        or has_prefix("--write-movie")
        or bool(environ.get("WSRUN_WORKSPACE"))
    )
    move_to_focused = not is_capture
    set_fullscreen = not has_prefix("shot:")
    return move_to_focused, set_fullscreen


def classify_det33(title: str, cmdline: bytes, environ: dict[str, str]) -> tuple[bool, bool]:
    """Return (move_to_focused, set_fullscreen) for DET-33."""
    if title.startswith("MovieWriter:"):
        return False, False
    if environ.get("WSRUN_WORKSPACE") or environ.get("DET33_ATTACH_CAPTURE") or environ.get("DET33_SHOT"):
        return False, False

    args = [part.decode("utf-8", errors="ignore") for part in cmdline.split(b"\0")][1:]
    exact_flags = {"--write-movie", "--disable-vsync", "--quit-after", "--render-only", "--all-locales"}
    for i, arg in enumerate(args):
        if arg in exact_flags:
            return False, False
        if arg.startswith(("--shots", "--write-movie=", "--quit-after=")):
            return False, False
        if arg.lower() == "--audio-driver=dummy":
            return False, False
        if arg == "--audio-driver" and i + 1 < len(args) and args[i + 1].lower() == "dummy":
            return False, False
        if "Scenes/Tools/" in arg:
            return False, False

    # DET-33 already sets window/size/mode=3 in project.godot; Niri's
    # FullscreenWindow action toggles, so never call it here.
    return True, False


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
    win_to_pid: dict[int, int],
    misses: dict[int, int],
    request_fn: Callable[[Any], dict[str, Any]],
    cmdline_fn: Callable[[int | None], bytes | None] = read_cmdline,
    environ_fn: Callable[[int | None], dict[str, str]] = read_environ,
    comm_fn: Callable[[int | None], str] = read_comm,
    x11_fn: Callable[[str], list[tuple[int, str]]] = x11_windows_of_class,
    sleep_fn: Callable[[float], None] = time.sleep,
) -> None:
    win_id = window.get("id")
    if not isinstance(win_id, int) or win_id in seen:
        return

    app_id = window.get("app_id")
    if not app_id:
        return

    if app_id not in WATCHED_APPS:
        seen.add(win_id)
        return

    title = str(window.get("title") or "")
    if app_id == "DET-33" and title.startswith("MovieWriter:"):
        seen.add(win_id)
        misses.pop(win_id, None)
        return

    real_pid = resolve_window_pid(window, win_to_pid, comm_fn=comm_fn, x11_fn=x11_fn)
    if real_pid is None:
        sleep_fn(0.05)
        real_pid = resolve_window_pid(window, win_to_pid, comm_fn=comm_fn, x11_fn=x11_fn)
    if real_pid is None:
        count = misses.get(win_id, 0) + 1
        misses[win_id] = count
        if count >= MAX_RESOLVE_MISSES:
            seen.add(win_id)
            misses.pop(win_id, None)
        return

    seen.add(win_id)
    misses.pop(win_id, None)
    win_to_pid[win_id] = real_pid

    cmdline = cmdline_fn(real_pid)
    if cmdline is None:
        return
    environ = environ_fn(real_pid)

    if app_id == "DET-33":
        move_to_focused, set_fullscreen = classify_det33(title, cmdline, environ)
    else:
        move_to_focused, set_fullscreen = classify_merciful(cmdline, environ)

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
    win_to_pid: dict[int, int] = {}
    misses: dict[int, int] = {}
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
                        if not isinstance(win, dict):
                            continue
                        win_id = win.get("id")
                        if not isinstance(win_id, int):
                            continue
                        seen.add(win_id)
                        if win.get("app_id") in WATCHED_APPS:
                            real_pid = resolve_window_pid(win, win_to_pid)
                            if real_pid is not None:
                                win_to_pid[win_id] = real_pid
                elif "WindowOpenedOrChanged" in event:
                    win = event["WindowOpenedOrChanged"].get("window")
                    if isinstance(win, dict):
                        try:
                            handle_window(win, seen, win_to_pid, misses, req)
                        except (OSError, ValueError) as exc:
                            print(f"merciful-watcher: {exc}", file=sys.stderr)
                elif "WindowClosed" in event:
                    win_id = event["WindowClosed"].get("id")
                    if isinstance(win_id, int):
                        seen.discard(win_id)
                        win_to_pid.pop(win_id, None)
                        misses.pop(win_id, None)
    return 0


if __name__ == "__main__":
    raise SystemExit(run())
