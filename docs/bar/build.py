#!/usr/bin/env python3
"""Draws the README's waybar: an animated hero, one strip per widget, and the
widget table in the README.

    python3 docs/bar/build.py            # this repo's pictures
    python3 docs/bar/build.py --heroes   # every app's README hero (heroes.py)

Reads the real bar (packages/waybar/.config/waybar/config.jsonc for the
pills, the module order and the window rewrites, style.css for the colors
and the padding), widgets.py for what each module shows, story.py for the
hero's timeline, and each app's own README hero for its panel (apps.py).
Writes:

- Pictures/bar/hero.svg: the animated hero (pure CSS animation, so GitHub
  plays it in an <img>; reduced motion gets a still with a drawer open).
- Pictures/bar/widgets/<module>.svg: each widget cycling through its states.
- The table between the `bar-widgets` markers in README.md.

The glyphs come from a Nerd Font subset embedded in each SVG, so the icons
are the same ones waybar draws. BAR_FONT picks the font file; the default is
JetBrains Mono Nerd Font Propo (OFL). Needs fontTools, and the apps checked
out beside dot-files (see apps.py).
"""


import html
import math
import re
import sys
from dataclasses import replace
from pathlib import Path

sys.dont_write_bytecode = True  # no __pycache__ next to widgets.py and story.py

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))

import bar  # noqa: E402
import heroes  # noqa: E402
import scenes  # noqa: E402
import suite  # noqa: E402
from bar import (  # noqa: E402
    ALL, ART, ART_PAD, BAR_CY, BAR_H, BAR_Y, CONFIG, CSS, DRAWERS, LEFT, PILL_LINE, RIGHT, W, H, Mod,
    draw_module_states, parse_jsonc,
)
from story import BEATS, DICTATED, LOOP, MOVE, ZOOM  # noqa: E402
from svgkit import (  # noqa: E402
    BG0, BG1, BOLD, CUT, DIM, FAINT, FG, FROST, GO, ORANGE, REG, VIOLET, WIN, WIN_BAR, WIN_LINE,
    Svg, at, esc, visible_points,
)

OUT = ROOT / "Pictures/bar"
README = ROOT / "README.md"

T = LOOP
STILL = 8.4  # the moment shown with reduced motion: Roundhouse's drawer
FADE = 0.24  # a caption coming or going
S = W / 1200  # captions and the cursor read at the size the old 1200 px hero had


# ------------------------------------------------------------------ the bar
# bar.py reads the real bar; the story gives each module its states.

# Each module's (and drawer's) states over the loop.
CHANGES: dict[str, list[tuple[float, str]]] = {m: [(0.0, ALL[m].w.default)] for m in ALL}
CHANGES.update({g: [(0.0, "closed")] for g in DRAWERS})
for b in BEATS:
    for m, s in b.set.items():
        if m in DRAWERS:
            if s not in ("open", "closed"):
                sys.exit(f"story.py: beat at {b.t}s sets {m} to {s!r}; a drawer is 'open' or 'closed'")
        elif m not in ALL:
            sys.exit(f"story.py: beat at {b.t}s sets {m}, which is not in the bar")
        elif s not in ALL[m].w.states:
            sys.exit(f"story.py: beat at {b.t}s sets {m} to {s!r}; widgets.py has {list(ALL[m].w.states)}")
        CHANGES[m].append((b.t, s))
for m, ch in CHANGES.items():
    ch.sort(key=lambda c: c[0])
    default = "closed" if m in DRAWERS else ALL[m].w.default
    if (m in DRAWERS or ALL[m].w.states) and ch[-1][1] != default:
        sys.exit(f"story.py: {m} ends the loop as {ch[-1][1]!r}; set it back to {default!r}")


BAR = bar.Timeline(CHANGES, T, STILL)
state_at, segments, layout, center = BAR.state_at, BAR.segments, BAR.layout, BAR.center
TIMES = BAR.times


# ------------------------------------------------------------------ camera

def ease(u: float) -> float:
    return u * u * (3 - 2 * u)


def clamp_cam(z: float, tx: float, ty: float):
    """Keeps the view inside the desktop."""
    return (z, min(0.0, max(W - W * z, tx)), min(0.0, max(H - H * z, ty)))


def frame_box(x0, y0, x1, y1, top=96, bottom=12, side=80):
    """The camera that fits a box under the caption, its bottom near the
    screen's bottom edge."""
    z = min(W / (x1 - x0 + 2 * side), (H - top - bottom) / (y1 - y0), 2.2)
    z = max(1.0, z)
    tx = W / 2 - (x0 + x1) / 2 * z
    ty = H - bottom - y1 * z
    if y0 * z + ty < top:
        ty = top - y0 * z
    return clamp_cam(z, tx, ty)


