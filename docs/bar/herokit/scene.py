"""The desk an app hero plays on: the canonical Tuesday afternoon, the real
bar at its real size, a camera onto it, window chrome, the cursor and its
clicks, and drawers that open the way bar-anchor opens them.

    hero = Hero(loop=13, still=4.0, alt="...", changes={"custom/waybill": [(1.2, "needs"), (4.9, "calm")]})
    hero.view(hero.frame((700, 380, 1880, 1080)))
    hero.window(720, 420, 600, 330, "kitty")      # desk coordinates
    p = hero.panel("custom/waybill", [(0, asked), (4.9, ruled)], 2.68, 10.4)
    hero.click(2.6, "custom/waybill")
    hero.click(4.8, p.point("option:0", 4.8))
    Path("hero.svg").write_text(hero.render())
"""

import math
import sys
from dataclasses import dataclass, field

import bar
from bar import BAR_CY, BAR_H, BAR_Y, H, W
from svgkit import BG0, BG1, CUT, DIM, FROST, WIN, WIN_BAR, WIN_LINE, Svg, at, draw_ring, swap_points, visible_points

from .ui import Drawn

# The ring that shows how far the loop is sits tight in the top left corner, a
# little smaller than the suite hero's, so it stays off the titles of windows
# that start there.
RING = 0.84

# Every app hero's canvas. 16:9 like the desk, so the camera shows a true
# crop of it.
CANVAS_W, CANVAS_H = 1200, 675
# The camera never shows more than 1200 desk pixels across: at GitHub's
# 880 px README column the bar's 15 px text then reads at 11 px or more.
MIN_ZOOM = 1.0
MAX_ZOOM = 2.2
# How far a view's edge may slide to clear the bar's pills, in desk pixels.
NUDGE = 80.0
MOVE = 0.7  # camera travel time, as in the suite's story
GAP = 8.0  # bar-anchor's default gap between the bar and a panel (drawer.rs)
SIDE = 10.0  # place.rs SIDE_MARGIN: a panel keeps this far from the screen's sides

# The wallpaper, as the suite's hero paints it.
WALLPAPER_DEFS = (
    f'<linearGradient id="bg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{BG0}"/><stop offset="1" stop-color="{BG1}"/></linearGradient>'
    '<radialGradient id="haze" cx=".85" cy=".1" r=".7"><stop offset="0" stop-color="#88c0d0" stop-opacity=".08"/><stop offset="1" stop-color="#88c0d0" stop-opacity="0"/></radialGradient>'
)


def wallpaper(svg: Svg):
    svg.add(f'<rect width="{W}" height="{H}" fill="url(#bg)"/>')
    svg.add(f'<rect width="{W}" height="{H}" fill="url(#haze)"/>')


def window(svg: Svg, x, y, w, h, title):
    """A window on the desk, with the title bar the suite's hero draws."""
    svg.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="12" fill="{WIN}" stroke="{WIN_LINE}"/>')
    svg.add(f'<path d="M{x},{y + 12} a12,12 0 0 1 12,-12 h{w - 24} a12,12 0 0 1 12,12 v22 h-{w} Z" fill="{WIN_BAR}"/>')
    svg.text(x + 18, y + 24, title, 15, DIM)


CURSOR = ('<path d="M0,0 L0,22 L6,17 L10,26 L14,24 L10,15 L18,15 Z" fill="#eceff4" '
          'stroke="#1d2024" stroke-width="1.4" stroke-linejoin="round"/>')


def ease(u: float) -> float:
    return u * u * (3 - 2 * u)


# ------------------------------------------------------------------ the desk

def modules(states: dict[str, str] | None = None, t: float = 0.0) -> dict[str, tuple[float, float, float, float]]:
    """Every module's box on the 1920x1080 desk, (x, y, w, h), with the
    canonical states and any `states` over them. A hidden module is 0 wide."""
    tl = timeline({m: [(0.0, s)] for m, s in (states or {}).items()}, 1.0, 0.0)
    return {m: (x, BAR_Y, w, BAR_H) for m, (x, w) in tl.layout(t)[0].items()}


