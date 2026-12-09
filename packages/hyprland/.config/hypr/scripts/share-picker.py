#!/usr/bin/env python3
"""Screen share picker with monitor thumbnails, run by share-picker.sh.

Shows a grim snapshot of each monitor in desk order (left to right by
position); one click shares that monitor. "Window, workspace or region"
hands over to the stock hyprland-share-picker. Prints xdph's selection
line on stdout and exits 0; prints nothing on cancel. Any other exit
makes share-picker.sh fall back to the stock picker.
"""

import json
import os
import subprocess
import sys

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Gdk", "4.0")
from gi.repository import Gdk, Gio, GLib, Gtk  # noqa: E402

THUMB_W = 440

CSS = b"""
window { background: #1b1d22; }
.title { font-size: 17px; font-weight: bold; color: #e5e9f0; }
.hint { color: #8a919e; }
.card {
  padding: 8px; border-radius: 10px; border: 2px solid #3b4252;
  background: #242830;
}
.card:hover, .card:focus { border-color: #2ff3d0; background: #2b303a; }
.card picture { border-radius: 6px; }
.name { color: #e5e9f0; font-weight: bold; }
.meta { color: #8a919e; }
.focused { color: #2ff3d0; }
button.flat { color: #c0c6d0; }
"""


def monitors():
    out = subprocess.run(["hyprctl", "monitors", "-j"], capture_output=True,
                         check=True, text=True).stdout
    mons = [m for m in json.loads(out) if not m.get("disabled")]
    return sorted(mons, key=lambda m: (m["x"], m["y"]))


def snapshots(mons):
    """Grab every monitor at once, before our window maps over one."""
    procs = {
        m["name"]: subprocess.Popen(
            ["grim", "-s", str(THUMB_W * 1.5 / m["width"]), "-o", m["name"], "-"],
            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        for m in mons
    }
    shots = {}
    for name, p in procs.items():
        data, _ = p.communicate(timeout=5)
        if p.returncode == 0 and data:
            shots[name] = Gdk.Texture.new_from_bytes(GLib.Bytes.new(data))
    return shots


def position_word(i, n):
    if n == 1:
        return "Screen"
    if n == 2:
        return ("Left", "Right")[i]
    return f"Screen {i + 1}"


class Picker(Gtk.Application):
    def __init__(self, mons, shots):
        super().__init__(application_id="dev.nate.share-picker",
                         flags=Gio.ApplicationFlags.NON_UNIQUE)
        self.mons, self.shots = mons, shots
        self.result = None  # selection line, "stock", or None for cancel

    def finish(self, result):
        self.result = result
        self.quit()

    def do_activate(self):
        provider = Gtk.CssProvider()
        provider.load_from_data(CSS)
        Gtk.StyleContext.add_provider_for_display(
            Gdk.Display.get_default(), provider,
            Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)

        win = Gtk.ApplicationWindow(application=self, title="Share a screen")
        win.set_resizable(False)

        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)
        for side in ("top", "bottom", "start", "end"):
            getattr(box, f"set_margin_{side}")(20)

        title = Gtk.Label(label="Share a screen")
        title.add_css_class("title")
        hint = Gtk.Label(label="Click a screen to share it.  Esc cancels.")
        hint.add_css_class("hint")
        box.append(title)
        box.append(hint)

        row = Gtk.Box(spacing=14, halign=Gtk.Align.CENTER)
        first = None
        for i, m in enumerate(self.mons):
            card = self.card(m, i)
            first = first or card
            row.append(card)
        box.append(row)

        more = Gtk.Button(label="Window, workspace or region…")
        more.add_css_class("flat")
        more.set_halign(Gtk.Align.CENTER)
        more.connect("clicked", lambda *_: self.finish("stock"))
        box.append(more)

        keys = Gtk.EventControllerKey()
        keys.connect("key-pressed", self.on_key)
        win.add_controller(keys)

        win.set_child(box)
        win.present()
        if first:
            first.grab_focus()

    def card(self, m, i):
        selection = f"[SELECTION]/screen:{m['name']}"
        btn = Gtk.Button()
        btn.add_css_class("card")
        btn.connect("clicked", lambda *_: self.finish(selection))

        inner = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        h = round(THUMB_W * m["height"] / m["width"])
        tex = self.shots.get(m["name"])
        if tex:
            pic = Gtk.Picture.new_for_paintable(tex)
            pic.set_content_fit(Gtk.ContentFit.CONTAIN)
        else:
            pic = Gtk.Label(label="(no preview)")
        pic.set_size_request(THUMB_W, h)
        inner.append(pic)

        n = len(self.mons)
        name = Gtk.Label(label=f"{i + 1}  ·  {position_word(i, n)}  ·  {m['name']}")
        name.add_css_class("name")
        meta_text = f"{m['width']}×{m['height']}  {m.get('model', '')}".strip()
        meta = Gtk.Label(label=meta_text)
        meta.add_css_class("meta")
        inner.append(name)
        inner.append(meta)
        if m.get("focused"):
            f = Gtk.Label(label="active screen")
            f.add_css_class("focused")
            inner.append(f)
        btn.set_child(inner)
        return btn

    def on_key(self, _ctl, keyval, _code, _state):
        if keyval == Gdk.KEY_Escape:
            self.finish(None)
            return True
        name = Gdk.keyval_name(keyval) or ""
        if name.isdigit() and 1 <= int(name) <= len(self.mons):
            self.finish(f"[SELECTION]/screen:{self.mons[int(name) - 1]['name']}")
            return True
        return False


def main():
    mons = monitors()
    app = Picker(mons, snapshots(mons))
    app.run([sys.argv[0]])
    if app.result == "stock":
        sys.stdout.flush()
        os.execvp("hyprland-share-picker", ["hyprland-share-picker", *sys.argv[1:]])
    if app.result:
        print(app.result, flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
