"""The README hero's story: each app in the suite opens out of its place in
the bar, strictly left to right, so a viewer always knows where the tour goes
next: the cover, the lamps, the audio pill, the desk pill (its drawer last)
and the clock. The build stops at a beat that goes back. A ring at the top
left (build.py's draw_ring) fills once over the loop.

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
- `caption`: show "Name: text" until the next caption, the close of its
  panel or the next camera move. Give it a settled camera.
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

LOOP = 127.8  # seconds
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
    Beat(3.2, click="tannoy:chip:Chrome", look=("tannoy", "podcast"), set={"custom/tannoy": "podcast"},
         caption=("Tannoy", "pick which player the media keys follow")),
    Beat(5.0, click="outside", close="tannoy"),

    # Roundhouse: a heavy build turns the lamp red, and the drawer says why.
    Beat(5.2, set={"custom/switchyard": "building"}),
    Beat(5.4, camera="panel:roundhouse"),
    Beat(6.2, set={"custom/roundhouse": "act"},
         caption=("Roundhouse", "one lamp for the whole machine, red when it needs you")),
    Beat(8.0, click="custom/roundhouse", open=("roundhouse", "act"),
         caption=("Roundhouse", "click it to see why: memory is stalling")),
    Beat(10.2, look=("roundhouse", "calm"), set={"custom/roundhouse": "calm"},
         caption=("Roundhouse", "memory frees, and the lamp calms")),
    Beat(11.7, click="outside", close="roundhouse"),

    # Switchyard: the build board, from its own signal.
    Beat(12.1, camera="panel:switchyard"),
    Beat(13.3, click="custom/switchyard", open=("switchyard", "held"),
         caption=("Switchyard", "the build board: android queues behind storefront until the line has room")),
    Beat(15.2, look=("switchyard", "done"),
         caption=("Switchyard", "storefront finishes, and android takes the main line")),
    Beat(16.8, click="outside", close="switchyard"),

    # Waybill: an agent files a decision, and one click in the drawer rules.
    Beat(17.2, camera="panel:waybill"),
    Beat(17.9, set={"custom/waybill": "needs"},
         caption=("Waybill", "amber when the agents are waiting on you: a decision is open")),
    Beat(19.8, click="custom/waybill", open=("waybill", "asked"),
         caption=("Waybill", "what waits on you, decisions first")),
    Beat(21.8, click="waybill:option:0", look=("waybill", "ruled"), set={"custom/waybill": "calm"},
         caption=("Waybill", "one click rules, and the task goes back to the agents")),
    Beat(23.5, click="outside", close="waybill"),

    # Signal Box: an agent asks for a secret, a touch grants it, and the
    # panel shows everything live and revokes it.
    Beat(23.8, camera="panel:request"),
    Beat(24.6, open=("request", "ask"), set={"custom/broker": "asking"},
         caption=("Signal Box", "an agent asks for a secret; broker asks you")),
    Beat(26.3, look=("request", "granted"), set={"custom/broker": "granted"},
         caption=("Signal Box", "a YubiKey touch grants it for an hour")),
    Beat(27.7, close="request"),
    Beat(28.0, camera="panel:signalbox"),
    Beat(29.2, click="custom/broker", open=("signalbox", "live"),
         caption=("Signal Box", "every secret agents can use right now, and for how long")),
    Beat(31.1, click="signalbox:revoke-all", look=("signalbox", "empty"), set={"custom/broker": "quiet"},
         caption=("Signal Box", "Revoke all, and the lamp goes dim")),
    Beat(32.4, click="custom/broker", close="signalbox"),

    # Tablet: the VPN lamp, frost only while the tunnel works.
    Beat(32.8, camera="panel:tablet"),
    Beat(34.0, click="custom/tablet", open=("tablet", "off"),
         caption=("Tablet", "a click opens the drawer; Connect starts the work VPN")),
    Beat(35.7, click="tablet:card:connect", look=("tablet", "signin"), set={"custom/tablet": "signin"},
         caption=("Tablet", "amber while the web sign-in waits")),
    Beat(37.2, look=("tablet", "held"), set={"custom/tablet": "held"},
         caption=("Tablet", "frost once its probes answer through the tunnel")),
    Beat(38.7, look=("tablet", "stale"), set={"custom/tablet": "stale"},
         caption=("Tablet", "connected, but nothing gets through: stale")),
    Beat(40.2, click="tablet:card:reconnect", look=("tablet", "reconnected"), set={"custom/tablet": "held"},
         caption=("Tablet", "one click reconnects")),
    Beat(41.5, click="outside", close="tablet"),

    # Logbook: a meeting on air, then its transcript, then dictation.
    Beat(41.9, camera="panel:logbook"),
    Beat(42.6, set={"custom/logbook": "mic"},
         caption=("Logbook", "frost: Chrome has the mic, and Logbook says so")),
    Beat(43.7, click="custom/logbook", open=("logbook", "mic")),
    Beat(45.1, click="logbook:record-meeting", look=("logbook", "onair"),
         set={"custom/logbook": "recording", "custom/telegraph": "quiet-dnd", "custom/tannoy": "hidden"},
         caption=("Logbook", "Record meeting: on air, and do not disturb hides the song")),
    Beat(46.9, click="logbook:mark", look=("logbook", "marked"),
         caption=("Logbook", "Mark the moment to come back to")),
    Beat(48.4, click="logbook:stop", look=("logbook", "transcribing"),
         set={"custom/logbook": "transcribing", "custom/telegraph": "one", "custom/tannoy": "podcast"},
         caption=("Logbook", "Stop: the transcript makes itself")),
    Beat(50.2, look=("logbook", "ready"), set={"custom/logbook": "mic"},
         caption=("Logbook", "ready to copy")),
    Beat(51.5, click="outside", close="logbook"),
    Beat(51.9, camera=(1.0, None), set={"custom/logbook": "dictating"}),
    Beat(52.6, scene="type",
         caption=("Dictation", "middle-click the lamp and talk; voxtype types where the cursor is")),
    Beat(54.1, set={"custom/logbook": "off"}),

    # Tender: the spark shows Antigravity's 5h quota on reset, Lock API
    # stops paid calls before an agent falls back to Prepay, and the ledger
    # keeps every paid call.
    Beat(54.6, camera="panel:tender"),
    Beat(55.8, click="custom/tender", open=("tender", "cooldown"), set={"custom/tender": "on-reset"},
         caption=("Tender", "amber while Antigravity's 5h image quota resets")),
    Beat(57.3, click="tender:action:lock", look=("tender", "held"), set={"custom/tender": "on-reset-locked"},
         caption=("Tender", "Lock API cuts off paid calls in one click")),
    Beat(58.9, click="tender:tab:ledger", look=("tender", "ledger"),
         caption=("Tender", "exact token cost of every paid image call in the ledger")),
    Beat(60.5, click="outside", close="tender"),

    # Points: the headset comes on and the sound follows it.
    Beat(61.0, camera="panel:points"),
    Beat(62.1, set={"custom/points": "headset"},
         caption=("Points", "the headset comes on and the sound goes to it")),
    Beat(63.8, click="custom/points", open=("points", "mixer"),
         caption=("Points", "every app and its volume; an agent's game stays muted")),
    Beat(65.5, click="points:tab:devices", look=("points", "devices"),
         caption=("Points", "every place sound can go, one click each")),
    Beat(67.2, click="outside", close="points"),

    # Coupler: the battery that runs out first, and Connect in the drawer.
    Beat(67.6, camera="panel:coupler"),
    Beat(68.4, set={"custom/coupler": "headset"},
         caption=("Coupler", "the battery that runs out first, amber when it needs a charge")),
    Beat(70.3, click="custom/coupler", open=("coupler", "low"),
         caption=("Coupler", "every device on the desk with its battery")),
    Beat(71.9, click="coupler:connect:bar", look=("coupler", "joined"),
         caption=("Coupler", "Connect brings the soundbar in")),
    Beat(73.5, click="outside", close="coupler"),

    # The key lights are a right-click on the same lamp, and the popup comes
    # while the whole desktop is in view, next door to the bell it lands in.
    Beat(73.9, camera=(1.0, None)),
    Beat(75.1, click="custom/coupler", scene="lights-on",
         caption=("Coupler", "right-click sets both key lights to the camera preset")),
    Beat(77.1, scene="toast", set={"custom/telegraph": "amber"},
         caption=("Notifications", "a Telegraph popup, in the drawers' colors")),
    Beat(78.7, scene="toast-dismiss"),

    # Telegraph: the bell turns red, and the drawer says what needs you.
    Beat(79.1, camera="panel:telegraph"),
    Beat(79.9, set={"custom/telegraph": "red"},
         caption=("Telegraph", "red only when something needs you: the nightly build failed")),
    Beat(81.6, click="custom/telegraph", open=("telegraph", "open"),
         caption=("Telegraph", "what came in, grouped by app, searchable back 30 days")),
    Beat(83.4, click="telegraph:x:41", look=("telegraph", "cleared"), set={"custom/telegraph": "amber"},
         caption=("Telegraph", "clear the one that mattered, and the bell calms")),
    Beat(85.0, click="outside", close="telegraph"),

    # Do not disturb hides the song title, which makes room for the camera.
    Beat(86.0, click="custom/telegraph", set={"custom/telegraph": "dnd"},
         caption=("Do not disturb", "right-click the bell: popups wait in the drawer, and the song title hides")),
    Beat(86.5, set={"custom/tannoy": "hidden"}),

    # Lineside: the shot just taken, on the shelf.
    Beat(88.2, camera="panel:lineside"),
    Beat(88.9, set={"custom/lineside": "frost"},
         caption=("Lineside", "Super+P takes a region in two clicks; amber while an agent waits for a shot")),
    Beat(91.1, click="custom/lineside", open=("lineside", "open"), set={"custom/lineside": "seen"},
         caption=("Lineside", "today's shots, each named for the app it shows")),
    Beat(93.5, click="outside", close="lineside"),

    # The desk: the moon, the leaf, the clipboard and the power menu wait
    # behind the arrow. The next three stops are in there.
    Beat(93.9, camera=(ZOOM, "custom/desk-handle")),
    Beat(95.5, hover="custom/desk-handle", set={"group/desk-drawer": "open"},
         caption=("Desk", "quiet lamps wait behind the arrow, and step out when they have something to say")),

    # Layover: the moon opens the idle line, and Hold keeps the screen on.
    Beat(97.7, camera="panel:layover"),
    Beat(98.9, click="custom/layover", open=("layover", "now"),
         caption=("Layover", "the idle line: a hack at 15 minutes, lock and screens off at an hour")),
    Beat(101.1, set={"group/desk-drawer": "closed"},
         caption=("Layover", "Hold 1h keeps the screen on, and the moon steps into the bar in red")),
    Beat(102.4, click="layover:hold:1h", look=("layover", "held"), set={"custom/layover": "held"}),
    Beat(104.3, click="outside", close="layover"),

    # Daypress: the leaf opens daily vector botanical wallpapers and the 12-month almanac.
    Beat(104.6, camera="panel:daypress"),
    Beat(105.8, hover="custom/desk-handle", set={"group/desk-drawer": "open"}),
    Beat(106.9, click="custom/daypress", open=("daypress", "today"),
         caption=("Daypress", "today's vector botanical plate graded to Nord with its Species Info Card")),
    Beat(108.8, click="daypress:tab:calendar", look=("daypress", "calendar"), set={"group/desk-drawer": "closed"},
         caption=("Daypress", "12 themed months with winter evergreens, cacti and ferns")),
    Beat(110.2, click="outside", close="daypress"),

    # Concourse: the clipboard lamp, and the history Enter pastes from.
    Beat(110.6, camera="panel:concourse"),
    Beat(111.8, hover="custom/desk-handle", set={"group/desk-drawer": "open"}),
    Beat(112.9, click="custom/concourse", open=("concourse", "clips"),
         caption=("Concourse", "the launcher's clipboard history: click a clip and it pastes where you were")),
    Beat(114.7, click="concourse:row:0", close="concourse", set={"group/desk-drawer": "closed"}),

    # Timetable: the clock says what's next.
    Beat(115.4, camera="panel:timetable"),
    Beat(116.1, set={"custom/timetable": "next"},
         caption=("Timetable", "the clock names the next meeting")),
    Beat(117.6, click="custom/timetable", open=("timetable", "next"),
         caption=("Timetable", "three zones, Join, and the day with its free gaps")),
    Beat(119.4, click="timetable:focus", look=("timetable", "focus"), set={"custom/timetable": "focus"},
         caption=("Timetable", "a focus block that ends before the next meeting")),
    Beat(121.2, click="outside", close="timetable"),
    Beat(121.6, camera=(ZOOM, "custom/timetable")),
    Beat(122.3, set={"custom/timetable": "soon"},
         caption=("Timetable", "amber once it is under 10 minutes away")),
    Beat(122.9, hover="custom/timetable"),
    Beat(123.8, set={"custom/timetable": "now"},
         caption=("Timetable", "red at start time; middle-click joins on workspace 2")),
    Beat(125.4, camera=(1.0, None)),

    # Back to rest.
    Beat(126.2, scene="lights-off",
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
