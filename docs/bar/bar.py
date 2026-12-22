"""Gantry, read from its real config and crate sources: 38 px frosted pills,
scrolling-tape workspaces with AppShape icons and overlay pips, Option A Cairo
micro-instruments, native quiet-drawer promotion, and overflow ellipsization.

`build.py` draws the README's hero and widget strips with it, and `herokit`
draws every app hero's bar with it, so there is one bar in every picture and
it is the one on the desk.

- `packages/gantry/.config/gantry/gantry.toml`: theme, height, margins,
  spacing, font size, workspace style, lamp style.
- `gantry/crates/gantry-core/src/{theme.rs,config.rs,discover.rs}`: Nord
  palette tokens, default pill groups/order, and quiet-lamp specs.
- `widgets.py`: what each module prints (and its micro-instrument metrics) in
  each state.
"""

import math
import os
import re
import sys
import tomllib
from dataclasses import dataclass
from pathlib import Path

from svgkit import CUT, FG, REG, Svg, at, fit, visible_points
from widgets import WIDGETS, State, Widget

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
APPS = Path(os.environ.get("BAR_APPS", ROOT.parent))
GANTRY_TOML = ROOT / "packages/gantry/.config/gantry/gantry.toml"
GANTRY_CORE = APPS / "gantry/crates/gantry-core/src"

DEFAULT_PALETTE = {
    "pill_bg": "rgba(40, 42, 46, 0.88)",
    "pill_border": "rgba(76, 86, 106, 0.58)",
    "hover_bg": "rgba(129, 161, 193, 0.18)",
    "panel_bg": "rgba(30, 32, 36, 0.96)",
    "well_bg": "#15171a",
    "fg": "#c5c8c6",
    "bright": "#eceeed",
    "dim": "#616e88",
    "frost": "#88c0d0",
    "blue": "#81a1c1",
    "green": "#a3be8c",
    "yellow": "#ebcb8b",
    "orange": "#d08770",
    "red": "#bf616a",
    "purple": "#b48ead",
}

DEFAULT_LAYOUT = {
    "left": ["launcher", "workspaces", "window"],
    "center": [],
    "right": ["tannoy", "group:lamps", "group:audio", "group:desk", "timetable", "tray"],
    "groups": {
        "lamps": ["roundhouse", "switchyard", "waybill", "broker", "tablet", "logbook", "tender"],
        "audio": ["points", "coupler"],
        "desk": ["telegraph", "lineside", "layover", "daypress", "concourse", "power"],
    },
}

DEFAULT_QUIET = {
    "custom/layover": ("group/desk-drawer", {"armed", "dark"}),
    "custom/daypress": ("group/desk-drawer", {"armed"}),
    "custom/concourse": ("group/desk-drawer", {"recording", "off"}),
    "custom/power-menu": ("group/desk-drawer", set()),
}

ID_TO_MOD = {
    "launcher": "custom/launcher",
    "workspaces": "hyprland/workspaces",
    "window": "hyprland/window",
    "tannoy": "custom/tannoy",
    "roundhouse": "custom/roundhouse",
    "switchyard": "custom/switchyard",
    "waybill": "custom/waybill",
    "broker": "custom/broker",
    "tablet": "custom/tablet",
    "logbook": "custom/logbook",
    "tender": "custom/tender",
    "points": "custom/points",
    "coupler": "custom/coupler",
    "telegraph": "custom/telegraph",
    "lineside": "custom/lineside",
    "layover": "custom/layover",
    "daypress": "custom/daypress",
    "concourse": "custom/concourse",
    "power": "custom/power-menu",
    "timetable": "custom/timetable",
}

MOD_TO_ID = {v: k for k, v in ID_TO_MOD.items()}

KEEP_FG_IDS = {"points", "coupler", "broker", "roundhouse", "waybill", "lineside", "telegraph", "tablet"}

WINDOW_REWRITES = (
    (r"(.*) - Google Chrome", "\uf268  \\1"),
    (r"(.*) - Discord", "\U000f0392  \\1"),
    (r"(.*?)( - Digital Turbine)? - Slack", "\uf198  \\1"),
    (r"nate@FROSTYARCH:(.*)", "\uf120  \\1"),
    (r"~/(.*)", "\ue62b  ~/\\1"),
    (r"T3 Code.*", "\uee0d  T3 Code"),
    (r"vit", "\uf0cb  tasks"),
    (r"Waybill", "\uf0cb  tasks"),
)

# ------------------------------------------------------------------ inputs


def load_toml(path: Path) -> dict:
    if not path.is_file():
        return {}
    return tomllib.loads(path.read_text(encoding="utf-8"))


def parse_palette(theme_name: str) -> dict[str, str]:
    pal = dict(DEFAULT_PALETTE)
    src_path = GANTRY_CORE / "theme.rs"
    if not src_path.is_file():
        return pal
    src = src_path.read_text(encoding="utf-8")
    variant = {
        "nord": "Nord",
        "gruvbox": "Gruvbox",
        "catppuccin": "Catppuccin",
        "paper": "Paper",
    }.get(theme_name.lower(), "Nord")
    m = re.search(rf"PaletteId::{variant}\s*=>\s*Self\s*\{{(.*?)\n\s*\}}", src, re.S)
    if not m:
        return pal
    for k, v in re.findall(r'(\w+):\s*"([^"]+)"', m.group(1)):
        if k in pal:
            pal[k] = v
    return pal


def parse_default_layout() -> dict:
    layout = {
        "left": list(DEFAULT_LAYOUT["left"]),
        "center": list(DEFAULT_LAYOUT["center"]),
        "right": list(DEFAULT_LAYOUT["right"]),
        "groups": {k: list(v) for k, v in DEFAULT_LAYOUT["groups"].items()},
    }
    src_path = GANTRY_CORE / "config.rs"
    if not src_path.is_file():
        return layout
    src = src_path.read_text(encoding="utf-8")
    m = re.search(r"impl Default for LayoutConfig\s*\{(.*?)\n\s*\}\n\}", src, re.S)
    if not m:
        return layout
    block = m.group(1)
    groups = {}
    for gname, body in re.findall(r'groups\.insert\(\s*"(\w+)"\.into\(\),\s*(?:vec!\[(.*?)\])', block, re.S):
        groups[gname] = re.findall(r'"([^"]+)"', body)
    if groups:
        layout["groups"] = groups
    for side in ("left", "center", "right"):
        sm = re.search(rf"{side}:\s*vec!\[(.*?)\]", block, re.S)
        if sm:
            layout[side] = re.findall(r'"([^"]+)"', sm.group(1))
    return layout


def parse_quiet_specs() -> dict[str, tuple[str, set[str]]]:
    specs = {k: (v[0], set(v[1])) for k, v in DEFAULT_QUIET.items()}
    cat_path = APPS / "bar-anchor/src/catalog.rs"
    if cat_path.is_file():
        src_path, pat = cat_path, r"AppSpec\s*\{(.*?)\n\s*\},"
    else:
        src_path, pat = GANTRY_CORE / "discover.rs", r"LamproomSpec\s*\{(.*?)\n\s*\},"
    if not src_path.is_file():
        return specs
    src = src_path.read_text(encoding="utf-8")
    for block in re.findall(pat, src, re.S):
        idm = re.search(r'id:\s*"([^"]+)"', block)
        qm = re.search(r'quiet_in:\s*Some\("([^"]+)"\)', block)
        cm = re.search(r"quiet_classes:\s*&\[(.*?)\]", block, re.S)
        if idm and qm and cm:
            mod = ID_TO_MOD.get(idm.group(1))
            if mod:
                drawer = "group/desk-drawer" if qm.group(1) == "desk" else f"group/{qm.group(1)}"
                specs[mod] = (drawer, set(re.findall(r'"([^"]+)"', cm.group(1))))
    return specs


