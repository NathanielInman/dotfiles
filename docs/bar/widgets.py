"""What each Gantry bar module shows, state by state.

One entry per module in Gantry's layout (`packages/gantry/.config/gantry/gantry.toml`
and `gantry/crates/gantry-core/src/config.rs`), keyed by the Lamproom module
name used by `story.py` and `herokit`.

Colors and micro-instrument geometry come from `gantry`'s `theme.rs`,
`protocol.rs`, `lamp_view.rs`, and `workspace_view.rs`. An empty string hides
the module. `ticking()` makes a counting timer.
"""

from dataclasses import dataclass, field


@dataclass
class State:
    # One string, or several shown one after another (`every` seconds each).
    text: str | list[str]
    # The CSS class the module gets in this state, if any.
    cls: str | None = None
    every: float = 1.0
    # Drawn after the text in Timetable's purple clock color, whatever the class.
    tail: str = ""
    # The media pill's cover: a symbol from Tannoy's cover_defs() ("song", "pod").
    art: str | None = None
    # Optional Gantry micro-instrument fields (matching gantry-core/src/protocol.rs).
    progress: float | None = None
    rings: tuple[float, float, float] | None = None
    aspect: str | None = None
    steps: tuple[float, ...] = ()
    grant: float | None = None
    asking: bool = False
    levels: tuple[float, ...] = ()
    tanks: tuple[float, ...] = ()
    vol: float | None = None
    bat: float | None = None
    lights_on: bool = False
    # (now, ((event_start, event_end), ...), next_span_or_None)
    strip: tuple[float, tuple[tuple[float, float], ...], tuple[float, float] | None] | None = None

    @property
    def frames(self) -> list[str]:
        return self.text if isinstance(self.text, list) else [self.text]


@dataclass
class Widget:
    name: str
    # One or two sentences for the README's widget table.
    what: str
    # The file that makes it, relative to the repo root. An app's name in
    # the table links to its repo from its suite.toml instead.
    source: str
    # What to install (or own) before the widget works, for the README's
    # Needs column. Markdown; empty for widgets drawn only in the hero.
    needs: str = ""
    states: dict[str, State] = field(default_factory=dict)
    default: str = ""
    # "custom" for lamp modules; "workspaces", "window", "tray" and "image"
    # are drawn by bar.py from the fields below.
    kind: str = "custom"
    # Workspaces: (id, [window classes], active), drawn as Gantry scrolling-tape columns;
    # window: the raw title, drawn through rewrite rules;
    # tray: icon glyphs with their colors;
    # image: the module whose state's `art` it shows.
    items: list = field(default_factory=list)


def ticking(
    icon: str,
    minutes: int,
    seconds: int,
    count: int,
    cls: str,
    tail: str = "",
    strip=None,
) -> State:
    """A timer counting down one second per frame."""
    total = minutes * 60 + seconds
    frames = [f"{icon} {(total - i) // 60:02d}:{(total - i) % 60:02d}" for i in range(count)]
    return State(frames, cls, tail=tail, strip=strip)


GANTRY = "packages/gantry/.config/gantry/gantry.toml"
# What Tannoy prints for the two players in the tour: cut at a word, with
# a real ellipsis.
SONG = "Marlow Fen \u00b7 Paper Lanterns"
PODCAST = "Slow Signals \u00b7 Where the\u2026"
DAY = "  Tue Nov 10  "
DAY_EVENTS = ((0.12, 0.22), (0.34, 0.44), (0.78, 0.86))
NEXT_EVENT = (0.60, 0.72)

