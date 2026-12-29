"""The panels the bar opens, drawn by the apps themselves.

Every app in the suite (Roundhouse, Switchyard, Signal Box from
credential-broker, Tannoy, Timetable, Logbook, Tablet, Waybill and Layover)
draws its own README hero, and each hero.py keeps its
panel's code above a line that reads `# ---- end of the panel ----`. This
module runs that top part of each file (never the story below it, which
would write the app's own hero) and wraps the panel functions in one
shape: `Look`, one state of a panel as SVG in the panel's own pixels, with
the spots a story can click.

So when an app's interface changes, its own hero changes, and this tour
picks it up on the next build. The apps are read from sibling checkouts:
~/Sites/roundhouse and so on, or BAR_APPS=<dir> for another parent.
"""

import os
import re
import sys
from dataclasses import dataclass, field, replace
from functools import cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
APPS = Path(os.environ.get("BAR_APPS", ROOT.parent))
MARK = "# ---- end of the panel ----"

HEROES = {
    "roundhouse": "roundhouse/docs/assets/hero.py",
    "switchyard": "switchyard/docs/assets/hero.py",
    "broker": "credential-broker/artwork/hero/hero.py",
    "tannoy": "tannoy/docs/assets/hero.py",
    "timetable": "timetable/docs/assets/hero.py",
    "logbook": "logbook/docs/assets/hero.py",
    "tablet": "tablet/docs/assets/hero.py",
    "waybill": "waybill/docs/assets/hero.py",
    "layover": "layover/docs/assets/hero.py",
    "daypress": "daypress/docs/assets/hero.py",
    "tender": "tender/docs/assets/hero.py",
    "telegraph": "telegraph/docs/assets/hero.py",
    "points": "points/docs/assets/hero.py",
    "coupler": "coupler/docs/assets/hero.py",
    "lineside": "lineside/docs/assets/hero.py",
    "concourse": "concourse/docs/assets/hero.py",
    "freight": "freight/docs/assets/hero.py",
}

# The heroes not yet on herokit use the system's monospace (an <img> loads
# no fonts), and so do their panels here. A panel drawn with herokit sets
# the embedded font on its own text, so this only reaches the others.
FONT = "JetBrains Mono, DejaVu Sans Mono, Menlo, Consolas, monospace"

# An app's hero imports herokit from Lamproom/herokit when this build runs
# it, so the panel and the tour share one bar and one look.
if "herokit" not in sys.modules:
    _hk = os.environ.get("HEROKIT") or str(APPS / "herokit")
    if Path(_hk).is_dir() and _hk not in sys.path:
        sys.path.insert(0, _hk)
import herokit  # noqa: E402,F401


@cache
def app(name: str) -> dict:
    """The namespace of an app's hero.py, run up to its panel mark."""
    path = APPS / HEROES[name]
    if not path.exists():
        sys.exit(f"apps.py: {path} is missing; clone {HEROES[name].split('/')[0]} beside dot-files or set BAR_APPS")
    src = path.read_text(encoding="utf-8")
    if MARK not in src:
        sys.exit(f"apps.py: {path} has no '{MARK}' line, so its panel can't be told from its story")
    ns = {"__name__": f"hero_{name}", "__file__": str(path)}
    exec(compile(src.split(MARK, 1)[0], str(path), "exec"), ns)  # noqa: S102
    return ns


@dataclass
class Look:
    """One state of a panel: its SVG with the top-left at (0, 0), its size,
    and where a story can click, name -> (x, y)."""
    svg: str
    w: float
    h: float
    spots: dict = field(default_factory=dict)


class StrPen:
    """A pen for the apps whose panels draw through add() and text()."""

    def __init__(self, text_fn=None):
        self.out: list[str] = []
        self._text = text_fn

    def add(self, s: str):
        self.out.append(s)

    def text(self, x, y, s, size=13, fill="#c5c8c6", weight=400, anchor="start", extra=""):
        s = s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        self.add(f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{fill}" font-weight="{weight}" '
                 f'text-anchor="{anchor}"{extra}>{s}</text>')

    def svg(self) -> str:
        return "".join(self.out)


def scoped(svg: str, prefix: str) -> str:
    """Renames the ids an SVG fragment defines (and its references to them),
    so two states of one panel can sit in the same file."""
    ids = set(re.findall(r'\sid="([^"]+)"', svg))
    if not ids:
        return svg
    pat = re.compile(r'(\sid="|url\(#|href="#)(' + "|".join(re.escape(i) for i in sorted(ids, key=len, reverse=True)) + r')(["\)])')
    return pat.sub(lambda m: f"{m.group(1)}{prefix}-{m.group(2)}{m.group(3)}", svg)


# ------------------------------------------------------------ Roundhouse

