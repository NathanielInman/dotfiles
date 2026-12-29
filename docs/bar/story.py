"""The README hero's story: a fast, zoomed-in left-to-right flyby of every
lamp in the Gantry bar, closing with a card pointing to the individual app
walkthroughs below. A ring at the top left fills once over the loop.

Each beat happens at `t` seconds into the loop and may:

- `camera`: (zoom, module) zooms to `zoom` centered on a module;
  (1.0, None) shows the full width of the bar. Moves take `MOVE` seconds.
- `focus`: highlights a module with Gantry's hover glow and a frost caret
  above it until the next camera move.
- `set`: put modules in new states, by name from widgets.py. A drawer
  group ("group/desk-drawer") is "open" or "closed".
- `caption`: show "Name: text" until the next caption or camera move. Give
  it a settled camera.
- `card`: when True on a camera or caption beat, dim the backdrop and draw
  the centered title card even at zoom 1.0 (used for the closing card).

Every module must be back in its default state by the end of the loop.
"""

from dataclasses import dataclass, field

LOOP = 42.25  # seconds
MOVE = 0.45  # camera travel time
ZOOM = 2.8


@dataclass
class Beat:
    t: float
    camera: tuple[float, str | None] | None = None
    focus: str | None = None
    set: dict[str, str] = field(default_factory=dict)
    caption: tuple[str, str] | None = None
    card: bool = False


BEATS: list[Beat] = [
    Beat(0.2, caption=("Gantry", "seventeen live instruments in one 38 px bar")),

    Beat(2.0, camera=(ZOOM, "hyprland/workspaces")),
    Beat(2.45, focus="hyprland/workspaces",
         caption=("Workspaces", "scrolling tape with app glyphs and window title")),

    Beat(4.05, camera=(ZOOM, "custom/tannoy"), set={"custom/tannoy": "podcast"}),
    Beat(4.5, focus="custom/tannoy",
         caption=("Tannoy", "now playing, cover art and media controls")),

    Beat(6.1, camera=(ZOOM, "custom/roundhouse"), set={"custom/tannoy": "playing", "custom/roundhouse": "act"}),
    Beat(6.55, focus="custom/roundhouse",
         caption=("Roundhouse", "CPU, memory and GPU gauge rings")),

    Beat(8.15, camera=(ZOOM, "custom/switchyard"), set={"custom/roundhouse": "calm", "custom/switchyard": "building"}),
    Beat(8.6, focus="custom/switchyard",
         caption=("Switchyard", "3-aspect build and deploy signal")),

    Beat(10.2, camera=(ZOOM, "custom/waybill"), set={"custom/switchyard": "idle", "custom/waybill": "needs"}),
    Beat(10.65, focus="custom/waybill",
         caption=("Waybill", "agent task queue and open decisions")),

    Beat(12.25, camera=(ZOOM, "custom/broker"), set={"custom/waybill": "calm", "custom/broker": "asking"}),
    Beat(12.7, focus="custom/broker",
         caption=("Signal Box", "draining ring for live secret grants")),

    Beat(14.3, camera=(ZOOM, "custom/tablet"), set={"custom/broker": "live", "custom/tablet": "held"}),
    Beat(14.75, focus="custom/tablet",
         caption=("Tablet", "work VPN probed through the tunnel")),

    Beat(16.35, camera=(ZOOM, "custom/logbook"), set={"custom/tablet": "off", "custom/logbook": "recording"}),
    Beat(16.8, focus="custom/logbook",
         caption=("Logbook", "5-bar mic VU meter, meetings and dictation")),

    Beat(18.4, camera=(ZOOM, "custom/tender"), set={"custom/logbook": "off", "custom/tender": "on-reset"}),
    Beat(18.85, focus="custom/tender",
         caption=("Tender", "four fuel tanks for AI and media quotas")),

    Beat(20.45, camera=(ZOOM, "custom/points"), set={"custom/tender": "idle", "custom/points": "headset"}),
    Beat(20.9, focus="custom/points",
         caption=("Points", "inline volume fader and output routing")),

    Beat(22.5, camera=(ZOOM, "custom/coupler"), set={"custom/points": "speakers", "custom/coupler": "headset-lit"}),
    Beat(22.95, focus="custom/coupler",
         caption=("Coupler", "lowest battery gauge and key light dot")),

    Beat(24.55, camera=(ZOOM, "custom/telegraph"), set={"custom/coupler": "ok", "custom/telegraph": "red"}),
    Beat(25.0, focus="custom/telegraph",
         caption=("Telegraph", "notifications, unread count and do not disturb")),

    Beat(26.6, camera=(ZOOM, "custom/lineside"), set={"custom/telegraph": "quiet", "custom/lineside": "frost"}),
    Beat(27.05, focus="custom/lineside",
         caption=("Lineside", "region screenshots and daily shot shelf")),

    Beat(28.65, camera=(ZOOM, "custom/layover"),
         set={"custom/lineside": "away", "group/desk-drawer": "open", "custom/layover": "held"}),
    Beat(29.1, focus="custom/layover",
         caption=("Layover", "screensaver and idle line (quiet drawer)")),

    Beat(30.7, camera=(ZOOM, "custom/daypress"), set={"custom/layover": "armed", "custom/daypress": "pin"}),
    Beat(31.15, focus="custom/daypress",
         caption=("Daypress", "daily vector botanical wallpaper (quiet drawer)")),

    Beat(32.75, camera=(ZOOM, "custom/concourse"), set={"custom/daypress": "armed", "custom/concourse": "paused"}),
    Beat(33.2, focus="custom/concourse",
         caption=("Concourse", "app launcher and clipboard history (quiet drawer)")),

    Beat(34.8, camera=(ZOOM, "custom/freight"), set={"custom/concourse": "recording", "custom/freight": "transfer"}),
    Beat(35.25, focus="custom/freight",
         caption=("Freight", "file manager, transfers and FileChooser portal (quiet drawer)")),

    Beat(36.85, camera=(ZOOM, "custom/timetable"),
         set={"custom/freight": "idle", "group/desk-drawer": "closed", "custom/timetable": "soon"}),
    Beat(37.3, focus="custom/timetable",
         caption=("Timetable", "clock, day-strip ribbon and next meeting")),

    Beat(38.9, camera=(1.0, None), set={"custom/timetable": "upcoming"}, card=True),
    Beat(39.35, card=True,
         caption=("Individual walkthroughs below", "expand any app under The bar to watch its full drawer tour")),

    Beat(41.65, camera=(1.0, None)),
]
