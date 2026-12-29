#!/usr/bin/env python3
"""Draws the README's Gantry bar: a fast zoomed-in tour banner, one strip per
widget, the widget table, and the collapsible walkthroughs section in README.md.

    python3 docs/bar/build.py            # this repo's pictures
    python3 docs/bar/build.py --heroes   # every app's README hero (heroes.py)

Reads the real bar (packages/gantry/.config/gantry/gantry.toml plus Gantry's
palette, layout, and quiet-drawer specs from ~/Sites/gantry), widgets.py for
what each module shows, and story.py for the banner's timeline.
Writes:

- Pictures/bar/hero.svg: the animated wide banner (pure CSS animation, so
  GitHub plays it in an <img>; reduced motion gets a still of the full bar).
- Pictures/bar/widgets/<module>.svg: each widget cycling through its states.
- The generated blocks (`bar-widgets`, `bar-walkthroughs`, `suite-summary`,
  `suite`) and hero alt text in README.md.

The glyphs come from a Nerd Font subset embedded in each SVG, so the icons
match what Gantry draws. BAR_FONT picks the font file; the default is
JetBrains Mono Nerd Font Propo (OFL). Needs fontTools, and the apps checked
out beside dot-files (see apps.py).
"""


import html
import os
import re
import sys
from dataclasses import replace
from pathlib import Path

sys.dont_write_bytecode = True  # no __pycache__ next to widgets.py and story.py

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
_hk = os.environ.get("HEROKIT") or str(Path(os.environ.get("BAR_APPS", ROOT.parent)) / "herokit")
if Path(_hk).is_dir() and _hk not in sys.path:
    sys.path.insert(0, _hk)
import herokit  # noqa: E402,F401  # registers bar, svgkit, widgets

import apps  # noqa: E402
import bar  # noqa: E402
import heroes  # noqa: E402
import suite  # noqa: E402
from bar import (  # noqa: E402
    ALL, BAR_H, BAR_Y, CONFIG, CSS, DRAWERS, LEFT, PILL_LINE, RIGHT, W, H, Mod,
    draw_module_states,
)
from story import BEATS, LOOP, MOVE  # noqa: E402
from svgkit import (  # noqa: E402
    BG0, BG1, BOLD, CUT, DIM, FAINT, FG, FROST, GO, ORANGE, REG, VIOLET, WIN, WIN_BAR, WIN_LINE,
    RING_R, Svg, draw_ring, esc,
)

OUT = ROOT / "Pictures/bar"
README = ROOT / "README.md"

T = LOOP
VIEW_H = 460
STILL = 0.5  # the moment shown with reduced motion: full bar with intro caption
FADE = 0.22  # a caption coming or going
S = W / 1200  # captions read at the size the 1200 px heroes use
DIM_ALPHA = 0.88

PULSE_CSS = (
    ".pulse { animation: pulse 1.4s ease-in-out infinite; }\n"
    "@keyframes pulse { 0%, 100% { opacity: 1; } 50% { opacity: .35; } }\n"
    "@media (prefers-reduced-motion: reduce) { .pulse { animation: none !important; } }"
)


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


def clamp_cam(z: float, tx: float):
    """Keeps the view within the desktop width and pins the bottom edge to VIEW_H."""
    return (z, min(0.0, max(W - W * z, tx)), VIEW_H - H * z)


def cam_target(spec, t: float):
    zoom, focus = spec
    if focus is None or zoom <= 1.0:
        return clamp_cam(1.0, 0.0)
    return clamp_cam(zoom, W / 2 - center(focus, t) * zoom)