def timeline(changes: dict[str, list[tuple[float, str]]], loop: float, still: float) -> bar.Timeline:
    """The canonical desk's bar with `changes` (module -> [(seconds, state)])
    over it. Each state must be one widgets.py gives that module: the bar a
    hero shows is the real bar, so a new state goes into widgets.py first."""
    full = {m: [(0.0, s)] for m, s in bar.defaults().items()}
    for m, ch in changes.items():
        mod = bar.ALL.get(m)
        if m not in full:
            sys.exit(f"herokit: {m} is not in the bar; the modules are {', '.join(full)}")
        for t, s in ch:
            ok = s in ("open", "closed") if m in bar.DRAWERS else s in mod.w.states
            if not ok:
                have = ["open", "closed"] if m in bar.DRAWERS else list(mod.w.states)
                sys.exit(f"herokit: {m} has no state {s!r}; widgets.py has {have}")
        ch = sorted(ch, key=lambda c: c[0])
        full[m] = ch if ch[0][0] <= 0 else [(0.0, full[m][0][1])] + ch
        if full[m][-1][1] != full[m][0][1]:
            sys.exit(f"herokit: {m} starts the loop as {full[m][0][1]!r} and ends it as {full[m][-1][1]!r}; "
                     "set it back so the loop has no seam")
    tl = bar.Timeline(full, loop, still)
    tl.overlap_check()
    return tl


# ------------------------------------------------------------------ the camera

@dataclass(frozen=True)
class View:
    """What the camera shows: the desk from (x, y), `w` desk pixels across
    (the height follows the canvas)."""
    x: float
    y: float
    w: float

    @property
    def zoom(self) -> float:
        return CANVAS_W / self.w

    @property
    def h(self) -> float:
        return self.w * CANVAS_H / CANVAS_W

    def to_canvas(self, x: float, y: float) -> tuple[float, float]:
        return ((x - self.x) * self.zoom, (y - self.y) * self.zoom)


def frame(x0, y0, x1, y1, margin=40.0) -> View:
    """The view that fits the desk box (x0, y0)-(x1, y1) with `margin` round
    it, zoomed in no further than MAX_ZOOM, kept on the desk."""
    w = max(x1 - x0 + 2 * margin, (y1 - y0 + 2 * margin) * CANVAS_W / CANVAS_H, CANVAS_W / MAX_ZOOM)
    w = min(w, W)
    h = w * CANVAS_H / CANVAS_W
    x = (x0 + x1) / 2 - w / 2
    y = (y0 + y1) / 2 - h / 2
    return View(min(max(0.0, x), W - w), min(max(0.0, y), H - h), w)


# ------------------------------------------------------------------ the drawer's motion

@dataclass(frozen=True)
class Motion:
    """bar-anchor's motion.rs: progress springs from 0 to 1; the panel shows
    `from_reveal` of itself at 0, unfolding out of the anchor, and moves
    `from_dy` toward the bar. Nothing is scaled; the reveal is a clip."""
    from_reveal: float
    from_dy: float
    stiffness: float
    damping: float


PANEL = Motion(0.45, 26.0, 340.0, 24.0)
SHADOW = 72.0  # motion.rs: room the panel's shadow takes outside it
RADIUS = 16.0
CLOSE = 0.17  # the close ease, seconds


def spring(m: Motion, fps=60.0) -> list[tuple[float, float]]:
    """(seconds, progress) of the open spring until it settles, as motion.rs
    integrates it (4 ms steps)."""
    x, v, t, out = 0.0, 0.0, 0.0, [(0.0, 0.0)]
    dt = 1 / fps
    while t < 2.0:
        steps = max(1, math.ceil(dt / 0.004))
        hstep = dt / steps
        for _ in range(steps):
            a = -m.stiffness * (x - 1.0) - m.damping * v
            v += a * hstep
            x += v * hstep
        t += dt
        out.append((t, x))
        if abs(x - 1.0) < 0.0015 and abs(v) < 0.01:
            out[-1] = (t, 1.0)
            break
    return out