WIDGETS: dict[str, Widget] = {
    "custom/launcher": Widget(
        "Launcher",
        "Opens [Concourse](https://github.com/Lamproom/concourse), the same box as Super+D, for a mouse or for when "
        "the key slips my mind (the tooltip says it). All apps at the end of the list browses them A to Z.",
        GANTRY,
        needs='[Concourse](https://github.com/Lamproom/concourse)',
        states={"idle": State("\uf002", "")},
        default="idle",
    ),
    "hyprland/workspaces": Widget(
        "Workspaces",
        "Gantry scrolling-tape columns with AppShape glyphs inside each viewport slot, a sliding focus pill, "
        "and live overlay pips for Logbook mic and Points mute state.",
        GANTRY,
        kind="workspaces",
        items=[
            ("1", ["google-chrome"], False),
            ("2", ["slack"], False),
            ("3", ["com.t3tools.T3Code"], False),
            ("4", ["neovide", "kitty"], True),
        ],
    ),
    "hyprland/window": Widget(
        "Window title",
        "The focused window's title.",
        GANTRY,
        kind="window",
        states={
            "ledger": State("~/Sites/ledger"),
            "storefront": State("nate@FROSTYARCH:~/Sites/storefront"),
            "notes": State("~/Sites/notes"),
            "home-ledger": State("~/ledger"),
            "request": State("broker request"),
            "ledger-api": State("~/Sites/ledger-api"),
            "layover": State("nate@FROSTYARCH:~/Sites/layover"),
        },
        default="ledger",
    ),
    "custom/tannoy": Widget(
        "Tannoy",
        "Now playing from any MPRIS player: an animated 3-bar equalizer while playing, rounded cover art, "
        "the track title, and a continuous progress underline. Click for the "
        "[Tannoy](https://github.com/Lamproom/tannoy) drawer: scrub, podcast skips, which player the media keys "
        "follow, the output device. Right-click skips, middle-click pauses, scroll seeks. While do not disturb is on "
        "only a dim note shows, so titles stay off screen shares.",
        GANTRY,
        needs='[Tannoy](https://github.com/Lamproom/tannoy), [Telegraph](https://github.com/Lamproom/telegraph)',
        states={
            "playing": State(SONG, "playing with-art", art="song", progress=0.46),
            "paused": State(SONG, "paused with-art", art="song", progress=0.46),
            "podcast": State(PODCAST, "playing with-art", art="pod", progress=0.35),
            "podcast-paused": State(PODCAST, "paused with-art", art="pod", progress=0.35),
            "hidden": State("\U000f075a", "hidden"),
            "stopped": State(""),
        },
        default="playing",
    ),
    # Logical anchor for Tannoy's cover art inside the custom/tannoy pill.
    "image#tannoy-art": Widget(
        "Cover",
        "",
        GANTRY,
        kind="image",
        items=["custom/tannoy"],
    ),
    "custom/roundhouse": Widget(
        "Roundhouse",
        "Three concentric gauge arcs for CPU, memory, and GPU: calm frost at rest, amber for a heads-up, "
        "and red when the machine needs you. Click it for the "
        "[Roundhouse](https://github.com/Lamproom/roundhouse) drawer: CPU, GPU, memory, disks and why the lamp is lit.",
        "packages/roundhouse/.config/roundhouse/config.toml",
        needs='[Roundhouse](https://github.com/Lamproom/roundhouse)',
        states={
            "calm": State("\U000f0765", "calm", rings=(0.11, 0.32, 0.09)),
            "heads-up": State("\U000f0028", "heads-up", rings=(0.68, 0.78, 0.42)),
            "act": State("\U000f0029", "act", rings=(0.43, 0.91, 0.09)),
        },
        default="calm",
    ),
    "custom/points": Widget(
        "Points",
        "Inline volume fader with the active output by name and volume, amber when muted or sound goes nowhere. "
        "It moves to the headset when the headset comes on and back when it goes off, and marks muted agent "
        "workspaces on the tape. Click opens the mixer, right-click the devices, middle-click mutes and scrolling "
        "sets the volume.",
        "packages/points/.config/systemd/user/points.service",
        needs='[Points](https://github.com/Lamproom/points)',
        states={
            "speakers": State("\U000f04c3 Desk 42", "quiet", vol=0.42),
            "headset": State("\U000f02ce Nova 42", "quiet", vol=0.42),
            "muted": State("\U000f075f Desk muted", "muted", vol=0.0),
        },
        default="speakers",
    ),
    "custom/coupler": Widget(
        "Coupler",
        "Horizontal battery gauge for the device that runs out first (with a warm Kelvin dot when the key lights "
        "are on): calm while every battery is fine, amber at 25%, red at 10%, frost while it charges. Click opens "
        "the drawer: every device with its battery and Connect, the key lights and their presets, and the log of "
        "connects. Right-click toggles the key lights.",
        "packages/coupler/.config/coupler/config.toml",
        needs='[Coupler](https://github.com/Lamproom/coupler), BlueZ, UPower',
        states={
            "ok": State("\U000f037d 85%", "quiet", bat=0.85),
            "ok-lit": State("\U000f037d 85%", "quiet", bat=0.85, lights_on=True),
            "low": State("\U000f037d 18%", "amber", bat=0.18),
            "charging": State("\U000f037d 64%", "frost charging", bat=0.64),
            "headset": State("\U000f02ce 22%", "amber", bat=0.22),
            "headset-lit": State("\U000f02ce 22%", "amber", bat=0.22, lights_on=True),
        },
        default="ok",
    ),
    "custom/logbook": Widget(
        "Logbook",
        "One On Air lamp for the mic: a dim mic glyph while quiet, a 5-bar frost VU meter while another app has "
        "the mic, a pulsing red 5-bar VU meter while recording or dictating (with a matching pip on the active "
        "workspace), and an amber mic while transcribing. Click for the "
        "[Logbook](https://github.com/Lamproom/logbook) drawer; right-click stops, middle-click dictates.",
        GANTRY,
        needs='[Logbook](https://github.com/Lamproom/logbook), [voxtype](https://voxtype.io), '
        '`wf-recorder`, `slurp`, `ffmpeg`',
        states={
            "off": State("\uf130", "off"),
            "mic": State("\U000f036c chrome", "mic", levels=(0.30, 0.70, 0.50, 0.80, 0.40)),
            "recording": State(
                [f"\U000f044a 00:24:{12 + i:02d}" for i in range(30)],
                "recording",
                levels=(0.35, 0.85, 0.55, 0.92, 0.48),
            ),
            "recording-start": State(
                [f"\U000f044a 00:00:{i:02d}" for i in range(30)],
                "recording",
                levels=(0.35, 0.85, 0.55, 0.92, 0.48),
            ),
            "recording-skip": State(
                [f"\U000f044a 00:{m:02d}:{s:02d}" for m, s in ((3, 20), (6, 40), (10, 0), (13, 20), (16, 40), (20, 0))],
                "recording",
                every=0.15,
                levels=(0.50, 0.95, 0.42, 0.88, 0.62),
            ),
            "dictating": State("\U000f036c listening", "dictating", levels=(0.45, 0.90, 0.60, 0.82, 0.40)),
            "transcribing": State(["\U000f051f 1/3", "\U000f051f 2/3", "\U000f051f 3/3"], "transcribing", every=2.0),
        },
        default="off",
    ),
    # The chevron handle that expands Gantry's native quiet-drawer revealer.
    "custom/desk-handle": Widget(
        "Desk drawer",
        "",
        GANTRY,
        states={"on": State("\uf053"), "open": State("\uf054")},
        default="on",
    ),
    "custom/tablet": Widget(
        "Tablet",
        "The lamp for [Tablet](https://github.com/Lamproom/tablet), the work VPN through openvpn3: frost only while "
        "the tunnel is up and a probe answers through it, plain until one has, amber while it connects or waits on "
        "the web sign-in or an agent's request, orange when openvpn3 says connected but nothing gets through, red "
        "when it failed or dropped. Click opens the drawer, right-click opens it on Checks, middle-click checks now.",
        "packages/tablet/.config/tablet/config.example.toml",
        needs='[Tablet](https://github.com/Lamproom/tablet), `openvpn3`',
        states={
            "off": State("\U000f0319", "off"),
            "asking": State("\U000f0319 asked", "asking"),
            "connecting": State("\U000f0319 \u2026", "connecting"),
            "signin": State("\U000f0319 sign in", "signin"),
            "held": State("\U000f0318", "held"),
            "unchecked": State("\U000f0318", "unchecked"),
            "stale": State("\U000f0319 stale", "stale"),
        },
        default="off",
    ),
    "custom/layover": Widget(
        "Layover",
        "The moon for [Layover](https://github.com/Lamproom/layover), the screensaver that replaced hypridle: "
        "dim in the quiet drawer while armed, promoted into the bar in amber while something keeps the saver away "
        "(a meeting about to start), red while a video, a call or a hold keeps the screens on, and the tooltip says "
        "which. After 15 minutes idle a hack runs; after an hour the session locks and the screens turn off. "
        "Click opens the drawer; middle-click starts now, right-click holds for an hour.",
        GANTRY,
        needs='[Layover](https://github.com/Lamproom/layover), `hyprlock`, `pactl`',
        states={
            "armed": State("\U000f0594", "armed"),
            "warn": State("\U000f0594", "warn"),
            "error": State("\U000f0594", "error"),
            "held": State("\U000f0594 1h", "error"),
        },
        default="armed",
    ),
    "custom/daypress": Widget(
        "Daypress",
        "The leaf for [Daypress](https://github.com/Lamproom/daypress), the daily vector botanical wallpaper "
        "engine: dim in the quiet drawer while active, promoted into the bar in amber while pinned or low on unseen "
        "plates, red on error. Traces curated specimens into semantic SVG plates graded in OKLCH across Nord, "
        "Gruvbox, Catppuccin, or Warm Paper with an optional Species Info Card. Click opens the drawer; right-click "
        "advances to the next plate, middle-click pins.",
        GANTRY,
        needs='[Daypress](https://github.com/Lamproom/daypress), `awww`, `potrace`',
        states={
            "armed": State("\U000f032a", "armed"),
            "pin": State("\U000f032a pin", "pinned"),
            "low": State("\U000f032a ?", "low"),
            "error": State("\U000f032a !", "error"),
        },
        default="armed",
    ),
    "custom/tender": Widget(
        "Tender",
        "Four vertical fuel tanks for [Tender](https://github.com/Lamproom/tender), tracking Antigravity's 5h Nano "
        "Banana quota and monthly ElevenLabs, Suno, and Meshy balances (red under 8%, amber under 25%, calm fg "
        "otherwise). Click opens Overview and the token Ledger; middle-click locks or unlocks paid API calls, "
        "right-click opens AI Studio billing.",
        "packages/tender/.config/tender/config.toml",
        needs='[Tender](https://github.com/Lamproom/tender), [broker](https://github.com/Lamproom/credential-broker)',
        states={
            "idle": State("\U000f0ae2", "idle", tanks=(0.86, 0.35, 0.87, 0.42)),
            "ok": State("\U000f0ae2 64", "ok", tanks=(0.60, 0.35, 0.87, 0.42)),
            "low": State("\U000f0ae2 14 \u00b7 16:05", "low", tanks=(0.13, 0.35, 0.87, 0.42)),
            "cooldown": State("\U000f0ae2 \U000f045016:05", "cooldown", tanks=(0.04, 0.35, 0.87, 0.42)),
            "locked": State("\U000f0ae2 LOCK", "locked", tanks=(0.04, 0.35, 0.87, 0.42)),
            "api-active": State("API $14/$100 \u00b7 \U000f045016:05", "api-active", tanks=(0.04, 0.22, 0.87, 0.42)),
            "api-locked": State("API $14/$100 \u00b7 \U000f045016:05 \u00b7 LOCK", "api-active", tanks=(0.04, 0.22, 0.87, 0.42)),
            "api-critical": State("API $92/$100", "api-critical", tanks=(0.04, 0.14, 0.87, 0.06)),
            "on-reset": State("\U000f0ae2 \U000f045016:05", "cooldown", tanks=(0.04, 0.72, 0.87, 0.22)),
            "on-reset-locked": State("\U000f0ae2 \U000f045016:05 \u00b7 LOCK", "cooldown", tanks=(0.04, 0.72, 0.87, 0.22)),
        },
        default="idle",
    ),
    "custom/switchyard": Widget(
        "Switchyard",
        "A 3-aspect railway signal for [Switchyard](https://github.com/Lamproom/switchyard), the board that builds, "
        "launches and deploys everything, one heavy build at a time: green at rest, pulsing amber with step bars "
        "while building, pulsing red when a run breaks.",
        "packages/switchyard/.config/switchyard/config.toml",
        needs='[Switchyard](https://github.com/Lamproom/switchyard)',
        states={
            "idle": State("\U000f0431", "idle", aspect="green"),
            "building": State("\U000f0431", "building", aspect="amber", steps=(0.90, 0.65, 0.40)),
            "ok": State("\U000f0431", "ok", aspect="green"),
            "failed": State("\U000f0431", "failed", aspect="red"),
        },
        default="idle",
    ),
    "custom/waybill": Widget(
        "Waybill",
        "The lamp for [Waybill](https://github.com/Lamproom/waybill), the task board my agents work from: dim "
        "until a task of mine holds other work up or a decision is waiting on me, then amber with how many. Click "
        "opens the drawer, where a decision is settled with one click; right-click brings the board on workspace 6 "
        "forward.",
        "packages/waybill/.config/waybill/config.toml",
        needs='[Waybill](https://github.com/Lamproom/waybill), `task`',
        states={
            "calm": State("\u25cf", "calm"),
            "needs": State("\u25cf 1", "needs-you"),
        },
        default="calm",
    ),
    "custom/telegraph": Widget(
        "Telegraph",
        "The bell for [Telegraph](https://github.com/Lamproom/telegraph), the notification daemon: dim when nothing "
        "is unread, frost with a count, amber when one waits on an answer, red only when one needs you. Click opens "
        "the drawer of what came in, grouped by app and searchable back 30 days. Right-click is do not disturb: the "
        "bell crosses out, popups wait in the drawer and the song title hides. Middle-click dismisses everything.",
        "packages/telegraph/.config/systemd/user/telegraph.service",
        needs='[Telegraph](https://github.com/Lamproom/telegraph)',
        states={
            "quiet": State("\U000f009c", "quiet"),
            "quiet-dnd": State("\U000f009b", "quiet dnd"),
            "one": State("\U000f009a 1", "frost"),
            "one-dnd": State("\U000f009b 1", "frost dnd"),
            "frost": State("\U000f009a 1", "frost"),
            "amber": State("\U000f009a 2", "amber"),
            "red": State("\U000f009a 3", "red"),
            "dnd": State("\U000f009b 2", "amber dnd"),
        },
        default="quiet",
    ),
    "custom/lineside": Widget(
        "Lineside",
        "The lamp for [Lineside](https://github.com/Lamproom/lineside), screenshots: a camera and how many shots I "
        "took today, frost for a few minutes after one and amber while an agent waits for one. Super+P freezes the "
        "screen and takes a region in two clicks, and each shot is named for the app it shows. Click opens the shelf "
        "of shots, where one is copied, edited or sent to the agent that asked; right-click takes a region.",
        "packages/lineside/.config/lineside/config.toml",
        needs='[Lineside](https://github.com/Lamproom/lineside), `grim`, `wl-copy`',
        states={
            "away": State(""),
            "fresh": State("\U000f0100 1", "frost"),
            "quiet": State("\U000f0100 3", "quiet"),
            "amber": State("\U000f0100 1?", "amber"),
            "frost": State("\U000f0100 4", "frost"),
            "seen": State("\U000f0100 4", "quiet"),
        },
        default="away",
    ),
    "custom/concourse": Widget(
        "Concourse",
        "The clipboard lamp for [Concourse](https://github.com/Lamproom/concourse), the launcher on Super+D: dim "
        "in the quiet drawer while what I copy is recorded, promoted into the bar in amber while a screen share hides "
        "the previews or it is paused, red when the watcher is down. Click opens the history, where Enter pastes "
        "into the window I came from; right-click pauses it for 30 minutes.",
        GANTRY,
        needs='[Concourse](https://github.com/Lamproom/concourse), `wl-clipboard`, `wtype`, `fd`',
        states={
            "recording": State("\U000f0147", "recording"),
            "hidden": State("\U000f0147", "hidden"),
            "paused": State("\U000f0147", "paused"),
        },
        default="recording",
    ),
    "custom/broker": Widget(
        "Signal Box",
        "A draining circular grant gauge for [Signal Box](https://github.com/Lamproom/credential-broker#signal-box): "
        "the frost ring shrinks with the soonest secret grant, the count sits beside it, and the core pulses amber "
        "while an agent is asking. Click for the panel, middle-click revokes everything.",
        GANTRY,
        needs='[credential-broker](https://github.com/Lamproom/credential-broker)',
        states={
            "live": State("\U000f0aa1 6", "live", grant=0.72),
            "asking": State("\U000f0306", "asking", grant=0.72, asking=True),
            "granted": State("\U000f0aa1 7", "live", grant=0.88),
            "quiet": State("\U000f0766", "quiet", grant=0.0),
        },
        default="live",
    ),
    "custom/power-menu": Widget(
        "Power",
        "[Concourse](https://github.com/Lamproom/concourse)'s power screen tucked inside the quiet drawer: lock, "
        "screens off, hold the idle line and the screensaver on top, suspend, log out, reboot and shut down under "
        "them. Those four ask twice and say which builds are still running.",
        GANTRY,
        needs='[Concourse](https://github.com/Lamproom/concourse), `hyprlock`',
        states={"on": State("\uf011")},
        default="on",
    ),
    "custom/timetable": Widget(
        "Timetable",
        "The clock with your next meeting and a micro day-strip ribbon along the bottom edge: amber 10 minutes out, "
        "red with Join at start time, a countdown during a focus block. Click for the "
        "[Timetable](https://github.com/Lamproom/timetable) drawer: Chicago, EET and GMT side by side, Join on "
        "workspace 2, the day with its free gaps, and focus blocks. Middle-click joins, right-click opens the month.",
        "packages/timetable/.config/timetable/config.toml",
        needs='[Timetable](https://github.com/Lamproom/timetable), a Google Calendar secret iCal address in broker',
        states={
            "free": State("free until 15:00", "free", tail=DAY + "13:47", strip=(0.42, ((0.12, 0.22), (0.78, 0.86)), None)),
            "upcoming": State("\U000f00ed Standup in 28m", "next", tail=DAY + "14:32", strip=(0.48, DAY_EVENTS, NEXT_EVENT)),
            "next": State("\U000f00ed Standup in 27m", "next", tail=DAY + "14:33", strip=(0.49, DAY_EVENTS, NEXT_EVENT)),
            "focus": ticking(
                "\U000f051b Focus",
                25,
                0,
                30,
                "focus",
                tail=DAY + "14:33",
                strip=(0.51, DAY_EVENTS, NEXT_EVENT),
            ),
            "soon": State("\U000f00ed Standup in 2m", "soon", tail=DAY + "14:58", strip=(0.58, DAY_EVENTS, NEXT_EVENT)),
            "now": State("\U000f0567 Standup \u00b7 Join", "now pulse", tail=DAY + "15:00", strip=(0.60, DAY_EVENTS, NEXT_EVENT)),
        },
        default="upcoming",
    ),
    "custom/steam": Widget(
        "Steam",
        "Gantry's built-in Steam button, shown while Steam runs, in place of Steam's tray icon. Click floats the "
        "Friends List or hides it; right-click opens Steam's menu: Friends, Library, Store, Settings and Quit.",
        GANTRY,
        needs='`steam`',
        states={"on": State("\uf1b6")},
        default="on",
    ),
    "tray": Widget(
        "Tray",
        "Apps that keep running in the background.",
        GANTRY,
        kind="tray",
        items=[("\uf198", "#e01e5a"), ("\U000f066f", "#7289da"), ("\uf293", "#5e81ac")],
    ),
}
