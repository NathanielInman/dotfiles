"""The waybar, read from its real config: the pills, the module order, the
padding and the colors, laid out the way waybar lays them out, for any set
of module states over time.

`build.py` draws the README's hero and strips with it, and `herokit` draws
every app hero's bar with it, so there is one bar in every picture and it is
the one on the desk.

- `packages/waybar/.config/waybar/config.jsonc`: the pills, the order, the
  drawer group, the bar's height, margins and spacing, the workspace glyphs
  and the window title rewrites.
- `packages/waybar/.config/waybar/style.css`: the font size, the pill and
  every module's color and padding, state by state.
- `widgets.py`: what each module prints in each state.

`Timeline` is the bar over a loop: each module's states as (seconds,
state) changes. A still picture is a timeline with one change per module.
"""

import json
import re
import sys
from dataclasses import dataclass, replace
from pathlib import Path

from svgkit import CUT, FG, REG, Svg, at, visible_points
from widgets import WIDGETS, Widget

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
WAYBAR = ROOT / "packages/waybar/.config/waybar"


# ------------------------------------------------------------------ inputs

def load_jsonc(path: Path):
    """JSON with // comments and trailing commas."""
    return parse_jsonc(path.read_text(encoding="utf-8"))


def parse_jsonc(s: str):
    out, i = [], 0
    in_str = False
    while i < len(s):
        c = s[i]
        if in_str:
            out.append(c)
            if c == "\\":
                out.append(s[i + 1])
                i += 1
            elif c == '"':
                in_str = False
        elif c == '"':
            in_str = True
            out.append(c)
        elif s.startswith("//", i):
            i = s.find("\n", i)
            if i < 0:
                break
            continue
        elif s.startswith("/*", i):
            i = s.find("*/", i) + 2
            continue
        else:
            out.append(c)
        i += 1
    text = re.sub(r",(\s*[}\]])", r"\1", "".join(out))
    data = json.loads(text)
    return data[0] if isinstance(data, list) else data


class Css:
    """Just enough of style.css to color and pad modules the way waybar does."""

    def __init__(self, path: Path):
        text = re.sub(r"/\*.*?\*/", "", path.read_text(encoding="utf-8"), flags=re.S)
        # @define-color names resolve wherever a value uses them
        self.defines = dict(re.findall(r"@define-color\s+([\w-]+)\s+([^;]+);", text))
        # Imports only add to modules the pictures draw without them
        text = re.sub(r"@(?:define-color|import)[^;]*;", "", text)
        # @keyframes blocks nest braces; they only matter by name
        text = re.sub(r"@keyframes[^{]*\{(?:[^{}]*\{[^}]*\})*[^}]*\}", "", text)
        self.rules = []
        for sel, body in re.findall(r"([^{}]+)\{([^}]*)\}", text):
            decls = {}
            for d in body.split(";"):
                if ":" in d:
                    k, v = d.split(":", 1)
                    decls[k.strip()] = v.strip()
            for s in sel.split(","):
                self.rules.append((s.strip(), decls))

    def get(self, selector: str, prop: str):
        found = None
        for s, d in self.rules:
            if s == selector and prop in d:
                found = d[prop]
        if found and found.startswith("@"):
            found = self.defines.get(found[1:], found)
        return found

    def color(self, css_id: str, cls: str | None) -> str:
        for c in reversed((cls or "").split()):
            found = self.get(f"#{css_id}.{c}", "color")
            if found:
                return found
        return self.get(f"#{css_id}", "color") or self.get("window#waybar", "color") or FG

    def animated(self, css_id: str, cls: str | None) -> bool:
        return any(self.get(f"#{css_id}.{c}", "animation") for c in (cls or "").split())

    def pad(self, selector: str) -> tuple[float, float]:
        """(left, right) padding in px from a `padding` (and `padding-left`)."""
        p = self.get(selector, "padding")
        left = right = 0.0
        if p:
            v = [float(x.rstrip("px")) for x in p.split()]
            top_, right_, bottom_, left_ = {1: v * 4, 2: v + v, 3: v + [v[1]], 4: v}[len(v)]
            left, right = left_, right_
        pl = self.get(selector, "padding-left")
        if pl is not None:
            left = float(pl.rstrip("px"))
        return left, right


