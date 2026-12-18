"""The README hero's story: each app in the suite opens out of its place in
the bar, left to right, with the small widgets and the desk drawer after
the lamps.

Each beat happens at `t` seconds into the loop and may:

- `camera`: (zoom, module) zooms to `zoom` (1 is the whole desktop)
  centered on a module; (1.0, None) shows the whole desktop; "panel:<name>"
  frames that panel (open now or opening at this beat) with room for a
  caption. The camera starts moving at `t` and arrives `MOVE` seconds later.
- `click`: click a module (the cursor goes there; a ripple marks it), a
  spot in an open panel ("tannoy:chip:Chrome"; each app names its spots),
  "outside" (the desktop, which closes a panel), or a screen point (x, y).
- `hover`: move the cursor onto a module without clicking.
- `set`: put modules in new states, by name from widgets.py. A drawer
  group ("group/desk-drawer") is "open" or "closed".
- `open`: (panel, look) springs a panel out of its module (scenes.ANCHORS)
  showing that look; `via` names another module to spring it from.
- `look`: (panel, look) switches an open panel to another look.
- `close`: a panel's name, or a list of names, folds it back.
- `caption`: show "Name: text" until the next caption.
- `scene`: "type" (dictated words appear in the editor), "toast" /
  "toast-dismiss" (a Telegraph popup), "lights-on" / "lights-off" (the
  room warms up with the key lights).

The looks each panel can show are in scenes.LOOKS. Every module must be
back in its default state, and every panel closed, by the end of the loop.

The camera settles once per app. Frame the panel before its lamp changes
("panel:<name>" works ahead of the opening) and stay there through the
lamp, the panel and its clicks; go from one app straight to the next. Zoom
on a module only when the beat has no panel (the desk) or the
lamp tells several beats on its own (Tablet connecting). Show the whole
desktop only for what happens out on it: dictation and the notification.
"""

from dataclasses import dataclass, field

LOOP = 113.4  # seconds
MOVE = 0.7  # camera travel time
ZOOM = 2.3


@dataclass
class Beat:
    t: float
    camera: tuple[float, str | None] | str | None = None
    click: str | tuple[float, float] | None = None
    hover: str | None = None
    set: dict[str, str] = field(default_factory=dict)
    open: tuple[str, str] | None = None
    via: str | None = None
    look: tuple[str, str] | None = None
    close: str | list[str] | None = None
    caption: tuple[str, str] | None = None
    scene: str | None = None


DICTATED = "// back off and retry, give up after five tries"

