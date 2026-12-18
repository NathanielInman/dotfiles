# Arch + Hyprland dotfiles

<p align="center">
  <img src="Pictures/bar/hero.svg" width="100%" alt="A Hyprland desktop under a floating waybar of frosted pills: workspaces with a glyph per open window, the window title, Tannoy&#x27;s cover and song, a pill of lamps for the programs in the suite, the audio pill, the desk pill with its drawer arrow and the Timetable clock. The tour goes left to right. The Tannoy player slides out of the cover, and picking Chrome swaps the bar to a podcast. A build turns the Roundhouse lamp red; its drawer says memory is stalling, then memory frees and the lamp calms. The Switchyard board opens from its own signal, android waiting for memory until storefront finishes. The Waybill lamp turns amber when an agent files a decision; its drawer lists what waits on you with the decision&#x27;s options as buttons, and a click on one rules and dims the lamp. An agent asks for a secret: broker&#x27;s request window waits for a YubiKey touch while the Signal Box lamp turns to an amber key, then the Signal Box panel lists every live grant and Revoke all dims the lamp. The Tablet lamp opens a drawer that starts the work VPN, pulses amber through the web sign-in and turns frost; the drawer shows the tunnel held, then stale when nothing gets through, and Reconnect brings it back. Logbook&#x27;s lamp turns frost when Chrome takes the mic; its drawer records the meeting on air while do not disturb crosses out Telegraph&#x27;s bell and hides the song, marks a moment and stops, and the transcript is ready to copy; dictation types a comment into the editor. Tender&#x27;s spark turns amber while the image quota resets; its drawer locks the paid API and lists what every call cost. Points&#x27; lamp moves to the headset when it comes on; its drawer mixes every app, then lists every output and input. Coupler&#x27;s lamp turns amber on the headset&#x27;s low battery, Connect in its drawer brings a soundbar in, and a right-click on the lamp warms the room with the key lights. A Telegraph popup arrives and the bell turns red for a failed build; its drawer lists what came in, and clearing the build calms the bell. Do not disturb on the bell hides the song, then Lineside&#x27;s camera shows a new shot and its drawer opens on the day&#x27;s shots. The desk drawer slides the quiet lamps and the power menu out of its arrow: Layover&#x27;s moon opens the idle line, and a hold moves it into the bar in red; Daypress&#x27;s leaf opens today&#x27;s botanical wallpaper and its calendar; Concourse&#x27;s clipboard opens the history and pastes a clip. The Timetable clock names the next meeting, its drawer starts a focus block, then the clock turns amber and red to join. A ring at the top left fills once over the tour.">
</p>

<p align="center">
  <a href="docs/setting-up-archlinux.md"><img alt="Arch Linux" src="https://img.shields.io/badge/Arch_Linux-1793D1?style=flat-square&logo=arch-linux&logoColor=white"></a>
  <a href="packages/hyprland/.config/hypr"><img alt="Hyprland, Lua config" src="https://img.shields.io/badge/Hyprland-Lua_config-58E1FF?style=flat-square&logo=hyprland&logoColor=white"></a>
  <a href="packages/nvim/.config/nvim/README.md"><img alt="Neovim" src="https://img.shields.io/badge/Neovim-57A143?style=flat-square&logo=neovim&logoColor=white"></a>
  <a href="packages/zsh/.zshrc"><img alt="Zsh" src="https://img.shields.io/badge/Zsh-F15A24?style=flat-square&logo=zsh&logoColor=white"></a>
  <a href="docs/fonts.md"><img alt="PragmataPro" src="https://img.shields.io/badge/PragmataPro-1BB91F?style=flat-square"></a>
</p>

<p align="center">
  <a href="#quick-start">Quick start</a> ·
  <a href="#the-bar">The bar</a> ·
  <a href="#the-suite">The suite</a> ·
  <a href="#packages">Packages</a> ·
  <a href="#field-notes">Field notes</a> ·
  <a href="#rebuilding-a-machine">Rebuilding a machine</a>
</p>