def cam_target(spec, t: float, panels: "Panels"):
    if isinstance(spec, str) and spec.startswith("panel:"):
        o = panels.opening(spec.split(":", 1)[1], t)
        p = panels.place(o)
        w, h = o.size()
        return frame_box(p.x, p.bottom - h, p.x + w, BAR_Y + BAR_H)
    zoom, focus = spec
    if focus is None or zoom <= 1.0:
        return (1.0, 0.0, 0.0)
    return clamp_cam(zoom, W / 2 - center(focus, t) * zoom, H / 2 - BAR_CY * zoom)


class Camera:
    def __init__(self, panels: "Panels"):
        self.moves = [(0.0, (1.0, 0.0, 0.0))]
        self.on_bar = [(0.0, False)]  # zoomed in on a module, not framing a panel
        for b in BEATS:
            if b.camera:
                self.moves.append((b.t, cam_target(b.camera, b.t + MOVE, panels)))
                self.on_bar.append((b.t, isinstance(b.camera, tuple) and b.camera[1] is not None and b.camera[0] > 1))

    def bar_zoom(self, t: float) -> bool:
        return [on for when, on in self.on_bar if when <= t][-1]

    def at(self, t: float):
        cur = self.moves[0][1]
        for start, target in self.moves[1:]:
            if t < start:
                break
            u = min(1.0, (t - start) / MOVE)
            k = ease(u)
            cur = tuple(c + (g - c) * k for c, g in zip(cur, target))
            if u < 1.0:
                return cur
        return cur

    def to_screen(self, x: float, y: float, t: float):
        z, tx, ty = self.at(t)
        return (x * z + tx, y * z + ty)


# ------------------------------------------------------------------ panels

class Panels:
    """Every opening of every panel, from the story's open/look/close beats."""

    def __init__(self):
        self.openings: list[scenes.Opening] = []
        now: dict[str, scenes.Opening] = {}
        for b in BEATS:
            closes = [b.close] if isinstance(b.close, str) else (b.close or [])
            for name in closes:
                if name not in now:
                    sys.exit(f"story.py: beat at {b.t}s closes {name}, which is not open")
                now.pop(name).t_close = b.t
            if b.open:
                name, key = b.open
                if name not in scenes.ANCHORS:
                    sys.exit(f"story.py: beat at {b.t}s opens {name}; scenes.ANCHORS has {list(scenes.ANCHORS)}")
                scenes.look(name, key)
                now[name] = scenes.Opening(name, b.via or scenes.ANCHORS[name], b.t, T, [(b.t, key)])
                self.openings.append(now[name])
            if b.look:
                name, key = b.look
                if name not in now:
                    sys.exit(f"story.py: beat at {b.t}s changes {name}'s look, but it is not open")
                scenes.look(name, key)
                now[name].looks.append((b.t, key))
        if now:
            sys.exit(f"story.py: {', '.join(now)} still open at the end of the loop; close it")

    def opening(self, name: str, t: float) -> scenes.Opening:
        """The opening of `name` that is open at t, or the next one."""
        for o in self.openings:
            if o.panel == name and o.t_close >= t - MOVE:
                return o
        sys.exit(f"story.py: the camera frames {name} at {t}s, but it does not open after that")

    def place(self, o: scenes.Opening) -> scenes.Place:
        w, h = o.size()
        if o.anchor is None:
            return scenes.place_window(W, BAR_Y - 70 - h, w, h)
        return scenes.place_above(center(o.anchor, o.t_open), BAR_Y, W, w)

    def hotspot(self, target: str, t: float):
        name, spot = target.split(":", 1)
        for o in self.openings:
            if o.panel == name and o.t_open <= t <= o.t_close:
                key = o.look_at(t - 0.01)
                lk = scenes.look(name, key)
                if spot not in lk.spots:
                    sys.exit(f"story.py: a click on {target} at {t}s; the {key!r} look has {list(lk.spots)}")
                return self.place(o).screen(lk, *lk.spots[spot])
        sys.exit(f"story.py: a click on {target} at {t}s, when that panel is not open")

    def beside(self, b, cam: "Camera") -> tuple[float, float]:
        """Where a click "outside" lands: on the desktop just beside the
        panel the beat closes, level with its middle and inside the
        picture, so the cursor does not cross the screen to close it."""
        names = [b.close] if isinstance(b.close, str) else (b.close or [])
        o = next((o for o in self.openings if o.panel in names and o.t_close == b.t), None)
        if o is None:
            sys.exit(f"story.py: a click outside at {b.t}s closes no panel; name the panel in close=")
        lk = scenes.look(o.panel, o.look_at(b.t - 0.01))
        pl = self.place(o)
        x0, y0 = cam.to_screen(pl.x, pl.bottom - lk.h, b.t)
        x1, y1 = cam.to_screen(pl.x + lk.w, pl.bottom, b.t)
        gap, edge = 90 * S, 60 * S
        y = min(max((y0 + y1) / 2, edge), cam.to_screen(0, BAR_Y, b.t)[1] - edge)
        left, right = x0 - gap, x1 + gap
        if left >= edge and (right > W - edge or x0 >= W - x1):
            return (left, y)
        if right <= W - edge:
            return (right, y)
        if max(x0, W - x1) >= 30 * S:  # a wide panel: the strip beside it
            return (x0 / 2, y) if x0 >= W - x1 else ((x1 + W) / 2, y)
        return (x0 + (x1 - x0) / 4, y0 / 2)  # wider than the picture: above it

    def draw(self, svg: Svg):
        for o in self.openings:
            scenes.panel(svg, o, self.place(o), STILL)