def roundhouse(level="calm") -> Look:
    """The drawer on its Machine tab with the lamp "calm", or at "act"
    because everything is stalling on memory."""
    rh = app("roundhouse")
    svg, h, spots = rh["draw_drawer"](level)
    return Look(svg, rh["DRAWER_W"], h, {k: rh["center"](v) for k, v in spots.items()})


# ------------------------------------------------------------ Switchyard

def switchyard(story: str) -> Look:
    """The board on its Overview at a moment of the tour's story: "build"
    (storefront on the main line, ledger-api and android queued behind
    it), "held" (android queued behind storefront, which holds most of the
    line's memory) or "done" (storefront finished, android on the main
    line)."""
    sy = app("switchyard")
    d = sy["tour"](story)
    return Look(d.svg, d.w, d.h, {k: d.center(k) for k in d.spots})


# ------------------------------------------------------------ Signal Box

def signal_box(state="live") -> Look:
    """The Signal Box panel, 640 tall like the page on a 1080p screen:
    "live", "register", "hover", "revoked" or "empty" (after Revoke all)."""
    sb = app("broker")
    svg, h, spots = sb["draw_drawer"](state)
    return Look(svg, sb["DRAWER_W"], h, {k: sb["center"](v) for k, v in spots.items()})


def request_window(done=False) -> Look:
    """broker's request window: waiting for a YubiKey touch, or granted."""
    sb = app("broker")
    svg, h, spots = sb["draw_request"](done)
    return Look(svg, sb["REQUEST_W"], h, {k: sb["center"](v) for k, v in spots.items()})


def broker_defs() -> str:
    """The request window's touch pulse (its panels carry their own defs)."""
    return app("broker")["PULSE_CSS"]


# ------------------------------------------------------------ Tannoy

def tannoy(track="song", status="playing", picked=False, hidden=False) -> Look:
    """The drawer playing the Spotify song or the Chrome podcast."""
    tn = app("tannoy")
    t = tn["SONG"] if track == "song" else tn["POD"]
    if track == "song":
        players = (("Chrome", "paused"), ("Spotify", status))
    else:
        players = (("Chrome", status), ("Spotify", "paused"))
    s = tn["DrawerState"](t, status, hidden, players, picked)
    svg, h, spots = tn["draw_drawer"](s)
    return Look(svg, tn["DRAWER_W"], h, {k: tn["center"](v) for k, v in spots.items()})


def tannoy_defs() -> str:
    """The covers, as symbols #pod and #song; the bar's media pill uses them too."""
    return app("tannoy")["cover_defs"]()


# ------------------------------------------------------------ Timetable

def timetable(hh: int, mm: int, focus_min: int | None = None) -> Look:
    """The drawer at hh:mm on Tue Nov 10, with a focus block running for
    `focus_min` minutes from then if given."""
    tt = app("timetable")
    now = tt["hm"](hh, mm)
    b = tt["Board"](now, (now, now + focus_min * 60) if focus_min else None)
    w, h = tt["drawer_size"](b)
    return Look(tt["drawer"](b), w, h, dict(tt["drawer_spots"](b)))


def timetable_defs() -> str:
    return app("timetable")["DRAWER_DEFS"]


# ------------------------------------------------------------ Logbook

def logbook(moment: str) -> Look:
    """The drawer's Now tab at a moment of the tour: "mic" (Chrome has the
    mic), "onair", "marked", "transcribing" or "ready", as Logbook's hero
    gives them (its MOMENTS)."""
    lb = app("logbook")
    svg, h, spots = lb["draw_drawer"](lb["MOMENTS"][moment])
    return Look(svg, lb["DRAWER_W"], h, {k: lb["center"](v) for k, v in spots.items()})


def logbook_css() -> str:
    return app("logbook")["METER_CSS"]


# ------------------------------------------------------------ Tablet

def tablet(state: str) -> Look:
    """The drawer at a moment of the tour: "off" (Connect), "signin" (the web
    sign-in waits), "held" (the work VPN up, both probes answering), "stale" (connected, nothing gets through) or
    "checks" (the Checks tab), "reconnected" (held again after Reconnect). The
    boards are the hero's own TOUR, drawn on herokit."""
    tb = app("tablet")
    svg, h, spots = tb["draw_drawer"](tb["TOUR"][state])
    return Look(svg, tb["DRAWER_W"], h, {k: tb["center"](v) for k, v in spots.items()})


__all__ = ["Look", "FONT", "scoped", "replace"]


# ------------------------------------------------------------ Waybill