def parse_color_rgba(s: str) -> tuple[str, float]:
    s = s.strip()
    m = re.fullmatch(r"rgba\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*,\s*([0-9.]+)\s*\)", s)
    if m:
        r, g, b, a = int(m[1]), int(m[2]), int(m[3]), float(m[4])
        return f"#{r:02x}{g:02x}{b:02x}", a
    return s, 1.0


def fill_attr(s: str, mul: float = 1.0) -> str:
    hex_c, a = parse_color_rgba(s)
    eff = max(0.0, min(1.0, a * mul))
    if eff >= 0.999:
        return f'fill="{hex_c}"'
    return f'fill="{hex_c}" fill-opacity="{eff:.3g}"'


def stroke_attr(s: str, mul: float = 1.0) -> str:
    hex_c, a = parse_color_rgba(s)
    eff = max(0.0, min(1.0, a * mul))
    if eff >= 0.999:
        return f'stroke="{hex_c}"'
    return f'stroke="{hex_c}" stroke-opacity="{eff:.3g}"'


_RAW_TOML = load_toml(GANTRY_TOML)
_LAYOUT_DEF = parse_default_layout()
_RAW_LAYOUT = _RAW_TOML.get("layout", {})
LAYOUT = {
    "left": _RAW_LAYOUT.get("left", _LAYOUT_DEF["left"]),
    "center": _RAW_LAYOUT.get("center", _LAYOUT_DEF["center"]),
    "right": _RAW_LAYOUT.get("right", _LAYOUT_DEF["right"]),
    "groups": {**_LAYOUT_DEF["groups"], **_RAW_LAYOUT.get("groups", {})},
}
THEME_NAME = _RAW_TOML.get("theme", "nord")
PAL = parse_palette(THEME_NAME)
QUIET_SPECS = parse_quiet_specs()

# The desktop the bar sits on: 1920x1080 so Gantry renders at real 15 px text.
W, H = 1920, 1080
FS = float(_RAW_TOML.get("font_size", 15))
ICON_FS = max(16.0, FS + 3.0)
WS_NUM_FS = 13.0
BAR_H = int(_RAW_TOML.get("height", 38))
MARGINS = _RAW_TOML.get("margins", [0, 6, 6, 6])
BAR_X = float(MARGINS[3])
BAR_W = W - BAR_X - float(MARGINS[1])
BAR_Y = H - float(MARGINS[2]) - BAR_H
BAR_CY = BAR_Y + BAR_H / 2
BASE_Y = BAR_CY + FS * 0.36
SPACING = float(_RAW_TOML.get("spacing", 6))

PILL_PAD_X = 6.0
PILL_BORDER = 1.0
PILL_CHROME = 2 * (PILL_PAD_X + PILL_BORDER)  # 14 px
PILL_GAP = 2.0  # make_pill(cfg, 2)
PILL_RX = {"pills": 10, "rail": 0, "island": 18}.get(_RAW_TOML.get("form", "pills"), 10)
MOD_PAD_X = 7.0
HANDLE_PAD_X = 5.0
ROW_GAP = 4.0
WINDOW_PAD_X = 8.0
TRAY_GAP = 6.0
ART = max(20, min(30, BAR_H - 10))  # 28 px at height=38
CANVAS_H = max(24, min(32, BAR_H - 8))  # 30 px at height=38
WS_H = max(24, min(34, BAR_H - 6))  # 32 px at height=38
COVER = "image#tannoy-art"
PULSE = 1.4

PILL = PAL["pill_bg"]
PILL_LINE = PAL["pill_border"]
HOVER = PAL["hover_bg"]
BRIGHT = PAL["bright"]
BAR_SOLID = "#282a2e"


class _CompatCss:
    """Minimal compatibility shim for `build.py` strip rendering."""

    defines = {"bar": BAR_SOLID}

    @staticmethod
    def pad(selector: str) -> tuple[float, float]:
        if selector == "#custom-desk-handle":
            return (HANDLE_PAD_X, HANDLE_PAD_X)
        if selector == "#window":
            return (WINDOW_PAD_X, WINDOW_PAD_X)
        return (MOD_PAD_X, MOD_PAD_X)


CSS = _CompatCss()


def _expand_config_names(entry: str) -> tuple[str, list[str]]:
    if entry.startswith("group:"):
        gname = entry.split(":", 1)[1]
        members = []
        for m in LAYOUT["groups"].get(gname, []):
            if m == "tray":
                members += ["custom/steam", "tray"]
            elif m in ID_TO_MOD:
                members.append(ID_TO_MOD[m])
        return f"group/pill-{gname}", members
    if entry == "tray":
        return "group/pill-tray", ["custom/steam", "tray"]
    mod = ID_TO_MOD.get(entry, entry)
    return mod, [mod]


CONFIG: dict = {
    "position": _RAW_TOML.get("position", "bottom"),
    "height": BAR_H,
    "margins": MARGINS,
    "spacing": SPACING,
    "font_size": FS,
    "theme": THEME_NAME,
    "form": _RAW_TOML.get("form", "pills"),
    "workspaces": _RAW_TOML.get("workspaces", {"style": "tape"}),
    "lamps": _RAW_TOML.get("lamps", {"style": "instruments"}),
    "modules-left": [],
    "modules-right": [],
}

# Build top-level pill entries in Gantry's real order.
@dataclass
class Entry:
    name: str
    mods: list[str]
    is_group: bool = False
    has_quiet_drawer: bool = False


LEFT: list[Entry] = []
RIGHT: list[Entry] = []
DRAWERS: dict[str, list[str]] = {}
TWINS: dict[str, str] = {}

for _side_name, _dest, _cfg_key in (
    ("left", LEFT, "modules-left"),
    ("center", LEFT, "modules-left"),
    ("right", RIGHT, "modules-right"),
):
    for _raw in LAYOUT[_side_name]:
        _ename, _mods = _expand_config_names(_raw)
        if not _mods:
            continue
        _is_group = _raw.startswith("group:") or _raw == "tray"
        _has_qd = _raw == "group:desk" and any(m in QUIET_SPECS for m in _mods)
        if _has_qd:
            DRAWERS["group/desk-drawer"] = [m for m in _mods if m in QUIET_SPECS]
            _mods = [m for m in _mods if m not in QUIET_SPECS] + ["custom/desk-handle"] + [
                m for m in _mods if m in QUIET_SPECS
            ]
        _dest.append(Entry(_ename, _mods, is_group=_is_group, has_quiet_drawer=_has_qd))
        CONFIG[_cfg_key].append(_ename)
        if _ename.startswith("group/"):
            CONFIG[_ename] = {"modules": list(_mods)}
            if _has_qd:
                CONFIG["group/desk-drawer"] = {"modules": ["custom/desk-handle"] + DRAWERS["group/desk-drawer"]}
        for _m in _mods:
            if _m not in CONFIG:
                CONFIG[_m] = {}

# Include logical `image#tannoy-art` in ALL so story.py / tannoy hero can target it.
ALL_NAMES: list[str] = []
for _e in LEFT + RIGHT:
    for _m in _e.mods:
        ALL_NAMES.append(_m)
        if _m == "custom/tannoy":
            ALL_NAMES.append(COVER)

# ------------------------------------------------------------------ tones & rules


def rewrite_title(title: str) -> str:
    for pat, rep in WINDOW_REWRITES:
        m = re.fullmatch(pat, title)
        if m:
            title = m.expand(rep)
    return title