@dataclass
class Placed:
    """A panel on the desk: its left edge, the bottom every look hangs from
    (a taller look grows upward, as the layer surface does), the point it
    unfolds from, and its looks over time."""
    x: float
    bottom: float
    origin: tuple[float, float]
    looks: list[tuple[float, Drawn]]
    t_open: float
    t_close: float

    def look_at(self, t: float) -> Drawn:
        cur = self.looks[0][1]
        for when, d in self.looks:
            if when <= t + 1e-9:
                cur = d
        return cur

    def point(self, spot: str, t: float) -> tuple[float, float]:
        """A spot's center on the desk, in the look showing at `t`."""
        d = self.look_at(t - 0.01)
        if spot not in d.spots:
            sys.exit(f"herokit: no spot {spot!r} in the panel at {t}s; it has {sorted(d.spots)}")
        cx, cy = d.center(spot)
        return (self.x + cx, self.bottom - d.h + cy)

    def box(self, spot: str, t: float) -> tuple[float, float, float, float]:
        d = self.look_at(t - 0.01)
        x, y, w, h = d.spots[spot]
        return (self.x + x, self.bottom - d.h + y, w, h)


def place(anchor_x: float, w: float, gap: float = GAP) -> tuple[float, float, tuple[float, float]]:
    """place.rs for a bottom bar: centered on the anchor, kept SIDE from the
    screen's sides, `gap` above the bar; and the point it unfolds from."""
    x = min(max(anchor_x - w / 2, SIDE), max(SIDE, W - w - SIDE))
    bottom = BAR_Y - gap
    return x, bottom, (min(max(anchor_x, x), x + w), BAR_Y)