class Camera:
    def __init__(self):
        self.moves = [(0.0, clamp_cam(1.0, 0.0))]
        self.dims = [(0.0, 0.0)]
        self.cards = [(0.0, False)]
        for b in BEATS:
            if b.camera is not None:
                target = cam_target(b.camera, b.t + MOVE)
                z = target[0]
                is_card = z > 1.0 or b.card
                self.moves.append((b.t, target))
                self.dims.append((b.t, DIM_ALPHA if is_card else 0.0))
                self.cards.append((b.t, is_card))
            elif b.card:
                self.cards.append((b.t, True))

    def is_card(self, t: float) -> bool:
        return [on for when, on in self.cards if when <= t][-1]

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

    def dim_at(self, t: float) -> float:
        cur = self.dims[0][1]
        for start, target in self.dims[1:]:
            if t < start:
                break
            u = min(1.0, (t - start) / MOVE)
            k = ease(u)
            cur = cur + (target - cur) * k
            if u < 1.0:
                return cur
        return cur


# ------------------------------------------------------------------ desktop

def code_line(svg: Svg, x, y, parts, size):
    for s, color in parts:
        svg.text(x, y, s, size, color)
        x += REG.width(s, size)


def window(svg: Svg, x, y, w, h, title):
    svg.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="12" fill="{WIN}" stroke="{WIN_LINE}"/>')
    svg.add(f'<path d="M{x},{y + 12} a12,12 0 0 1 12,-12 h{w - 24} a12,12 0 0 1 12,12 v22 h-{w} Z" fill="{WIN_BAR}"/>')
    svg.text(x + 18, y + 24, title, 15, DIM)


def draw_desktop(svg: Svg):
    svg.add(f'<rect width="{W}" height="{H}" fill="url(#bg)"/>')
    svg.add(f'<rect width="{W}" height="{H}" fill="url(#haze)"/>')
    # Editor window, sized to sit cleanly inside the bottom 460 px banner strip.
    fs, lh = 18, 32
    ex, ey, ew, eh = 104, 718, 1008, 302
    window(svg, ex, ey, ew, eh, "~/Sites/ledger/src/retry.ts")
    K, Sg, N, F, C = VIOLET, GO, ORANGE, FROST, FAINT
    lines = [
        [("export async function", K), (" retry", F), ("<T>(run: () => Promise<T>, tries = ", FG), ("5", N), ("): Promise<T> {", FG)],
        [("  for", K), (" (let i = ", FG), ("0", N), ("; ; i++) {", FG)],
        [("    try", K), (" {", FG)],
        [("      return await", K), (" run();", FG)],
        [("    } ", FG), ("catch", K), (" (err) {", FG)],
        [("      if", K), (" (i + ", FG), ("1", N), (" >= tries) ", FG), ("throw", K), (" err;", FG)],
        [("      await", K), (" sleep(", FG), ("2", N), (" ** i * ", FG), ("250", N), (");", FG)],
    ]
    y = ey + 68
    for i, parts in enumerate(lines, start=3):
        svg.text(ex + 26, y, f"{i:>2}", fs, C)
        code_line(svg, ex + 74, y, parts, fs)
        y += lh
    # Terminal beside it.
    tx, ty, tw, th = 1144, 732, 672, 288
    window(svg, tx, ty, tw, th, "kitty")
    rows = [
        [("~/Sites/ledger", F), (" main ", VIOLET), ("❯", GO), (" pnpm test retry", FG)],
        [(" ✓ ", GO), ("retries five times", DIM)],
        [(" ✓ ", GO), ("backs off 250, 500, 1000 ms", DIM)],
        [(" ✓ ", GO), ("rethrows the last error", DIM)],
        [],
        [("Tests  ", DIM), ("3 passed", GO), (" (3)", DIM)],
    ]
    y = ty + 64
    for parts in rows:
        code_line(svg, tx + 22, y, parts, 17)
        y += 31


# ------------------------------------------------------------------ spotlight