def window_shape(cls: str) -> str:
    low = cls.lower()
    if any(k in low for k in ("chrome", "firefox", "chromium")):
        return "browser"
    if any(k in low for k in ("t3code", "claude")):
        return "agent"
    if any(k in low for k in ("slack", "discord", "zoom")):
        return "comms"
    if any(k in low for k in ("godot", "blender", "steam")):
        return "game"
    if any(k in low for k in ("neovide", "nvim", "code")):
        return "code"
    if any(k in low for k in ("kitty", "foot", "term")):
        return "term"
    return "other"


def state_classes(st: State) -> set[str]:
    return set((st.cls or "").split())


def tone_for(lamp_id: str, st: State) -> str:
    """Exact parity with gantry-core/src/protocol.rs `tone_for`."""
    cls = state_classes(st)
    if lamp_id == "tannoy":
        if "playing" in cls:
            return "yellow"
        if "paused" in cls or "stopped" in cls:
            return "dim"
    elif lamp_id == "timetable":
        if "now" in cls:
            return "red"
        if "soon" in cls:
            return "yellow"
        if "next" in cls:
            return "frost"
        if "away" in cls:
            return "green"
    elif lamp_id == "concourse":
        if "recording" in cls:
            return "dim"
    if cls & {
        "act", "failed", "alarm", "error", "broken", "dropped", "red",
        "critical", "recording", "dictating", "api-critical", "credits-out",
        "now", "open",
    }:
        return "red"
    if cls & {"stale", "api-active"}:
        return "orange"
    if cls & {
        "heads-up", "building", "queued", "needs-you", "asking", "ending",
        "degraded", "connecting", "signin", "amber", "dnd", "warn", "pinned",
        "low", "cooldown", "credits-wait", "transcribing", "processing",
        "soon", "hidden", "paused", "night", "missed",
    }:
        return "yellow"
    if cls & {"ok", "calm", "credits-ready", "focus", "own"}:
        return "green"
    if cls & {"running", "held", "frost", "mic", "saver", "playing", "next", "in", "picking"}:
        return "frost"
    if "locked" in cls:
        return "blue"
    if "free" in cls:
        return "purple"
    return "dim"


def tone_hex(tone: str) -> str:
    return PAL.get(tone, PAL["dim"])


def is_quiet_state(mod_name: str, st: State) -> bool:
    """Exact parity with gantry-core/src/protocol.rs `is_quiet`."""
    spec = QUIET_SPECS.get(mod_name)
    if not spec:
        return False
    _, quiet_classes = spec
    if not quiet_classes:
        return True
    cls = state_classes(st)
    has_alnum = any(c.isalnum() for c in st.frames[0])
    return bool(cls & quiet_classes) and not has_alnum


def is_logbook_active(st: State) -> bool:
    return bool(state_classes(st) & {"recording", "dictating", "mic", "running"})


def count_badge(st: State) -> str | None:
    plain = st.frames[0].strip()
    if not plain:
        return None
    tok = plain.split()[-1]
    return tok if tok.isdigit() else None


def compact_points_text(st: State) -> str:
    cls = state_classes(st)
    glyph = "\U000f075f" if (cls & {"muted", "warn"}) else "\uf028"
    compact = " ".join(t for t in st.frames[0].split() if any(c.isalnum() for c in t))
    return f"{glyph} {compact}" if compact else glyph


def instrument_width(lamp_id: str, st: State) -> float:
    cls = state_classes(st)
    if lamp_id == "roundhouse":
        return 30.0
    if lamp_id == "switchyard":
        return 38.0 if ("building" in cls or st.steps) else 20.0
    if lamp_id == "broker":
        return 24.0
    if lamp_id == "logbook":
        return 28.0 if is_logbook_active(st) else 0.0
    if lamp_id == "tender":
        return 30.0
    if lamp_id == "points":
        return 34.0
    if lamp_id == "coupler":
        return 38.0 if st.lights_on else 28.0
    if lamp_id == "tannoy":
        return 20.0 if "playing" in cls else 0.0
    return 0.0


def display_spec(lamp_id: str, st: State, text_override: str | None = None) -> tuple[str, str, float, bool]:
    """Returns `(text, tail, font_size, is_icon_only)` matching Gantry's `lamp_view.rs`."""
    raw = text_override if text_override is not None else st.frames[0]
    if lamp_id in ("roundhouse", "broker", "tender", "switchyard"):
        badge = count_badge(st)
        return (badge or "", "", FS, False)
    if lamp_id == "logbook":
        if is_logbook_active(st):
            return ("", "", FS, False)
        return ("\uf130", "", ICON_FS, True)
    if lamp_id == "points":
        txt = compact_points_text(st)
        return (txt, "", FS, False)
    if lamp_id == "coupler":
        pct = f"{round(st.bat * 100)}%" if st.bat is not None else ""
        return (pct, "", FS, False)
    if lamp_id == "power":
        return (raw, "", ICON_FS, True)
    if lamp_id == "launcher":
        return (raw, "", ICON_FS, True)
    if lamp_id == "steam":
        return (raw, "", ICON_FS, True)
    if not raw:
        return ("", "", FS, False)
    has_alnum = any(c.isalnum() for c in raw)
    is_icon = not has_alnum and len(raw.strip()) <= 2
    return (raw, st.tail, ICON_FS if is_icon else FS, is_icon)


def label_color(lamp_id: str, st: State) -> str:
    if lamp_id in ("steam",):
        return PAL["fg"]
    if lamp_id in ("launcher", "power"):
        return PAL["dim"]
    tone = tone_for(lamp_id, st)
    txt, _, _, _ = display_spec(lamp_id, st)
    has_alnum = any(c.isalnum() for c in txt)
    if tone == "dim" and has_alnum and lamp_id in KEEP_FG_IDS:
        return PAL["fg"]
    return tone_hex(tone)


def is_pulsing(lamp_id: str, st: State) -> bool:
    cls = state_classes(st)
    if lamp_id == "switchyard":
        return bool(cls & {"building", "queued"})
    if lamp_id == "logbook":
        return bool(cls & {"recording", "dictating"})
    if lamp_id == "broker":
        return st.asking or "asking" in cls
    if lamp_id == "tablet":
        return bool(cls & {"asking", "connecting", "signin"})
    if lamp_id == "timetable":
        return "now" in cls
    return bool(cls & {"alarm", "critical", "api-critical"})


# ------------------------------------------------------------------ workspaces


def ws_slot_layout(items) -> tuple[list[tuple[float, float, str, list[str], bool]], float]:
    """Computes `(x, w, id, classes, active)` relative to the canvas left edge."""
    slots = []
    x = 4.0
    for idx, (wid, wins, active) in enumerate(items):
        num_w = 26.0 if wid.isdigit() and int(wid) >= 10 else 18.0
        n = len(wins)
        if n == 0:
            tape_w = 0.0
        else:
            ratio = 1.0 / n
            cw = max(10.0, min(30.0, ratio * 28.0))
            tape_w = min(n, 4) * cw + (min(n, 4) - 1) * 2.5
        sw = max(num_w + 8.0, min(148.0, num_w + 8.0 + tape_w))
        slots.append((x, sw, wid, wins, active))
        x += sw + (3.0 if idx + 1 < len(items) else 0.0)
    return slots, x + 4.0


def rounded_rect_svg(x: float, y: float, w: float, h: float, r: float, attrs: str) -> str:
    rr = max(0.0, min(r, w / 2, h / 2))
    return f'<rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" rx="{rr:.2f}" {attrs}/>'