def code_line(svg: Svg, x, y, parts, size):
    for s, color in parts:
        svg.text(x, y, s, size, color)
        x += REG.width(s, size)


def window(svg: Svg, x, y, w, h, title):
    svg.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="12" fill="{WIN}" stroke="{WIN_LINE}"/>')
    svg.add(f'<path d="M{x},{y + 12} a12,12 0 0 1 12,-12 h{w - 24} a12,12 0 0 1 12,12 v22 h-{w} Z" fill="{WIN_BAR}"/>')
    svg.text(x + 18, y + 24, title, 15, DIM)


def draw_desktop(svg: Svg, typing: tuple[float, float] | None):
    svg.add(f'<rect width="{W}" height="{H}" fill="url(#bg)"/>')
    svg.add(f'<rect width="{W}" height="{H}" fill="url(#haze)"/>')
    # The editor, where dictation lands.
    fs, lh = 19, 35
    ex, ey, ew, eh = 104, 46, 1008, 860  # left of it, the ring
    window(svg, ex, ey, ew, eh, "~/Sites/ledger/src/retry.ts")
    K, Sg, N, F, C = VIOLET, GO, ORANGE, FROST, FAINT
    lines = [
        [("import", K), (" { sleep } ", FG), ("from", K), (' "./time"', Sg), (";", FG)],
        [],
        [("export async function", K), (" retry", F), ("<T>(", FG)],
        [("  run: () => Promise<T>,", FG)],
        [("  tries = ", FG), ("5", N), (",", FG)],
        [("): Promise<T> {", FG)],
        None,  # dictation lands here
        [("  for", K), (" (let i = ", FG), ("0", N), ("; ; i++) {", FG)],
        [("    try", K), (" {", FG)],
        [("      return await", K), (" run();", FG)],
        [("    } ", FG), ("catch", K), (" (err) {", FG)],
        [("      if", K), (" (i + ", FG), ("1", N), (" >= tries) ", FG), ("throw", K), (" err;", FG)],
        [("      await", K), (" sleep(", FG), ("2", N), (" ** i * ", FG), ("250", N), (");", FG)],
        [("    }", FG)],
        [("  }", FG)],
        [("}", FG)],
    ]
    y = ey + 84
    for i, parts in enumerate(lines):
        svg.text(ex + 28, y, f"{i + 1:>2}", fs, C)
        if parts is None:
            if typing:
                t0, t1 = typing
                # A letter at a time: a clip that grows smoothly slices them.
                line = "  " + DICTATED
                full = REG.width(line, fs) + 1
                typed, was = [(0, "0px"), (t0, "0px")], "0px"
                for n in range(3, len(line) + 1):
                    t, now = t0 + (t1 - t0) * (n - 2) / len(DICTATED), f"{REG.width(line[:n], fs):.1f}px"
                    typed += [(t, was), (t + CUT, now)]
                    was = now
                svg.add('<clipPath id="typed"><rect class="a" style="animation-name:'
                        + svg.keyframes("width", typed + [(T - 4, was), (T - 4 + CUT, "0px")])
                        + f'" x="{ex + 78}" y="{y - 20}" width="{full if t1 <= STILL else 0:.0f}" height="30"/></clipPath>')
                svg.add('<g clip-path="url(#typed)">')
                svg.text(ex + 78, y, "  " + DICTATED, fs, DIM)
                svg.add("</g>")
        elif parts:
            code_line(svg, ex + 78, y, parts, fs)
        y += lh
    # A terminal beside it.
    tx, ty, tw, th = 1144, 100, 600, 420
    window(svg, tx, ty, tw, th, "kitty")
    rows = [
        [("~/Sites/ledger", F), (" main ", VIOLET), ("❯", GO), (" pnpm test retry", FG)],
        [(" ✓ ", GO), ("retries five times", DIM)],
        [(" ✓ ", GO), ("backs off 250, 500, 1000 ms", DIM)],
        [(" ✓ ", GO), ("rethrows the last error", DIM)],
        [],
        [("Tests  ", DIM), ("3 passed", GO), (" (3)", DIM)],
        [],
        [("~/Sites/ledger", F), (" main ", VIOLET), ("❯", GO)],
    ]
    y = ty + 76
    for parts in rows:
        code_line(svg, tx + 22, y, parts, 18)
        y += 34


def read_time(name: str, words: str) -> float:
    """The least time a caption is up, its fades included."""
    return round(max(1.5, 0.6 + 0.1 * len(f"{name} {words}".split())), 1)