def css_id(module: str) -> str:
    if module.startswith("hyprland/"):
        return module.split("/", 1)[1]
    # waybar leaves a "#name" suffix out of the CSS id (it becomes a class)
    return module.split("#", 1)[0].replace("/", "-")


CONFIG = load_jsonc(WAYBAR / "config.jsonc")
CSS = Css(WAYBAR / "style.css")

# The desktop the bar sits on: the real 1920x1080 screen, so the bar's font
# and padding are waybar's own and a camera zooms in to read it.
W, H = 1920, 1080
FS = float(CSS.get("*", "font-size").rstrip("px"))
BAR_H = CONFIG.get("height", 34)
BAR_X = CONFIG.get("margin-left", 6)
BAR_W = W - BAR_X - CONFIG.get("margin-right", 6)
BAR_Y = H - CONFIG.get("margin-bottom", 6) - BAR_H
BAR_CY = BAR_Y + BAR_H / 2
BASE_Y = BAR_CY + FS * 0.36
SPACING = CONFIG.get("spacing", 0)

PILL = CSS.get("#workspaces", "background")
PILL_LINE = CSS.get("#workspaces", "border").split(" ", 2)[2]
HOVER = CSS.get("#custom-points:hover", "background")
WS_HOVER = CSS.get("#workspaces button:hover", "background")
WS_ACTIVE = CSS.get("#workspaces button.active", "background")
BRIGHT = CSS.defines["bright"]
# Tannoy's cover is in its text module ("icon": true). It is drawn as a module
# of its own, left of the text: the box's padding, the cover, waybar's
# icon-spacing, the text.
COVER = "image#tannoy-art"
ART = CONFIG["custom/tannoy"]["icon-size"]
ART_PAD = CSS.pad("#custom-tannoy.with-art")[0]
ART_GAP = CONFIG["custom/tannoy"].get("icon-spacing", 8)
PULSE = 1.4  # seconds, style.css's alert animation
TRAY_GAP = CONFIG.get("tray", {}).get("spacing", 8)


# ------------------------------------------------------------------ modules

def rewrite_title(title: str) -> str:
    """hyprland/window's rewrite rules, applied as waybar does (all that match)."""
    for pat, rep in CONFIG.get("hyprland/window", {}).get("rewrite", {}).items():
        m = re.fullmatch(pat, title)
        if m:
            title = m.expand(rep.replace("$", "\\"))
    return title


def window_glyph(cls: str) -> str:
    ws = CONFIG.get("hyprland/workspaces", {})
    for key, rep in ws.get("window-rewrite", {}).items():
        m = re.fullmatch(r"class<(.*)>", key)
        if m and re.fullmatch(m.group(1), cls):
            return rep
    return ws.get("window-rewrite-default", "")