def draw_spotlights(svg: Svg, spots: list[tuple[float, float, str]]):
    """A frost accent bar and downward caret above the focused module."""
    for t_start, t_end, mod in spots:
        x, w = layout(t_start)[0][mod]
        if w <= 0:
            continue
        cx = x + w / 2
        pts = [
            (0.0, "0"),
            (max(0.0, t_start - 0.15), "0"),
            (t_start, "1"),
            (max(t_start, t_end - 0.18), "1"),
            (t_end, "0"),
        ]
        op = svg.keyframes("opacity", pts)
        on = 1 if t_start <= STILL < t_end else 0
        bar_w = max(6.0, w - 4)
        svg.add(
            f'<g class="a" style="animation-name:{op}" opacity="{on}">'
            f'<rect x="{x + 2:.1f}" y="{BAR_Y - 5.5:.1f}" width="{bar_w:.1f}" height="2.0" rx="1.0" fill="{FROST}"/>'
            f'<polygon points="{cx - 4.0:.1f},{BAR_Y - 12.0:.1f} {cx + 4.0:.1f},{BAR_Y - 12.0:.1f} {cx:.1f},{BAR_Y - 7.0:.1f}" fill="{FROST}"/>'
            f'</g>'
        )


# ------------------------------------------------------------------ captions

def read_time(name: str, words: str) -> float:
    """The least time a caption is up, its fades included."""
    return round(max(1.5, 0.6 + 0.1 * len(f"{name} {words}".split())), 1)


def draw_caption(svg: Svg, captions, cam: Camera):
    """A centered title card over the dimmed backdrop when zoomed or on the
    closing card; otherwise a top pill beside the progress ring."""
    ends = []
    for i, (t, name, _) in enumerate(captions):
        for start, _ in cam.moves[1:]:
            if start - 1e-6 < t < start + MOVE - 1e-6:
                sys.exit(f"story.py: the caption at {t}s ({name}) comes while the camera moves; give it at {start + MOVE:.1f}s")
        ends.append(min([t + 4.2, T] + [s for s, _ in cam.moves[1:] if s > t] + [c[0] for c in captions[i + 1:i + 2]]))
    for i, (t, name, words) in enumerate(captions):
        end = ends[i]
        need = read_time(name, words)
        if end - t < need - 1e-6:
            sys.exit(f"story.py: the caption at {t}s ({name}: {words}) is up for {end - t:.1f}s; give it {need:.1f}s")
        follows = i > 0 and ends[i - 1] > t - 1e-6
        followed = i + 1 < len(captions) and end > captions[i + 1][0] - 1e-6

        def shown(late: float, early: float) -> str:
            pts = [(0, "0"), (t, "0"), (t + CUT, "1")] if follows else [(0, "0"), (t + late, "0"), (t + FADE - early, "1")]
            pts += [(end, "1"), (end + CUT, "0")] if followed else [(end - FADE + early, "1"), (end - late, "0")]
            return (f'<g class="a" style="animation-name:{svg.keyframes("opacity", pts)}" '
                    f'opacity="{1 if t <= STILL < end else 0}">')

        z, _, ty = cam.at(t + 0.01)
        if cam.is_card(t + 0.01):
            bar_top = BAR_Y * z + ty
            cy = (bar_top - 34) / 2 if z > 1.0 else bar_top / 2
            svg.add(shown(0, 0))
            svg.text(W / 2, cy - 14, name, 34 * S, FROST, 700, "middle")
            svg.text(W / 2, cy + 36, words, 20 * S, FG, 400, "middle")
        else:
            fs = 15 * S
            label = f"{name}  "
            width = BOLD.width(label, fs) + REG.width(words, fs) + 36 * S
            x0 = (W - width) / 2
            if x0 < RING_X + (RING_R + 8) * S:
                sys.exit(f"story.py: the caption at {t}s ({name}: {words}) is so long it runs into the ring; shorten it")
            svg.add(shown(0, FADE / 2))
            svg.add(f'<rect x="{x0:.1f}" y="26" width="{width:.1f}" height="56" rx="28" '
                    f'fill="#101216" stroke="#3b4048"/></g>')
            svg.add(shown(FADE / 2, 0))
            svg.text(x0 + 18 * S, 62.5, label, fs, FROST, 700)
            svg.text(x0 + 18 * S + BOLD.width(label, fs), 62.5, words, fs, FG)
        svg.add("</g>")