def arc_path(cx: float, cy: float, r: float, a0: float, a1: float) -> str:
    """SVG arc path from angle `a0` to `a1` (radians, screen coords)."""
    span = max(0.01, min(2 * math.pi - 0.001, a1 - a0))
    x0, y0 = cx + r * math.cos(a0), cy + r * math.sin(a0)
    x1, y1 = cx + r * math.cos(a0 + span), cy + r * math.sin(a0 + span)
    large = 1 if span > math.pi else 0
    return f"M{x0:.2f},{y0:.2f} A{r:.2f},{r:.2f} 0 {large},1 {x1:.2f},{y1:.2f}"


def draw_app_shape(svg: Svg, shape: str, cx: float, cy: float, r: float, color: str):
    attr = fill_attr(color, 0.95)
    if shape == "browser":
        svg.add(f'<circle cx="{cx:.2f}" cy="{cy:.2f}" r="{r:.2f}" {attr}/>')
    elif shape == "code":
        pts = f"{cx:.2f},{cy - r:.2f} {cx + r:.2f},{cy:.2f} {cx:.2f},{cy + r:.2f} {cx - r:.2f},{cy:.2f}"
        svg.add(f'<polygon points="{pts}" {attr}/>')
    elif shape == "term":
        svg.add(rounded_rect_svg(cx - r * 0.88, cy - r * 0.88, r * 1.76, r * 1.76, 1.0, attr))
    elif shape == "comms":
        pts = f"{cx:.2f},{cy - r:.2f} {cx + r:.2f},{cy + r * 0.85:.2f} {cx - r:.2f},{cy + r * 0.85:.2f}"
        svg.add(f'<polygon points="{pts}" {attr}/>')
    elif shape == "game":
        pts = " ".join(
            f"{cx + math.cos(i * math.pi / 3 - math.pi / 6) * r:.2f},"
            f"{cy + math.sin(i * math.pi / 3 - math.pi / 6) * r:.2f}"
            for i in range(6)
        )
        svg.add(f'<polygon points="{pts}" {attr}/>')
    elif shape == "agent":
        ri = r * 0.42
        pts = " ".join(
            f"{cx + math.cos(i * math.pi / 4 - math.pi / 2) * (r * 1.15 if i % 2 == 0 else ri):.2f},"
            f"{cy + math.sin(i * math.pi / 4 - math.pi / 2) * (r * 1.15 if i % 2 == 0 else ri):.2f}"
            for i in range(8)
        )
        svg.add(f'<polygon points="{pts}" {attr}/>')
    else:
        svg.add(rounded_rect_svg(cx - r * 0.9, cy - r * 0.65, r * 1.8, r * 1.3, 2.0, attr))


def draw_workspaces(svg: Svg, items, y0: float):
    slots, _ = ws_slot_layout(items)
    for sx, sw, wid, wins, active in slots:
        if active:
            svg.add(
                rounded_rect_svg(
                    sx,
                    y0 + 2.0,
                    sw,
                    WS_H - 4.0,
                    7.0,
                    f'{fill_attr(PAL["hover_bg"], 0.92)} {stroke_attr(PAL["frost"], 0.55)} stroke-width="1.2"',
                )
            )
        num_color = PAL["bright"] if active else PAL["dim"]
        num_op = ' fill-opacity="1"' if active else ' fill-opacity="0.85"'
        svg.text(sx + 5.0, y0 + WS_H * 0.5 + WS_NUM_FS * 0.35, wid, WS_NUM_FS, num_color, weight=700, extra=num_op)
        cx = sx + (26.0 if wid.isdigit() and int(wid) >= 10 else 18.0)
        col_h = max(13.0, min(17.0, WS_H * 0.52))
        col_y = y0 + (WS_H - col_h) * 0.5
        n = len(wins)
        if n > 0:
            ratio = 1.0 / n
            cw = max(10.0, min(30.0, ratio * 28.0))
            for cls in wins[:4]:
                if active:
                    attrs = f'{fill_attr(PAL["frost"], 0.36)} {stroke_attr(PAL["frost"], 0.95)} stroke-width="1.1"'
                    icon_c = PAL["bright"]
                else:
                    attrs = f'{fill_attr(PAL["fg"], 0.25)} {stroke_attr(PAL["dim"], 0.70)} stroke-width="0.8"'
                    icon_c = PAL["fg"]
                svg.add(rounded_rect_svg(cx, col_y, cw, col_h, 3.0, attrs))
                if cw >= 14.0:
                    draw_app_shape(svg, window_shape(cls), cx + cw * 0.5, y0 + WS_H * 0.5, 3.4, icon_c)
                cx += cw + 2.5


# ------------------------------------------------------------------ instruments


