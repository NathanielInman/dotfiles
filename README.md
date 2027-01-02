# Arch + Niri dotfiles

<p align="center">
  <img src="Pictures/bar/hero.svg" width="100%" alt="A zoomed-in tour of a floating 38 px Gantry status bar of frosted pills on a Niri desktop. Starting from the full bar, the camera zooms in and glides left to right with a frost spotlight caret above each module: scrolling-tape workspaces with app glyphs and the window title, Tannoy, Roundhouse, Switchyard, Waybill, Signal Box, Tablet, Logbook, Tender, Points, Coupler, Telegraph, Lineside, Layover, Daypress and Concourse in the quiet drawer, and the Timetable clock with its day-strip ribbon. It zooms back out to a closing card noting that individual app walkthroughs are expandable below. A ring at the top left fills once over the loop.">
</p>

<p align="center">
  <a href="docs/setting-up-archlinux.md"><img alt="Arch Linux" src="https://img.shields.io/badge/Arch_Linux-1793D1?style=flat-square&logo=arch-linux&logoColor=white"></a>
  <a href="packages/niri/.config/niri"><img alt="Niri, KDL config" src="https://img.shields.io/badge/Niri-KDL_config-58E1FF?style=flat-square&logo=wayland&logoColor=white"></a>
  <a href="packages/nvim/.config/nvim/README.md"><img alt="Neovim" src="https://img.shields.io/badge/Neovim-57A143?style=flat-square&logo=neovim&logoColor=white"></a>
  <a href="packages/bash/.bashrc"><img alt="Bash" src="https://img.shields.io/badge/Bash-4EAA25?style=flat-square&logo=gnubash&logoColor=white"></a>
  <a href="docs/fonts.md"><img alt="PragmataPro" src="https://img.shields.io/badge/PragmataPro-1BB91F?style=flat-square"></a>
</p>

<p align="center">
  <a href="#quick-start">Quick start</a> ·
  <a href="#the-bar">The bar</a> ·
  <a href="#walkthroughs">Walkthroughs</a> ·
  <a href="#the-suite">The suite</a> ·
  <a href="#packages">Packages</a> ·
  <a href="#field-notes">Field notes</a> ·
  <a href="#rebuilding-a-machine">Rebuilding a machine</a> ·
  <a href="https://lamproom.github.io/">Lamproom docs</a>
</p>