BEATS: list[Beat] = [
    # Tannoy: the player slides out of the cover.
    Beat(0.3, camera="panel:tannoy"),
    Beat(1.5, click="image#tannoy-art", open=("tannoy", "song"),
         caption=("Tannoy", "now playing, and the player slides out of the cover")),
    Beat(2.8, click="tannoy:chip:Chrome", look=("tannoy", "podcast"), set={"custom/tannoy": "podcast"},
         caption=("Tannoy", "pick which player the media keys follow")),
    Beat(4.6, click="outside", close="tannoy"),

    # Roundhouse: a heavy build turns the lamp red, and the drawer says why.
    Beat(4.8, set={"custom/switchyard": "building"}),
    Beat(5.0, camera="panel:roundhouse"),
    Beat(5.8, set={"custom/roundhouse": "act"},
         caption=("Roundhouse", "one lamp for the whole machine, red when it needs you")),
    Beat(7.3, click="custom/roundhouse", open=("roundhouse", "act"),
         caption=("Roundhouse", "click it to see why: memory is stalling")),
    Beat(9.5, look=("roundhouse", "calm"), set={"custom/roundhouse": "calm"},
         caption=("Roundhouse", "memory frees, and the lamp calms")),
    Beat(11.0, click="outside", close="roundhouse"),

    # Switchyard: the build board, from its own signal.
    Beat(11.4, camera="panel:switchyard"),
    Beat(12.6, click="custom/switchyard", open=("switchyard", "held"),
         caption=("Switchyard", "the build board: android queues behind storefront until the line has room")),
    Beat(14.2, look=("switchyard", "done"),
         caption=("Switchyard", "storefront finishes, and android takes the main line")),
    Beat(15.8, click="outside", close="switchyard"),

    # Waybill: an agent files a decision, and one click in the drawer rules.
    Beat(16.2, camera="panel:waybill"),
    Beat(16.9, set={"custom/waybill": "needs"},
         caption=("Waybill", "amber when the agents are waiting on you: a decision is open")),
    Beat(18.3, click="custom/waybill", open=("waybill", "asked"),
         caption=("Waybill", "what waits on you, decisions first")),
    Beat(20.3, click="waybill:option:0", look=("waybill", "ruled"), set={"custom/waybill": "calm"},
         caption=("Waybill", "one click rules, and the task goes back to the agents")),
    Beat(22.0, click="outside", close="waybill"),

    # Signal Box: an agent asks for a secret, a touch grants it, and the
    # panel shows everything live and revokes it.
    Beat(22.9, camera="panel:request", open=("request", "ask"), set={"custom/broker": "asking"},
         caption=("Signal Box", "an agent asks for a secret; broker asks you")),
    Beat(24.8, look=("request", "granted"), set={"custom/broker": "granted"},
         caption=("Signal Box", "a YubiKey touch grants it for an hour")),
    Beat(25.9, close="request"),
    Beat(26.0, camera="panel:signalbox"),
    Beat(27.2, click="custom/broker", open=("signalbox", "live"),
         caption=("Signal Box", "every secret agents can use right now, and for how long")),
    Beat(28.8, click="signalbox:revoke-all", look=("signalbox", "empty"), set={"custom/broker": "quiet"},
         caption=("Signal Box", "Revoke all, and the lamp goes dim")),
    Beat(30.0, click="custom/broker", close="signalbox"),

    # Tablet: the VPN lamp, frost only while the tunnel works.
    Beat(30.4, camera="panel:tablet"),
    Beat(31.6, click="custom/tablet", open=("tablet", "off"),
         caption=("Tablet", "a click opens the drawer; Connect starts the work VPN")),
    Beat(32.9, click="tablet:card:connect", look=("tablet", "signin"), set={"custom/tablet": "signin"},
         caption=("Tablet", "amber while the web sign-in waits")),
    Beat(34.3, look=("tablet", "held"), set={"custom/tablet": "held"},
         caption=("Tablet", "frost once its probes answer through the tunnel")),
    Beat(35.8, look=("tablet", "stale"), set={"custom/tablet": "stale"},
         caption=("Tablet", "connected, but nothing gets through: stale")),
    Beat(37.1, click="tablet:card:reconnect", look=("tablet", "reconnected"), set={"custom/tablet": "held"},
         caption=("Tablet", "one click reconnects")),
    Beat(38.4, click="outside", close="tablet"),

    # Logbook: a meeting on air, then its transcript, then dictation.
    Beat(38.8, camera="panel:logbook"),
    Beat(39.2, set={"custom/logbook": "mic"},
         caption=("Logbook", "frost: Chrome has the mic, and Logbook says so")),
    Beat(40.6, click="custom/logbook", open=("logbook", "mic")),
    Beat(42.0, click="logbook:record-meeting", look=("logbook", "onair"),
         set={"custom/logbook": "recording", "custom/telegraph": "quiet-dnd", "custom/tannoy": "hidden"},
         caption=("Logbook", "Record meeting: on air, and do not disturb hides the song")),
    Beat(43.6, click="logbook:mark", look=("logbook", "marked"),
         caption=("Logbook", "Mark the moment to come back to")),
    Beat(44.8, click="logbook:stop", look=("logbook", "transcribing"),
         set={"custom/logbook": "transcribing", "custom/telegraph": "quiet", "custom/tannoy": "podcast"},
         caption=("Logbook", "Stop: the transcript makes itself")),
    Beat(46.6, look=("logbook", "ready"), set={"custom/logbook": "mic"},
         caption=("Logbook", "ready to copy")),
    Beat(47.6, click="outside", close="logbook"),
    Beat(48.0, camera=(1.0, None), set={"custom/logbook": "dictating"}),
    Beat(48.4, scene="type",
         caption=("Dictation", "middle-click the lamp and talk; voxtype types where the cursor is")),
    Beat(50.0, set={"custom/logbook": "off"}),

    # The notification arrives while the whole desktop is in view.
    Beat(50.2, scene="toast", set={"custom/telegraph": "one"},
         caption=("Notifications", "a Telegraph popup, in the drawers' colors")),

    # Layover: the moon opens the idle line, and Hold keeps the screen on.
    # It waits in the desk drawer while it is quiet, as the leaf and the
    # clipboard do.
    Beat(51.1, hover="custom/desk-handle", set={"group/desk-drawer": "open"}),
    Beat(51.4, camera="panel:layover"),
    Beat(52.6, click="custom/layover", open=("layover", "now"),
         caption=("Layover", "the idle line: a hack at 15 minutes, lock and screens off at an hour")),
    Beat(54.2, click="layover:tab:hacks", look=("layover", "hacks"), set={"group/desk-drawer": "closed"},
         caption=("Layover", "every hack, with what the wear test measured")),
    Beat(56.0, click="layover:tab:now", look=("layover", "now")),
    Beat(56.6, set={"custom/layover": "error"},
         caption=("Layover", "Hold 1h keeps the screen on, and the moon steps into the bar in red")),
    Beat(57.8, click="outside", close="layover"),

    # Daypress: the leaf opens daily vector botanical wallpapers and the 12-month almanac.
    Beat(58.1, camera="panel:daypress"),
    Beat(59.3, hover="custom/desk-handle", set={"group/desk-drawer": "open"}),
    Beat(60.1, click="custom/daypress", open=("daypress", "today"),
         caption=("Daypress", "today's vector botanical plate graded to Nord with its Species Info Card")),
    Beat(61.4, click="daypress:tab:calendar", look=("daypress", "calendar"), set={"group/desk-drawer": "closed"},
         caption=("Daypress", "12 themed months with winter evergreens, cacti and ferns")),
    Beat(62.7, click="outside", close="daypress"),

    # Tender: the spark shows Antigravity's 5h quota on reset, Lock API
    # stops paid calls before an agent falls back to Prepay, and the ledger
    # keeps every paid call.
    Beat(63.1, camera="panel:tender"),
    Beat(64.3, click="custom/tender", open=("tender", "cooldown"), set={"custom/tender": "on-reset"},
         caption=("Tender", "amber while Antigravity's 5h image quota resets")),
    Beat(65.8, click="tender:action:lock", look=("tender", "held"), set={"custom/tender": "on-reset-locked"},
         caption=("Tender", "Lock API cuts off paid calls in one click")),
    Beat(67.3, click="tender:tab:ledger", look=("tender", "ledger"),
         caption=("Tender", "exact token cost of every paid image call in the ledger")),
    Beat(68.8, click="outside", close="tender"),

    # Points: the headset comes on and the sound follows it.
    Beat(69.3, camera="panel:points"),
    Beat(70.4, set={"custom/points": "headset"},
         caption=("Points", "the headset comes on and the sound goes to it")),
    Beat(71.6, click="custom/points", open=("points", "mixer"),
         caption=("Points", "every app and its volume; an agent's game stays muted")),
    Beat(73.3, click="points:tab:devices", look=("points", "devices"),
         caption=("Points", "every place sound can go, one click each")),
    Beat(75.0, click="outside", close="points"),

    # Coupler: the battery that runs out first, and Connect in the drawer.
    Beat(75.4, camera="panel:coupler"),
    Beat(76.2, set={"custom/coupler": "headset"},
         caption=("Coupler", "the battery that runs out first, amber when it needs a charge")),
    Beat(77.4, click="custom/coupler", open=("coupler", "low"),
         caption=("Coupler", "every device on the desk with its battery")),
    Beat(79.0, click="coupler:connect:bar", look=("coupler", "joined"),
         caption=("Coupler", "Connect brings the soundbar in")),
    Beat(80.6, click="outside", close="coupler"),

    # Telegraph: the bell turns red, and the drawer says what needs you.
    Beat(81.0, camera="panel:telegraph"),
    Beat(81.8, set={"custom/telegraph": "red"},
         caption=("Telegraph", "red only when something needs you: the nightly build failed")),
    Beat(83.0, click="custom/telegraph", open=("telegraph", "open"), scene="toast-dismiss",
         caption=("Telegraph", "what came in, grouped by app, searchable back 30 days")),
    Beat(84.8, click="telegraph:x:41", look=("telegraph", "cleared"), set={"custom/telegraph": "amber"},
         caption=("Telegraph", "clear the one that mattered, and the bell calms")),
    Beat(86.4, click="outside", close="telegraph"),

    # Do not disturb hides the song title, which makes room for the camera.
    Beat(87.2, click="custom/telegraph", set={"custom/telegraph": "dnd"},
         caption=("Do not disturb", "right-click the bell: popups wait in the drawer, and the song title hides")),
    Beat(87.7, set={"custom/tannoy": "hidden"}),

    # Lineside: the shot just taken, on the shelf.
    Beat(88.8, camera="panel:lineside", set={"custom/lineside": "frost"},
         caption=("Lineside", "Super+P takes a region in two clicks; amber while an agent waits for a shot")),
    Beat(90.4, click="custom/lineside", open=("lineside", "open"), set={"custom/lineside": "seen"},
         caption=("Lineside", "today's shots, each named for the app it shows")),
    Beat(92.8, click="outside", close="lineside"),

    # Concourse: the clipboard lamp, and the history Enter pastes from.
    Beat(93.2, camera="panel:concourse"),
    Beat(94.4, hover="custom/desk-handle", set={"group/desk-drawer": "open"}),
    Beat(95.2, click="custom/concourse", open=("concourse", "clips"),
         caption=("Concourse", "the launcher's clipboard history: click a clip and it pastes where you were")),
    Beat(97.0, click="concourse:row:0", close="concourse", set={"group/desk-drawer": "closed"}),

    # The desk: the quiet lamps and the power menu wait behind the arrow. The
    # key lights are a right-click on Coupler's lamp.
    Beat(97.8, camera=(ZOOM, "custom/desk-handle")),
    Beat(99.4, hover="custom/desk-handle", set={"group/desk-drawer": "open"},
         caption=("Desk", "quiet lamps wait behind the arrow, and step out when they have something to say")),
    Beat(101.0, click="custom/coupler", set={"group/desk-drawer": "closed"}, scene="lights-on",
         caption=("Coupler", "right-click sets both key lights to the camera preset")),

    # Timetable: the clock says what's next.
    Beat(102.6, camera="panel:timetable", set={"custom/timetable": "next"},
         caption=("Timetable", "the clock names the next meeting")),
    Beat(104.0, click="custom/timetable", open=("timetable", "next"),
         caption=("Timetable", "three zones, Join, and the day with its free gaps")),
    Beat(105.8, click="timetable:focus", look=("timetable", "focus"), set={"custom/timetable": "focus"},
         caption=("Timetable", "a focus block that ends before the next meeting")),
    Beat(107.6, click="outside", close="timetable"),
    Beat(108.0, camera=(ZOOM, "custom/timetable")),
    Beat(108.6, set={"custom/timetable": "soon"},
         caption=("Timetable", "amber 10 minutes out")),
    Beat(109.7, set={"custom/timetable": "now"},
         caption=("Timetable", "red at start time; middle-click joins on workspace 2")),
    Beat(111.0, camera=(1.0, None)),

    # Back to rest.
    Beat(111.8, scene="lights-off",
         set={
             "custom/timetable": "upcoming",
             "custom/telegraph": "quiet",
             "custom/lineside": "away",
             "custom/tannoy": "playing",
             "custom/broker": "live",
             "custom/logbook": "off",
             "custom/tablet": "off",
             "custom/waybill": "calm",
             "custom/layover": "armed",
             "custom/daypress": "armed",
             "custom/tender": "idle",
             "custom/switchyard": "idle",
             "custom/points": "speakers",
             "custom/coupler": "ok",
         }),
]