# Progress ring at the top left, aligned vertically with the intro caption pill.
RING_X, RING_Y = 56.0, 54.0


def check_order():
    """The tour walks the bar left to right: no focused module left of the one before it."""
    order = [m for e in LEFT + RIGHT for m in e.mods]
    last = None
    for b in BEATS:
        m = b.focus
        if m not in order:
            continue
        if last and order.index(m) < order.index(last):
            sys.exit(f"story.py: the beat at {b.t}s goes back to {m}, left of {last}; the tour runs left to right")
        last = m


ALT = (
    "A zoomed-in tour of a floating 38 px Gantry status bar of frosted pills on a Niri desktop. "
    "Starting from the full bar, the camera zooms in and glides left to right with a frost spotlight caret "
    "above each module: scrolling-tape workspaces with app glyphs and the window title, Tannoy, Roundhouse, "
    "Switchyard, Waybill, Signal Box, Tablet, Logbook, Tender, Points, Coupler, Telegraph, Lineside, "
    "Layover, Daypress and Concourse in the quiet drawer, and the Timetable clock with its day-strip ribbon. "
    "It zooms back out to a closing card noting that individual app walkthroughs are expandable below. "
    "A ring at the top left fills once over the loop."
)


def hero() -> str:
    svg = Svg(T)
    svg.css.append(PULSE_CSS)
    BAR.overlap_check()
    check_order()
    cam = Camera()
    touched, spots, captions = [], [], []
    for b in BEATS:
        if b.focus is not None:
            if b.focus not in ALL:
                sys.exit(f"story.py: beat at {b.t}s focuses {b.focus}, which is not in the bar")
            t_end = min([T] + [s for s, _ in cam.moves[1:] if s > b.t])
            x, w = layout(b.t)[0][b.focus]
            if not w:
                sys.exit(f"story.py: beat at {b.t}s focuses {b.focus}, when it is not in the bar")
            touched.append((b.t, b.focus, t_end - 0.12))
            spots.append((b.t, t_end, b.focus))
        if b.caption:
            captions.append((b.t, *b.caption))

    svg.add('<defs>'
            f'<linearGradient id="bg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{BG0}"/><stop offset="1" stop-color="{BG1}"/></linearGradient>'
            '<radialGradient id="haze" cx=".85" cy=".1" r=".7"><stop offset="0" stop-color="#88c0d0" stop-opacity=".08"/><stop offset="1" stop-color="#88c0d0" stop-opacity="0"/></radialGradient>'
            + apps.tannoy_defs()
            + "</defs>")

    # Behind everything, for the edges the zoomed desktop does not cover.
    svg.add(f'<rect width="{W}" height="{VIEW_H}" fill="{BG1}"/>')
    # Everything the camera moves.
    samples = sorted({0.0, T} | {s + MOVE * k / 10 for s, _ in cam.moves[1:] for k in range(11)})
    pts = []
    for t in samples:
        z, tx, ty = cam.at(t)
        pts.append((t, f"translate({tx:.2f}px, {ty:.2f}px) scale({z:.4f})"))
    move = svg.keyframes("transform", pts)
    z, tx, ty = cam.at(STILL)
    svg.add(f'<g class="a" style="animation-name:{move};transform-origin:0 0" '
            f'transform="translate({tx:.2f} {ty:.2f}) scale({z:.4f})">')
    draw_desktop(svg)
    # The desktop dims as the camera closes in and on the closing card.
    dim = svg.keyframes("opacity", [(t, f"{cam.dim_at(t):.3f}") for t in samples])
    svg.add(f'<rect class="a" style="animation-name:{dim}" opacity="{cam.dim_at(STILL):.3f}" '
            f'x="-{W}" y="-{H}" width="{3 * W}" height="{H + BAR_Y - 6}" fill="{BG1}"/>')
    BAR.draw(svg, touched)
    draw_spotlights(svg, spots)
    svg.add("</g>")

    draw_caption(svg, captions, cam)
    draw_ring(svg, RING_X, RING_Y, S)
    return svg.render(W, VIEW_H, ALT)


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
    states = [s for s, st in m.w.states.items() if any(st.frames) or st.art]
    if not states:
        return None
    loop = STRIP_STEP * len(states) if len(states) > 1 else T
    timeline = [(i * STRIP_STEP, (i + 1) * STRIP_STEP, s) for i, s in enumerate(states)] if len(states) > 1 else [(0.0, loop, states[0])]
    arts = any(m.w.states[s].art for s in states)
    width = max(m.width_for(s) for s in states) + 8
    height = BAR_H + 8
    svg = Svg(loop)
    defs = apps.tannoy_defs() if arts else ""
    svg.add(f"<defs>{defs}</defs>")
    svg.add(f'<rect x=".5" y=".5" width="{width - 1:.1f}" height="{height - 1}" rx="12" fill="{CSS.defines["bar"]}" stroke="{PILL_LINE}"/>')
    draw_module_states(svg, m, 4, 4, timeline, loop, 0.0, win_w=width - 8)
    return svg.render(round(width, 1), height, f"{m.w.name}: " + ", ".join(states), scale=1.5)