My Arch Linux desktop: Niri, Gantry, kitty, bash and Neovim, and the programs I wrote to run the bar. Each tool is its own [GNU Stow](https://www.gnu.org/software/stow/) package, so you can take the bar or the editor and leave the rest. The configs stay compact and commented; the bar is where the effort went.

- **Niri in one file.** Binds, rules, monitors, animations and autostart are all in [`config.kdl`](packages/niri/.config/niri/config.kdl). <!-- suite-summary:start -->
- **A bar of real programs.** Eighteen of the bar's twenty widgets come from seventeen apps with their own repos: a `bar` command that [Gantry](https://github.com/Lamproom/gantry) runs, and a drawer or board that opens from the lamp. Sixteen are Rust and credential-broker (Signal Box) is Go, over 530,000 lines and 3400 tests between them. The rest are power and steam, built into Gantry, and the table says what each one needs.
- **[A suite behind the bar](#the-suite).** [Tannoy](https://github.com/Lamproom/tannoy) for what's playing, [Roundhouse](https://github.com/Lamproom/roundhouse) for the machine's health, [Switchyard](https://github.com/Lamproom/switchyard) for builds and deploys, [Waybill](https://github.com/Lamproom/waybill) for the task list my agents work from, [Signal Box](https://github.com/Lamproom/credential-broker#signal-box) for the secrets agents hold, [Tablet](https://github.com/Lamproom/tablet) for networking and the work VPN, [Logbook](https://github.com/Lamproom/logbook) for the mic, [Tender](https://github.com/Lamproom/tender) for Nano Banana image quota and Gemini API Prepay saturation, [Points](https://github.com/Lamproom/points) for where sound goes, [Coupler](https://github.com/Lamproom/coupler) for batteries, Bluetooth, USB drives and key lights, [Telegraph](https://github.com/Lamproom/telegraph) for notifications, [Lineside](https://github.com/Lamproom/lineside) for screenshots, [Layover](https://github.com/Lamproom/layover) for the screensaver and idle, [Daypress](https://github.com/Lamproom/daypress) for the daily botanical wallpaper, [Concourse](https://github.com/Lamproom/concourse) for launching, switching and the clipboard, [Freight](https://github.com/Lamproom/freight) for files, transfers, and the file chooser portal and [Timetable](https://github.com/Lamproom/timetable) for the day. The header above tours each lamp in the bar; full drawer walkthroughs are [below](#walkthroughs). <!-- suite-summary:end -->
- **The apps talk to each other.** Opening any app's drawer closes whichever one was open, by a lamp, a key or the command line ([bar-anchor](https://github.com/Lamproom/bar-anchor)'s one-drawer rule). A stopped meeting in Logbook queues its transcript in Switchyard, behind any build. Layover won't start the saver while Logbook is on air or a meeting is minutes away, and draws at half rate while Switchyard builds. Timetable reads its calendar address from broker, and agents ask Tablet for the VPN and Waybill for my decisions instead of guessing.
- **Pictures that can't go stale.** The animation above and the widget strips are drawn from the real Gantry config and theme by [`docs/bar/build.py`](docs/bar/README.md), not screenshotted, so they change when the bar does. Each app's [walkthrough](#walkthroughs) below comes straight from that app's own README hero, built on the same bar through [herokit](https://github.com/Lamproom/herokit).
- **A one-reboot rebuild.** [`rebuild/`](rebuild/README.md) takes a blank machine from the Arch ISO to a working Niri session with every package installed.
- **[Field notes](#field-notes)** for the problems real hardware threw at it, so you don't lose the evening I did.

<p align="center">
  <img src="Pictures/desktop.png" width="100%" alt="A real screenshot of the desktop on niri: Neovide on Telegraph's desk.rs, with kitty showing fastfetch and Telegraph's git log stacked beside it, all blurred behind the scrim of the Roundhouse drawer, open over its lamp on the Machine tab: meters for CPU, CPU temperature, GPU, memory, disk wait and network, the last minute of CPU temperature, CPU by app, and a heads-up that the CPU is at its limit, mostly from a picture-disc build that yields. The Gantry bar shows the Concourse search, the workspace tape and the window title on the left; on the right, Tannoy's now playing, the lamps pill with Roundhouse lit red, Points' volume on Desk and Coupler's battery, Telegraph's bell with its unread count and Lineside's camera, the quiet-lamps arrow, then Timetable and the clock.">
  <br><sub>The real thing on niri: Neovide, fastfetch and a git log behind the Roundhouse drawer's blurred scrim, open from its lamp in the Gantry bar.</sub>
</p>

## Quick start

```bash
sudo pacman -S stow
git clone https://github.com/NathanielInman/dotfiles.git ~/Sites/dot-files
cd ~/Sites/dot-files

./install.sh -l              # list the packages
./install.sh gantry nvim     # link just those into ~
./install.sh -a              # or everything
```

`./install.sh -u nvim` removes a package and `./install.sh -r nvim` restows it after a pull. Stow refuses to overwrite a real file, so move an existing config aside before installing over it; `-a` carries on and lists the packages it had to leave. Every directory stays real and each file is its own link, so what an app saves beside its config stays out of the clone, and a new file in a package needs `-r` to be linked. `bash` uses `bash-completion` and `blesh-git` (typeahead, syntax highlighting) when installed, `git` reads your name and credentials from `~/.gitconfig`, and `hyprland` sets NVIDIA variables when the NVIDIA driver is loaded. Stowing `gantry` alone leaves the app lamps blank until the apps are installed; see [The suite](#the-suite).

## The bar

Every widget in [`packages/gantry`](packages/gantry/.config/gantry), as it looks in the bar. The name links to the program or config behind it.

<!-- bar-widgets:start -->
| | Widget | What it does | Needs |
|---|---|---|---|
| <img src="Pictures/bar/widgets/tannoy.svg" height="36" alt="Tannoy"> | [Tannoy](https://github.com/Lamproom/tannoy) | Now playing from any MPRIS player: an animated 3-bar equalizer while playing, rounded cover art, the track title, and a continuous progress underline. Click for the [Tannoy](https://github.com/Lamproom/tannoy) drawer: scrub, podcast skips, which player the media keys follow, the output device. Right-click skips, middle-click pauses, scroll seeks. While do not disturb is on only a dim note shows, so titles stay off screen shares. | [Tannoy](https://github.com/Lamproom/tannoy), [Telegraph](https://github.com/Lamproom/telegraph) |
| <img src="Pictures/bar/widgets/roundhouse.svg" height="36" alt="Roundhouse"> | [Roundhouse](https://github.com/Lamproom/roundhouse) | Three concentric gauge arcs for CPU, memory, and GPU: calm frost at rest, amber for a heads-up, and red when the machine needs you. Click it for the [Roundhouse](https://github.com/Lamproom/roundhouse) drawer: CPU, GPU, memory, disks and why the lamp is lit. | [Roundhouse](https://github.com/Lamproom/roundhouse) |
| <img src="Pictures/bar/widgets/switchyard.svg" height="36" alt="Switchyard"> | [Switchyard](https://github.com/Lamproom/switchyard) | A 3-aspect railway signal for [Switchyard](https://github.com/Lamproom/switchyard), the board that builds, launches and deploys everything, with heavy builds sharing one queue: green at rest, pulsing amber while building, pulsing red when a run breaks or a probe is down. | [Switchyard](https://github.com/Lamproom/switchyard) |
| <img src="Pictures/bar/widgets/waybill.svg" height="36" alt="Waybill"> | [Waybill](https://github.com/Lamproom/waybill) | The lamp for [Waybill](https://github.com/Lamproom/waybill), the task board my agents work from: dim until a task of mine holds other work up or a decision is waiting on me, then amber (with a count when `show_values` is on). Click opens the drawer, where a decision is settled with one click; right-click brings the board on workspace 6 forward. | [Waybill](https://github.com/Lamproom/waybill), `task` |
| <img src="Pictures/bar/widgets/broker.svg" height="36" alt="Signal Box"> | [Signal Box](https://github.com/Lamproom/credential-broker#signal-box) | A draining circular grant gauge for [Signal Box](https://github.com/Lamproom/credential-broker#signal-box): the frost ring shrinks with the soonest secret grant (with the live count beside it when `show_values` is on), and the core pulses amber while an agent is asking. Click for the panel, middle-click revokes everything. | [credential-broker](https://github.com/Lamproom/credential-broker) |
| <img src="Pictures/bar/widgets/tablet.svg" height="36" alt="Tablet"> | [Tablet](https://github.com/Lamproom/tablet) | The lamp for [Tablet](https://github.com/Lamproom/tablet), networking and the work VPN: green on Ethernet or Wi-Fi, frost only while the tunnel is up and a probe answers through it, plain until one has, amber while it connects, waits on a web sign-in or an agent's request, or is degraded, orange when stale or behind a captive portal, red when it failed, dropped, or lost its link. Click opens the drawer, right-click opens it on Checks, middle-click checks now. | [Tablet](https://github.com/Lamproom/tablet), `openvpn3` |
| <img src="Pictures/bar/widgets/logbook.svg" height="36" alt="Logbook"> | [Logbook](https://github.com/Lamproom/logbook) | One On Air lamp for the mic: a dim mic glyph while quiet, a 5-bar frost VU meter while another app has the mic, a pulsing red 5-bar VU meter while recording or dictating (with a matching pip on the active workspace), and an amber mic while transcribing. Click for the [Logbook](https://github.com/Lamproom/logbook) drawer; right-click stops, middle-click dictates. | [Logbook](https://github.com/Lamproom/logbook), `whisper-cpp`, `gpu-screen-recorder`, `ffmpeg` |
| <img src="Pictures/bar/widgets/tender.svg" height="36" alt="Tender"> | [Tender](https://github.com/Lamproom/tender) | Four vertical fuel tanks for [Tender](https://github.com/Lamproom/tender), tracking Antigravity's 5h Nano Banana quota and monthly ElevenLabs, Suno, and Meshy balances (red under 8%, amber under 25%, calm fg otherwise). Click opens Overview and the token Ledger; middle-click locks or unlocks paid API calls, right-click opens AI Studio billing. | [Tender](https://github.com/Lamproom/tender), [broker](https://github.com/Lamproom/credential-broker) |
| <img src="Pictures/bar/widgets/points.svg" height="36" alt="Points"> | [Points](https://github.com/Lamproom/points) | Inline volume fader with the active output's icon and name (and volume percent when `show_values` is on), amber when muted or sound goes nowhere. It moves to the headset when the headset comes on and back when it goes off, and marks muted agent workspaces on the tape. Click opens the mixer, right-click the devices, middle-click mutes and scrolling sets the volume. | [Points](https://github.com/Lamproom/points) |
| <img src="Pictures/bar/widgets/coupler.svg" height="36" alt="Coupler"> | [Coupler](https://github.com/Lamproom/coupler) | Horizontal battery gauge for the device that runs out first (with a warm Kelvin dot when the key lights are on): calm while every battery is fine, amber at 25%, red at 10%, frost while it charges. Click opens the drawer: every device with its battery and Connect, the key lights and their presets, and the log of connects. Right-click toggles the key lights. | [Coupler](https://github.com/Lamproom/coupler), BlueZ, UPower |
| <img src="Pictures/bar/widgets/coupler-drives.svg" height="36" alt="Drives"> | [Drives](https://github.com/Lamproom/coupler) | Quiet-until-mounted USB drive lamp from [Coupler](https://github.com/Lamproom/coupler): hidden when no removable drive is attached, frost while mounted, amber while flushing writes or waiting on LUKS unlock, and red when an eject is blocked or errors. Click opens the Drives tab in Coupler; right-click quick-ejects. | [Coupler](https://github.com/Lamproom/coupler), UDisks2 |
| <img src="Pictures/bar/widgets/telegraph.svg" height="36" alt="Telegraph"> | [Telegraph](https://github.com/Lamproom/telegraph) | The bell for [Telegraph](https://github.com/Lamproom/telegraph), the notification daemon: dim when nothing is unread, frost with a count, amber when one waits on an answer, red only when one needs you. Click opens the drawer of what came in, grouped by app and searchable back 30 days. Right-click is do not disturb: the bell crosses out, popups wait in the drawer and the song title hides. Middle-click dismisses everything. | [Telegraph](https://github.com/Lamproom/telegraph) |
| <img src="Pictures/bar/widgets/lineside.svg" height="36" alt="Lineside"> | [Lineside](https://github.com/Lamproom/lineside) | The lamp for [Lineside](https://github.com/Lamproom/lineside), screenshots: a camera (with today's shot count when `show_values` is on), frost for a few minutes after one and amber while an agent waits for one. Super+P freezes the screen and takes a region in two clicks, and each shot is named for the app it shows. Click opens the shelf of shots, where one is copied, edited or sent to the agent that asked; right-click takes a region. | [Lineside](https://github.com/Lamproom/lineside) |
| <img src="Pictures/bar/widgets/layover.svg" height="36" alt="Layover"> | [Layover](https://github.com/Lamproom/layover) | The moon for [Layover](https://github.com/Lamproom/layover), the screensaver and screen locker (built-in `layover-lock`): dim in the quiet drawer while armed, promoted into the bar in amber while something keeps the saver away (a meeting about to start), red while a video, a call or a hold keeps the screens on, and the tooltip says which. After 15 minutes idle a hack runs; after an hour the session locks with `layover-lock` and the screens turn off. Click opens the drawer; middle-click starts now, right-click holds for an hour. | [Layover](https://github.com/Lamproom/layover) |
| <img src="Pictures/bar/widgets/daypress.svg" height="36" alt="Daypress"> | [Daypress](https://github.com/Lamproom/daypress) | The leaf for [Daypress](https://github.com/Lamproom/daypress), the daily vector botanical wallpaper engine: dim in the quiet drawer while active, promoted into the bar in amber while pinned or low on unseen plates, red on error. Traces curated specimens into semantic SVG plates graded in OKLCH across Nord, Gruvbox, Catppuccin, or Warm Paper with an optional Species Info Card. Click opens the drawer; right-click advances to the next plate, middle-click pins. | [Daypress](https://github.com/Lamproom/daypress) |
| <img src="Pictures/bar/widgets/concourse.svg" height="36" alt="Concourse"> | [Concourse](https://github.com/Lamproom/concourse) | The clipboard lamp for [Concourse](https://github.com/Lamproom/concourse), the launcher on Super+D: dim in the quiet drawer while what I copy is recorded, promoted into the bar in amber while a screen share hides the previews or it is paused, red when the watcher is down. Click opens the history, where Enter pastes into the window I came from; right-click pauses it for 30 minutes. | [Concourse](https://github.com/Lamproom/concourse) |
| <img src="Pictures/bar/widgets/freight.svg" height="36" alt="Freight"> | [Freight](https://github.com/Lamproom/freight) | Quiet file manager and transfer lamp for [Freight](https://github.com/Lamproom/freight): dim in the desk drawer while idle, frost with progress while transferring, and red when a transfer hits a conflict, fails, or Freight's daemon is down. Click toggles the drawer, where undo says what it will reverse; right-click opens the file manager window. | [Freight](https://github.com/Lamproom/freight) |
| <img src="Pictures/bar/widgets/power-menu.svg" height="36" alt="Power"> | [Power](packages/gantry/.config/gantry/gantry.toml) | [Concourse](https://github.com/Lamproom/concourse)'s power screen tucked inside the quiet drawer: lock (via [Layover](https://github.com/Lamproom/layover)'s `layover-lock`), screens off, hold the idle line and the screensaver on top, suspend, log out, reboot and shut down under them. Those four ask twice and say which builds are still running. | [Concourse](https://github.com/Lamproom/concourse), [Layover](https://github.com/Lamproom/layover) |
| <img src="Pictures/bar/widgets/timetable.svg" height="36" alt="Timetable"> | [Timetable](https://github.com/Lamproom/timetable) | The clock with your next meeting and a micro day-strip ribbon along the bottom edge: amber 10 minutes out, red with Join at start time, a countdown during a focus block. Click for the [Timetable](https://github.com/Lamproom/timetable) drawer: Chicago, EET and GMT side by side, Join on workspace 2, the day with its free gaps, and focus blocks. Middle-click joins, right-click opens the month. | [Timetable](https://github.com/Lamproom/timetable), a Google Calendar secret iCal address in broker |
| <img src="Pictures/bar/widgets/steam.svg" height="36" alt="Steam"> | [Steam](packages/gantry/.config/gantry/gantry.toml) | Gantry's built-in Steam button, shown while Steam runs, in place of Steam's tray icon. Click floats the Friends List or hides it; right-click opens Steam's menu: Friends, Library, Store, Settings and Quit. | `steam` |
<!-- bar-widgets:end -->

Gantry reads [`packages/gantry/.config/gantry/gantry.toml`](packages/gantry/.config/gantry/gantry.toml) and auto-discovers every installed Lamproom app on `$PATH`:

```toml
suite = "auto"
theme = "nord"
form = "pills"
height = 38

[workspaces]
style = "tape"

[lamps]
style = "instruments"
```

### Walkthroughs

<!-- bar-walkthroughs:start -->
Each app draws its own drawer walkthrough on the same Gantry bar. Expand one below, or click the animation to open its repo.

<details>
<summary><strong>Gantry</strong> - the bar itself</summary>

<p align="center">
  <a href="https://github.com/Lamproom/gantry">
    <img src="https://raw.githubusercontent.com/Lamproom/gantry/main/docs/assets/hero.svg" width="100%" alt="Gantry walkthrough">
  </a>
</p>

</details>

<details>
<summary><strong>Tannoy</strong> - what's playing</summary>

<p align="center">
  <a href="https://github.com/Lamproom/tannoy">
    <img src="https://raw.githubusercontent.com/Lamproom/tannoy/main/docs/assets/hero.svg" width="100%" alt="Tannoy walkthrough">
  </a>
</p>

</details>

<details>
<summary><strong>Roundhouse</strong> - the machine's health</summary>

<p align="center">
  <a href="https://github.com/Lamproom/roundhouse">
    <img src="https://raw.githubusercontent.com/Lamproom/roundhouse/main/docs/assets/hero.svg" width="100%" alt="Roundhouse walkthrough">
  </a>
</p>

</details>

<details>
<summary><strong>Switchyard</strong> - builds and deploys</summary>

<p align="center">
  <a href="https://github.com/Lamproom/switchyard">
    <img src="https://raw.githubusercontent.com/Lamproom/switchyard/main/docs/assets/hero.svg" width="100%" alt="Switchyard walkthrough">
  </a>
</p>

</details>

<details>
<summary><strong>Waybill</strong> - the task list my agents work from</summary>

<p align="center">
  <a href="https://github.com/Lamproom/waybill">
    <img src="https://raw.githubusercontent.com/Lamproom/waybill/main/docs/assets/hero.svg" width="100%" alt="Waybill walkthrough">
  </a>
</p>

</details>

<details>
<summary><strong>Signal Box</strong> - the secrets agents hold</summary>

<p align="center">
  <a href="https://github.com/Lamproom/credential-broker#signal-box">
    <img src="https://raw.githubusercontent.com/Lamproom/credential-broker/master/artwork/hero.svg" width="100%" alt="Signal Box walkthrough">
  </a>
</p>

</details>

<details>
<summary><strong>Tablet</strong> - networking and the work VPN</summary>

<p align="center">
  <a href="https://github.com/Lamproom/tablet">
    <img src="https://raw.githubusercontent.com/Lamproom/tablet/main/docs/assets/hero.svg" width="100%" alt="Tablet walkthrough">
  </a>
</p>

</details>

<details>
<summary><strong>Logbook</strong> - the mic</summary>

<p align="center">
  <a href="https://github.com/Lamproom/logbook">
    <img src="https://raw.githubusercontent.com/Lamproom/logbook/main/docs/assets/hero.svg" width="100%" alt="Logbook walkthrough">
  </a>
</p>

</details>

<details>
<summary><strong>Tender</strong> - Nano Banana image quota and Gemini API Prepay saturation</summary>

<p align="center">
  <a href="https://github.com/Lamproom/tender">
    <img src="https://raw.githubusercontent.com/Lamproom/tender/main/docs/assets/hero.svg" width="100%" alt="Tender walkthrough">
  </a>
</p>

</details>

<details>
<summary><strong>Points</strong> - where sound goes</summary>

<p align="center">
  <a href="https://github.com/Lamproom/points">
    <img src="https://raw.githubusercontent.com/Lamproom/points/main/docs/assets/hero.svg" width="100%" alt="Points walkthrough">
  </a>
</p>

</details>

<details>
<summary><strong>Coupler</strong> - batteries, Bluetooth, USB drives and key lights</summary>

<p align="center">
  <a href="https://github.com/Lamproom/coupler">
    <img src="https://raw.githubusercontent.com/Lamproom/coupler/main/docs/assets/hero.svg" width="100%" alt="Coupler walkthrough">
  </a>
</p>

</details>

<details>
<summary><strong>Telegraph</strong> - notifications</summary>

<p align="center">
  <a href="https://github.com/Lamproom/telegraph">
    <img src="https://raw.githubusercontent.com/Lamproom/telegraph/main/docs/assets/hero.svg" width="100%" alt="Telegraph walkthrough">
  </a>
</p>

</details>

<details>
<summary><strong>Lineside</strong> - screenshots</summary>

<p align="center">
  <a href="https://github.com/Lamproom/lineside">
    <img src="https://raw.githubusercontent.com/Lamproom/lineside/main/docs/assets/hero.svg" width="100%" alt="Lineside walkthrough">
  </a>
</p>

</details>

<details>
<summary><strong>Layover</strong> - the screensaver and idle</summary>

<p align="center">
  <a href="https://github.com/Lamproom/layover">
    <img src="https://raw.githubusercontent.com/Lamproom/layover/main/docs/assets/hero.svg" width="100%" alt="Layover walkthrough">
  </a>
</p>

</details>

<details>
<summary><strong>Daypress</strong> - the daily botanical wallpaper</summary>

<p align="center">
  <a href="https://github.com/Lamproom/daypress">
    <img src="https://raw.githubusercontent.com/Lamproom/daypress/main/docs/assets/hero.svg" width="100%" alt="Daypress walkthrough">
  </a>
</p>

</details>

<details>
<summary><strong>Concourse</strong> - launching, switching and the clipboard</summary>

<p align="center">
  <a href="https://github.com/Lamproom/concourse">
    <img src="https://raw.githubusercontent.com/Lamproom/concourse/main/docs/assets/hero.svg" width="100%" alt="Concourse walkthrough">
  </a>
</p>

</details>

<details>
<summary><strong>Freight</strong> - files, transfers, and the file chooser portal</summary>

<p align="center">
  <a href="https://github.com/Lamproom/freight">
    <img src="https://raw.githubusercontent.com/Lamproom/freight/main/docs/assets/hero.svg" width="100%" alt="Freight walkthrough">
  </a>
</p>

</details>

<details>
<summary><strong>Timetable</strong> - the day</summary>

<p align="center">
  <a href="https://github.com/Lamproom/timetable">
    <img src="https://raw.githubusercontent.com/Lamproom/timetable/main/docs/assets/hero.svg" width="100%" alt="Timetable walkthrough">
  </a>
</p>

</details>
<!-- bar-walkthroughs:end -->

## The suite

<!-- suite:start -->
Eighteen of the widgets are front ends for seventeen apps that live in their own repos in the [Lamproom](https://github.com/Lamproom) organization. Each app describes itself in a `suite.toml` beside its README hero, and `docs/bar/build.py` writes this section from those files, so it changes when an app does.

| App | In the bar | Replaced | Built in | Runs on | Package | Stow here |
|---|---|---|---|---|---|---|
| [Tannoy](https://github.com/Lamproom/tannoy) | 3-bar equalizer, rounded cover, song title and progress underline from any MPRIS player | `currently-playing.sh` | Rust | Linux, Windows, macOS | `lamproom-tannoy-bin` | `tannoy` |
| [Roundhouse](https://github.com/Lamproom/roundhouse) | Three concentric gauge arcs for CPU, memory and GPU: calm frost, amber or red, and a drawer that says why |  | Rust | Linux (Windows, macOS planned) | `lamproom-roundhouse-bin` | `roundhouse` |
| [Switchyard](https://github.com/Lamproom/switchyard) | A 3-aspect build signal: green at rest, amber while building or when something wants a look, red when a run fails or a probe is down |  | Rust | Linux, Windows, macOS | `lamproom-switchyard-bin` | `switchyard` |
| [Waybill](https://github.com/Lamproom/waybill) | Amber when a decision or a task of yours holds work up | `vit` | Rust | Linux, Windows, macOS | `lamproom-waybill-bin` | `waybill` |
| [Signal Box](https://github.com/Lamproom/credential-broker#signal-box) | A draining frost ring for the soonest grant, pulsing amber inside while an agent asks |  | Go | Linux, Windows, macOS | `lamproom-credential-broker-bin` |  |
| [Tablet](https://github.com/Lamproom/tablet) | Green on LAN/Wi-Fi, frost when VPN probes answer, amber/orange/red on trouble | `vpn.sh` | Rust | Linux, Windows, macOS | `lamproom-tablet-bin` | `tablet` |
| [Logbook](https://github.com/Lamproom/logbook) | A 5-bar VU meter (and workspace pip) for meetings, captures, dictation and any app with the mic | `meeting-record.sh`, `screen-record.sh`, `voxtype-status.sh` | Rust | Linux, Windows, macOS | `lamproom-logbook-bin` |  |
| [Tender](https://github.com/Lamproom/tender) | Four vertical fuel tanks for Antigravity quota and monthly ElevenLabs, Suno and Meshy credits |  | Rust | Linux (Windows, macOS planned) | `lamproom-tender-bin` |  |
| [Points](https://github.com/Lamproom/points) | Inline volume fader with the active device name, dim while muted, amber when sound goes nowhere | `headset-autoswitch.sh`, `workspace-mute.py`, `audio-switch.sh`, `swayosd` | Rust | Linux | `lamproom-points-bin` | `points` |
| [Coupler](https://github.com/Lamproom/coupler) | Horizontal battery gauge for the device that runs out first, with a warm Kelvin dot while key lights are on | `mouse-battery.sh`, `keylights.sh`, `keylights-toggle.sh`, `blueman-applet` | Rust | Linux | `lamproom-coupler-bin` | `coupler` |
| [Telegraph](https://github.com/Lamproom/telegraph) | How many notifications are unread, red only when one needs you | `swaync`, `popup-watchdog.sh`, `log-notification.sh` | Rust | Linux | `lamproom-telegraph-bin` | `telegraph` |
| [Lineside](https://github.com/Lamproom/lineside) | How many shots you took today, amber while an agent waits for one | `screenshot.sh`, `share-picker.py`, `share-picker.sh` | Rust | Linux | `lamproom-lineside-bin` | `lineside` |
| [Layover](https://github.com/Lamproom/layover) | The moon in the quiet drawer: dim while armed, promoted into the bar in amber or red when held | `hypridle` | Rust | Linux, Windows, macOS | `lamproom-layover-bin` |  |
| [Daypress](https://github.com/Lamproom/daypress) | The leaf in the quiet drawer: dim while active, amber while pinned or low on plates, orange when the wallpaper is out of date, red on error | `wallpaper.sh` | Rust | Linux (Windows, macOS planned) | `lamproom-daypress-bin` |  |
| [Concourse](https://github.com/Lamproom/concourse) | The clipboard in the quiet drawer: dim while recording, promoted in amber when paused or screen-sharing | `walker`, `elephant` | Rust | Linux | `lamproom-concourse-bin` | `concourse` |
| [Freight](https://github.com/Lamproom/freight) | Quiet when idle; transfer progress while busy, red for a conflict or a failure | `thunar`, `thunar-archive-plugin`, `tumbler`, `file-roller` | Rust | Linux | `lamproom-freight-bin` | `freight` |
| [Timetable](https://github.com/Lamproom/timetable) | The clock and day-strip ribbon, with the next meeting beside it | `timezone.sh`, `pomodoro.sh` | Rust | Linux, Windows, macOS | `lamproom-timetable-bin` | `timetable` |

[Lamproom/pkgbuilds](https://github.com/Lamproom/pkgbuilds) holds the Arch package for each app, built from its releases, and `paru` installs and upgrades from there. The `paru` package here adds that repo to its config, and `lamproom` pulls in every app:

```bash
cd ~/Sites/dot-files
./install.sh paru
paru -Sy --pkgbuilds && paru -S lamproom
./install.sh gantry concourse coupler freight lineside points roundhouse switchyard tablet tannoy telegraph timetable waybill
systemctl --user daemon-reload
```

`paru -Syu` upgrades them with everything else. For one app, install its package from the table instead of `lamproom`. To build one from source, or to run one on Windows or macOS, see its README.

Some apps need a step of their own the first time:

```bash
# Gantry
systemctl --user enable --now gantry.service
# Switchyard
yard setup
# Signal Box
sudo pacman -S --needed --asdeps age pcsclite ccid age-plugin-yubikey yubikey-manager
sudo pacman -S --needed --asdeps gtk4-layer-shell webkitgtk-6.0   # for Signal Box
sudo systemctl enable --now pcscd.socket
# Tablet
sudo install -Dm644 /usr/share/doc/lamproom-tablet-bin/polkit/50-tablet.rules /etc/polkit-1/rules.d/50-tablet.rules
# Logbook
logbook setup --systemd   # the Switchyard task and the user service
# Points
systemctl --user enable --now points.service
# Coupler
systemctl --user enable --now coupler.service
# Telegraph
systemctl --user mask swaync.service
systemctl --user reload dbus-broker.service
systemctl --user enable --now telegraph.service
# Lineside
systemctl --user enable --now lineside.service
systemctl --user restart xdg-desktop-portal
# Layover
systemctl --user enable --now layover.service
# Daypress
systemctl --user enable --now daypress.service
daypress apply
# Concourse
systemctl --user enable --now concourse.service
# Freight
systemctl --user enable --now freight.service
systemctl --user restart xdg-desktop-portal
# Timetable
broker set TIMETABLE_ICAL_URL --public --desc "Google Calendar secret iCal address for Timetable"
```

Then check them:

```bash
lamproom doctor
lamproom status
```
<!-- suite:end -->

### On this desk

How the apps are wired into this setup, beyond their own install:

- **Tannoy** takes the media keys in `config.kdl`.
- **Logbook** records a meeting on F14, drops a mark that becomes a heading in the transcript on Shift+F14, and records a region of the screen on Super+R. Its transcribe task is `tasks.d/logbook.toml` in the `switchyard` package.
- **Timetable** reads Google Calendar's secret iCal address from broker as `TIMETABLE_ICAL_URL` (public tier, so no touch), never from a file here. Join switches to workspace 2 and opens the Zoom or Meet link; reminders at 5 and 1 minutes go through Telegraph, so do not disturb holds them.
- **Tablet** checks the tunnel's DNS, which the `openvpn3-tun-dns` hook still applies ([field note](docs/openvpn3-vpn-dns.md)). Agents run `tablet why <host>` before blaming a service and `tablet need dt -- <command>` to ask for the VPN.
- **Waybill** lives on workspace 6: the autostart line and the window rule are in `packages/niri`, and `waybill-board` brings that window forward. My agents work the Taskwarrior list through its `waybill` command.
- **Layover** locks with its own `layover-lock` (Super+Escape runs `layover lock`) and starts with the session through `layover.service`.
- **Coupler** keeps the key lights' addresses and the camera preset in `packages/coupler`, where `lightson` and `lightsoff` read them too. It handles first-time Bluetooth pairing inside its drawer (with a fallback to `blueman-manager` or `bluetoothctl` for edge cases) and uses `/etc/polkit-1/rules.d/50-coupler.rules` for one-click UB500 resets and `bt-force-central`.
- **Lineside** answers the screen-share portal through its own portal backend (`packages/portal` points Niri at it), and takes Super+P, Super+Ctrl+P and Super+I in `config.kdl`. Agents read `lineside last --path` (or `~/Downloads/current.png`, which it keeps) and ask for a shot with `lineside request`.
- **Concourse** needs no config; `packages/concourse` only says which workspace is my agents' and where notes open.
- **Gantry** auto-discovers installed Lamproom apps on `$PATH` (`suite = "auto"`), so apps without a companion package here (Signal Box, Logbook, Layover, Daypress) need nothing stowed.

## Packages

| | Package | What it holds |
| --- | --- | --- |
| Desktop | `niri` | Scrollable-tiling Wayland compositor (KDL config) |
| | `roadbed` | Lamproom-native Wayland compositor config (includes Niri config plus Siding, Trust, Privacy, OLED, and PBP) |
| | `gantry` | The bar above (`gantry.toml`) |
| | `telegraph` | Telegraph's D-Bus activation file, which makes it the notification daemon |
| | `points` | Where each device's sound goes |
| | `coupler` | Coupler's config (the key lights and their camera preset) |
| | `lineside` | Lineside's config (screen shares take the left monitor without asking) |
| | `freight` | Freight's config (pinned repos, CIFS cache, Snapper/Restic roots) |
| | `portal` | Which portal backends niri and Roadbed use: Lamproom, Lineside, and Freight, with GTK fallback |
| | `kitty` | Terminal |
| | `pipewire` | rtkit wait and WirePlumber no-suspend drop-ins |
| | `fontconfig` | Maps `monospace` to PragmataPro Mono Liga |
| | `chrome` | Chrome Wayland flags |
| Shell | `bash` | Bash, session env (`environment.d`), `ble.sh`, and `.inputrc` |
| | `bin` | Shell-agnostic helper scripts and broker wrappers in `~/.local/bin` |
| | `starship` | Prompt |
| Editors | `nvim` | Standalone lazy.nvim config ([README](packages/nvim/.config/nvim/README.md)) |
| Dev tools | `git` | Git config with the delta pager |
| | `biome` | Global Biome formatter and linter config |
| | `cargo` | Cargo dev profile that keeps `target/` small |
| | `task` | Taskwarrior, pointed at the list Waybill draws |
| | `topgrade` | Upgrade everything in one command |
| | `paru` | AUR helper config: removes build-only dependencies after each install, and adds the repo the suite installs from |
| | `t3code` | T3 Code color theme |
| Companions | `bar-anchor` | The bar's font and glass panel for every drawer in the suite |
| | `lamproom` | Session profiles, output settling, security, login apps, and declarative default apps (`defaults.toml`) |
| | `roundhouse` | Config for the Roundhouse drawer |
| | `switchyard` | Tasks for the Switchyard board |
| | `waybill` | Which tags need my hands, and the projects Waybill's lint knows |
| | `tender` | Monthly credit services (ElevenLabs, Suno, Meshy) and the day each refills |
| | `tablet` | An example VPN profile with the probes Tablet checks |
| | `tannoy` | Tannoy's Change button, pointed at Points' devices |
| | `timetable` | Where Timetable reads the calendar, and the purple clock |
| | `concourse` | Which workspace is my agents' and where notes open |

The companion packages configure apps from [The suite](#the-suite).

## Field notes

Fixes for things that broke on this machine, each written up where it lives:

- [NVIDIA hoards VRAM under Niri](docs/system-files.md#nvidia-hoards-vram-under-niri): one driver profile setting stops the leak. Downgrading doesn't.
- [Bluetooth headset stutters at full signal](docs/system-files.md#bluetooth-headset-stutters-at-full-signal): the PC had ended up as the peripheral. A udev rule switches it back on every link.
- [openvpn3 ignores the DNS the server pushes](docs/openvpn3-vpn-dns.md), so internal hosts don't resolve.
- [Hold-to-talk without key-release binds](docs/system-files.md#hold-to-talk-dictation), and without giving your user every keystroke.
- [Never losing uncommitted work](docs/sites-nightly-backup.md): a 3am job puts every dirty checkout in `~/Sites` on its remote, and an [encrypted home backup](rebuild/README.md#the-backup-it-restores) takes everything else.
- [A Claude Code statusline](docs/setting-up-archlinux.md#claude-code-statusline) with context, usage window and cost.
- [Drawing the README's bar from the real config](docs/bar/README.md), and adding a widget to it.

## Rebuilding a machine

[`docs/setting-up-archlinux.md`](docs/setting-up-archlinux.md) is the full guide for my desktop (Ryzen 9800X3D, RTX 3080, three NVMe drives) and explains why each package is there. [`rebuild/`](rebuild/README.md) scripts it with one reboot: `bootstrap.sh` and `10-live.sh` on the live ISO, `40-first-boot.sh` afterwards. A step that fails either stops and hands over to a person or, if it's minor, goes in `/var/log/rebuild/followups.md` for later.

[`pkglist/`](pkglist) lists every explicitly installed package, refreshed nightly, so a rebuild installs everything in one pass:

```bash
grep -v '^#' pkglist/repo.txt | sudo pacman -S --needed -
grep -v '^#' pkglist/aur.txt  | paru -S --needed -
```

Files outside `$HOME` (udev rules, systemd units, the NVIDIA profile, the Niri launcher) install with `./install.sh -s`. [`docs/system-files.md`](docs/system-files.md) says what each one does.

## License

[MIT](LICENSE) for what I wrote. `packages/nvim` carries its [own license](packages/nvim/.config/nvim/LICENSE).

---

<p align="center">
  I'm Nathaniel Inman, a software engineer who makes roguelikes for fun.<br>
  <a href="https://nathanielinman.com">nathanielinman.com</a> ·
  <a href="https://github.com/NathanielInman">GitHub</a> ·
  <a href="https://www.linkedin.com/in/nathanielinman">LinkedIn</a> ·
  <a href="https://codepen.io/NathanielInman">CodePen</a>
</p>
