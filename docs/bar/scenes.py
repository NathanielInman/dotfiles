"""The panels the bar opens, and the other effects the story can start.

Every panel is drawn by its own app (apps.py runs the panel part of each
app's README hero), so this file only says which states the tour shows
(`LOOKS`), where each panel springs out of (`ANCHORS`), and how a panel
opens, changes state and closes on screen.

A panel is placed above the module that opened it, at the app's real
size, anchored at its bottom edge like the GTK layer surfaces are: a
taller state grows upward.
"""

from dataclasses import dataclass, replace
from functools import cache

import apps
from herokit.scene import Placed, draw_panel
from svgkit import FROST, Svg, fit, visible_points

PULSE_CSS = (
    ".pulse { animation: pulse 1.4s ease-in-out infinite; }\n"
    "@keyframes pulse { 0%, 100% { opacity: 1; } 50% { opacity: .35; } }\n"
    "@media (prefers-reduced-motion: reduce) { .pulse { animation: none !important; } }"
)

# The module each panel springs out of. None: the panel is a window of
# its own, centered on the desk (broker's request window).
ANCHORS = {
    "roundhouse": "custom/roundhouse",
    "switchyard": "custom/switchyard",
    "signalbox": "custom/broker",
    "request": None,
    "tannoy": "image#tannoy-art",
    "logbook": "custom/logbook",
    "timetable": "custom/timetable",
    "tablet": "custom/tablet",
    "waybill": "custom/waybill",
    "layover": "custom/layover",
    "daypress": "custom/daypress",
    "tender": "custom/tender",
    "points": "custom/points",
    "coupler": "custom/coupler",
    "telegraph": "custom/telegraph",
    "lineside": "custom/lineside",
    "concourse": "custom/concourse",
}

# The states the tour shows, by panel. Each is a function so an app is
# only read when the story uses it.
LOOKS = {
    "roundhouse": {
        "act": lambda: apps.roundhouse("act"),
        "calm": lambda: apps.roundhouse("calm"),
    },
    "switchyard": {
        "build": lambda: apps.switchyard("build"),
        "held": lambda: apps.switchyard("held"),
        "done": lambda: apps.switchyard("done"),
    },
    "signalbox": {
        "live": lambda: apps.signal_box("live"),
        "register": lambda: apps.signal_box("register"),
        "empty": lambda: apps.signal_box("empty"),
    },
    "request": {
        "ask": lambda: apps.request_window(False),
        "granted": lambda: apps.request_window(True),
    },
    "tannoy": {
        "song": lambda: apps.tannoy("song"),
        "podcast": lambda: apps.tannoy("pod", picked=True),
    },
    "logbook": {k: (lambda k=k: apps.logbook(k)) for k in ("mic", "onair", "marked", "transcribing", "ready")},
    "tablet": {k: (lambda k=k: apps.tablet(k)) for k in ("off", "signin", "held", "stale", "reconnected", "checks")},
    "waybill": {k: (lambda k=k: apps.waybill(k)) for k in ("asked", "ruled")},
    "layover": {k: (lambda k=k: apps.layover(k)) for k in ("now", "held", "hacks", "history")},
    "daypress": {k: (lambda k=k: apps.daypress(k)) for k in ("today", "calendar", "catalog")},
    "tender": {k: (lambda k=k: apps.tender(k)) for k in ("cooldown", "held", "api", "locked", "ledger")},
    "points": {k: (lambda k=k: apps.points(k)) for k in ("mixer", "devices")},
    "coupler": {k: (lambda k=k: apps.coupler(k)) for k in ("low", "joined", "dark", "lit")},
    "telegraph": {k: (lambda k=k: apps.telegraph(k)) for k in ("open", "cleared", "history")},
    "lineside": {k: (lambda k=k: apps.lineside(k)) for k in ("open", "week", "asking")},
    "concourse": {k: (lambda k=k: apps.concourse(k)) for k in ("empty", "typed", "clips")},
    "timetable": {
        "next": lambda: apps.timetable(14, 33),
        "focus": lambda: apps.timetable(14, 33, 25),
    },
}


@cache
def look(panel: str, key: str) -> apps.Look:
    if panel not in LOOKS or key not in LOOKS[panel]:
        raise KeyError(f"no look {key!r} for panel {panel!r}; scenes.py has {list(LOOKS.get(panel, {}))}")
    return LOOKS[panel][key]()


def defs() -> str:
    """What the apps' panels reference by id: Tannoy's covers (the bar's
    media pill uses them too), Signal Box's and Timetable's shadows."""
    return apps.tannoy_defs() + apps.broker_defs() + apps.timetable_defs()