# The apps that describe themselves in a suite.toml, in the bar's order.
SUITE = suite.in_bar_order(suite.load(), [m for e in LEFT + RIGHT for m in e.mods])
SUITE_REPO = {a.module: a.repo for a in SUITE}


def app_repo_map(mods) -> dict[str, str]:
    out = dict(SUITE_REPO)
    for m in mods:
        if m.name in out:
            continue
        for pfx, repo in SUITE_REPO.items():
            if m.name.startswith(f"{pfx}-"):
                out[m.name] = repo
                break
    return out


def widget_table() -> str:
    """The widget table. An app's name links to its repo (from its
    suite.toml); a script's to the script."""
    own = own_widgets()
    repos = app_repo_map(own)
    rows = ["| | Widget | What it does | Needs |", "|---|---|---|---|"]
    for m in own:
        slug = m.name.split("/")[-1]
        rows.append(
            f'| <img src="Pictures/bar/widgets/{slug}.svg" height="36" alt="{esc(m.w.name)}"> '
            f"| [{m.w.name}]({repos.get(m.name, m.w.source)}) | {m.w.what} | {m.w.needs} |"
        )
    return "\n".join(rows) + "\n"


def readme() -> str:
    """README.md with every generated block brought up to date."""
    own = own_widgets()
    repos = app_repo_map(own)
    apps_list = [m for m in own if m.name in repos]
    scripts = [m for m in own if m.name not in repos and m.w.source.endswith(".sh")]
    others = [m.w.name[0].lower() + m.w.name[1:] for m in own if m not in apps_list and m not in scripts]
    toured = all(any(a.module in b.set or b.focus == a.module for b in BEATS) for a in SUITE)
    text = README.read_text(encoding="utf-8")
    for name, body in [
        ("bar-widgets", widget_table()),
        ("bar-walkthroughs", suite.walkthroughs(SUITE)),
        ("suite-summary", suite.summary(SUITE, len(own), len(scripts), others, toured, app_widgets=len(apps_list))),
        ("suite", suite.section(SUITE, app_widgets=len(apps_list))),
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
    """Every generated picture, by path, and the bar's module list, which
    suite.screenshot reads at the commit that last retook desktop.png."""
    out = {OUT / "hero.svg": hero(), suite.MODULES: suite.modules_text(CONFIG)}
    for m in own_widgets():
        s = strip(m)
        if s:
            out[OUT / "widgets" / f"{m.name.split('/')[-1]}.svg"] = s
    return out


def check():
    """`build.py --check`: writes nothing, says what has drifted."""
    errors, warnings = suite.problems(SUITE, CONFIG, BEATS, readme())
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