def draw_caption(svg: Svg, captions, cam: Camera, closes: list[float]):
    """Zoomed in on a module, a title card in the dimmed space above the
    bar; otherwise a pill at the top, over the desktop or above a panel.

    A caption goes with what it describes: when its panel closes, when the
    camera moves on, or after 4.2 s. One that follows straight on replaces it
    with a cut. Only the first and last of a run fade, the pill before its
    words and the words before the pill, so the words never mix with what is
    under them."""
    ends = []
    for i, (t, name, _) in enumerate(captions):
        for start, _ in cam.moves[1:]:
            if start - 1e-6 < t < start + MOVE - 1e-6:
                sys.exit(f"story.py: the caption at {t}s ({name}) comes while the camera moves; give it at {start + MOVE:.1f}s")
        # (the moment it is gone)
        ends.append(min([t + 4.2, T] + [s for s, _ in cam.moves[1:] if s > t] + [c + FADE for c in closes if c > t]
                        + [c[0] for c in captions[i + 1:i + 2]]))
    for i, (t, name, words) in enumerate(captions):
        end = ends[i]
        need = read_time(name, words)
        if end - t < need - 1e-6:
            sys.exit(f"story.py: the caption at {t}s ({name}: {words}) is up for {end - t:.1f}s; give it {need:.1f}s")
        follows = i > 0 and ends[i - 1] > t - 1e-6
        followed = i + 1 < len(captions) and end > captions[i + 1][0] - 1e-6

        def shown(late: float, early: float) -> str:
            """Fades in over the part of FADE after `late`, out by `early` before the end."""
            pts = [(0, "0"), (t, "0"), (t + CUT, "1")] if follows else [(0, "0"), (t + late, "0"), (t + FADE - early, "1")]
            pts += [(end, "1"), (end + CUT, "0")] if followed else [(end - FADE + early, "1"), (end - late, "0")]
            return (f'<g class="a" style="animation-name:{svg.keyframes("opacity", pts)}" '
                    f'opacity="{1 if t <= STILL < end else 0}">')

        z, _, ty = cam.at(t + MOVE)
        if cam.bar_zoom(t + 0.01):
            bar_top = BAR_Y * z + ty
            cy = bar_top / 2 + 10
            svg.add(shown(0, 0))
            svg.text(W / 2, cy - 10 * S, name, 34 * S, FROST, 700, "middle")
            svg.text(W / 2, cy + 30 * S, words, 20 * S, FG, 400, "middle")
        else:
            fs = 15 * S
            label = f"{name}  "
            width = BOLD.width(label, fs) + REG.width(words, fs) + 36 * S
            x0 = (W - width) / 2
            if x0 < RING_X + RING_R + 8 * S:
                sys.exit(f"story.py: the caption at {t}s ({name}: {words}) is so long it runs into the ring; shorten it")
            svg.add(shown(0, FADE / 2))
            svg.add(f'<rect x="{x0:.1f}" y="{18 * S:.1f}" width="{width:.1f}" height="{36 * S:.1f}" rx="{18 * S:.1f}" '
                    f'fill="#101216" stroke="#3b4048"/></g>')
            svg.add(shown(FADE / 2, 0))
            svg.text(x0 + 18 * S, 41 * S, label, fs, FROST, 700)
            svg.text(x0 + 18 * S + BOLD.width(label, fs), 41 * S, words, fs, FG)
        svg.add("</g>")


RING_R = 22 * S  # 32 px across where GitHub shows the hero, level with the caption pill
RING_X, RING_Y = 52.0, 36 * S  # in the gutter left of the editor


def draw_ring(svg: Svg):
    """Where the loop is: a ring at the top left that fills clockwise once
    over the tour, stands full for a moment on the desk at rest, then
    empties for the next time round. A still has no use for it."""
    r = 14.5 * S
    full = 2 * math.pi * r
    svg.css.append("@media (prefers-reduced-motion: reduce) { .ring { display: none; } }")
    done = T - 0.9
    fill = svg.keyframes("stroke-dashoffset", [(0.0, f"{full:.2f}px"), (done, "0px"), (T, "0px")])
    gone = svg.keyframes("opacity", [(0.0, "1"), (T - FADE, "1"), (T, "0")])
    svg.add(f'<g class="ring" transform="translate({RING_X:.1f} {RING_Y:.1f})" fill="none" stroke-width="{5.5 * S:.1f}">'
            f'<circle r="{RING_R:.1f}" fill="#101216" stroke="#3b4048" stroke-width="1"/>'
            f'<circle r="{r:.1f}" stroke="#343941"/>'
            f'<circle class="a" style="animation-name:{fill},{gone}" r="{r:.1f}" transform="rotate(-90)" stroke="{FROST}" '
            f'stroke-dasharray="{full:.2f}" stroke-dashoffset="{full:.2f}"/></g>')