def waybill(state: str) -> Look:
    """The Desk drawer at a moment of the tour: "asked" (a decision waits,
    its options as buttons) or "ruled" (the option was clicked: the decision
    is gone and the drawer says what was written)."""
    wb = app("waybill")
    desk = {"asked": wb["ASKED"], "ruled": wb["RULED"]}[state]
    svg, h, spots = wb["draw_drawer"](desk)
    return Look(svg, wb["DRAWER_W"], h, {k: wb["center"](v) for k, v in spots.items()})


# ------------------------------------------------------------ Layover

def layover(tab: str) -> Look:
    """The drawer on one of its tabs: "now" (the idle line, with Start and
    Hold), "held" (the same, held for an hour) or "hacks" (every hack with its wear test numbers)."""
    lo = app("layover")
    svg, h, spots = lo["draw_drawer"]({"now": "Now", "held": "Held", "hacks": "Hacks", "history": "History"}[tab])
    return Look(svg, lo["DRAWER_W"], h, {k: lo["center"](v) for k, v in spots.items()})


# ------------------------------------------------------------ Daypress

def daypress(tab: str) -> Look:
    """The Daypress drawer on "today", "calendar" or "catalog"."""
    dp = app("daypress")
    # Each tab's own width: Today's theme pills make it 412 px, the others 404.
    d = dp["drawn"]({"today": "Today", "calendar": "Calendar", "catalog": "Catalog"}[tab])
    return Look(d.svg, d.w, d.h, {k: dp["center"](v) for k, v in d.spots.items()})


# ------------------------------------------------------------ Tender

def tender(state: str) -> Look:
    """The Tender drawer on "cooldown", "api", "locked" or "ledger"."""
    td = app("tender")
    svg, h, spots = td["draw_drawer"](state)
    return Look(svg, td["DRAWER_W"], h, {k: td["center"](v) for k, v in spots.items()})


# ------------------------------------------------------------ Telegraph

def telegraph(state: str) -> Look:
    """The Telegraph drawer on "open" (the build that needs you first),
    "cleared" (after its x) or "history"."""
    tg = app("telegraph")
    desk = {"open": tg["OPEN"], "cleared": tg["CLEARED"], "history": tg["PAST"]}[state]
    svg, h, spots = tg["draw_drawer"](desk)
    return Look(svg, tg["DRAWER_W"], h, {k: tg["center"](v) for k, v in spots.items()})


# ------------------------------------------------------------ Points

def points(tab: str) -> Look:
    """The Points drawer on "mixer" (the headset, the mic and the apps) or
    "devices" (every output and input)."""
    pt = app("points")
    svg, h, spots = pt["draw_drawer"]({"mixer": pt["ON"], "devices": pt["DEVICES"]}[tab])
    return Look(svg, pt["DRAWER_W"], h, {k: pt["center"](v) for k, v in spots.items()})


# ------------------------------------------------------------ Coupler

def coupler(state: str) -> Look:
    """The Coupler drawer on "low" (the headset low), "joined" (after
    Connect), "dark" (the Lights tab) or "lit" (the camera preset on)."""
    cp = app("coupler")
    desk = {"low": cp["LOW"], "joined": cp["JOINED"], "dark": cp["DARK"], "lit": cp["LIT"]}[state]
    svg, h, spots = cp["draw_drawer"](desk)
    return Look(svg, cp["DRAWER_W"], h, {k: cp["center"](v) for k, v in spots.items()})


# ------------------------------------------------------------ Lineside

def lineside(state: str) -> Look:
    """The Lineside drawer on "open" (today's shots), "week" (This week) or
    "asking" (an agent waits for a shot)."""
    ls = app("lineside")
    desk = {"open": ls["OPEN"], "week": ls["WEEKLY"], "asking": ls["ASKING"]}[state]
    svg, h, spots = ls["draw_drawer"](desk)
    return Look(svg, ls["DRAWER_W"], h, {k: ls["center"](v) for k, v in spots.items()})


# ------------------------------------------------------------ Concourse

def concourse(state: str) -> Look:
    """Concourse's box on "empty" (cards and recent rows), "typed" (three
    letters) or "clips" (the clipboard history)."""
    cc = app("concourse")
    desk = {"empty": cc["EMPTY"], "typed": cc["TYPED"], "clips": cc["CLIPS"]}[state]
    svg, h, spots = cc["draw_drawer"](desk)
    return Look(svg, cc["DRAWER_W"], h, {k: cc["center"](v) for k, v in spots.items()})


# ------------------------------------------------------------ Freight

def freight(state: str) -> Look:
    """The Freight drawer on "idle", "transfer" or "conflict"."""
    fr = app("freight")
    desk = {"idle": fr["IDLE"], "transfer": fr["TRANSFERRING"], "conflict": fr["CONFLICT"]}[state]
    svg, h, spots = fr["draw_drawer"](desk)
    return Look(svg, fr["DRAWER_W"], h, {k: fr["center"](v) for k, v in spots.items()})