My Arch Linux desktop: Hyprland, waybar, kitty, zsh and Neovim, and the programs I wrote to run the bar. Each tool is its own [GNU Stow](https://www.gnu.org/software/stow/) package, so you can take the bar or the editor and leave the rest. The configs stay compact and commented; the bar is where the effort went.

- **Hyprland in Lua.** There is no `hyprland.conf`. Binds, rules, monitors and autostart are all [Lua files](packages/hyprland/.config/hypr). <!-- suite-summary:start -->
- **A bar of real programs.** Sixteen of the bar's eighteen widgets are apps with their own repos: a `bar` command that waybar runs, and a drawer or board that opens from the lamp. Fifteen are Rust and credential-broker (Signal Box) is Go, over 250,000 lines and 2100 tests between them. The rest are one shell script and power, small enough to drop into your own waybar, and the table says what each one needs.
- **[A suite behind the bar](#the-suite).** [Tannoy](https://github.com/Lamproom/tannoy) for what's playing, [Roundhouse](https://github.com/Lamproom/roundhouse) for the machine's health, [Switchyard](https://github.com/Lamproom/switchyard) for builds and deploys, [Waybill](https://github.com/Lamproom/waybill) for the task list my agents work from, [Signal Box](https://github.com/Lamproom/credential-broker#signal-box) for the secrets agents hold, [Tablet](https://github.com/Lamproom/tablet) for the work VPN, [Logbook](https://github.com/Lamproom/logbook) for the mic, [Tender](https://github.com/Lamproom/tender) for Nano Banana image quota and Gemini API Prepay saturation, [Points](https://github.com/Lamproom/points) for where sound goes, [Coupler](https://github.com/Lamproom/coupler) for batteries, Bluetooth and key lights, [Telegraph](https://github.com/Lamproom/telegraph) for notifications, [Lineside](https://github.com/Lamproom/lineside) for screenshots, [Layover](https://github.com/Lamproom/layover) for the screensaver and idle, [Daypress](https://github.com/Lamproom/daypress) for the daily botanical wallpaper, [Concourse](https://github.com/Lamproom/concourse) for launching, switching and the clipboard and [Timetable](https://github.com/Lamproom/timetable) for the day. The tour above opens each one. <!-- suite-summary:end -->
- **The apps talk to each other.** Opening any app's drawer closes whichever one was open, by a lamp, a key or the command line ([bar-anchor](https://github.com/Lamproom/bar-anchor)'s one-drawer rule). A stopped meeting in Logbook queues its transcript in Switchyard, behind any build. Layover won't start the saver while Logbook is on air or a meeting is minutes away, and draws at half rate while Switchyard builds. Timetable reads its calendar address from broker, and agents ask Tablet for the VPN and Waybill for my decisions instead of guessing.
- **Pictures that can't go stale.** The animation above and the widget strips are drawn from the real config and stylesheet by [`docs/bar/build.py`](docs/bar/README.md), not screenshotted, so they change when the bar does. Each app's panel comes from that app's own README animation, so it changes when the app does.
- **A one-reboot rebuild.** [`rebuild/`](rebuild/README.md) takes a blank machine from the Arch ISO to a working Hyprland session with every package installed.
- **[Field notes](#field-notes)** for the problems real hardware threw at it, so you don't lose the evening I did.

<p align="center">
  <img src="Pictures/desktop.png" width="100%" alt="A real screenshot of the desktop: Neovide split between a Godot shader and a Makefile, kitty showing fastfetch, and the Roundhouse drawer open over the bar with CPU, GPU, memory, pressure, network, audio devices and memory by app. The bar shows workspaces and window title on the left and Tannoy, the lamps pill (Roundhouse, Switchyard, Waybill, Broker, Tablet, Logbook and Layover), audio and mouse battery, the closed desk drawer arrow, Timetable, tray icons and clock on the right.">
  <br><sub>The real thing: Neovide on a Godot shader and a Makefile, kitty showing fastfetch, and the Roundhouse drawer open over the bar.</sub>
</p>

## Quick start

```bash
sudo pacman -S stow
git clone https://github.com/NathanielInman/dotfiles.git ~/Sites/dot-files
cd ~/Sites/dot-files

./install.sh -l              # list the packages
./install.sh waybar nvim     # link just those into ~
./install.sh -a              # or everything
```

`./install.sh -u nvim` removes a package and `./install.sh -r nvim` restows it after a pull. Stow refuses to overwrite a real file, so move an existing config aside before installing over it; `-a` carries on and lists the packages it had to leave. Every directory stays real and each file is its own link, so what an app saves beside its config stays out of the clone, and a new file in a package needs `-r` to be linked. `zsh` expects [Oh My Zsh](https://github.com/ohmyzsh/ohmyzsh) cloned to `~/.oh-my-zsh`, `git` reads your name and credentials from `~/.gitconfig`, and `hyprland` sets NVIDIA variables when the NVIDIA driver is loaded. Stowing `waybar` alone leaves the app lamps blank until the apps are installed; see [The suite](#the-suite).

## The bar

Every widget in [`packages/waybar`](packages/waybar/.config/waybar), as it looks in the bar. The name links to the script or program behind it.

<!-- bar-widgets:start -->
| | Widget | What it does | Needs |
|---|---|---|---|
| <img src="Pictures/bar/widgets/tannoy.svg" height="36" alt="Tannoy"> | [Tannoy](https://github.com/Lamproom/tannoy) | Now playing from any MPRIS player, the cover beside it and the text cut at a word. Click for the [Tannoy](https://github.com/Lamproom/tannoy) drawer: scrub, podcast skips, which player the media keys follow, the output device. Right-click skips, middle-click pauses, scroll seeks. While do not disturb is on only a dim note shows, so titles stay off screen shares. | [Tannoy](https://github.com/Lamproom/tannoy), [Telegraph](https://github.com/Lamproom/telegraph) |
| <img src="Pictures/bar/widgets/roundhouse.svg" height="36" alt="Roundhouse"> | [Roundhouse](https://github.com/Lamproom/roundhouse) | One lamp for the whole machine: green, amber, red. Click it for the [Roundhouse](https://github.com/Lamproom/roundhouse) drawer: CPU, GPU, memory, disks and why the lamp is lit. | [Roundhouse](https://github.com/Lamproom/roundhouse) |
| <img src="Pictures/bar/widgets/switchyard.svg" height="36" alt="Switchyard"> | [Switchyard](https://github.com/Lamproom/switchyard) | The signal for [Switchyard](https://github.com/Lamproom/switchyard), the board that builds, launches and deploys everything, one heavy build at a time: blue at rest, amber while building, green when it worked, red when it broke. | [Switchyard](https://github.com/Lamproom/switchyard) |
| <img src="Pictures/bar/widgets/waybill.svg" height="36" alt="Waybill"> | [Waybill](https://github.com/Lamproom/waybill) | The lamp for [Waybill](https://github.com/Lamproom/waybill), the task board my agents work from: dim until a task of mine holds other work up or a decision is waiting on me, then amber with how many. Click opens the drawer, where a decision is settled with one click; right-click brings the board on workspace 6 forward. | [Waybill](https://github.com/Lamproom/waybill), `task` |
| <img src="Pictures/bar/widgets/broker.svg" height="36" alt="Signal Box"> | [Signal Box](https://github.com/Lamproom/credential-broker#signal-box) | The lamp for [Signal Box](https://github.com/Lamproom/credential-broker#signal-box): the secrets agents can use right now through broker. The pie drains with the soonest grant and turns to a key while an agent is asking. Click for the panel, middle-click revokes everything. | [credential-broker](https://github.com/Lamproom/credential-broker) |
| <img src="Pictures/bar/widgets/tablet.svg" height="36" alt="Tablet"> | [Tablet](https://github.com/Lamproom/tablet) | The lamp for [Tablet](https://github.com/Lamproom/tablet), the work VPN through openvpn3: frost only while the tunnel is up and a probe answers through it, plain until one has, amber while it connects or waits on the web sign-in or an agent's request, orange when openvpn3 says connected but nothing gets through, red when it failed or dropped. Click opens the drawer, right-click opens it on Checks, middle-click checks now. | [Tablet](https://github.com/Lamproom/tablet), `openvpn3` |
| <img src="Pictures/bar/widgets/logbook.svg" height="36" alt="Logbook"> | [Logbook](https://github.com/Lamproom/logbook) | One On Air lamp for the mic: dim while nothing listens, frost while another app has the mic, red with a running clock while a meeting or the screen records, red while dictating, amber while a transcript is made. Click for the [Logbook](https://github.com/Lamproom/logbook) drawer: the live recording with Stop and Mark, who else has the mic, every recording and its transcript with Copy. Right-click stops, middle-click dictates. | [Logbook](https://github.com/Lamproom/logbook), [voxtype](https://voxtype.io), `wf-recorder`, `slurp`, `ffmpeg` |
| <img src="Pictures/bar/widgets/tender.svg" height="36" alt="Tender"> | [Tender](https://github.com/Lamproom/tender) | The spark for [Tender](https://github.com/Lamproom/tender), tracking Antigravity's 5h Nano Banana image quota from local transcripts and Gemini API Prepay wallet saturation: frost while using included quota, amber when low or waiting on reset, orange pill while actively spending paid API, pulsing red near cap, and blue when locked. Click opens Overview and the token Ledger; middle-click locks or unlocks paid API calls, right-click opens AI Studio billing. | [Tender](https://github.com/Lamproom/tender), [broker](https://github.com/Lamproom/credential-broker) |
| <img src="Pictures/bar/widgets/points.svg" height="36" alt="Points"> | [Points](https://github.com/Lamproom/points) | The lamp for [Points](https://github.com/Lamproom/points), where sound goes: the output by name and its volume, amber when sound goes nowhere. It moves to the headset when the headset comes on and back when it goes off, and keeps an agent's workspace muted. Click opens the mixer, right-click the devices, middle-click mutes and scrolling sets the volume, with a pop-up for the keys. | [Points](https://github.com/Lamproom/points) |
| <img src="Pictures/bar/widgets/coupler.svg" height="36" alt="Coupler"> | [Coupler](https://github.com/Lamproom/coupler) | The lamp for [Coupler](https://github.com/Lamproom/coupler): the battery that runs out first among the mouse, the headset and anything else paired, from BlueZ, UPower and the headset's base station. Dim while every battery is fine, amber at 25%, red at 10%, frost while it charges. Click opens the drawer: every device with its battery and Connect, the key lights and their presets, and the log of connects. Right-click toggles the key lights. | [Coupler](https://github.com/Lamproom/coupler), BlueZ, UPower |
| <img src="Pictures/bar/widgets/telegraph.svg" height="36" alt="Telegraph"> | [Telegraph](https://github.com/Lamproom/telegraph) | The bell for [Telegraph](https://github.com/Lamproom/telegraph), the notification daemon: dim when nothing is unread, frost with a count, amber when one waits on an answer, red only when one needs you. Click opens the drawer of what came in, grouped by app and searchable back 30 days. Right-click is do not disturb: the bell crosses out, popups wait in the drawer and the song title hides. Middle-click dismisses everything. | [Telegraph](https://github.com/Lamproom/telegraph) |
| <img src="Pictures/bar/widgets/lineside.svg" height="36" alt="Lineside"> | [Lineside](https://github.com/Lamproom/lineside) | The lamp for [Lineside](https://github.com/Lamproom/lineside), screenshots: a camera and how many shots I took today, frost for a few minutes after one and amber while an agent waits for one. Super+P freezes the screen and takes a region in two clicks, and each shot is named for the app it shows. Click opens the shelf of shots, where one is copied, edited or sent to the agent that asked; right-click takes a region. | [Lineside](https://github.com/Lamproom/lineside), `grim`, `wl-copy` |
| <img src="Pictures/bar/widgets/layover.svg" height="36" alt="Layover"> | [Layover](https://github.com/Lamproom/layover) | The moon for [Layover](https://github.com/Lamproom/layover), the screensaver that replaced hypridle: dim in the desk drawer while armed, out in the bar in amber while something keeps the saver away (a meeting about to start), red while a video, a call or a hold keeps the screens on, and the tooltip says which. After 15 minutes idle a hack runs; after an hour the session locks and the screens turn off. Click for the Layover drawer: the idle line now with Start and Hold, every hack with its wear numbers and a preview, and the history of what the line did and why. Middle-click starts the saver now, right-click holds everything for an hour. | [Layover](https://github.com/Lamproom/layover), `hyprlock`, `pactl` |
| <img src="Pictures/bar/widgets/daypress.svg" height="36" alt="Daypress"> | [Daypress](https://github.com/Lamproom/daypress) | The leaf for [Daypress](https://github.com/Lamproom/daypress), the daily vector botanical wallpaper engine: dim in the desk drawer while active, out in the bar in amber while pinned or low on unseen plates, red on error. Traces curated specimens into semantic SVG plates graded in OKLCH across Nord, Gruvbox, Catppuccin, or Warm Paper with an optional Species Info Card. Click opens the Daypress drawer (Today preview, 12-month themed Calendar, and Catalog with representation bias weights); right-click advances to the next plate, middle-click pins. | [Daypress](https://github.com/Lamproom/daypress), `awww`, `potrace` |
| <img src="Pictures/bar/widgets/concourse.svg" height="36" alt="Concourse"> | [Concourse](https://github.com/Lamproom/concourse) | The clipboard lamp for [Concourse](https://github.com/Lamproom/concourse), the launcher on Super+D: dim in the desk drawer while what I copy is recorded, out in the bar in amber while a screen share hides the previews or it is paused, red when the watcher is down. Click opens the history, where Enter pastes into the window I came from; right-click pauses it for 30 minutes. | [Concourse](https://github.com/Lamproom/concourse), `wl-clipboard`, `wtype`, `fd` |
| <img src="Pictures/bar/widgets/power-menu.svg" height="36" alt="Power"> | [Power](packages/waybar/.config/waybar/config.jsonc) | [Concourse](https://github.com/Lamproom/concourse)'s power screen: lock, screens off, hold the idle line and the screensaver on top, suspend, log out, reboot and shut down under them. Those four ask twice and say which builds are still running. | [Concourse](https://github.com/Lamproom/concourse), `hyprlock` |
| <img src="Pictures/bar/widgets/timetable.svg" height="36" alt="Timetable"> | [Timetable](https://github.com/Lamproom/timetable) | The clock with your next meeting beside it: amber 10 minutes out, red with Join at start time, a countdown during a focus block. Click for the [Timetable](https://github.com/Lamproom/timetable) drawer: Chicago, EET and GMT side by side, Join on workspace 2, the day with its free gaps, and focus blocks that end before the next meeting. Middle-click joins, right-click opens the calendar. | [Timetable](https://github.com/Lamproom/timetable), a Google Calendar secret iCal address in broker |
| <img src="Pictures/bar/widgets/steam.svg" height="36" alt="Steam"> | [Steam](packages/waybar/.config/waybar/scripts/steam-friends.sh) | Steam's icon, shown while Steam runs, in place of its tray icon (which has no unread dot and ignores a click). Click floats the Friends List or hides it; right-click opens Steam's own menu: Friends, Library, Store and Settings. | `steam` |
<!-- bar-widgets:end -->

To use one widget without the rest, copy its script (if it has one) into `~/.config/waybar/scripts/`, its block from [`config.jsonc`](packages/waybar/.config/waybar/config.jsonc) and its `#custom-<name>` rules from [`style.css`](packages/waybar/.config/waybar/style.css). The power menu, for example:

```jsonc
"custom/power-menu": {
  "format": "⏻",
  "on-click": "~/.local/bin/concourse toggle power",
  "tooltip-format": "Power menu"
}
```

## The suite

<!-- suite:start -->
Sixteen of the widgets are front ends for apps that live in their own repos in the [Lamproom](https://github.com/Lamproom) organization. Each app describes itself in a `suite.toml` beside its README hero, and `docs/bar/build.py` writes this section from those files, so it changes when an app does.

| App | In the bar | Replaced | Built in | Runs on | Stow here |
|---|---|---|---|---|---|
| [Tannoy](https://github.com/Lamproom/tannoy) | The cover and song from any MPRIS player | `currently-playing.sh` | Rust | Linux, Windows, macOS |  |
| [Roundhouse](https://github.com/Lamproom/roundhouse) | Green, amber or red for the whole machine, and a drawer that says why |  | Rust | Linux (Windows, macOS planned) | `roundhouse` |
| [Switchyard](https://github.com/Lamproom/switchyard) | The build signal: blue at rest, teal while something runs, amber building, green or red when it ends, with a ! when a scheduled run was missed |  | Rust | Linux, Windows, macOS | `switchyard` |
| [Waybill](https://github.com/Lamproom/waybill) | Amber when a decision or a task of yours holds work up | `vit` | Rust | Linux, Windows, macOS | `waybill` |
| [Signal Box](https://github.com/Lamproom/credential-broker#signal-box) | A pie that drains with the soonest grant, a key while an agent asks |  | Go | Linux, Windows, macOS |  |
| [Tablet](https://github.com/Lamproom/tablet) | Frost only while the VPN's probes answer through it | `vpn.sh` | Rust | Linux, Windows, macOS | `tablet` |
| [Logbook](https://github.com/Lamproom/logbook) | On Air for meetings, captures, dictation and any app with the mic | `meeting-record.sh`, `screen-record.sh`, `voxtype-status.sh` | Rust | Linux, Windows, macOS |  |
| [Tender](https://github.com/Lamproom/tender) | The spark: dim when idle, frost while using included quota, yellow on low or reset wait, orange while spending paid API, red at cap |  | Rust | Linux (Windows, macOS planned) |  |
| [Points](https://github.com/Lamproom/points) | The device you're hearing and its volume, amber when sound goes nowhere | `headset-autoswitch.sh`, `workspace-mute.py`, `audio-switch.sh`, `swayosd` | Rust | Linux | `points` |
| [Coupler](https://github.com/Lamproom/coupler) | The battery that runs out first, amber when it needs a charge; a bulb for the key lights | `mouse-battery.sh`, `keylights.sh`, `keylights-toggle.sh`, `blueman-applet` | Rust | Linux | `coupler` |
| [Telegraph](https://github.com/Lamproom/telegraph) | How many notifications are unread, red only when one needs you | `swaync`, `popup-watchdog.sh`, `log-notification.sh` | Rust | Linux | `telegraph` |
| [Lineside](https://github.com/Lamproom/lineside) | How many shots you took today, amber while an agent waits for one | `screenshot.sh`, `share-picker.py`, `share-picker.sh` | Rust | Linux | `lineside` |
| [Layover](https://github.com/Lamproom/layover) | The moon: dim while armed, amber while something holds the screen on | `hypridle` | Rust | Linux (Windows, macOS planned) |  |
| [Daypress](https://github.com/Lamproom/daypress) | The leaf: dim while active, amber while pinned or low stock, red on error | `wallpaper.sh` | Rust | Linux (Windows, macOS planned) |  |
| [Concourse](https://github.com/Lamproom/concourse) | Whether clipboard history is recording | `walker`, `elephant` | Rust | Linux | `concourse` |
| [Timetable](https://github.com/Lamproom/timetable) | The clock, with the next meeting beside it | `timezone.sh`, `pomodoro.sh` | Rust | Linux, Windows, macOS | `timetable` |

Install an app, then stow its package here if it has one. Each block runs on Arch after `sudo pacman -S --needed base-devel git stow rustup && rustup default stable`:

<details><summary>Tannoy</summary>

```bash
sudo pacman -S --needed gtk4 gtk4-layer-shell
git clone https://github.com/Lamproom/tannoy.git ~/Sites/tannoy
cd ~/Sites/tannoy && cargo build --release
install -Dm755 target/release/tannoy target/release/tannoy-board -t ~/.local/bin/
tannoy doctor
```

</details>

<details><summary>Roundhouse</summary>

```bash
sudo pacman -S --needed gtk4 gtk4-layer-shell
git clone https://github.com/Lamproom/roundhouse.git ~/Sites/roundhouse
cd ~/Sites/roundhouse && cargo build --release
install -Dm755 target/release/rh target/release/rh-board -t ~/.local/bin/
cd ~/Sites/dot-files && ./install.sh roundhouse
rh doctor
```

</details>

<details><summary>Switchyard</summary>

```bash
sudo pacman -S --needed gtk4 gtk4-layer-shell libnotify
git clone https://github.com/Lamproom/switchyard.git ~/Sites/switchyard
~/Sites/switchyard/install.sh   # installs yard and yard-board, runs yard setup
cd ~/Sites/dot-files && ./install.sh switchyard
yard doctor
```

</details>

<details><summary>Waybill</summary>

```bash
sudo pacman -S --needed gtk4 gtk4-layer-shell task
git clone https://github.com/Lamproom/waybill.git ~/Sites/waybill
cd ~/Sites/waybill && cargo build --release
install -Dm755 target/release/waybill target/release/waybill-board -t ~/.local/bin/
mkdir -p ~/.local/share/applications
sed "s|^Exec=|Exec=$HOME/.local/bin/|" packaging/io.github.nathanielinman.Waybill.desktop > ~/.local/share/applications/io.github.nathanielinman.Waybill.desktop
cd ~/Sites/dot-files && ./install.sh waybill
waybill doctor
```

</details>

<details><summary>Signal Box</summary>

```bash
sudo pacman -S --needed age gtk3 webkit2gtk-4.1 pcsclite ccid age-plugin-yubikey yubikey-manager
sudo pacman -S --needed gtk4-layer-shell webkitgtk-6.0   # for Signal Box
sudo systemctl enable --now pcscd.socket
git clone https://github.com/Lamproom/credential-broker.git ~/Sites/credential-broker
cd ~/Sites/credential-broker/packaging/aur/lamproom-credential-broker-bin && makepkg -si
```

</details>

<details><summary>Tablet</summary>

```bash
sudo pacman -S --needed base-devel git rust gtk4 gtk4-layer-shell
git clone https://github.com/Lamproom/tablet.git ~/Sites/tablet
cd ~/Sites/tablet && cargo build --release
install -Dm755 target/release/tablet target/release/tablet-board -t ~/.local/bin/
sudo install -Dm644 packaging/polkit/50-tablet.rules /etc/polkit-1/rules.d/50-tablet.rules
cd ~/Sites/dot-files && ./install.sh tablet
tablet doctor
```

</details>

<details><summary>Logbook</summary>

```bash
sudo pacman -S --needed gtk4 gtk4-layer-shell pipewire clang wf-recorder slurp ffmpeg wl-clipboard
git clone https://github.com/Lamproom/logbook.git ~/Sites/logbook
cd ~/Sites/logbook && cargo build --release
install -Dm755 target/release/logbook target/release/logbook-board -t ~/.local/bin/
logbook setup --systemd   # the Switchyard task and the user service
logbook doctor
```

</details>

<details><summary>Tender</summary>

```bash
sudo pacman -S --needed gtk4 gtk4-layer-shell
git clone https://github.com/Lamproom/tender.git ~/Sites/tender
cd ~/Sites/tender && cargo build --release --locked
install -Dm755 target/release/tender target/release/tender-board -t ~/.local/bin/
tender doctor
```

</details>

<details><summary>Points</summary>

```bash
sudo pacman -S --needed gtk4 gtk4-layer-shell pipewire wireplumber
git clone https://github.com/Lamproom/points.git ~/Sites/points
cd ~/Sites/points && cargo build --release
install -Dm755 target/release/points target/release/points-board -t ~/.local/bin/
systemctl --user daemon-reload && systemctl --user enable --now points.service
cd ~/Sites/dot-files && ./install.sh points
points status
points ls
```

</details>

<details><summary>Coupler</summary>

```bash
sudo pacman -S --needed gtk4 gtk4-layer-shell bluez upower
git clone https://github.com/Lamproom/coupler.git ~/Sites/coupler
cd ~/Sites/coupler && cargo build --release
install -Dm755 target/release/coupler target/release/coupler-board -t ~/.local/bin/
cd ~/Sites/dot-files && ./install.sh coupler
systemctl --user daemon-reload && systemctl --user enable --now coupler.service
coupler status
coupler devices
```

</details>

<details><summary>Telegraph</summary>

```bash
sudo pacman -S --needed gtk4 gtk4-layer-shell
git clone https://github.com/Lamproom/telegraph.git ~/Sites/telegraph
cd ~/Sites/telegraph && cargo build --release
install -Dm755 target/release/telegraph target/release/telegraph-board -t ~/.local/bin/
systemctl --user mask swaync.service
systemctl --user daemon-reload && systemctl --user reload dbus-broker.service
systemctl --user enable --now telegraph.service
cd ~/Sites/dot-files && ./install.sh telegraph
telegraph status
notify-send Telegraph 'It works'
```

</details>

<details><summary>Lineside</summary>

```bash
sudo pacman -S --needed gtk4 gtk4-layer-shell grim wl-clipboard
git clone https://github.com/Lamproom/lineside.git ~/Sites/lineside
cd ~/Sites/lineside && cargo build --release
install -Dm755 target/release/lineside target/release/lineside-board -t ~/.local/bin/
systemctl --user daemon-reload && systemctl --user enable --now lineside.service
systemctl --user restart xdg-desktop-portal-hyprland
cd ~/Sites/dot-files && ./install.sh lineside
lineside status
lineside last --path
```

</details>

<details><summary>Layover</summary>

```bash
sudo pacman -S --needed git gtk4 gtk4-layer-shell vulkan-icd-loader libpulse hyprlock
git clone https://github.com/Lamproom/layover.git ~/Sites/layover
cd ~/Sites/layover && cargo build --release --locked
install -Dm755 target/release/layover target/release/layover-board -t ~/.local/bin/
install -Dm644 packaging/systemd/layover.service -t ~/.config/systemd/user/
sed -i 's|^ExecStart=.*|ExecStart=%h/.local/bin/layover daemon|' ~/.config/systemd/user/layover.service
systemctl --user enable --now layover.service
layover doctor
```

</details>

<details><summary>Daypress</summary>

```bash
sudo pacman -S --needed gtk4 gtk4-layer-shell potrace awww ttf-liberation
git clone https://github.com/Lamproom/daypress.git ~/Sites/daypress
cd ~/Sites/daypress && cargo build --release --locked
install -Dm755 target/release/daypress target/release/daypress-board -t ~/.local/bin/
install -Dm644 plates/* -t ~/.local/share/daypress/plates/
daypress doctor
```

</details>

<details><summary>Concourse</summary>

```bash
sudo pacman -S --needed gtk4 gtk4-layer-shell wl-clipboard wtype fd
git clone https://github.com/Lamproom/concourse.git ~/Sites/concourse
cd ~/Sites/concourse && cargo build --release
install -Dm755 target/release/concourse target/release/concourse-board -t ~/.local/bin/
cd ~/Sites/dot-files && ./install.sh concourse
systemctl --user daemon-reload && systemctl --user enable --now concourse.service
concourse doctor
```

</details>

<details><summary>Timetable</summary>

```bash
sudo pacman -S --needed gtk4 gtk4-layer-shell
git clone https://github.com/Lamproom/timetable.git ~/Sites/timetable
cd ~/Sites/timetable && cargo build --release
install -Dm755 target/release/timetable target/release/timetable-board -t ~/.local/bin/
broker set TIMETABLE_ICAL_URL --public --desc "Google Calendar secret iCal address for Timetable"
cd ~/Sites/dot-files && ./install.sh timetable
timetable doctor
```

</details>
<!-- suite:end -->

### On this desk

How the apps are wired into this setup, beyond their own install:

- **Tannoy** takes the media keys in `binds.lua`.
- **Logbook** records a meeting on F14 (`code:192`), drops a mark that becomes a heading in the transcript on Shift+F14, and records a region of the screen on Super+R. Its transcribe task is `tasks.d/logbook.toml` in the `switchyard` package.
- **Timetable** reads Google Calendar's secret iCal address from broker as `TIMETABLE_ICAL_URL` (public tier, so no touch), never from a file here. Join switches to workspace 2 and opens the Zoom or Meet link; reminders at 5 and 1 minutes go through Telegraph, so do not disturb holds them.
- **Tablet** checks the tunnel's DNS, which the `openvpn3-tun-dns` hook still applies ([field note](docs/openvpn3-vpn-dns.md)). Agents run `tablet why <host>` before blaming a service and `tablet need dt -- <command>` to ask for the VPN.
- **Waybill** lives on workspace 6: the autostart line and the window rule are in `packages/hyprland`, and `waybill-board` brings that window forward. My agents work the Taskwarrior list through its `waybill` command.
- **Layover** locks with `hyprlock` (its config is in the `hyprland` package) and starts with the session through `layover.service`.
- **Coupler** keeps the key lights' addresses and the camera preset in `packages/coupler`, where `lightson` and `lightsoff` read them too. Pairing a new Bluetooth device still goes through `blueman-manager` or `bluetoothctl`; Coupler connects it from the drawer after that.
- **Lineside** answers the screen-share portal through `custom_picker_binary` in `packages/hyprland`'s `xdph.conf`, and Super+P, Super+Ctrl+P and Super+I in `binds.lua`. Agents read `lineside last --path` (or `~/Downloads/current.png`, which it keeps) and ask for a shot with `lineside request`.
- **Signal Box**, Tannoy, Logbook, Layover, Daypress and Tender need nothing stowed: their modules are already in the waybar config.

## Packages

| | Package | What it holds |
| --- | --- | --- |
| Desktop | `hyprland` | Wayland compositor (Lua config) and the lock screen |
| | `waybar` | The bar above |
| | `concourse` | Concourse's user unit (the launcher's daemon: clipboard history and the file index) |
| | `telegraph` | Telegraph's user unit and its D-Bus activation file (the notification daemon) |
| | `points` | Points' user unit and where each device's sound goes |
| | `coupler` | Coupler's config (the key lights and their camera preset) and its user unit |
| | `lineside` | Lineside's config (screen shares take the left monitor without asking) and its user unit |
| | `kitty` | Terminal |
| | `pipewire` | rtkit wait and WirePlumber no-suspend drop-ins |
| | `chrome` | Chrome Wayland flags |
| Shell | `zsh` | Zsh and Oh My Zsh |
| | `starship` | Prompt |
| | `nushell` | Second shell |
| Editors | `nvim` | Standalone lazy.nvim config ([README](packages/nvim/.config/nvim/README.md)) |
| | `vim` | Vim config |
| Dev tools | `git` | Git config with the delta pager |
| | `biome` | Global Biome formatter and linter config |
| | `cargo` | Cargo dev profile that keeps `target/` small |
| | `task` | Taskwarrior, pointed at the list Waybill draws |
| | `topgrade` | Upgrade everything in one command |
| | `paru` | AUR helper config: removes build-only dependencies after each install |
| | `t3code` | T3 Code color theme |
| Companions | `bar-anchor` | The bar's font for every drawer in the suite |
| | `roundhouse` | Config for the Roundhouse drawer |
| | `switchyard` | Tasks for the Switchyard board |
| | `waybill` | Which tags need my hands, and the projects Waybill's lint knows |
| | `tender` | Monthly credit services (ElevenLabs, Suno, Meshy) and the day each refills |
| | `tablet` | An example VPN profile with the probes Tablet checks |
| | `tannoy` | Tannoy's Change button, pointed at Points' devices |
| | `timetable` | Where Timetable reads the calendar, and the purple clock |

The companion packages configure apps from [The suite](#the-suite).

## Field notes

Fixes for things that broke on this machine, each written up where it lives:

- [NVIDIA hoards VRAM under Hyprland](docs/system-files.md#nvidia-hoards-vram-under-hyprland): one driver profile setting stops the leak. Downgrading doesn't.
- [Bluetooth headset stutters at full signal](docs/system-files.md#bluetooth-headset-stutters-at-full-signal): the PC had ended up as the peripheral. A udev rule switches it back on every link.
- [openvpn3 ignores the DNS the server pushes](docs/openvpn3-vpn-dns.md), so internal hosts don't resolve.
- [Don't name your launcher `start-hyprland`](docs/system-files.md#starting-hyprland-on-tty1): it shadows Hyprland's own crash watchdog.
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

Files outside `$HOME` (udev rules, systemd units, the NVIDIA profile, the Hyprland launcher) install with `./install.sh -s`. [`docs/system-files.md`](docs/system-files.md) says what each one does.

## License

[MIT](LICENSE) for what I wrote. `packages/nvim` carries its [own license](packages/nvim/.config/nvim/LICENSE), and the diff in `docs/patches` is under Waybar's.

---

<p align="center">
  I'm Nathaniel Inman, a software engineer who makes roguelikes for fun.<br>
  <a href="https://nathanielinman.com">nathanielinman.com</a> ·
  <a href="https://github.com/NathanielInman">GitHub</a> ·
  <a href="https://www.linkedin.com/in/nathanielinman">LinkedIn</a> ·
  <a href="https://codepen.io/NathanielInman">CodePen</a>
</p>