def check_order():
    """The tour walks the bar left to right: no click on a module, and no
    panel, left of the one before it."""
    order = [m for e in LEFT + RIGHT for m in e.mods]
    last = None
    for b in BEATS:
        for m in (b.click, scenes.ANCHORS.get(b.open[0]) if b.open else None):
            if m not in order:
                continue
            if last and order.index(m) < order.index(last):
                sys.exit(f"story.py: the beat at {b.t}s goes back to {m}, left of {last}; the tour runs left to right")
            last = m


ALT = (
    "A Hyprland desktop under a floating waybar of frosted pills: workspaces with a glyph per open window, the window "
    "title, Tannoy's cover and song, a pill of lamps for the programs in the suite, the audio pill, the desk pill "
    "with its drawer arrow and the Timetable clock. The tour goes left to right. The Tannoy player slides out of the "
    "cover, and picking Chrome swaps the bar to a podcast. A build turns the Roundhouse lamp red; its drawer says "
    "memory is stalling, then memory frees and the lamp calms. The Switchyard board opens from its own signal, "
    "android waiting for memory until storefront finishes. The Waybill lamp turns amber when an agent files a "
    "decision; its drawer lists what waits on you with the decision's options as buttons, and a click on one "
    "rules and dims the lamp. "
    "An agent asks for a secret: broker's request window waits "
    "for a YubiKey touch while the Signal Box lamp turns to an amber key, then the Signal Box panel lists every live "
    "grant and Revoke all dims the lamp. The Tablet lamp opens a drawer that starts the work VPN, pulses amber "
    "through the web sign-in and turns frost; the drawer shows the tunnel held, then stale when nothing gets through, and Reconnect brings it "
    "back. Logbook's lamp turns frost when Chrome takes the mic; its drawer records the meeting on air while do not "
    "disturb crosses out Telegraph's bell and hides the song, marks a moment and stops, and the transcript is ready "
    "to copy; dictation types a comment into the editor. Tender's spark turns amber while the image quota resets; its "
    "drawer locks the paid API and lists what every call cost. Points' lamp moves "
    "to the headset when it comes on; its drawer mixes every app, then lists every output and input. Coupler's lamp "
    "turns amber on the headset's low battery, Connect in its drawer brings a soundbar in, and a right-click on the "
    "lamp warms the room with the key lights. A Telegraph popup arrives and the bell turns "
    "red for a failed build; its drawer lists what came in, and clearing the build calms the bell. Do not disturb on "
    "the bell hides the song, then Lineside's camera shows a new shot and its drawer opens on the day's shots. The "
    "desk drawer slides the quiet lamps and the power menu out of its arrow: Layover's moon opens the idle line, and "
    "a hold moves it into the bar in red; Daypress's leaf opens today's botanical wallpaper and its calendar; "
    "Concourse's clipboard opens the history and pastes a clip. The Timetable clock names the next meeting, its drawer "
    "starts a focus block, then the clock turns amber and red to join. A ring at the top left fills once over the tour."
)


class Cursor:
    """The pointer, in screen space. Between clicks it stays on what it last
    touched, zooming with the desktop around it, and leaves just in time for
    the next one: a slow drift across a long gap points at whatever it passes
    while the caption is about something else."""
    TRAVEL = 0.7  # seconds from one target to the next, when there is room
    REST = (W * 0.66, H * 0.42)

    def __init__(self, clicks, cam: Camera):
        self.cam = cam
        # (reaches the target, leaves it, where it is on screen when reached)
        self.stays = [(0.0, 0.3, self.REST)]
        for t, p, _ in clicks:
            self.stays.append((t - 0.5, t + 0.3, p))
        self.stays.append((T - 0.6, T, self.REST))
        for i, (a, b, p) in enumerate(self.stays[:-1]):
            self.stays[i] = (a, max(b, self.stays[i + 1][0] - self.TRAVEL), p)

    def leaves(self, t: float) -> float:
        """When it leaves the target it is on at t."""
        return next(b for a, b, _ in self.stays if a <= t <= b)

    def held(self, i: int, t: float) -> tuple[float, float]:
        """Stay i's target at t, moved by the camera since, on the picture."""
        a, _, (x, y) = self.stays[i]
        z, tx, ty = self.cam.at(a)
        x, y = self.cam.to_screen((x - tx) / z, (y - ty) / z, t)
        return (min(max(x, 8), W - 24), min(max(y, 8), H - 12))

    def at(self, t: float) -> tuple[float, float]:
        i = max(i for i, (a, _, _) in enumerate(self.stays) if a <= t + 1e-9)
        x, y = self.held(i, t)
        _, b, _ = self.stays[i]
        if t <= b or i + 1 == len(self.stays):
            return (x, y)
        a, _, (nx, ny) = self.stays[i + 1]
        k = ease((t - b) / (a - b))
        return (x + (nx - x) * k, y + (ny - y) * k)

    def points(self):
        times = {0.0, T}
        for (a, b, _), (n, _, _) in zip(self.stays, self.stays[1:]):
            times |= {a, b, n} | {b + (n - b) * k / 10 for k in range(11)}
        times |= {s + MOVE * k / 10 for s, _ in self.cam.moves[1:] for k in range(11)}
        last, out = -1.0, []
        for t in sorted(times):
            if t - last > 0.01:
                out.append((t, self.at(t)))
                last = t
        return out