def css() -> str:
    return PULSE_CSS + "\n" + apps.logbook_css()


@dataclass
class Opening:
    """One time a panel is open: from `t_open` to `t_close`, sprung out of
    `anchor` (a module, or None for a window), showing each look from its
    time on."""
    panel: str
    anchor: str | None
    t_open: float
    t_close: float
    looks: list[tuple[float, str]]

    def look_at(self, t: float) -> str:
        key = self.looks[0][1]
        for when, k in self.looks:
            if when <= t + 1e-9:
                key = k
        return key

    def size(self) -> tuple[float, float]:
        """The widest and tallest of its looks: the box the camera frames."""
        ls = [look(self.panel, k) for _, k in self.looks]
        return max(lk.w for lk in ls), max(lk.h for lk in ls)


@dataclass
class Place:
    """Where an opening sits on screen: the left edge, the bottom edge every
    look is anchored to, and the point it springs out of."""
    x: float
    bottom: float
    origin: tuple[float, float]

    def screen(self, lk: apps.Look, sx: float, sy: float) -> tuple[float, float]:
        return (self.x + sx, self.bottom - lk.h + sy)


def place_above(anchor_x: float, bar_y: float, screen_w: float, w: float) -> Place:
    x = min(max(anchor_x - w / 2, 10), screen_w - 10 - w)
    return Place(x, bar_y - 8, (anchor_x, bar_y))


def place_window(screen_w: float, top: float, w: float, h: float) -> Place:
    x = (screen_w - w) / 2
    return Place(x, top + h, (x + w / 2, top + h / 2))


_drawn = 0


def panel(svg: Svg, o: Opening, p: Place, still: float) -> None:
    """One opening, with the motion every app hero's drawer has (herokit's,
    read from bar-anchor): it unfolds out of its anchor, cuts between its
    looks (each at the same bottom edge) and folds back."""
    global _drawn
    looks = []
    for when, key in o.looks:
        _drawn += 1
        lk = look(o.panel, key)
        looks.append((when, replace(lk, svg=apps.scoped(lk.svg, f"p{_drawn}"))))
    svg.add(f'<g font-family="{apps.FONT}">')
    draw_panel(svg, Placed(p.x, p.bottom, p.origin, looks, o.t_open, o.t_close), still)
    svg.add("</g>")


# ------------------------------------------------------------ Telegraph

TOAST_W, TOAST_H = 400, 92
TOAST_DEFS = ""


def toast(svg: Svg, x: float, y: float, appear: float, dismiss: float, still: float):
    """A Telegraph popup, as Telegraph's crates/telegraph-board/src/style.css
    draws the normal urgency: the drawers' panel with a frost edge on the
    left, the app's name small and dim over the summary and the body. It is
    the message Telegraph's drawer lists a moment later."""
    move = svg.keyframes("transform", [
        (0.0, "translateX(48px)"), (appear, "translateX(48px)"), (appear + 0.25, "translateX(0px)"),
        (dismiss, "translateX(0px)"), (dismiss + 0.3, "translateX(64px)"),
    ])
    show = svg.keyframes("opacity", visible_points([(appear, dismiss + 0.15)], fade=0.2, loop=svg.loop))
    on = 1 if appear <= still < dismiss else 0
    svg.add(f'<g class="a" style="animation-name:{move},{show}" opacity="{on}">')
    svg.add(f'<g transform="translate({x:.1f},{y:.1f})">')
    svg.add(f'<rect width="{TOAST_W}" height="{TOAST_H}" rx="13" fill="#1e2024" fill-opacity=".96" stroke="#3b4252" filter="url(#shadow)"/>')
    svg.add(f'<path d="M13,0.5 H3.5 V{TOAST_H - 0.5} H13" fill="none" stroke="{FROST}" stroke-opacity=".75" stroke-width="3"/>')
    # The app's icon.
    svg.add('<rect x="14" y="16" width="48" height="48" rx="10" fill="#2e3440"/>')
    svg.text(38, 50, "\U000f066f", 26, "#5865f2", 400, "middle")
    svg.text(74, 28, "DISCORD", 10.5, "#616e88", 700)
    svg.text(74, 50, "Ada Okafor", 14.5, "#eceff4", 700)
    body = fit("Lunch at the usual place? I can book for 12:30.", 13.5, TOAST_W - 74 - 18)
    svg.text(74, 72, body, 13.5, "#d8dee9")
    svg.text(TOAST_W - 18, 28, "\U000f0156", 13, "#616e88", 400, "middle")
    svg.add("</g></g>")
