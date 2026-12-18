"""What each waybar module shows, state by state.

One entry per module in `modules-left` / `modules-right` of
packages/waybar/.config/waybar/config.jsonc, keyed by the module's name
there. `build.py` refuses to run while a module in the config has no entry,
so a new widget cannot slip into the bar without being described here.

Colors are not set here: they come from the real style.css, by the module's
CSS id (`#custom-timetable`) and the state's class (`.soon`), the same way
waybar picks them.

A state's text is exactly what the module prints: an empty string hides the
module (waybar does the same). `ticking()` makes a counting timer.
"""

from dataclasses import dataclass, field


@dataclass
class State:
    # One string, or several shown one after another (`every` seconds each).
    text: str | list[str]
    # The CSS class the module gets in this state, if any.
    cls: str | None = None
    every: float = 1.0
    # Drawn after the text in the module's own color, whatever the class:
    # Timetable's date and time stay purple while the event beside it
    # changes color.
    tail: str = ""
    # The media pill's cover: a symbol from Tannoy's cover_defs() ("song",
    # "pod"), drawn by the image module beside the text.
    art: str | None = None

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
    # "custom" for exec modules; "workspaces", "window", "tray" and "image"
    # are drawn by build.py from the fields below.
    kind: str = "custom"
    # Workspaces: (id, [window classes], active), drawn through the
    # config's window-rewrite; window: the raw title, drawn through its
    # rewrite rules; tray: icon glyphs with their colors; image: the module
    # whose state's `art` it shows.
    items: list = field(default_factory=list)


def ticking(icon: str, minutes: int, seconds: int, count: int, cls: str, tail: str = "") -> State:
    """A timer counting down one second per frame."""
    total = minutes * 60 + seconds
    frames = [f"{icon} {(total - i) // 60:02d}:{(total - i) % 60:02d}" for i in range(count)]
    return State(frames, cls, tail=tail)


WAYBAR = "packages/waybar/.config/waybar"
# What Tannoy prints for the two players in the tour: cut at a word, with
# a real ellipsis.
SONG = "Marlow Fen \u00b7 Paper Lanterns"
PODCAST = "Slow Signals \u00b7 Where the Night\u2026"
DAY = "  Tue Nov 10  "