def draw_instrument(
    svg: Svg,
    lamp_id: str,
    st: State,
    x0: float,
    y0: float,
    w: float,
    h: float,
    loop: float,
    start_t: float,
):
    """Draws one Gantry Option A Cairo micro-instrument at `(x0, y0)` sized `w x h`."""
    cy = y0 + h * 0.5
    tone = tone_for(lamp_id, st)
    t_hex = tone_hex(tone)
    cls = state_classes(st)
    beat = loop / max(1, round(loop / PULSE))
    delay = start_t % beat - beat
    pulse_attr = f' class="pulse" style="animation-duration:{beat:.4f}s;animation-delay:{delay:.4f}s"'

    if lamp_id == "roundhouse":
        rings = st.rings or (0.14, 0.30, 0.22)
        cx = x0 + w * 0.5
        calm_colors = ((PAL["fg"], 0.65), (PAL["frost"], 0.85), (PAL["blue"], 0.75))
        for idx, (ratio, (bc, ba)) in enumerate(zip(rings, calm_colors)):
            r = 11.2 - idx * 3.35
            bg_d = arc_path(cx, cy, r, -math.pi * 0.75, math.pi * 0.75)
            svg.add(
                f'<path d="{bg_d}" fill="none" {stroke_attr(PAL["dim"], 0.30)} '
                f'stroke-width="2.2" stroke-linecap="round"/>'
            )
            span = math.pi * 1.5 * max(0.05, min(1.0, ratio))
            if tone == "red" or ratio >= 0.90:
                rc, ra = PAL["red"], 0.95
            elif tone == "orange" or ratio >= 0.80:
                rc, ra = PAL["orange"], 0.95
            elif tone == "yellow" or ratio >= 0.75:
                rc, ra = PAL["yellow"], 0.95
            else:
                rc, ra = bc, ba
            fg_d = arc_path(cx, cy, r, -math.pi * 0.75, -math.pi * 0.75 + span)
            svg.add(
                f'<path d="{fg_d}" fill="none" {stroke_attr(rc, ra)} '
                f'stroke-width="2.2" stroke-linecap="round"/>'
            )
    elif lamp_id == "switchyard":
        active_aspect = st.aspect or ("red" if tone == "red" else "amber" if tone in ("yellow", "orange") else "green")
        building = "building" in cls or bool(st.steps)
        hx = x0 + (3.0 if building else (w - 14.0) * 0.5)
        hy = cy - 12.0
        svg.add(
            rounded_rect_svg(
                hx,
                hy,
                14.0,
                24.0,
                6.0,
                f'{fill_attr(PAL["well_bg"], 0.95)} {stroke_attr(PAL["dim"], 0.65)} stroke-width="1.1"',
            )
        )
        for idx, (name, col) in enumerate((("red", PAL["red"]), ("amber", PAL["yellow"]), ("green", PAL["green"]))):
            ly = hy + 4.8 + idx * 7.2
            lit = active_aspect == name
            rad = 3.0 if lit else 1.9
            alpha = (0.70 if name == "green" and not building else 0.95) if lit else 0.18
            extra = pulse_attr if (lit and (building or name == "red")) else ""
            svg.add(f'<circle cx="{hx + 7.0:.2f}" cy="{ly:.2f}" r="{rad:.1f}" {fill_attr(col, alpha)}{extra}/>')
        if building:
            bars = st.steps or (0.8, 0.55, 0.35)
            for i, v in enumerate(bars[:4]):
                bh = max(3.0, 16.0 * max(0.18, min(1.0, v)))
                svg.add(
                    rounded_rect_svg(
                        x0 + 20.5 + i * 4.4,
                        cy + 8.0 - bh,
                        3.2,
                        bh,
                        1.2,
                        fill_attr(PAL["yellow"], 0.92),
                    )
                )
    elif lamp_id == "broker":
        cx = x0 + w * 0.5
        fill_v = st.grant or 0.0
        svg.add(
            f'<circle cx="{cx:.2f}" cy="{cy:.2f}" r="9.5" fill="none" '
            f'{stroke_attr(PAL["dim"], 0.32)} stroke-width="2.4"/>'
        )
        if fill_v > 0.01:
            d = arc_path(cx, cy, 9.5, -math.pi * 0.5, -math.pi * 0.5 + 2 * math.pi * min(1.0, fill_v))
            svg.add(
                f'<path d="{d}" fill="none" {stroke_attr(PAL["frost"], 0.95)} '
                f'stroke-width="2.4" stroke-linecap="round"/>'
            )
        asking = st.asking or "asking" in cls
        if asking:
            dot_c, dot_a, extra = PAL["yellow"], 0.95, pulse_attr
        elif tone == "dim":
            dot_c, dot_a, extra = PAL["fg"], 0.65, ""
        else:
            dot_c, dot_a, extra = t_hex, 0.92, ""
        svg.add(f'<circle cx="{cx:.2f}" cy="{cy:.2f}" r="3.2" {fill_attr(dot_c, dot_a)}{extra}/>')
    elif lamp_id == "logbook":
        rec = bool(cls & {"recording", "dictating"})
        lvs = st.levels or ((0.42, 0.85, 0.55, 0.90, 0.45) if rec else (0.30, 0.70, 0.50, 0.80, 0.40))
        col = PAL["red"] if rec else PAL["frost"]
        for i in range(5):
            lv = lvs[i % len(lvs)]
            bh = max(4.0, 22.0 * max(0.18, min(1.0, lv)))
            extra = ""
            if rec:
                extra = f' class="pulse" style="animation-duration:{beat:.4f}s;animation-delay:{-(i * 0.23):.4f}s"'
            svg.add(
                rounded_rect_svg(x0 + 1.8 + i * 5.2, cy - bh * 0.5, 3.4, bh, 1.4, fill_attr(col, 0.95) + extra)
            )
    elif lamp_id == "tender":
        tanks = st.tanks or (0.86, 0.35, 0.87, 0.42)
        for i, val in enumerate(tanks[:4]):
            bx = x0 + 2.4 + i * 6.8
            svg.add(rounded_rect_svg(bx, cy - 10.0, 4.8, 20.0, 1.5, fill_attr(PAL["dim"], 0.28)))
            fh = max(3.0, 20.0 * max(0.08, min(1.0, val)))
            if val < 0.08:
                tc, ta = PAL["red"], 0.95
            elif val < 0.25:
                tc, ta = PAL["yellow"], 0.95
            else:
                tc, ta = PAL["fg"], 0.62
            svg.add(rounded_rect_svg(bx, cy + 10.0 - fh, 4.8, fh, 1.5, fill_attr(tc, ta)))
    elif lamp_id == "points":
        vol = 0.5 if st.vol is None else max(0.0, min(1.0, st.vol))
        muted = bool(cls & {"muted", "warn"})
        tx, tw = x0 + 2.0, max(8.0, w - 4.0)
        svg.add(rounded_rect_svg(tx, cy - 2.6, tw, 5.2, 2.6, fill_attr(PAL["dim"], 0.30)))
        fw = max(3.0, tw * vol)
        fcol = PAL["yellow"] if muted else PAL["frost"]
        svg.add(rounded_rect_svg(tx, cy - 2.6, fw, 5.2, 2.6, fill_attr(fcol, 0.92)))
        kr = 3.6
        kx = max(tx + kr, min(x0 + w - 2.0 - kr, tx + fw))
        kcol = PAL["yellow"] if muted else PAL["bright"]
        svg.add(f'<circle cx="{kx:.2f}" cy="{cy:.2f}" r="{kr:.1f}" {fill_attr(kcol, 1.0)}/>')
    elif lamp_id == "coupler":
        bat = 0.8 if st.bat is None else max(0.0, min(1.0, st.bat))
        svg.add(
            rounded_rect_svg(
                x0 + 2.0,
                cy - 6.0,
                21.0,
                12.0,
                2.5,
                f'fill="none" {stroke_attr(PAL["dim"], 0.78)} stroke-width="1.4"',
            )
        )
        svg.add(rounded_rect_svg(x0 + 23.6, cy - 2.75, 2.2, 5.5, 0.8, fill_attr(PAL["dim"], 0.78)))
        if bat < 0.15:
            bc, ba = PAL["red"], 0.95
        elif bat < 0.30:
            bc, ba = PAL["yellow"], 0.95
        else:
            bc, ba = PAL["fg"], 0.72
        bw = max(2.5, 17.0 * max(0.08, bat))
        svg.add(rounded_rect_svg(x0 + 4.0, cy - 4.0, bw, 8.0, 1.4, fill_attr(bc, ba)))
        if st.lights_on:
            svg.add(f'<circle cx="{x0 + 32.5:.2f}" cy="{cy:.2f}" r="3.2" {fill_attr(PAL["yellow"], 0.95)}/>')
    elif lamp_id == "tannoy":
        for i, lv in enumerate((0.46, 0.88, 0.62)):
            bh = max(3.5, lv * 18.0)
            extra = f' class="pulse" style="animation-duration:{beat * 0.85:.4f}s;animation-delay:{-(i * 0.28):.4f}s"'
            svg.add(
                rounded_rect_svg(x0 + 2.0 + i * 5.6, cy + 9.0 - bh, 3.6, bh, 1.3, fill_attr(PAL["yellow"], 0.95) + extra)
            )


def draw_chrome_overlay(svg: Svg, lamp_id: str, st: State, x0: float, y0: float, w: float, h: float):
    if lamp_id == "tannoy" and st.progress is not None:
        playing = "playing" in state_classes(st)
        bw = max(4.0, w - 12.0)
        y = y0 + h - 3.0
        svg.add(rounded_rect_svg(x0 + 6.0, y, bw, 2.2, 1.1, fill_attr(PAL["dim"], 0.35)))
        fill_c = PAL["yellow"] if playing else PAL["dim"]
        fill_a = 0.95 if playing else 0.75
        svg.add(rounded_rect_svg(x0 + 6.0, y, max(2.0, bw * st.progress), 2.2, 1.1, fill_attr(fill_c, fill_a)))
    elif lamp_id == "timetable" and st.strip is not None:
        now, events, nxt = st.strip
        bw = max(8.0, w - 10.0)
        y = y0 + h - 2.0
        svg.add(rounded_rect_svg(x0 + 5.0, y, bw, 1.8, 0.9, fill_attr(PAL["dim"], 0.25)))
        for a, b in events:
            sx = x0 + 5.0 + max(0.0, min(1.0, a)) * bw
            ex = x0 + 5.0 + max(0.0, min(1.0, b)) * bw
            svg.add(rounded_rect_svg(sx, y, max(2.0, ex - sx), 1.8, 0.9, fill_attr(PAL["purple"], 0.85)))
        if nxt is not None:
            sx = x0 + 5.0 + max(0.0, min(1.0, nxt[0])) * bw
            ex = x0 + 5.0 + max(0.0, min(1.0, nxt[1])) * bw
            svg.add(rounded_rect_svg(sx, y, max(2.0, ex - sx), 1.8, 0.9, fill_attr(PAL["yellow"], 0.95)))
        nx = x0 + 5.0 + max(0.0, min(1.0, now)) * bw
        svg.add(f'<circle cx="{nx:.2f}" cy="{y + 0.9:.2f}" r="1.8" {fill_attr(PAL["bright"], 1.0)}/>')