def hero() -> str:
    svg = Svg(T)
    svg.css.append(scenes.css())
    BAR.overlap_check()
    check_order()
    panels = Panels()
    cam = Camera(panels)
    touched, clicks, captions, times = [], [], [], {}
    for b in BEATS:
        if b.scene:
            times.setdefault(b.scene, []).append(b.t)
        for target, ripple in ((b.click, True), (b.hover, False)):
            if target is None:
                continue
            if target == "outside":
                p = panels.beside(b, cam)
            elif isinstance(target, str) and target in ALL:
                touched.append((b.t, target))
                x, w = layout(b.t - 0.01)[0][target]
                if not w:
                    sys.exit(f"story.py: a click on {target} at {b.t}s, when it is not in the bar")
                p = cam.to_screen(x + w / 2, BAR_CY, b.t)
            elif isinstance(target, str) and ":" in target:
                p = cam.to_screen(*panels.hotspot(target, b.t), b.t)
            elif isinstance(target, str):
                sys.exit(f"story.py: beat at {b.t}s clicks {target}, which is not a module, a panel spot or 'outside'")
            else:
                p = target
            clicks.append((b.t, p, ripple))
        if b.caption:
            captions.append((b.t, *b.caption))
    # The cursor is on its target 0.5 s before the click and stays 0.3 s
    # after it, which leaves at least 0.2 s to travel (less is a teleport), with the picture still: a click whose approach overlaps the last
    # one, or that the camera is still moving under, reads as a twitch.
    for (t0, _, _), (t1, _, _) in zip(clicks, clicks[1:]):
        if t1 - 0.5 < t0 + 0.5 - 1e-6:
            sys.exit(f"story.py: the click at {t1}s comes {t1 - t0:.1f}s after the one at {t0}s; leave at least 1s")
    for t, _, _ in clicks:
        for start, _ in cam.moves[1:]:
            if t - 0.5 < start + MOVE - 1e-6 and start < t + 0.3 - 1e-6:
                sys.exit(f"story.py: the click at {t}s happens while the camera moves ({start}s to "
                         f"{start + MOVE:.1f}s); start the camera by {t - 0.5 - MOVE:.1f}s or click later")
    cursor = Cursor(clicks, cam)
    # A module is lit for as long as the cursor is on it: until it leaves, or
    # until a change in the bar moves the module out from under it.
    touches = []
    for t, m in touched:
        x, w = layout(t - 0.01)[0][m]
        on = lambda box: box[0] <= x + w / 2 <= box[0] + box[1]  # noqa: E731
        moved = [k for k in TIMES if k > t + 0.45 and not on(layout(k)[0][m])]
        touches.append((t, m, min([cursor.leaves(t), *moved])))
    one = lambda k: (times.get(k) or [None])[0]  # noqa: E731

    svg.add('<defs>'
            f'<linearGradient id="bg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{BG0}"/><stop offset="1" stop-color="{BG1}"/></linearGradient>'
            '<radialGradient id="haze" cx=".85" cy=".1" r=".7"><stop offset="0" stop-color="#88c0d0" stop-opacity=".08"/><stop offset="1" stop-color="#88c0d0" stop-opacity="0"/></radialGradient>'
            '<radialGradient id="warm" cx=".5" cy=".2" r=".9"><stop offset="0" stop-color="#ffd8a8" stop-opacity=".13"/><stop offset="1" stop-color="#ffd8a8" stop-opacity=".02"/></radialGradient>'
            '<filter id="shadow" x="-20%" y="-20%" width="140%" height="140%"><feDropShadow dx="0" dy="10" stdDeviation="14" flood-color="#000" flood-opacity=".5"/></filter>'
            + scenes.TOAST_DEFS + scenes.defs()
            + "</defs>")

    # Behind everything, for the edges the zoomed desktop does not cover.
    svg.add(f'<rect width="{W}" height="{H}" fill="{BG1}"/>')
    # Everything the camera moves.
    samples = sorted({0.0, T} | {s + MOVE * k / 10 for s, _ in cam.moves[1:] for k in range(11)})
    pts = []
    for t in samples:
        z, tx, ty = cam.at(t)
        pts.append((t, f"translate({tx:.2f}px, {ty:.2f}px) scale({z:.4f})"))
    move = svg.keyframes("transform", pts)
    z, tx, ty = cam.at(STILL)
    camera = (f'<g class="a" style="animation-name:{move};transform-origin:0 0" '
              f'transform="translate({tx:.2f} {ty:.2f}) scale({z:.4f})">')
    svg.add(camera)
    typing = (one("type"), one("type") + 1.4) if one("type") is not None else None
    draw_desktop(svg, typing)
    # The desktop dims as the camera closes in.
    dimmed = lambda t: f"{min(0.72, 0.72 * (cam.at(t)[0] - 1) / (ZOOM - 1)):.3f}"  # noqa: E731
    dim = svg.keyframes("opacity", [(t, dimmed(t)) for t in samples])
    svg.add(f'<rect class="a" style="animation-name:{dim}" opacity="{dimmed(STILL)}" x="-{W}" y="-{H}" width="{3 * W}" height="{2 * H + BAR_Y - 6}" fill="{BG1}"/>')
    # The room lights up with the key lights: the desktop, not the bar or the
    # panels, which are screens of their own. It stays put as the camera moves.
    if one("lights-on") is not None:
        on, off = one("lights-on"), one("lights-off") or T - 1
        name = svg.keyframes("opacity", visible_points([(on, off)], fade=0.5))
        svg.add(f'</g><rect class="a" style="animation-name:{name}" opacity="0" width="{W}" height="{H}" fill="url(#warm)"/>')
        svg.add(camera)
    BAR.draw(svg, touches)
    panels.draw(svg)
    # Telegraph's popup, top right where it puts them.
    if one("toast") is not None:
        gone = one("toast-dismiss") or one("toast") + 6
        scenes.toast(svg, W - 14 - scenes.TOAST_W, 14, one("toast"), gone, STILL)
    svg.add("</g>")

    draw_caption(svg, captions, cam, [o.t_close for o in panels.openings])
    draw_ring(svg)

    # The cursor and its clicks, in screen space.
    name = svg.keyframes("transform", [(t, f"translate({x:.1f}px, {y:.1f}px)") for t, (x, y) in cursor.points()])
    for t, (x, y), ripple in clicks:
        if not ripple:
            continue
        rip = svg.keyframes("transform", [(0, "scale(.3)"), (t, "scale(.3)"), (t + 0.45, "scale(1.7)"), (t + 0.46, "scale(.3)")])
        op = svg.keyframes("opacity", [(0, "0"), (t - 0.01, "0"), (t, ".9"), (t + 0.45, "0")])
        svg.add(f'<circle class="a" style="animation-name:{rip},{op};transform-box:fill-box;transform-origin:center" opacity="0" '
                f'cx="{x:.1f}" cy="{y:.1f}" r="{16 * S:.1f}" fill="none" stroke="{FROST}" stroke-width="{2.5 * S:.1f}"/>')
    sx, sy = cursor.at(STILL)
    svg.add(f'<g class="a" style="animation-name:{name}" transform="translate({sx:.1f} {sy:.1f})">'
            f'<path transform="scale({S:.3f})" d="M0,0 L0,22 L6,17 L10,26 L14,24 L10,15 L18,15 Z" fill="#eceff4" '
            'stroke="#1d2024" stroke-width="1.4" stroke-linejoin="round"/></g>')
    return svg.render(W, H, ALT)