WIDGETS: dict[str, Widget] = {
    "hyprland/workspaces": Widget(
        "Workspaces",
        "A dim number, then a glyph per open window; the active one is lit.",
        f"{WAYBAR}/config.jsonc",
        kind="workspaces",
        items=[("1", ["google-chrome"], False), ("2", ["slack"], False), ("3", ["com.t3tools.T3Code"], False),
               ("4", ["neovide", "kitty"], True)],
    ),
    "hyprland/window": Widget(
        "Window title",
        "The focused window's title.",
        f"{WAYBAR}/config.jsonc",
        kind="window",
        # The raw title of the focused window, as Hyprland reports it; the
        # bar applies config.jsonc's rewrite rules, which pick the glyph
        # ("~/..." is Neovide, "nate@FROSTYARCH:..." a kitty shell). A hero
        # whose story focuses another window adds its title here as a state.
        states={"ledger": State("~/Sites/ledger"), "storefront": State("nate@FROSTYARCH:~/Sites/storefront"),
                # Logbook's hero: meeting notes in Neovide.
                "notes": State("~/Sites/notes"),
                # Tannoy's hero: a title short enough to leave its drawer, which
                # opens far left, room in the view.
                "home-ledger": State("~/ledger"),
                # Signal Box's hero: broker's request window, focused while it asks.
                "request": State("broker request"),
                # Switchyard's hero: the file a failed build points into.
                "ledger-api": State("~/Sites/ledger-api"),
                # Layover's hero: a kitty shell in the Layover checkout.
                "layover": State("nate@FROSTYARCH:~/Sites/layover")},
        default="ledger",
    ),
    "custom/tannoy": Widget(
        "Tannoy",
        "Now playing from any MPRIS player, the cover beside it and the text cut at a word. Click for the "
        "[Tannoy](https://github.com/Lamproom/tannoy) drawer: scrub, podcast skips, which player the media keys "
        "follow, the output device. Right-click skips, middle-click pauses, scroll seeks. While do not disturb is on "
        "only a dim note shows, so titles stay off screen shares.",
        f"{WAYBAR}/config.jsonc",
        needs='[Tannoy](https://github.com/Lamproom/tannoy), [Telegraph](https://github.com/Lamproom/telegraph)',
        states={
            "playing": State(SONG, "playing with-art", art="song"),
            "paused": State(SONG, "paused with-art", art="song"),
            "podcast": State(PODCAST, "playing with-art", art="pod"),
            "podcast-paused": State(PODCAST, "paused with-art", art="pod"),
            "hidden": State("\U000f075a", "hidden"),
            # Nothing playing: the module prints nothing and the pill goes.
            "stopped": State(""),
        },
        default="playing",
    ),
    # Tannoy's cover, the left end of the media pill
    "image#tannoy-art": Widget(
        "Cover",
        "",
        f"{WAYBAR}/config.jsonc",
        kind="image",
        items=["custom/tannoy"],
    ),
    "custom/roundhouse": Widget(
        "Roundhouse",
        "One lamp for the whole machine: green, amber, red. Click it for the "
        "[Roundhouse](https://github.com/Lamproom/roundhouse) drawer: CPU, GPU, memory, disks and why the lamp is lit.",
        "packages/roundhouse/.config/roundhouse/config.toml",
        needs='[Roundhouse](https://github.com/Lamproom/roundhouse)',
        states={
            "calm": State("\U000f0765", "calm"),
            # rh-core's config.rs: a lamp glyph per level.
            "heads-up": State("\U000f0028", "heads-up"),
            "act": State("\U000f0029", "act"),
        },
        default="calm",
    ),
    "custom/points": Widget(
        "Points",
        "The lamp for [Points](https://github.com/Lamproom/points), where sound goes: the output by name and its "
        "volume, amber when sound goes nowhere. It moves to the headset when the headset comes on and back when it "
        "goes off, and keeps an agent's workspace muted. Click opens the mixer, right-click the devices, "
        "middle-click mutes and scrolling sets the volume, with a pop-up for the keys.",
        "packages/points/.config/systemd/user/points.service",
        needs='[Points](https://github.com/Lamproom/points)',
        states={
            # points-core's bar.rs: the device's glyph, its name and volume.
            "speakers": State("\U000f04c3 Desk 42", "quiet"),
            "headset": State("\U000f02ce Nova 42", "quiet"),
            "muted": State("\U000f075f Desk muted", "muted"),
        },
        default="speakers",
    ),
    "custom/coupler": Widget(
        "Coupler",
        "The lamp for [Coupler](https://github.com/Lamproom/coupler): the battery that runs out first among the mouse, "
        "the headset and anything else paired, from BlueZ, UPower and the headset's base station. Dim while every "
        "battery is fine, amber at 25%, red at 10%, frost while it charges. Click opens the drawer: every device with "
        "its battery and Connect, the key lights and their presets, and the log of connects. Right-click toggles the "
        "key lights.",
        "packages/coupler/.config/coupler/config.toml",
        needs='[Coupler](https://github.com/Lamproom/coupler), BlueZ, UPower',
        states={
            "ok": State("\U000f037d 85%", "quiet"),
            "low": State("\U000f037d 18%", "amber"),
            "charging": State("\U000f037d 64%", "frost charging"),
            # Coupler's own hero: the headset switched on, low.
            "headset": State("\U000f02ce 22%", "amber"),
        },
        default="ok",
    ),
    "custom/logbook": Widget(
        "Logbook",
        "One On Air lamp for the mic: dim while nothing listens, frost while another app has the mic, red with a "
        "running clock while a meeting or the screen records, red while dictating, amber while a transcript is made. "
        "Click for the [Logbook](https://github.com/Lamproom/logbook) drawer: the live recording with Stop and "
        "Mark, who else has the mic, every recording and its transcript with Copy. Right-click stops, middle-click "
        "dictates.",
        "packages/waybar/.config/waybar/config.jsonc",
        needs='[Logbook](https://github.com/Lamproom/logbook), [voxtype](https://voxtype.io), '
        '`wf-recorder`, `slurp`, `ffmpeg`',
        states={
            "off": State("\U000f036c", "off"),
            "mic": State("\U000f036c chrome", "mic"),
            "recording": State(
                [f"\U000f044a 00:24:{12 + i:02d}" for i in range(30)], "recording"
            ),
            # A meeting's first seconds on air, then the same clock skipping
            # ahead (a time lapse) to where "recording" picks up.
            "recording-start": State([f"\U000f044a 00:00:{i:02d}" for i in range(30)], "recording"),
            "recording-skip": State(
                [f"\U000f044a 00:{m:02d}:{s:02d}" for m, s in ((3, 20), (6, 40), (10, 0), (13, 20), (16, 40), (20, 0))],
                "recording", every=0.15,
            ),
            "dictating": State("\U000f036c listening", "dictating"),
            "transcribing": State(["\U000f051f 1/3", "\U000f051f 2/3", "\U000f051f 3/3"], "transcribing", every=2.0),
        },
        default="off",
    ),
    # Coupler's key lights bulb in the desk drawer, shown only while they are off.
    "custom/coupler#lights": Widget(
        "Key lights",
        "Both Elgato Key Lights on to the camera preset or off in one click, through Coupler.",
        "packages/coupler/.config/coupler/config.toml",
        needs="[Coupler](https://github.com/Lamproom/coupler), Elgato Key Lights",
        states={"off": State("\U000f0335", "off"), "on": State("", "on")},
        default="off",
    ),
    # The arrow the desk drawer slides out of
    "custom/desk-handle": Widget(
        "Desk drawer",
        "",
        f"{WAYBAR}/config.jsonc",
        states={"on": State("\uf053")},
        default="on",
    ),
    # The same bulb outside the desk drawer, shown only while the lights are on
    "custom/coupler#lit": Widget(
        "Key lights",
        "",
        "packages/coupler/.config/coupler/config.toml",
        states={"off": State("", "off"), "on": State("\U000f06e8", "on")},
        default="off",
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
            # An agent's `tablet need` waits on you (pulses, as connecting does).
            "asking": State("\U000f0319 asked", "asking"),
            "connecting": State("\U000f0319 \u2026", "connecting"),
            "signin": State("\U000f0319 sign in", "signin"),
            "held": State("\U000f0318", "held"),
            # Up, and no probe has answered through it yet: plain, not frost.
            "unchecked": State("\U000f0318", "unchecked"),
            "stale": State("\U000f0319 stale", "stale"),
        },
        default="off",
    ),
    "custom/layover": Widget(
        "Layover",
        "The moon for [Layover](https://github.com/Lamproom/layover), the screensaver that replaced hypridle: "
        "dim while armed, amber while something keeps the saver away (a meeting about to start), red while a "
        "video, a call or a hold keeps the screens on, and the tooltip says which. After 15 minutes idle a hack runs; after an hour the session locks and the "
        "screens turn off. Click for the Layover drawer: the idle line now with Start and Hold, every hack with "
        "its wear numbers and a preview, and the history of what the line did and why. Middle-click starts the "
        "saver now, right-click holds everything for an hour.",
        "packages/waybar/.config/waybar/config.jsonc",
        needs='[Layover](https://github.com/Lamproom/layover), `hyprlock`, `pactl`',
        states={
            "armed": State("\U000f0594", "armed"),
            "warn": State("\U000f0594", "warn"),
            "error": State("\U000f0594", "error"),
            # `layover hold 1h`: your hold is red (lamp.hold = "error" as
            # shipped), with the time it has left beside the moon.
            "held": State("\U000f0594 1h", "error"),
        },
        default="armed",
    ),
    "custom/daypress": Widget(
        "Daypress",
        "The leaf for [Daypress](https://github.com/Lamproom/daypress), the daily vector botanical wallpaper "
        "engine: dim while active, amber while pinned or low on unseen plates, red on error. Traces curated specimens "
        "into semantic SVG plates graded in OKLCH across Nord, Gruvbox, Catppuccin, or Warm Paper with an optional "
        "Species Info Card. Click opens the Daypress drawer (Today preview, 12-month themed Calendar, and Catalog "
        "with representation bias weights); right-click advances to the next plate, middle-click pins.",
        "packages/waybar/.config/waybar/config.jsonc",
        needs='[Daypress](https://github.com/Lamproom/daypress), `awww`, `potrace`',
        states={
            "armed": State("\U000f032a", "armed"),
            # What `daypress bar` prints while a plate is pinned (lamp.rs).
            "pin": State("\U000f032a pin", "pinned"),
            "low": State("\U000f032a ?", "low"),
            "error": State("\U000f032a !", "error"),
        },
        default="armed",
    ),
    "custom/tender": Widget(
        "Tender",
        "The spark for [Tender](https://github.com/Lamproom/tender), tracking Antigravity's 5h Nano Banana "
        "image quota from local transcripts and Gemini API Prepay wallet saturation: frost while using included "
        "quota, amber when low or waiting on reset, orange pill while actively spending paid API, pulsing red "
        "near cap, and blue when locked. Click opens Overview and the token Ledger; middle-click locks or "
        "unlocks paid API calls, right-click opens AI Studio billing.",
        "packages/waybar/.config/waybar/config.jsonc",
        needs='[Tender](https://github.com/Lamproom/tender), [broker](https://github.com/Lamproom/credential-broker)',
        states={
            "idle": State("\U000f0ae2", "idle"),
            "ok": State("\U000f0ae2 64", "ok"),
            "low": State("\U000f0ae2 14 \u00b7 16:05", "low"),
            "cooldown": State("\U000f0ae2 \U000f045016:05", "cooldown"),
            "locked": State("\U000f0ae2 LOCK", "locked"),
            "api-active": State("API $14/$100 \u00b7 \U000f045016:05", "api-active"),
            # Lock API appends LOCK to whatever the lamp shows (lamp.rs).
            "api-locked": State("API $14/$100 \u00b7 \U000f045016:05 \u00b7 LOCK", "api-active"),
            "api-critical": State("API $92/$100", "api-critical"),
            # Tender's hero, at the desk's 14:32: Antigravity's 5h window is on reset
            # until 16:05, and Lock API appends LOCK to whatever the lamp shows
            # (lamp.rs: the class stays cooldown).
            "on-reset": State("\U000f0ae2 \U000f045016:05", "cooldown"),
            "on-reset-locked": State("\U000f0ae2 \U000f045016:05 \u00b7 LOCK", "cooldown"),
        },
        default="idle",
    ),
    "custom/switchyard": Widget(
        "Switchyard",
        "The signal for [Switchyard](https://github.com/Lamproom/switchyard), the board that builds, launches and deploys "
        "everything, one heavy build at a time: blue at rest, amber while building, green when it worked, red when it broke.",
        "packages/switchyard/.config/switchyard/config.toml",
        needs='[Switchyard](https://github.com/Lamproom/switchyard)',
        states={
            "idle": State("\U000f0431", "idle"),
            "building": State("\U000f0431", "building"),
            "ok": State("\U000f0431", "ok"),
            "failed": State("\U000f0431", "failed"),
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
            # The suite tour: the one notification, then do not disturb.
            "quiet-dnd": State("\U000f009b", "quiet dnd"),
            "one": State("\U000f009a 1", "frost"),
            "one-dnd": State("\U000f009b 1", "frost dnd"),
            # Telegraph's own hero.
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
            # The suite tour has no room for the camera until Tannoy's
            # title hides, then shows the first shot of the day.
            "away": State(""),
            "fresh": State("\U000f0100 1", "frost"),
            # Lineside's own hero.
            "quiet": State("\U000f0100 3", "quiet"),
            "amber": State("\U000f0100 1?", "amber"),
            "frost": State("\U000f0100 4", "frost"),
            # Opening the drawer clears frost.
            "seen": State("\U000f0100 4", "quiet"),
        },
        default="away",
    ),
    "custom/concourse": Widget(
        "Concourse",
        "The clipboard lamp for [Concourse](https://github.com/Lamproom/concourse), the launcher on Super+D: green "
        "while what I copy is recorded, amber while a screen share hides the previews, dim while it is paused, red "
        "when the watcher is down. Click opens the history, where Enter pastes into the window I came from; "
        "right-click pauses it for 30 minutes.",
        "packages/waybar/.config/waybar/config.jsonc",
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
        "The lamp for [Signal Box](https://github.com/Lamproom/credential-broker#signal-box): the secrets agents can use "
        "right now through broker. The pie drains with the soonest grant and turns to a key while an agent is asking. "
        "Click for the panel, middle-click revokes everything.",
        "packages/waybar/.config/waybar/config.jsonc",
        needs='[credential-broker](https://github.com/Lamproom/credential-broker)',
        states={
            "live": State("\U000f0aa1 6", "live"),
            "asking": State("\U000f0306", "asking"),
            "granted": State("\U000f0aa1 7", "live"),
            "quiet": State("\U000f0766", "quiet"),
        },
        default="live",
    ),
    "custom/power-menu": Widget(
        "Power",
        "Idle, lock, log out, suspend, reboot or shut down, through Concourse.",
        f"{WAYBAR}/scripts/power-menu.sh",
        needs='`concourse`, `hyprlock`',
        states={"on": State("\u23fb")},
        default="on",
    ),
    "custom/timetable": Widget(
        "Timetable",
        "The clock with your next meeting beside it: amber 10 minutes out, red with Join at start time, a countdown "
        "during a focus block. Click for the [Timetable](https://github.com/Lamproom/timetable) drawer: "
        "Chicago, EET and GMT side by side, Join on workspace 2, the day with its free gaps, and focus blocks that "
        "end before the next meeting. Middle-click joins, right-click opens the calendar.",
        "packages/timetable/.config/timetable/config.toml",
        needs='[Timetable](https://github.com/Lamproom/timetable), a Google Calendar secret iCal address in broker',
        states={
            # Free only while nothing starts within bar.next_minutes (60).
            "free": State("free until 15:00", "free", tail=DAY + "13:47"),
            # The desk's resting moment: Standup at 15:00 is 28 minutes out.
            "upcoming": State("\U000f00ed Standup in 28m", "next", tail=DAY + "14:32"),
            "next": State("\U000f00ed Standup in 27m", "next", tail=DAY + "14:33"),
            "focus": ticking("\U000f051b Focus", 25, 0, 30, "focus", tail=DAY + "14:33"),
            "soon": State("\U000f00ed Standup in 2m", "soon", tail=DAY + "14:58"),
            "now": State("\U000f0567 Standup \u00b7 Join", "now pulse", tail=DAY + "15:00"),
        },
        default="upcoming",
    ),
    "custom/steam": Widget(
        "Steam",
        "Steam's icon, shown while Steam runs, in place of its tray icon (which has no unread dot and ignores a "
        "click). Click floats the Friends List or hides it; right-click opens Steam's own menu: Friends, Library, "
        "Store and Settings.",
        f"{WAYBAR}/scripts/steam-friends.sh",
        needs='`steam`',
        states={"on": State("\uf1b6")},
        default="on",
    ),
    "tray": Widget(
        "Tray",
        "Apps that keep running in the background.",
        f"{WAYBAR}/config.jsonc",
        kind="tray",
        items=[("\uf198", "#e01e5a"), ("\U000f066f", "#7289da"), ("\uf293", "#5e81ac")],
    ),
}
