# System files and scripts

Stow only links files into `$HOME`. Everything here lives outside it, so the repo keeps copies under `etc/`, `usr/` and `scripts/` and `./install.sh -s` puts them in place, asking about each one first (`./install.sh -y -s` says yes to all of them). It's safe to run in a chroot: anything that needs udev or D-Bus waits for the first boot.

Most of these exist because something broke on real hardware. The sections below say what broke.

## NVIDIA hoards VRAM under Niri

`etc/nvidia/nvidia-application-profiles-rc.d/50-limit-free-buffer-pool-in-wayland-compositors.json`

Under Hyprland, which ran here before Niri, the compositor's VRAM grew by 10-20 MiB every time a window opened or the config reloaded, and never came back. On the old 4 GB GTX 1650 that added up within a few days. It isn't the compositor: the NVIDIA driver keeps freed buffers in a reuse pool, and a compositor allocates and frees enough of them to grow that pool for days. Downgrading the compositor or the driver doesn't help.

The fix comes from an NVIDIA engineer in [Hyprland discussion #10517](https://github.com/hyprwm/Hyprland/discussions/10517): an application profile that matches the compositor's process (`niri`) and sets `GLVidHeapReuseRatio` to `0`. [Niri's wiki](https://github.com/YaLTeR/niri/wiki/Nvidia) recommends the same one. Log out and back in after installing it. It survives driver updates, and it's harmless once NVIDIA ships a real fix. `install.sh -s` only offers it on machines with the NVIDIA driver.

## Bluetooth headset stutters at full signal

`etc/modprobe.d/btusb-no-autosuspend.conf`, `etc/udev/rules.d/52-disable-onboard-bt.rules`, `51-bt-force-central.rules`, `etc/systemd/system/bt-force-central.service`, `bt-dongle-watchdog.service`, `usr/local/bin/bt-force-central`, `usr/local/bin/bt-dongle-watchdog`

Four fixes for one TP-Link UB500 dongle:

- USB autosuspend powered the dongle down after 2 seconds idle and dropped the mouse mid-drag, and on some boots it made the firmware download time out, leaving no controller at all. The modprobe option turns btusb autosuspend off. A udev rule setting `power/control=on` used to do this, but btusb turns autosuspend back on when it binds, after the rule has run.
- If the firmware download still fails at boot (`bluetoothctl list` is empty, the kernel log loops on `hci0: Resetting usb device`), `bt-dongle-watchdog` replugs the dongle in software (`authorized` 0 then 1), which reloads the firmware cleanly.
- The board's onboard MediaTek Bluetooth became the default controller and grabbed the mouse. `52-disable-onboard-bt.rules` turns it off so only the UB500 is used.
- When the Arctis headset reconnects on its own it takes the central role, and with the PC as the peripheral A2DP audio stutters even at -20 dBm. On every new link `51-bt-force-central.rules` starts `bt-force-central`, which switches the PC back to central (`hcitool sr <addr> master`) and sets the link policy so the headset can't switch it again.

`sudo hcitool con` should show `CENTRAL`. The [setup guide](setting-up-archlinux.md#first-boot) has the full story.

## Starting Niri on tty1 (and `layover-greeter` via `greetd`)

`scripts/niri-launch` -> `/usr/local/bin/niri-launch`
`etc/greetd/{config.toml,niri-greeter.kdl}`, `etc/lamproom/niri-minimal.kdl`, `etc/pam.d/greetd` (and `/etc/tmpfiles.d/lamproom-greeter.conf` generated with `$USER`)

`lamproom-layover-bin` owns `/usr/bin/lamproom-greeter-session`, `/usr/bin/lamproom-minimal-session`, and `/usr/share/polkit-1/rules.d/40-lamproom-greeter-power.rules`; `install.sh -s` removes older copies in `/usr/local/bin` and `/etc/polkit-1/rules.d`, which would shadow them.

When `greetd` and `layover-greeter` are installed, `install.sh -s` installs the locked-down `niri-greeter.kdl` (matching `DP-3` + `DP-2` geometry for zero-flash handoff), `/var/lib/lamproom/greeter` (`2750 $USER:greeter`, setgid so `0640` drop files inherit group `greeter`), removes the old `getty@tty1` autologin drop-in, disables `getty@tty1.service`, and enables `greetd.service`. `.bash_profile` keeps its tty1 `niri-launch` block guarded by `LAMPROOM_SAFE_SHELL`, `LAMPROOM_SESSION`, and `! -L /etc/systemd/system/display-manager.service` so `Safe Shell (TTY)` drops cleanly to bash on VT1 and `niri-launch` remains available as a manual fallback.

`lamproom-depot-bin` owns `/usr/bin/lamproom-session`, and `layover-greeter` invokes `/usr/bin/lamproom-session start` as the primary session (the retired `scripts/lamproom-session` shell wrapper and `/usr/local/bin/lamproom-session` copy are removed so the Rust binary is never shadowed). `.bash_profile`'s tty1 fallback also prefers `/usr/bin/lamproom-session start` over `niri-launch`. `lamproom-session` handles GPU-aware NVIDIA/Wayland environment synthesis, login-shell env re-exec, theme pre-sync, ordered Stage 2 shell daemon readiness in `session-lamproom.slice`, Stage 3 workspace app scopes from `packages/lamproom/.config/lamproom/session.toml`, crash-loop protection with TTY recovery, and guarded teardown.

While `LAMPROOM_SESSION_ID` is unset (for break-glass manual `niri-launch` runs), `config.kdl` runs `packages/niri/.config/niri/scripts/legacy-autostart.sh` (with a `readlink -f` fallback if `niri` has not been restowed yet), and `scripts/niri-launch` exports the full toolkit environment (`CLUTTER_BACKEND`, `GDK_BACKEND`, `QT_AUTO_SCREEN_SCALE_FACTOR`, `QT_QPA_PLATFORM`, `QT_QPA_PLATFORMTHEME`, `QT_WAYLAND_DISABLE_WINDOWDECORATION`, `XCURSOR_THEME`, `XCURSOR_SIZE`). Run `./install.sh -s` when updating `dot-files` so `/usr/local/bin/niri-launch` stays in sync with those exports.

## Hold-to-talk dictation

`usr/local/bin/dictation-release`, `etc/systemd/system/dictation-release@.service`, `etc/udev/rules.d/81-dictation-release.rules`

Niri 26.04 can't bind a key's release, so F13 starts Logbook dictation through a normal bind and this service stops it when the key is let go. The udev rule starts one instance per Voyager keyboard interface. systemd opens the device and hands it over, so the user stays out of the `input` group, and a kernel event mask means the script is only ever sent F13. The next Niri release adds `press {}` and `release {}` binds, which can replace all three files.

## VPN DNS

`scripts/openvpn3-tun-dns`, `etc/systemd/system/openvpn3-tun-dns@.service`, `etc/udev/rules.d/80-openvpn3-tun-dns.rules`

`openvpn3` doesn't apply the DNS server the VPN pushes, so internal hosts don't resolve. This attaches the resolver to the tunnel (`tun0`, `tun1`, ... or `ovpnN`) on every connect. Write-up: [openvpn3-vpn-dns.md](openvpn3-vpn-dns.md).

## Network share hangs shutdown

`etc/systemd/system/rime-umount.service`

Unmounts the Rime CIFS share early on shutdown, while the network is still up, so shutdown doesn't hang waiting on it.

## Hidden desktop entries

`usr/share/applications/` holds `.desktop` overrides, mostly `NoDisplay=true`, to keep unwanted apps out of the launcher (Concourse). Copy them to `/usr/share/applications/` by hand.

## Desktop headroom and SysRq

`etc/systemd/system/user@.service.d/50-desktop-headroom.conf`, `etc/systemd/user/app.slice.d/50-desktop-headroom.conf`, `etc/systemd/user/background.slice.d/50-desktop-headroom.conf`, `etc/systemd/system/-.slice.d/50-oomd.conf`, `etc/systemd/user/app.slice.d/50-oomd.conf`, `etc/systemd/user/background.slice.d/50-oomd.conf`, `etc/sysctl.d/90-sysrq.conf`

`install.sh -s` pins the user manager's `app.slice` and `background.slice` (apps, agents, terminals and builds) off CPU core 0 (logical CPUs 0 and 8 on the 9800X3D) so Niri and PipeWire, which run in `session.slice`, keep a clean core. `user@.service` gets the `cpuset` controller delegated so it can do that. It also sets `kernel.sysrq = 244` for emergency rescue keys (unraw, sync, remount, signal, reboot), and enables `systemd-oomd.service`. Because upstream `user@.service` sets `MemoryPressureWatch=skip` and `Delegate=pids memory cpu`, oomd monitoring lives on `-.slice` (system swap at 90%) and on the user manager's `app.slice` and `background.slice` (memory pressure at 50% for 30s).

## Swap settings for zram

`etc/sysctl.d/99-zram.conf`

Swap is compressed RAM first and the swapfile after that, but the kernel's defaults are tuned for a slow disk. This raises `vm.swappiness` to 180 so idle pages move into zram before a heavy build needs the room, reads back one page at a time (`vm.page-cluster = 0`), and starts reclaiming memory sooner. `install.sh -s` offers it only where zram is configured.

## Disabling LLMNR

`etc/systemd/resolved.conf.d/10-no-llmnr.conf`

Sets `LLMNR=no` in `systemd-resolved` so the host does not answer link-local multicast name queries on untrusted LANs. When a `tun*` interface is active, `install.sh -s` disables LLMNR per active link with `resolvectl` rather than restarting `systemd-resolved`.

## Godot launchers

`usr/local/bin/godot`, `usr/local/bin/godot-mono`

Wrappers for the official builds unpacked in `/scratch/godot` (plain GDScript and .NET). Arch's `godot-mono` links system Embree whose AVX-512 path segfaults in occlusion culling on the Ryzen 9800X3D.

## Scheduled jobs and other scripts

`scripts/` holds the scheduled jobs, which Switchyard runs from `packages/switchyard/.config/switchyard/tasks.d/cron.toml` (they lived in the crontab until 2026-11-23, hence the `cron-` names), and a few other tools:

- `cron-git-notes-auto-update.sh` and `cron-git-tasks-auto-update.sh` sync the `notes` and `tasks` repos hourly.
- `cron-sites-nightly-backup.sh` runs at 3am and puts uncommitted work in private and work `~/Sites` checkouts on their remotes. Private repos I own get a commit and push on the current branch (`dot-files` gets only `pkglist/` and `lazy-lock.json` when clean of staged changes and unpushed commits); other public repos are left to the home backup. Every other dirty repo is snapshotted to a `backup/auto/<host>/<branch>` ref on its remote without touching the working tree. Write-up: [sites-nightly-backup.md](sites-nightly-backup.md).
- `packages/switchyard/.config/switchyard/bin/on-finish.sh` is Switchyard's `hooks.on_finish`: when a scheduled job, a one-off `--at` run or a watched timer fails, it files one high-priority `alarm` task in Waybill's `ops` project (the Waybill lamp turns red), keeps a count and the latest log in its note, and closes it when the job next runs green.
- `pkglist-refresh.sh` rewrites `pkglist/` from `pacman -Qqe` at 2:55am, just before the backup commits it.
- `statusline-command.sh` is a Claude Code statusline: directory, branch, model, context, usage window, cost and session length. See the [setup guide](setting-up-archlinux.md#claude-code-statusline).

The rebuild (`rebuild/20-chroot.sh`) installs four more udev rules: `etc/udev/rules.d/50-zsa.rules` (ZSA keyboard flashing), `60-udisks2-media.rules` (removable drives mount at `/media/<label>`, because Chrome will not let a web page open anything under `/run/media`), `61-udisks2-bdi-limit.rules` (caps dirty writeback cache at about 64 MiB at plug-in time with `bdi/strict_limit=1` on removable/USB/MMC disks and udisks2 `luks-*` dm containers so ejects flush promptly; already-attached drives need a replug), and `70-titan-key.rules` (Titan security key). `install.sh -s` also installs `60-udisks2-media.rules`, `61-udisks2-bdi-limit.rules`, and `61-ddcutil-i2c.rules` (augments upstream `60-ddcutil-i2c.rules` to allow wheel and active desktop users to talk DDC/CI over GPU `/dev/i2c-*` buses for Layover brightness).