def draw_panel(svg: Svg, p: Placed, still: float):
    """A panel's whole opening, as bar-anchor's motion.rs moves it: it unfolds
    out of its origin behind a clip, cuts between its looks and folds back.
    Nothing of it reaches the bar: Hyprland reserves the bar's strip, so on
    the desk neither the sliding panel nor its shadow can paint there."""
    hmax = max(d.h for _, d in p.looks)
    wmax = max(d.w for _, d in p.looks)
    first = p.look_at(p.t_open)
    ox, oy = p.origin
    # The clip at rest: every look and its shadow.
    bx, by, bw, bh = p.x - SHADOW, p.bottom - hmax - SHADOW, wmax + 2 * SHADOW, hmax + 2 * SHADOW
    rx, ry = p.x, p.bottom - first.h
    rw, rh = first.w, first.h
    pts = spring(PANEL)
    open_pts, clip_pts = [], []
    for dt, prog in pts:
        m = PANEL
        s = min(1.0, max(0.0, m.from_reveal + (1 - m.from_reveal) * prog))
        k = min(1.0, max(0.0, (s - m.from_reveal) / (1 - m.from_reveal)))
        pad = SHADOW * k * k
        cx = ox - (ox - rx) * s - pad
        cy = oy - (oy - ry) * s - pad
        cw, ch = rw * s + 2 * pad, rh * s + 2 * pad
        sx, sy = cw / bw, ch / bh
        open_pts.append((p.t_open + dt, {"transform": f"translateY({(1 - prog) * m.from_dy:.2f}px)",
                                         "opacity": f"{min(1.0, max(0.0, prog * 1.7)):.3f}"}))
        clip_pts.append((p.t_open + dt, {"transform": f"translate({cx - bx * sx:.2f}px, {cy - by * sy:.2f}px) "
                                                      f"scale({sx:.4f}, {sy:.4f})"}))
    # The close: a quick ease out from where it is, progress = 1 - k².
    close = []
    for i in range(0, 11):
        u = i / 10
        prog = 1 - u * u
        close.append((p.t_close + CLOSE * u, prog))
    closing_move = [(t, {"transform": f"translateY({(1 - prog) * PANEL.from_dy:.2f}px)",
                         "opacity": f"{min(1.0, max(0.0, prog * 1.7)):.3f}"}) for t, prog in close]
    closing_clip = []
    for t, prog in close:
        s = min(1.0, max(0.0, PANEL.from_reveal + (1 - PANEL.from_reveal) * prog))
        k = min(1.0, max(0.0, (s - PANEL.from_reveal) / (1 - PANEL.from_reveal)))
        pad = SHADOW * k * k
        cur = p.look_at(p.t_close)
        crx, cry = p.x, p.bottom - cur.h
        cx = ox - (ox - crx) * s - pad
        cy = oy - (oy - cry) * s - pad
        cw, ch = cur.w * s + 2 * pad, cur.h * s + 2 * pad
        sx, sy = cw / bw, ch / bh
        closing_clip.append((t, {"transform": f"translate({cx - bx * sx:.2f}px, {cy - by * sy:.2f}px) "
                                              f"scale({sx:.4f}, {sy:.4f})"}))
    hidden = {"transform": "translateY(0px)", "opacity": "0"}
    rest = {"transform": "translate(0px, 0px) scale(1, 1)"}
    move = [(0.0, hidden), (p.t_open - 0.001, hidden)] + open_pts + [(p.t_close, open_pts[-1][1])] \
        + closing_move + [(p.t_close + CLOSE + 0.001, hidden)]
    clip = [(0.0, clip_pts[0][1]), (p.t_open - 0.001, clip_pts[0][1])] + clip_pts[:-1] \
        + [(clip_pts[-1][0], rest), (p.t_close, rest)] + closing_clip + [(p.t_close + CLOSE + 0.001, closing_clip[-1][1])]
    mv = svg.frames(move)
    cl = svg.frames(clip)
    svg.n += 1
    cid = f"reveal{svg.n}"
    shown = p.t_open <= still < p.t_close
    svg.add(f'<clipPath id="{cid}" clipPathUnits="userSpaceOnUse"><rect class="a" style="animation-name:{cl}" '
            f'x="{bx:.1f}" y="{by:.1f}" width="{bw:.1f}" height="{bh:.1f}" rx="{RADIUS + SHADOW:g}"/></clipPath>')
    svg.add(f'<clipPath id="above{svg.n}"><rect width="{W}" height="{BAR_Y}"/></clipPath><g clip-path="url(#above{svg.n})">')
    svg.add(f'<g class="a" style="animation-name:{mv}" opacity="{1 if shown else 0}">'
            f'<g clip-path="url(#{cid})">')
    for i, (when, d) in enumerate(p.looks):
        until = p.looks[i + 1][0] if i + 1 < len(p.looks) else svg.loop
        span = [(0.0 if i == 0 else when, until)]
        if len(p.looks) > 1:
            last = i + 1 == len(p.looks)
            name = svg.keyframes("opacity", swap_points(when, until, i == 0, last))
            svg.add(f'<g class="a" style="animation-name:{name}" opacity="{1 if at(span, still) else 0}">')
        else:
            svg.add("<g>")
        svg.add(f'<g transform="translate({p.x:.1f},{p.bottom - d.h:.1f})">{d.svg}</g></g>')
    svg.add("</g></g></g>")


# ------------------------------------------------------------------ the hero