# ------------------------------------------------------------------ strips

STRIP_STEP = 1.6


def with_parts(m: Mod) -> Mod:
    """A module drawn as one widget with its "#name" parts (the lit key
    lights beside the drawer): each state shows whichever part prints it."""
    parts = [m.w] + [p.w for p in ALL.values() if p.name.split("#", 1)[0] == m.name and p is not m]
    states = {
        s: next((p.states[s] for p in parts if s in p.states and any(p.states[s].frames)), st)
        for s, st in m.w.states.items()
    }
    out = Mod(m.name, replace(m.w, states=states))
    return out


def own_widgets() -> list[Mod]:
    """The right side's custom modules with a strip and a table row each;
    "#name" parts are drawn inside their module's strip instead, and the
    handle and the cover belong to their pills."""
    right = [m for e in RIGHT for m in e.mods]
    return [with_parts(ALL[m]) for m in right if ALL[m].w.kind == "custom" and "#" not in m and ALL[m].w.what]


def strip(m: Mod):
    states = [s for s, st in m.w.states.items() if any(st.frames)]
    if not states:
        return None
    loop = STRIP_STEP * len(states) if len(states) > 1 else T
    timeline = [(i * STRIP_STEP, (i + 1) * STRIP_STEP, s) for i, s in enumerate(states)] if len(states) > 1 else [(0.0, loop, states[0])]
    arts = any(m.w.states[s].art for s in states)
    art_w = ART_PAD + ART if arts else 0.0
    width = max(m.lpad(s) + m.text_width(s) + CSS.pad(f"#{m.css}")[1] for s in states) + art_w + 8
    height = BAR_H + 8
    svg = Svg(loop)
    defs = scenes.apps.tannoy_defs() if arts else ""
    svg.add(f"<defs>{defs}</defs>")
    # Opaque: the pill's own color is see-through for the wallpaper, and a
    # README can be white behind it.
    svg.add(f'<rect x=".5" y=".5" width="{width - 1:.1f}" height="{height - 1}" rx="12" fill="{CSS.defines["bar"]}" stroke="{PILL_LINE}"/>')
    if arts:
        for art in sorted({m.w.states[s].art for s in states} - {None}):
            ivs = [(a, b) for a, b, s in timeline if m.w.states[s].art == art]
            name = svg.keyframes("opacity", visible_points(ivs, loop=loop))
            svg.add(f'<g class="a" style="animation-name:{name}" opacity="{1 if at(ivs, 0.0) else 0}">'
                    f'<use href="#{art}" x="{4 + ART_PAD:.1f}" y="{4 + (BAR_H - ART) / 2:.1f}" width="{ART}" height="{ART}"/></g>')
    draw_module_states(svg, m, 4, 4, timeline, loop, 0.0, art_w=art_w)
    return svg.render(round(width, 1), height, f"{m.w.name}: " + ", ".join(states), scale=1.5)