class Mod:
    def __init__(self, name: str, widget: Widget):
        self.name = name
        self.w = widget
        self.css = css_id(name)
        self.drawer: str | None = None  # the drawer group that hides it

    def lpad(self, state: str) -> float:
        st = self.w.states.get(state)
        if CONFIG.get(self.name, {}).get("icon"):
            # Without a cover there is a clear one, 1px wide
            return ART_GAP if st and st.art else CSS.pad(f"#{self.css}")[0] + 1 + ART_GAP
        left = CSS.pad(f"#{self.css}")[0]
        for c in (st.cls or "").split() if st else []:
            if CSS.get(f"#{self.css}.{c}", "padding-left") is not None:
                left = CSS.pad(f"#{self.css}.{c}")[0]
        return left

    def text_width(self, state: str) -> float:
        st = self.w.states[state]
        widest = max(REG.width(f, FS) for f in st.frames)
        return 0.0 if widest == 0 else widest + REG.width(st.tail, FS)

    def width(self, state_of) -> float:
        """Its width when `state_of(name)` gives each module's (and
        drawer's) state."""
        if self.drawer and state_of(self.drawer) != "open":
            return 0.0
        k = self.w.kind
        if k == "workspaces":
            l, r = CSS.pad("#workspaces")
            return l + r + sum(ws_button(n, wins)[1] for n, wins, _ in self.w.items)
        if k == "window" and not self.w.states:
            l, r = CSS.pad("#window")
            return l + r + REG.width(rewrite_title(self.w.items[0]), FS)
        if k == "tray":
            l, r = CSS.pad("#tray")
            return l + r + sum(REG.width(g, FS) for g, _ in self.w.items) + TRAY_GAP * (len(self.w.items) - 1)
        if k == "image":
            other = self.w.items[0]
            return ART_PAD + ART if ALL[other].w.states[state_of(other)].art else 0.0
        state = state_of(self.name)
        tw = self.text_width(state)
        if tw == 0:
            return 0.0
        return self.lpad(state) + tw + CSS.pad(f"#{self.css}")[1]


def ws_button(n: str, wins: list[str]) -> tuple[str, float]:
    """A workspace button's label after window-rewrite, and its width with
    its padding and margin."""
    label = "".join(window_glyph(c) for c in wins)
    pl, pr = CSS.pad("#workspaces button")
    return label, 1 + pl + REG.width(n + label, FS) + pr + 1


@dataclass
class Entry:
    """One top-level item of the bar: a pill of modules."""
    name: str
    mods: list[str]
    pad: tuple[float, float]  # the group's own padding inside its border


DRAWERS: dict[str, list[str]] = {}  # drawer group -> the modules it hides


def expand(name: str) -> list[str]:
    g = CONFIG.get(name, {})
    members = g.get("modules", [])
    if "drawer" not in g:
        return [m for n in members for m in (expand(n) if n.startswith("group/") else [n])]
    # The first module is the drawer's handle; the rest slide out beside it.
    DRAWERS[name] = members[1:]
    lead, rest = members[0], members[1:]
    return rest + [lead] if not g["drawer"].get("transition-left-to-right", True) else [lead] + rest


def entries(names: list[str]) -> list[Entry]:
    out = []
    for n in names:
        if n.startswith("group/"):
            out.append(Entry(n, expand(n), CSS.pad(f"#{n.split('/', 1)[1]}")))
        else:
            out.append(Entry(n, [COVER, n] if CONFIG.get(n, {}).get("icon") else [n], (0.0, 0.0)))
    return out


# A lamp that waits in the drawer while it is quiet is two modules there,
# "custom/x" in the drawer and its "custom/x#lit" twin in the bar, both run
# through scripts/lamp.sh with the classes that count as quiet. widgets.py
# and the stories know only "custom/x"; each half shows the states it prints.
SPLIT = re.compile(r"lamp\.sh (quiet|lit) (\S+) ")
TWINS: dict[str, str] = {}  # "custom/x#lit" -> "custom/x"


def widget(name: str) -> Widget | None:
    split = SPLIT.search(CONFIG.get(name, {}).get("exec", ""))
    if not split:
        return WIDGETS.get(name)
    base = name.split("#", 1)[0]
    w = WIDGETS.get(base)
    if not w:
        return None
    if base != name:
        TWINS[name] = base
    quiet = set(split[2].split(","))
    return replace(w, states={
        k: st if bool(quiet & set((st.cls or "").split())) == (split[1] == "quiet") else replace(st, text="", tail="")
        for k, st in w.states.items()
    })