def draw_cover_art(svg: Svg, art: str, x: float, y: float, size: float, uid: str):
    svg.add(f'<clipPath id="{uid}"><rect x="{x:.2f}" y="{y:.2f}" width="{size:.2f}" height="{size:.2f}" rx="5"/></clipPath>')
    svg.add(f'<g clip-path="url(#{uid})"><use href="#{art}" x="{x:.2f}" y="{y:.2f}" width="{size:.2f}" height="{size:.2f}"/></g>')
    svg.add(rounded_rect_svg(x + 0.4, y + 0.4, size - 0.8, size - 0.8, 4.6, f'fill="none" {stroke_attr(PAL["pill_border"], 0.65)} stroke-width="0.8"'))


# ------------------------------------------------------------------ modules


class Mod:
    def __init__(self, name: str, widget: Widget):
        self.name = name
        self.w = widget
        self.lamp_id = MOD_TO_ID.get(name, name.split("/")[-1])
        self.css = name.replace("/", "-")
        self.drawer: str | None = QUIET_SPECS[name][0] if name in QUIET_SPECS else None

    def part_widths(self, state: str, text_override: str | None = None) -> tuple[float, float, float]:
        """Returns `(canvas_w, art_w, label_w)` for one state."""
        st = self.w.states[state]
        if self.w.kind == "custom" and not any(st.frames) and not st.art:
            return (0.0, 0.0, 0.0)
        cw = instrument_width(self.lamp_id, st)
        aw = float(ART) if st.art else 0.0
        if text_override is not None:
            txt, tail, fs, _ = display_spec(self.lamp_id, st, text_override)
            lw = REG.width(txt, fs) + REG.width(tail, FS) if txt else 0.0
        else:
            widest = 0.0
            for f in st.frames:
                txt, tail, fs, _ = display_spec(self.lamp_id, st, f)
                if txt:
                    widest = max(widest, REG.width(txt, fs) + REG.width(tail, FS))
            lw = widest
        return (cw, aw, lw)

    def width_for(self, state: str, text_override: str | None = None) -> float:
        k = self.w.kind
        if k == "workspaces":
            return ws_slot_layout(self.w.items)[1]
        if k == "tray":
            return 12.0 + sum(REG.width(g, ICON_FS) for g, _ in self.w.items) + TRAY_GAP * max(0, len(self.w.items) - 1)
        if k == "image":
            return 0.0
        if k == "window":
            raw = text_override if text_override is not None else (
                self.w.states[state].frames[0] if self.w.states else self.w.items[0]
            )
            title = rewrite_title(raw) if text_override is None else raw
            return 0.0 if not title else 2 * WINDOW_PAD_X + REG.width(title, FS)
        if self.name == "custom/desk-handle":
            return 2 * HANDLE_PAD_X + REG.width(self.w.states[state].frames[0], ICON_FS)
        cw, aw, lw = self.part_widths(state, text_override)
        parts = [p for p in (cw, aw, lw) if p > 0]
        if not parts:
            return 0.0
        return 2 * MOD_PAD_X + sum(parts) + ROW_GAP * (len(parts) - 1)

    def width(self, state_of) -> float:
        if self.name == COVER:
            return 0.0
        if self.drawer and is_quiet_state(self.name, self.w.states[state_of(self.name)]):
            if state_of(self.drawer) != "open":
                return 0.0
        return self.width_for(state_of(self.name))

    def lpad(self, state: str) -> float:
        return HANDLE_PAD_X if self.name == "custom/desk-handle" else MOD_PAD_X

    def text_width(self, state: str) -> float:
        return self.part_widths(state)[2]


ALL: dict[str, Mod] = {}
for _name in ALL_NAMES:
    _w = WIDGETS.get(_name)
    if not _w:
        sys.exit(f"bar.py: module {_name!r} has no entry in docs/bar/widgets.py")
    ALL[_name] = Mod(_name, _w)


def defaults() -> dict[str, str]:
    return {**{m: ALL[m].w.default for m in ALL}, **{g: "closed" for g in DRAWERS}}


# ------------------------------------------------------------------ drawing


_art_uid = 0


def draw_module_states(
    svg: Svg,
    m: Mod,
    x0: float,
    y0: float,
    segs,
    loop: float,
    still: float,
    *,
    win_w: float | None = None,
    with_instruments: bool = True,
    force_glyph: str | None = None,
):
    """Draws each state (and frame) of a module at `(x0, y0)` over its loop."""
    global _art_uid
    w = m.w
    for state, st in w.states.items():
        mine = [(a, b) for a, b, s in segs if s == state]
        if not mine:
            continue
        if not any(st.frames) and not st.art:
            continue
        cw, aw, _ = m.part_widths(state) if with_instruments else (0.0, float(ART) if st.art else 0.0, 0.0)
        color = label_color(m.lamp_id, st)
        pulse = ""
        if is_pulsing(m.lamp_id, st):
            beat = loop / max(1, round(loop / PULSE))
            pulse = f' class="pulse" style="animation-duration:{beat:.4f}s;animation-delay:{mine[0][0] % beat - beat:.4f}s"'
        mw = win_w if win_w is not None else m.width_for(state)
        for i, raw_frame in enumerate(st.frames):
            if len(st.frames) == 1:
                ivs = mine
            else:
                ivs = []
                for a, b in mine:
                    k = 0
                    while a + k * st.every < b:
                        if k % len(st.frames) == i:
                            ivs.append((a + k * st.every, min(b, a + (k + 1) * st.every)))
                        k += 1
            if not ivs:
                continue
            static = len(segs) == 1 and len(st.frames) == 1
            if static:
                svg.add("<g>")
            else:
                name = svg.keyframes("opacity", visible_points(ivs, fade=CUT, loop=loop))
                svg.add(f'<g class="a" style="animation-name:{name}" opacity="{1 if at(ivs, still) else 0}">')
            cx = x0 + m.lpad(state)
            if with_instruments and cw > 0:
                draw_instrument(svg, m.lamp_id, st, cx, y0 + (BAR_H - CANVAS_H) * 0.5, cw, CANVAS_H, loop, ivs[0][0])
                cx += cw + ROW_GAP
            if aw > 0 and st.art:
                _art_uid += 1
                draw_cover_art(svg, st.art, cx, y0 + (BAR_H - ART) * 0.5, ART, f"art-{_art_uid}")
                cx += aw + ROW_GAP
            if force_glyph is not None:
                svg.text(cx, y0 + BAR_H * 0.5 + ICON_FS * 0.36, force_glyph, ICON_FS, PAL["dim"])
            else:
                txt, tail, fs, _ = display_spec(m.lamp_id, st, raw_frame)
                if txt:
                    svg.text(cx, y0 + BAR_H * 0.5 + fs * 0.36, txt, fs, color, extra=pulse)
                    if tail:
                        svg.text(cx + REG.width(txt, fs), y0 + BAR_H * 0.5 + FS * 0.36, tail, FS, PAL["purple"])
            if with_instruments:
                draw_chrome_overlay(svg, m.lamp_id, st, x0, y0, mw, BAR_H)
            svg.add("</g>")