# The apps that describe themselves in a suite.toml, in the bar's order.
SUITE = suite.in_bar_order(suite.load(), [m for e in LEFT + RIGHT for m in e.mods])
SUITE_REPO = {a.module: a.repo for a in SUITE}


def widget_table() -> str:
    """The widget table. An app's name links to its repo (from its
    suite.toml); a script's to the script."""
    rows = ["| | Widget | What it does | Needs |", "|---|---|---|---|"]
    for m in own_widgets():
        slug = m.name.split("/")[-1]
        rows.append(
            f'| <img src="Pictures/bar/widgets/{slug}.svg" height="36" alt="{esc(m.w.name)}"> '
            f"| [{m.w.name}]({SUITE_REPO.get(m.name, m.w.source)}) | {m.w.what} | {m.w.needs} |"
        )
    return "\n".join(rows) + "\n"


def readme() -> str:
    """README.md with every generated block brought up to date."""
    own = own_widgets()
    apps = [m for m in own if m.name in SUITE_REPO]
    scripts = [m for m in own if m.name not in SUITE_REPO and m.w.source.endswith(".sh")]
    others = [m.w.name[0].lower() + m.w.name[1:] for m in own if m not in apps and m not in scripts]
    toured = all(any(a.module in b.set or b.click == a.module for b in BEATS) for a in SUITE)
    text = README.read_text(encoding="utf-8")
    for name, body in [
        ("bar-widgets", widget_table()),
        ("suite-summary", suite.summary(SUITE, len(own), len(scripts), others, toured)),
        ("suite", suite.section(SUITE)),
    ]:
        out = suite.replace_block(text, name, body)
        if out is None:
            print(f"README.md has no {name} markers; skipped it")
        else:
            text = out
    # The hero's alt text is what the hero says about itself.
    alt = html.escape(ALT)
    return re.sub(r'(<img src="Pictures/bar/hero\.svg"[^>]* alt=")[^"]*', lambda m: m[1] + alt, text, count=1)


def pictures() -> dict[Path, str]:
    """Every generated picture, by path."""
    out = {OUT / "hero.svg": hero()}
    for m in own_widgets():
        s = strip(m)
        if s:
            out[OUT / "widgets" / f"{m.name.split('/')[-1]}.svg"] = s
    return out


def check():
    """`build.py --check`: writes nothing, says what has drifted."""
    errors, warnings = suite.problems(SUITE, CONFIG, BEATS, parse_jsonc, readme())
    e, w = heroes.problems()
    errors += e
    warnings += w
    drawn = pictures()
    stale = [p for p, s in drawn.items() if not p.exists() or p.read_text(encoding="utf-8") != s]
    stale += [p for p in (OUT / "widgets").glob("*.svg") if p not in drawn]
    for p in sorted(stale):
        errors.append(f"{p.relative_to(ROOT)} is not what the bar looks like now; run python3 docs/bar/build.py")
    for w in warnings:
        print(f"warning: {w}")
    for e in errors:
        print(f"error: {e}", file=sys.stderr)
    sys.exit(1 if errors else 0)


def main():
    if "--check" in sys.argv[1:]:
        check()
    if "--heroes" in sys.argv[1:]:
        sys.exit(heroes.redraw())
    (OUT / "widgets").mkdir(parents=True, exist_ok=True)
    drawn = pictures()
    for path, svg in drawn.items():
        path.write_text(svg, encoding="utf-8")
    keep = {p for p in drawn if p.parent.name == "widgets"}
    for old in (OUT / "widgets").glob("*.svg"):
        if old not in keep:
            old.unlink()
    README.write_text(readme(), encoding="utf-8")
    size = (OUT / "hero.svg").stat().st_size // 1024
    print(f"wrote Pictures/bar/hero.svg ({size} KB) and {len(keep)} widget strips")
    missing = REG.missing | BOLD.missing
    if missing:
        print("glyphs the font does not have: " + " ".join(f"U+{ord(c):04X}" for c in sorted(missing)))


if __name__ == "__main__":
    main()