LEFT = entries(CONFIG.get("modules-left", []) + CONFIG.get("modules-center", []))
RIGHT = entries(CONFIG.get("modules-right", []))
missing = [m for e in LEFT + RIGHT for m in e.mods if not widget(m)]
if missing:
    sys.exit(
        "build.py: these modules are in config.jsonc but not in docs/bar/widgets.py:\n  "
        + "\n  ".join(missing)
        + "\nAdd an entry for each (name, what it does, its states), then run again."
    )
ALL = {m: Mod(m, widget(m)) for e in LEFT + RIGHT for m in e.mods}
# A window title given as states (the raw title each focused window has)
# is drawn like any module's text, after the config's rewrite rules, so a
# hero's bar names the window it shows focused.
for _m in ALL.values():
    if _m.w.kind == "window" and _m.w.states:
        _m.w = replace(_m.w, states={k: replace(st, text=[rewrite_title(f) for f in st.frames])
                                     for k, st in _m.w.states.items()})
for g, hidden in DRAWERS.items():
    for m in hidden:
        ALL[m].drawer = g


def defaults() -> dict[str, str]:
    """Every module (and drawer group) in its resting state."""
    return {**{m: ALL[m].w.default for m in ALL}, **{g: "closed" for g in DRAWERS}}


# ------------------------------------------------------------------ drawing

def draw_module_states(svg: Svg, m: Mod, x0: float, y0: float, segs, loop: float, still: float, art_w=0.0):
    """The module's text for each state (and frame), shown when it is active.
    `segs` is (start, end, state) over the loop. Coordinates are relative to
    the module's left edge; `art_w` moves the text of states with a cover
    past it (the strips draw the cover inline)."""
    w = m.w
    base_y = y0 + BAR_H / 2 + FS * 0.36
    for state, st in w.states.items():
        mine = [(a, b) for a, b, s in segs if s == state]
        if not mine or not any(f for f in st.frames):
            continue
        color = CSS.color(m.css, st.cls)
        pulse = ""
        if CSS.animated(m.css, st.cls):
            # A state lights at full and dims from there: the pulse keeps a
            # whole number of beats to the loop, the first as the state
            # starts. On one shared clock a lamp could come on at its dimmest.
            beat = loop / max(1, round(loop / PULSE))
            pulse = f' class="pulse" style="animation-duration:{beat:.4f}s;animation-delay:{mine[0][0] % beat - beat:.4f}s"'
        lp = m.lpad(state) + (art_w if st.art else 0.0)
        for i, frame in enumerate(st.frames):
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
            svg.text(x0 + lp, base_y, frame, FS, color, extra=pulse)
            if st.tail:
                svg.text(x0 + lp + REG.width(frame, FS), base_y, st.tail, FS, CSS.color(m.css, None))
            svg.add("</g>")