class Timeline:
    """The bar over a loop of `loop` seconds, matching Gantry's layout rules."""

    def __init__(self, changes: dict[str, list[tuple[float, str]]], loop: float, still: float):
        self.changes = {m: list(changes[m]) for m in changes if m in ALL or m in DRAWERS}
        for m in ALL:
            if m == COVER:
                continue
            if m not in self.changes:
                self.changes[m] = [(0.0, ALL[m].w.default)]
        for g in DRAWERS:
            if g not in self.changes:
                self.changes[g] = [(0.0, "closed")]
        self.loop = loop
        self.still = still
        self.times = sorted({0.0} | {t for ch in self.changes.values() for t, _ in ch})
        self._win_fit: dict[float, str] = {}
        self._compute_overflow_fits()

    def state_at(self, m: str, t: float) -> str:
        s = self.changes[m][0][1]
        for when, st in self.changes[m]:
            if when <= t + 1e-9:
                s = st
        return s

    def segments(self, m: str):
        ch = self.changes[m]
        out = []
        for i, (a, s) in enumerate(ch):
            b = ch[i + 1][0] if i + 1 < len(ch) else self.loop
            if b > a:
                out.append((a, b, s))
        return out

    def _entry_order(self, e: Entry, state_of) -> list[str]:
        if not e.has_quiet_drawer:
            return [m for m in e.mods if m != COVER]
        fixed, promoted, quiet = [], [], []
        drawer_open = state_of("group/desk-drawer") == "open"
        for m in e.mods:
            if m == "custom/desk-handle":
                continue
            if m in QUIET_SPECS:
                if is_quiet_state(m, ALL[m].w.states[state_of(m)]):
                    if drawer_open:
                        quiet.append(m)
                else:
                    promoted.append(m)
            else:
                fixed.append(m)
        return fixed + promoted + ["custom/desk-handle"] + quiet

    def _raw_layout(self, t: float, win_override: str | None = None):
        state_of = lambda n: self.state_at(n, t)  # noqa: E731
        mods, pills = {}, {}

        def place(e: Entry, x: float):
            order = self._entry_order(e, state_of)
            ws = []
            for m in order:
                if m == "hyprland/window" and win_override is not None:
                    ws.append(ALL[m].width_for(state_of(m), text_override=win_override))
                else:
                    ws.append(ALL[m].width_for(state_of(m)))
            visible = [(m, w) for m, w in zip(order, ws) if w > 0]
            if not visible:
                pills[e.name] = (x, 0.0)
                for m in e.mods:
                    mods[m] = (x, 0.0)
                return 0.0
            gap = PILL_GAP if e.is_group else 0.0
            ew = PILL_CHROME + sum(w for _, w in visible) + gap * (len(visible) - 1)
            pills[e.name] = (x, ew)
            mx = x + PILL_BORDER + PILL_PAD_X
            placed = set()
            for m, w in visible:
                mods[m] = (mx, w)
                placed.add(m)
                mx += w + gap
            for m in e.mods:
                if m not in placed:
                    mods[m] = (x, 0.0)
            if "custom/tannoy" in placed:
                tx, _ = mods["custom/tannoy"]
                tst = ALL["custom/tannoy"].w.states[state_of("custom/tannoy")]
                if tst.art:
                    cw = instrument_width("tannoy", tst)
                    art_x = tx + MOD_PAD_X + (cw + ROW_GAP if cw > 0 else 0.0)
                    mods[COVER] = (art_x, float(ART))
                else:
                    mods[COVER] = (tx, 0.0)
            return ew

        x = BAR_X
        for e in LEFT:
            ew = place(e, x)
            if ew:
                x += ew + SPACING
        x = BAR_X + BAR_W
        for e in reversed(RIGHT):
            state_of_e = self._entry_order(e, state_of)
            vis_ws = [
                ALL[m].width_for(state_of(m), text_override=win_override if m == "hyprland/window" else None)
                for m in state_of_e
            ]
            vis_ws = [w for w in vis_ws if w > 0]
            if not vis_ws:
                pills[e.name] = (x, 0.0)
                for m in e.mods:
                    mods[m] = (x, 0.0)
                continue
            gap = PILL_GAP if e.is_group else 0.0
            ew = PILL_CHROME + sum(vis_ws) + gap * (len(vis_ws) - 1)
            x -= ew
            place(e, x)
            x -= SPACING
        return mods, pills

    def _compute_overflow_fits(self):
        self._win_fit.clear()
        for t in self.times:
            _, pills = self._raw_layout(t)
            left_end = max((x + w for e in LEFT for x, w in (pills[e.name],) if w), default=BAR_X)
            right_start = min((x for e in RIGHT for x, w in (pills[e.name],) if w), default=BAR_X + BAR_W)
            gap = right_start - left_end
            if gap >= 24.0:
                continue
            win_mod = ALL.get("hyprland/window")
            if not win_mod or pills.get("hyprland/window", (0, 0))[1] == 0:
                continue
            raw_title = (
                win_mod.w.states[self.state_at("hyprland/window", t)].frames[0]
                if win_mod.w.states
                else win_mod.w.items[0]
            )
            full_title = rewrite_title(raw_title)
            full_w = REG.width(full_title, FS)
            allowed = full_w - (24.0 - gap)
            if allowed <= 24.0:
                self._win_fit[t] = ""
            else:
                self._win_fit[t] = fit(full_title, FS, allowed)

    def window_text_at(self, t: float) -> str:
        win_mod = ALL["hyprland/window"]
        raw = (
            win_mod.w.states[self.state_at("hyprland/window", t)].frames[0]
            if win_mod.w.states
            else win_mod.w.items[0]
        )
        t_key = max(k for k in self.times if k <= t + 1e-9)
        return self._win_fit[t_key] if t_key in self._win_fit else rewrite_title(raw)

    def layout(self, t: float):
        t_key = max(k for k in self.times if k <= t + 1e-9)
        return self._raw_layout(t, win_override=self._win_fit.get(t_key))

    def center(self, m: str, t: float) -> float:
        x, w = self.layout(t)[0][m]
        return x + w / 2

    def overlap_check(self):
        for t in self.times:
            _, pills = self.layout(t)
            left_end = max((x + w for e in LEFT for x, w in (pills[e.name],) if w), default=BAR_X)
            right_start = min((x for e in RIGHT for x, w in (pills[e.name],) if w), default=BAR_X + BAR_W)
            if right_start - left_end < 24.0 - 0.5:
                sys.exit(f"build.py: at {t}s the bar's right side runs into its left side ({right_start - left_end:.1f} px)")

    def geometry_rects(self, svg: Svg, boxes: list[tuple[float, float, float]], y: float, h: float, rx: float, fill: str, stroke=None):
        spans: dict[tuple[float, float], list[tuple[float, float]]] = {}
        for i, (t, x, w) in enumerate(boxes):
            end = boxes[i + 1][0] if i + 1 < len(boxes) else self.loop
            if w and end > t:
                spans.setdefault((round(x, 1), round(w, 1)), []).append((t, end))
        line = f" {stroke_attr(stroke)}" if stroke else ""
        fa = fill_attr(fill)
        for (x, w), ivs in spans.items():
            if len(spans) == 1 and ivs == [(0.0, self.loop)]:
                svg.add(f'<rect x="{x + 0.5:.1f}" y="{y + 0.5:.1f}" width="{w - 1:.1f}" height="{h - 1:.1f}" rx="{rx}" {fa}{line}/>')
                continue
            name = svg.keyframes("opacity", visible_points(ivs, fade=CUT, loop=self.loop))
            svg.add(
                f'<rect class="a" style="animation-name:{name}" opacity="{1 if at(ivs, self.still) else 0}" '
                f'x="{x + 0.5:.1f}" y="{y + 0.5:.1f}" width="{w - 1:.1f}" height="{h - 1:.1f}" rx="{rx}" {fa}{line}/>'
            )

    def _draw_window_module(self, svg: Svg, m: Mod, lays):
        # Group spans where rendered (overflow-fitted) text is identical.
        spans: list[tuple[float, float, str]] = []
        for i, (t, _) in enumerate(lays):
            end = lays[i + 1][0] if i + 1 < len(lays) else self.loop
            txt = self.window_text_at(t)
            if end <= t or not txt:
                continue
            if spans and spans[-1][2] == txt and abs(spans[-1][1] - t) < 1e-6:
                spans[-1] = (spans[-1][0], end, txt)
            else:
                spans.append((t, end, txt))
        for a, b, txt in spans:
            if len(spans) == 1 and a == 0.0 and b == self.loop:
                svg.add("<g>")
            else:
                name = svg.keyframes("opacity", visible_points([(a, b)], fade=CUT, loop=self.loop))
                svg.add(f'<g class="a" style="animation-name:{name}" opacity="{1 if a <= self.still < b else 0}">')
            svg.text(WINDOW_PAD_X, BASE_Y, txt, FS, PAL["bright"])
            svg.add("</g>")

    def _draw_ws_overlay_pips(self, svg: Svg, items, y0: float):
        if "custom/logbook" not in self.changes:
            return
        slots, _ = ws_slot_layout(items)
        active = next(((sx, sw) for sx, sw, _, _, act in slots if act), None)
        if not active:
            return
        asx, asw = active
        pip_x, pip_y = asx + asw - 4.0, y0 + WS_H - 5.0
        for color, pred in (
            (PAL["red"], lambda s: bool(state_classes(ALL["custom/logbook"].w.states[s]) & {"recording", "dictating"})),
            (PAL["frost"], lambda s: bool(state_classes(ALL["custom/logbook"].w.states[s]) & {"mic", "running"})),
        ):
            ivs = [(a, b) for a, b, s in self.segments("custom/logbook") if pred(s)]
            if not ivs:
                continue
            name = svg.keyframes("opacity", visible_points(ivs, fade=CUT, loop=self.loop))
            svg.add(
                f'<circle class="a" style="animation-name:{name}" opacity="{1 if at(ivs, self.still) else 0}" '
                f'cx="{pip_x:.1f}" cy="{pip_y:.1f}" r="2.2" {fill_attr(color, 1.0)}/>'
            )

    def draw(self, svg: Svg, touches: list[tuple] = ()):
        lays = [(t, self.layout(t)) for t in self.times]
        for e in LEFT + RIGHT:
            boxes = [(t, *lay[1][e.name]) for t, lay in lays]
            self.geometry_rects(svg, boxes, BAR_Y, BAR_H, PILL_RX, PILL, PILL_LINE)
        for name, m in ALL.items():
            if name == COVER:
                continue
            xs = [(t, lay[0][name][0]) for t, lay in lays]
            x_still = self.layout(self.still)[0][name][0]
            if len({round(x, 2) for _, x in xs}) > 1:
                pts = []
                for i, (t, x) in enumerate(xs):
                    if i:
                        pts.append((t, f"translate({xs[i - 1][1]:.1f}px, 0px)"))
                    pts.append((t + (CUT if i else 0), f"translate({x:.1f}px, 0px)"))
                anim_name = svg.keyframes("transform", pts)
                svg.add(f'<g class="a" style="animation-name:{anim_name}" transform="translate({x_still:.1f} 0)">')
            else:
                svg.add(f'<g transform="translate({xs[0][1]:.1f} 0)">')

            # Hide quiet modules when the drawer is closed (and promoted lamps stay visible).
            vis_ivs = []
            for i, (t, lay) in enumerate(lays):
                end = lays[i + 1][0] if i + 1 < len(lays) else self.loop
                if lay[0][name][1] > 0 and end > t:
                    if vis_ivs and abs(vis_ivs[-1][1] - t) < 1e-6:
                        vis_ivs[-1] = (vis_ivs[-1][0], end)
                    else:
                        vis_ivs.append((t, end))
            if not vis_ivs:
                svg.add("</g>")
                continue
            always_on = vis_ivs == [(0.0, self.loop)]
            if not always_on:
                vname = svg.keyframes("opacity", visible_points(vis_ivs, fade=CUT, loop=self.loop))
                svg.add(f'<g class="a" style="animation-name:{vname}" opacity="{1 if at(vis_ivs, self.still) else 0}">')

            # Hover feedback around each click or hover on this module.
            for t, target, *leaves in touches:
                if target == name or (target == COVER and name == "custom/tannoy"):
                    off, dark = (leaves[0], leaves[0] + 0.12) if leaves else (t + 0.45, t + 0.57)
                    lit = [(t - 0.4, "0"), (t - 0.28, "1"), (off, "1"), (dark, "0")]
                    widths = [(t - 0.4, self.layout(max(0.0, t - 0.01))[0][name][1])]
                    for k in self.times:
                        w = self.layout(k)[0][name][1]
                        if t <= k < off and w != widths[-1][1]:
                            widths.append((k, w))
                    spans = []
                    for i, (start, w) in enumerate(widths):
                        pts = lit[:2] if i == 0 else [(start, "0"), (start + CUT, "1")]
                        end = widths[i + 1][0] if i + 1 < len(widths) else None
                        spans.append((w, pts + (lit[2:] if end is None else [(end, "1"), (end + CUT, "0")])))
                    for w, pts in spans:
                        if w:
                            hname = svg.keyframes("opacity", pts)
                            svg.add(
                                f'<rect class="a" style="animation-name:{hname}" opacity="0" x="0" y="{BAR_Y + 3}" '
                                f'width="{w:.1f}" height="{BAR_H - 6}" rx="7" {fill_attr(HOVER)}/>'
                            )

            kind = m.w.kind
            if kind == "workspaces":
                y0 = BAR_Y + (BAR_H - WS_H) * 0.5
                draw_workspaces(svg, m.w.items, y0)
                self._draw_ws_overlay_pips(svg, m.w.items, y0)
            elif kind == "window":
                self._draw_window_module(svg, m, lays)
            elif kind == "tray":
                tx = 6.0
                for g, color in m.w.items:
                    svg.text(tx, BAR_Y + BAR_H * 0.5 + ICON_FS * 0.36, g, ICON_FS, color)
                    tx += REG.width(g, ICON_FS) + TRAY_GAP
            elif name == "custom/desk-handle":
                open_ivs = [(a, b) for a, b, s in self.segments("group/desk-drawer") if s == "open"]
                closed_ivs = [(a, b) for a, b, s in self.segments("group/desk-drawer") if s != "open"]
                for ivs, glyph in ((closed_ivs, "\uf053"), (open_ivs, "\uf054")):
                    if not ivs:
                        continue
                    if ivs == [(0.0, self.loop)]:
                        svg.text(HANDLE_PAD_X, BAR_Y + BAR_H * 0.5 + ICON_FS * 0.36, glyph, ICON_FS, PAL["dim"])
                    else:
                        gname = svg.keyframes("opacity", visible_points(ivs, fade=CUT, loop=self.loop))
                        svg.add(f'<g class="a" style="animation-name:{gname}" opacity="{1 if at(ivs, self.still) else 0}">')
                        svg.text(HANDLE_PAD_X, BAR_Y + BAR_H * 0.5 + ICON_FS * 0.36, glyph, ICON_FS, PAL["dim"])
                        svg.add("</g>")
            else:
                draw_module_states(svg, m, 0.0, BAR_Y, self.segments(name), self.loop, self.still)

            if not always_on:
                svg.add("</g>")
            svg.add("</g>")