@dataclass
class Hero:
    """An app hero: the canonical desk (the suite hero's Tuesday afternoon:
    its date, clock, song, workspaces, tray and wallpaper) with `changes` to
    the bar over a `loop` of seconds, seen through the camera on the
    standard canvas. `still` is the moment a reduced-motion viewer sees."""
    loop: float
    still: float
    alt: str
    changes: dict = field(default_factory=dict)
    made_by: str = "docs/assets/hero.py with dot-files' docs/bar/herokit"

    def __post_init__(self):
        self.svg = Svg(self.loop)
        self.bar = timeline(self.changes, self.loop, self.still)
        self.views: list[tuple[float, View]] = []
        self.panels: list[Placed] = []
        self.windows: list[tuple[float, float, str]] = []  # (x, w, title)
        self.clicks: list[tuple[float, tuple[float, float], bool]] = []
        self.touches: list[tuple[float, str]] = []
        self.rest: tuple[float, float] | None = None
        self.defs: list[str] = []
        self.pressed: list[str] = []
        # Drawn over everything on the desk, the bar and the drawers too
        # (Layover's saver), in desk coordinates.
        self.over: list[str] = []
        # (start, end) spans the cursor is hidden (a saver hides it).
        self.cursor_hidden: list[tuple[float, float]] = []

    # ---- where things are

    def module(self, name: str, t: float = 0.0) -> tuple[float, float]:
        """A module's (x, w) on the desk at `t`."""
        if name not in bar.ALL:
            sys.exit(f"herokit: {name} is not in the bar")
        return self.bar.layout(t)[0][name]

    def anchor(self, name: str, t: float = 0.0) -> tuple[float, float]:
        """The middle of a module on the desk at `t`: where a click on it
        lands and where its panel springs from."""
        x, w = self.module(name, t)
        if not w:
            sys.exit(f"herokit: {name} is hidden at {t}s")
        return (x + w / 2, BAR_CY)

    # ---- the camera

    def view(self, v: View, t: float = 0.0):
        """Point the camera at `v` from `t` on (it travels for MOVE seconds)."""
        if v.zoom < MIN_ZOOM - 1e-6:
            sys.exit(f"herokit: the view is {v.w:.0f} desk px across; at most {CANVAS_W / MIN_ZOOM:.0f}, or the bar "
                     "is too small to read in a README")
        self.views.append((t, v))
        self.views.sort(key=lambda p: p[0])

    frame = staticmethod(frame)

    def camera(self, t: float) -> View:
        if not self.views:
            sys.exit("herokit: no view; call hero.view(...) before drawing")
        cur = self.views[0][1]
        for start, target in self.views[1:]:
            if t < start:
                break
            u = min(1.0, (t - start) / MOVE)
            k = ease(u)
            cur = View(*(c + (g - c) * k for c, g in zip((cur.x, cur.y, cur.w), (target.x, target.y, target.w))))
        return cur

    def to_canvas(self, p: tuple[float, float], t: float) -> tuple[float, float]:
        return self.camera(t).to_canvas(*p)

    # ---- the desk's contents

    def window(self, x, y, w, h, title):
        self.windows.append((x, w, title))
        window(self.svg, x, y, w, h, title)

    def panel(self, anchor: str | tuple[float, float] | None, looks: list[tuple[float, Drawn]], t_open: float,
              t_close: float, gap: float = GAP) -> Placed:
        """A drawer that springs out of `anchor` (a module, or a desk point;
        None centers it as a window) at `t_open`, shows each look from its
        time on, and folds back at `t_close`."""
        w = max(d.w for _, d in looks)
        if anchor is None:
            hmax = max(d.h for _, d in looks)
            x = (W - w) / 2
            bottom = (H - hmax) / 2 * 0.85 + hmax
            origin = (x + w / 2, bottom - hmax / 2)
        else:
            ax = self.anchor(anchor, t_open)[0] if isinstance(anchor, str) else anchor[0]
            x, bottom, origin = place(ax, w, gap)
        p = Placed(x, bottom, origin, sorted(looks, key=lambda l: l[0]), t_open, t_close)
        self.panels.append(p)
        return p

    # ---- the cursor

    def click(self, t: float, target: str | tuple[float, float], ripple: bool = True):
        """The cursor clicks `target` at `t`: a module (which also lights
        waybar's hover around it) or a desk point."""
        if isinstance(target, str):
            self.touches.append((t, target))
            target = self.anchor(target, t - 0.01)
        self.clicks.append((t, target, ripple))

    def hover(self, t: float, target: str | tuple[float, float]):
        self.click(t, target, ripple=False)

    def press(self, p: Placed, spot: str, t: float, rx: float = 8.0):
        """A button in a panel flashes under a click at `t` (GTK's :active).
        The flash goes with the look it is on: once the panel changes or
        closes there is no button under it."""
        x, y, w, h = p.box(spot, t)
        end = min([w for w, _ in p.looks if w > t - 0.01] + [p.t_close])
        pts = [(0, "0"), (t - 0.08, "0"), (t - 0.04, "1")]
        if end <= t:
            pts += [(end, "1"), (end + CUT, "0")]
        elif end < t + 0.3:
            pts += [(t, "1"), (end, f"{1 - (end - t) / 0.3:.2f}"), (end + CUT, "0")]
        else:
            pts += [(t, "1"), (t + 0.3, "0")]
        name = self.svg.keyframes("opacity", pts)
        self.pressed.append(f'<rect class="a" style="animation-name:{name}" opacity="0" x="{x:.1f}" y="{y:.1f}" '
                            f'width="{w:.1f}" height="{h:.1f}" rx="{rx:g}" fill="#fff" fill-opacity=".16"/>')

    # ---- drawing

    def pills(self, spans: list[tuple[float, float]]) -> list[tuple[float, float, str]]:
        """Every stretch of the bar a pill covers at some moment in `spans`,
        as (left, right, names), overlapping ones merged."""
        times = {a for a, _ in spans} | {t for t in self.bar.times if any(a <= t < b for a, b in spans)}
        boxes = sorted((x + 0.5, x + w - 0.5, name) for t in times
                       for name, (x, w) in self.bar.layout(t)[1].items() if w)
        out: list[tuple[float, float, str]] = []
        for a, b, name in boxes:
            if out and a < out[-1][1]:
                l, r, names = out[-1]
                out[-1] = (l, max(r, b), names if name in names.split(", ") else f"{names}, {name}")
            else:
                out.append((a, b, name))
        return out

    def settle(self):
        """Slide each resting camera's side edges off the bar's pills. A hero
        asks for its crop in desk pixels, and the pills move whenever the bar
        changes, so an edge that would cut through one goes to the nearest
        gap that stays clear while the camera rests. A view whose edges are
        clear is left exactly as asked. Stops when no gap is within NUDGE,
        or when the slide would cut a window or a drawer the hero asked to
        show whole. Moves are exempt while they travel."""
        rests: dict[tuple[float, float], list[tuple[float, float]]] = {}
        for i, (start, v) in enumerate(self.views):
            if v.y + v.h > BAR_Y:  # else the bar is out of the picture
                end = self.views[i + 1][0] if i + 1 < len(self.views) else self.loop
                rests.setdefault((v.x, v.w), []).append((start + (MOVE if i else 0.0), end))
        settled = {}
        for (x, w), spans in rests.items():
            pills = self.pills(spans)
            stops = [0.0, *(e for a, b, _ in pills for e in (a, b)), float(W)]
            gaps = [(a, b) for a, b in zip(stops[::2], stops[1::2]) if b > a]

            def places(edge: float) -> list[float]:
                if not any(a < edge < b for a, b, _ in pills):
                    return [edge]
                near = []
                for a, b in gaps:
                    pad = min(3.0, (b - a) / 2)
                    near.append(min(max(edge, a + pad), b - pad))
                return [e for e in near if abs(e - edge) <= NUDGE]

            pairs = [(l, r) for l in places(x) for r in places(x + w) if 0 < r - l <= CANVAS_W / MIN_ZOOM + 1e-6]
            if not pairs:
                cut = next(names for a, b, names in pills for e in (x, x + w) if a < e < b)
                sys.exit(f"herokit: the view {x:.1f} to {x + w:.1f} cuts through {cut}, with no clear gap within "
                         f"{NUDGE:.0f} px that keeps it {CANVAS_W / MIN_ZOOM:.0f} across or less; move the view")
            l, r = min(pairs, key=lambda p: abs(p[0] - x) + abs(p[1] - x - w))
            boxes = self.windows + [(p.x, max(d.w for _, d in p.looks), "the drawer") for p in self.panels]
            for bx, bw, name in boxes:
                if x <= bx and bx + bw <= x + w and not (l <= bx and bx + bw <= r):
                    sys.exit(f"herokit: the bar's pills put the view at {l:.1f} to {r:.1f} (it asks for {x:.1f} to "
                             f"{x + w:.1f}), which cuts {name} ({bx:.1f} to {bx + bw:.1f}); move one of them")
            settled[(x, w)] = (l, r - l)
        for i, (start, v) in enumerate(self.views):
            l, w = settled.get((v.x, v.w), (v.x, v.w))
            if v.y + v.h > BAR_Y and (l, w) != (v.x, v.w):
                self.views[i] = (start, View(l, v.y + v.h - w * CANVAS_H / CANVAS_W, w))

    def render(self) -> str:
        """The finished SVG."""
        self.settle()
        svg = self.svg
        content, svg.body = svg.body, []
        import apps  # the bar's media pill shows Tannoy's covers
        svg.add("<defs>" + WALLPAPER_DEFS + apps.tannoy_defs() + "".join(self.defs) + "</defs>")
        svg.add(f'<rect width="{CANVAS_W}" height="{CANVAS_H}" fill="{BG1}"/>')
        # The camera: everything on the desk moves with it.
        if len(self.views) == 1:
            v = self.views[0][1]
            svg.add(f'<g transform="scale({v.zoom:.5f}) translate({-v.x:.2f} {-v.y:.2f})">')
        else:
            samples = sorted({0.0, self.loop} | {s + MOVE * k / 10 for s, _ in self.views[1:] for k in range(11)})
            pts = []
            for t in samples:
                v = self.camera(t)
                pts.append((t, f"scale({v.zoom:.5f}) translate({-v.x:.2f}px, {-v.y:.2f}px)"))
            name = svg.keyframes("transform", pts)
            v = self.camera(self.still)
            svg.add(f'<g class="a" style="animation-name:{name};transform-origin:0 0" '
                    f'transform="scale({v.zoom:.5f}) translate({-v.x:.2f} {-v.y:.2f})">')
        wallpaper(svg)
        svg.body += content
        self.bar.draw(svg, self.touches)
        for p in self.panels:
            draw_panel(svg, p, self.still)
        svg.body += self.pressed
        svg.body += self.over
        svg.add("</g>")
        draw_ring(svg, 24, 24, RING)
        self._draw_cursor(svg)
        return svg.render(CANVAS_W, CANVAS_H, self.alt, made_by=self.made_by)

    def _draw_cursor(self, svg: Svg):
        rest = self.rest or (CANVAS_W * 0.62, CANVAS_H * 0.45)
        clicks = sorted(self.clicks, key=lambda c: c[0])
        pts = [(0.0, rest)]
        for t, p, _ in clicks:
            c = self.to_canvas(p, t)
            pts += [(t - 0.45, c), (t + 0.3, c)]
        pts.append((self.loop - 0.6, rest))
        for t, p, ripple in clicks:
            if not ripple:
                continue
            x, y = self.to_canvas(p, t)
            rip = svg.keyframes("transform", [(0, "scale(.3)"), (t, "scale(.3)"), (t + 0.45, "scale(1.7)"), (t + 0.46, "scale(.3)")])
            op = svg.keyframes("opacity", [(0, "0"), (t - 0.01, "0"), (t, ".9"), (t + 0.45, "0")])
            svg.add(f'<circle class="a" style="animation-name:{rip},{op};transform-box:fill-box;transform-origin:center" '
                    f'opacity="0" cx="{x:.1f}" cy="{y:.1f}" r="16" fill="none" stroke="{FROST}" stroke-width="2.5"/>')
        name = svg.keyframes("transform", [(t, f"translate({x:.1f}px, {y:.1f}px)") for t, (x, y) in pts])
        sx, sy = next((p for t, p in reversed(pts) if t <= self.still), rest)
        cursor = CURSOR
        if self.cursor_hidden:
            shown, t0 = [], 0.0
            for a, b in sorted(self.cursor_hidden):
                shown.append((t0, a))
                t0 = b
            shown.append((t0, self.loop))
            op = svg.keyframes("opacity", visible_points([s for s in shown if s[1] > s[0]], fade=0.03, loop=self.loop))
            cursor = (f'<g class="a" style="animation-name:{op}" opacity="{1 if at(shown, self.still) else 0}">'
                      f'{CURSOR}</g>')
        svg.add(f'<g class="a" style="animation-name:{name};animation-timing-function:cubic-bezier(.45,0,.25,1)" '
                f'transform="translate({sx:.1f} {sy:.1f})">{cursor}</g>')