class Timeline:
    """The bar over a loop of `loop` seconds: `changes` is each module's (and
    drawer group's) states as sorted (seconds, state) lists, starting at 0.
    `still` is the moment a reduced-motion viewer sees. Waybar redraws, it
    does not fade, so a state change snaps: text, pills and places together."""

    def __init__(self, changes: dict[str, list[tuple[float, str]]], loop: float, still: float):
        # Both halves of a split lamp hear the same daemon.
        self.changes = {m: changes[TWINS.get(m, m)] for m in changes}
        self.loop = loop
        self.still = still
        self.times = sorted({0.0} | {t for ch in changes.values() for t, _ in ch})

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

    def entry_width(self, e: Entry, t: float) -> tuple[float, list[float]]:
        ws = [ALL[m].width(lambda n: self.state_at(n, t)) for m in e.mods]
        if not any(ws):
            return 0.0, ws
        return 1 + e.pad[0] + sum(ws) + e.pad[1] + 1, ws

    def layout(self, t: float):
        """Where everything is at time t: {module: (x, w)}, {entry: (x, w)}."""
        mods, pills = {}, {}

        def place(e: Entry, x: float, ew: float, ws: list[float]):
            pills[e.name] = (x, ew)
            mx = x + 1 + e.pad[0]
            for m, w in zip(e.mods, ws):
                mods[m] = (mx, w)
                mx += w

        x = BAR_X
        for e in LEFT:
            ew, ws = self.entry_width(e, t)
            place(e, x, ew, ws)
            if ew:
                x += ew + SPACING
        x = BAR_X + BAR_W
        for e in reversed(RIGHT):
            ew, ws = self.entry_width(e, t)
            if ew:
                x -= ew
            place(e, x, ew, ws)
            if ew:
                x -= SPACING
        return mods, pills

    def center(self, m: str, t: float) -> float:
        x, w = self.layout(t)[0][m]
        return x + w / 2

    def overlap_check(self):
        for t in self.times:
            _, pills = self.layout(t)
            left_end = max(x + w for e, (x, w) in pills.items() if any(e == le.name for le in LEFT) and w)
            right_start = min(x for e, (x, w) in pills.items() if any(e == re_.name for re_ in RIGHT) and w)
            if right_start - left_end < 24:
                sys.exit(f"build.py: at {t}s the bar's right side runs into its left side; shorten a state's text")

    def draw_cover(self, svg: Svg, m: Mod, x0: float, y0: float):
        """The image module: the followed module's cover, state by state."""
        other = ALL[m.w.items[0]]
        segs = self.segments(other.name)
        for art in sorted({other.w.states[s].art for _, _, s in segs} - {None}):
            ivs = [(a, b) for a, b, s in segs if other.w.states[s].art == art]
            name = svg.keyframes("opacity", visible_points(ivs, fade=CUT, loop=self.loop))
            svg.add(f'<g class="a" style="animation-name:{name}" opacity="{1 if at(ivs, self.still) else 0}">')
            svg.add(f'<use href="#{art}" x="{x0 + ART_PAD:.1f}" y="{y0 + (BAR_H - ART) / 2:.1f}" width="{ART}" height="{ART}"/>')
            svg.add("</g>")

    def geometry_rects(self, svg: Svg, boxes: list[tuple[float, float, float]], y: float, h: float, rx: float, fill: str, stroke=None):
        """A rect that snaps between (t, x, w) geometries: one per distinct box,
        shown while it applies."""
        spans: dict[tuple[float, float], list[tuple[float, float]]] = {}
        for i, (t, x, w) in enumerate(boxes):
            end = boxes[i + 1][0] if i + 1 < len(boxes) else self.loop
            if w and end > t:
                spans.setdefault((round(x, 1), round(w, 1)), []).append((t, end))
        line = f' stroke="{stroke}"' if stroke else ""
        for (x, w), ivs in spans.items():
            if len(spans) == 1 and ivs == [(0.0, self.loop)]:
                svg.add(f'<rect x="{x + .5:.1f}" y="{y + .5:.1f}" width="{w - 1:.1f}" height="{h - 1:.1f}" rx="{rx}" fill="{fill}"{line}/>')
                continue
            name = svg.keyframes("opacity", visible_points(ivs, fade=CUT, loop=self.loop))
            svg.add(f'<rect class="a" style="animation-name:{name}" opacity="{1 if at(ivs, self.still) else 0}" '
                    f'x="{x + .5:.1f}" y="{y + .5:.1f}" width="{w - 1:.1f}" height="{h - 1:.1f}" rx="{rx}" fill="{fill}"{line}/>')

    def draw(self, svg: Svg, touches: list[tuple] = ()):
        """The whole bar. `touches` are (seconds, module) moments the cursor
        is on a module: each gets waybar's hover feedback around it, until
        the cursor leaves when a third item says when that is."""
        lays = [(t, self.layout(t)) for t in self.times]
        # The pills.
        for e in LEFT + RIGHT:
            boxes = [(t, *lay[1][e.name]) for t, lay in lays]
            self.geometry_rects(svg, boxes, BAR_Y, BAR_H, 10, PILL, PILL_LINE)
        # The modules, each moving as the pills around it grow and shrink.
        for m in ALL.values():
            xs = [(t, lay[0][m.name][0]) for t, lay in lays]
            x_still = self.layout(self.still)[0][m.name][0]
            if len({round(x, 2) for _, x in xs}) > 1:
                pts = []
                for i, (t, x) in enumerate(xs):
                    if i:
                        pts.append((t, f"translate({xs[i - 1][1]:.1f}px, 0px)"))
                    pts.append((t + (CUT if i else 0), f"translate({x:.1f}px, 0px)"))
                name = svg.keyframes("transform", pts)
                svg.add(f'<g class="a" style="animation-name:{name}" transform="translate({x_still:.1f} 0)">')
            else:
                svg.add(f'<g transform="translate({xs[0][1]:.1f} 0)">')
            # A drawer's modules show only while it is open.
            if m.drawer:
                ivs = [(a, b) for a, b, s in self.segments(m.drawer) if s == "open"]
                name = svg.keyframes("opacity", visible_points(ivs, fade=CUT, loop=self.loop))
                svg.add(f'<g class="a" style="animation-name:{name}" opacity="{1 if at(ivs, self.still) else 0}">')
            # Hover feedback around each click or hover on this module.
            for t, target, *leaves in touches:
                if target == m.name:
                    off, dark = (leaves[0], leaves[0] + 0.12) if leaves else (t + 0.45, t + 0.57)
                    # It follows the module's width when the click changes it.
                    lit = [(t - 0.4, "0"), (t - 0.28, "1"), (off, "1"), (dark, "0")]
                    widths = [(t - 0.4, self.layout(t - 0.01)[0][m.name][1])]
                    for k in self.times:
                        w = self.layout(k)[0][m.name][1]
                        if t <= k < off and w != widths[-1][1]:
                            widths.append((k, w))
                    spans = []
                    for i, (start, w) in enumerate(widths):
                        pts = lit[:2] if i == 0 else [(start, "0"), (start + CUT, "1")]
                        end = widths[i + 1][0] if i + 1 < len(widths) else None
                        spans.append((w, pts + (lit[2:] if end is None else [(end, "1"), (end + CUT, "0")])))
                    for w, pts in spans:
                        if w:
                            name = svg.keyframes("opacity", pts)
                            svg.add(f'<rect class="a" style="animation-name:{name}" opacity="0" x="0" y="{BAR_Y + 4}" '
                                    f'width="{w:.1f}" height="{BAR_H - 8}" rx="7" fill="{HOVER}"/>')
            kind = m.w.kind
            if kind == "workspaces":
                x = CSS.pad("#workspaces")[0]
                pl = CSS.pad("#workspaces button")[0]
                for n, wins, active in m.w.items:
                    label, bw = ws_button(n, wins)
                    if active:
                        svg.add(f'<rect x="{x + 1:.1f}" y="{BAR_Y + 5}" width="{bw - 2:.1f}" height="{BAR_H - 10}" rx="7" fill="{WS_ACTIVE}"/>')
                    color = BRIGHT if active else FG
                    svg.text(x + 1 + pl, BASE_Y, n, FS, color, extra=' fill-opacity=".55"')
                    svg.text(x + 1 + pl + REG.width(n, FS), BASE_Y, label, FS, color)
                    x += bw
            elif kind == "window" and not m.w.states:
                svg.text(CSS.pad("#window")[0], BASE_Y, rewrite_title(m.w.items[0]), FS, CSS.color("window", None))
            elif kind == "tray":
                x = CSS.pad("#tray")[0]
                for g, color in m.w.items:
                    svg.text(x, BASE_Y, g, FS, color)
                    x += REG.width(g, FS) + TRAY_GAP
            elif kind == "image":
                self.draw_cover(svg, m, 0.0, BAR_Y)
            else:
                draw_module_states(svg, m, 0.0, BAR_Y, self.segments(m.name), self.loop, self.still)
            if m.drawer:
                svg.add("</g>")
            svg.add("</g>")
