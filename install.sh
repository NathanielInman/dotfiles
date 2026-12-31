#!/usr/bin/env bash

# Dotfiles installer using GNU Stow
# https://www.gnu.org/software/stow/

set -e

DOTFILES_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PACKAGES_DIR="$DOTFILES_DIR/packages"
TARGET_DIR="$HOME"

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[0;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# -y/--yes answers every setup prompt with yes (used by rebuild/ scripts).
ASSUME_YES="false"

# Read a y/N answer for the prompt just printed; -y answers yes.
confirm() {
    if [[ "$ASSUME_YES" == "true" ]]; then
        echo "y"
        return 0
    fi
    local answer
    read -r answer
    [[ "$answer" =~ ^[Yy]$ ]]
}

# In a chroot (the rebuild runs this from the archiso) there is no udev or
# D-Bus to talk to: systemctl already skips start/reload there, but udevadm
# and openvpn3-admin fail, so skip them. The rules load on first boot.
in_chroot() {
    systemd-detect-virt --chroot &>/dev/null
}

udev_reload() {
    in_chroot && return 0
    sudo udevadm control --reload-rules || echo "  udev reload failed; the rules load on next boot"
}

# All available packages (directories in packages/)
get_packages() {
    local packages=()
    for dir in "$PACKAGES_DIR"/*/; do
        dir_name=$(basename "$dir")
        packages+=("$dir_name")
    done
    echo "${packages[@]}"
}

usage() {
    echo -e "${BLUE}Dotfiles Installer${NC}"
    echo ""
    echo "Usage: $0 [OPTIONS] [PACKAGES...]"
    echo ""
    echo "Options:"
    echo "  -l, --list      List all available packages"
    echo "  -a, --all       Install all packages, carrying on past any that conflict"
    echo "  -u, --unstow    Uninstall (unstow) packages"
    echo "  -r, --restow    Restow packages (useful after updates)"
    echo "  -n, --dry-run   Show what would be done without making changes"
    echo "  -s, --setup-system  Run optional system-level configuration (requires sudo; no dry run)"
    echo "  -y, --yes       Answer yes to every -s prompt (unattended)"
    echo "  -h, --help      Show this help message"
    echo ""
    echo "Examples:"
    echo "  $0 -l                  # List available packages"
    echo "  $0 -a                  # Install all packages"
    echo "  $0 nvim zsh kitty      # Install specific packages"
    echo "  $0 -u nvim             # Uninstall nvim package"
    echo "  $0 -r nvim             # Restow nvim (after pulling updates)"
    echo "  $0 -n -a               # Dry-run: show what would be installed"
    echo "  $0 -s                  # Run system-level configuration prompts"
    echo ""
}

list_packages() {
    echo -e "${BLUE}Available packages:${NC}"
    echo ""
    for pkg in $(get_packages); do
        if is_stowed "$pkg"; then
            echo -e "  ${GREEN}[installed]${NC} $pkg"
        else
            echo -e "  ${YELLOW}[available]${NC} $pkg"
        fi
    done
    echo ""
}

# True if any of the package's tracked files is linked into $HOME.
is_stowed() {
    local pkg="$1" f
    while IFS= read -r f; do
        [[ "$(readlink -f "$TARGET_DIR/${f#"$PACKAGES_DIR/$pkg/"}")" == "$f" ]] && return 0
    done < <(find "$PACKAGES_DIR/$pkg" -type f)
    return 1
}

stow_package() {
    local pkg="$1"
    local action="$2"
    local dry_run="$3"

    # --no-folding links files one by one and keeps every directory real. A
    # folded ~/.config/<app> is a symlink into this public repo, so whatever
    # the app saves beside its config (a token, once) lands in the repo. It
    # also keeps ~/.local and ~/.cargo out of ~/Sites, and systemd ignores
    # drop-in directories that are symlinks.
    local stow_opts=("-v" "--no-folding" "-t" "$TARGET_DIR" "-d" "$PACKAGES_DIR")

    if [[ "$dry_run" == "true" ]]; then
        stow_opts+=("-n")
    fi

    case "$action" in
        install)
            echo -e "${GREEN}Installing${NC} $pkg..."
            # A fresh user gets stub ~/.bashrc and ~/.bash_profile from /etc/skel,
            # which makes stow refuse the whole package. Park them.
            if [[ "$pkg" == "bash" && "$dry_run" != "true" ]]; then
                local rc
                for rc in .bashrc .bash_profile; do
                    if [[ -f "$TARGET_DIR/$rc" && ! -L "$TARGET_DIR/$rc" ]]; then
                        mv "$TARGET_DIR/$rc" "$TARGET_DIR/${rc}.pre-stow"
                        echo -e "  ${YELLOW}moved${NC} existing ~/$rc to ~/${rc}.pre-stow"
                    fi
                done
            fi
            stow "${stow_opts[@]}" "$pkg"
            ;;
        unstow)
            echo -e "${YELLOW}Uninstalling${NC} $pkg..."
            stow "${stow_opts[@]}" -D "$pkg"
            ;;
        restow)
            echo -e "${BLUE}Restowing${NC} $pkg..."
            stow "${stow_opts[@]}" -R "$pkg"
            ;;
    esac
}

setup_system() {
    echo -e "${BLUE}System-level configuration${NC}"
    echo ""

    # OpenVPN3 + systemd-resolved DNS integration
    if command -v openvpn3 &> /dev/null && command -v openvpn3-admin &> /dev/null && in_chroot; then
        echo -e "  ${YELLOW}[deferred]${NC} openvpn3 systemd-resolved DNS (needs D-Bus; rerun -s after boot)"
    elif command -v openvpn3 &> /dev/null && command -v openvpn3-admin &> /dev/null; then
        local current_config
        current_config=$(sudo cat /var/lib/openvpn3/netcfg.json 2>/dev/null || echo "")
        if echo "$current_config" | grep -q '"systemd_resolved" : true'; then
            echo -e "  ${GREEN}[configured]${NC} openvpn3 systemd-resolved DNS"
        else
            echo -n -e "  ${YELLOW}[available]${NC} Configure openvpn3 to use systemd-resolved for DNS? [y/N] "
            if confirm; then
                sudo mkdir -p /var/lib/openvpn3
                sudo openvpn3-admin netcfg-service --config-set systemd-resolved true
                echo -e "  ${GREEN}[configured]${NC} openvpn3 systemd-resolved DNS"
            else
                echo -e "  ${YELLOW}[skipped]${NC} openvpn3 systemd-resolved DNS"
            fi
        fi
    fi

    # openvpn3-tun-dns@<iface>: attach CloudConnexa DNS to the tunnel link.
    # netcfg doesn't apply the VPN-pushed DNS, so internal DT hosts won't resolve
    # without this. A udev rule starts it for every tun*/ovpn* device, so it
    # re-runs on every connect whatever name openvpn3 gives the tunnel.
    if command -v openvpn3 &> /dev/null; then
        local tundns_script_src="$DOTFILES_DIR/scripts/openvpn3-tun-dns"
        local tundns_script_dst="/usr/local/bin/openvpn3-tun-dns"
        local tundns_unit_src="$DOTFILES_DIR/etc/systemd/system/openvpn3-tun-dns@.service"
        local tundns_unit_dst="/etc/systemd/system/openvpn3-tun-dns@.service"
        local tundns_udev_src="$DOTFILES_DIR/etc/udev/rules.d/80-openvpn3-tun-dns.rules"
        local tundns_udev_dst="/etc/udev/rules.d/80-openvpn3-tun-dns.rules"
        if [[ -x "$tundns_script_dst" ]] && cmp -s "$tundns_script_src" "$tundns_script_dst" \
            && cmp -s "$tundns_unit_src" "$tundns_unit_dst" \
            && cmp -s "$tundns_udev_src" "$tundns_udev_dst"; then
            echo -e "  ${GREEN}[configured]${NC} openvpn3-tun-dns DNS hook"
        else
            echo -n -e "  ${YELLOW}[available]${NC} Install openvpn3 tunnel DNS hook (resolves internal DT hosts)? [y/N] "
            if confirm; then
                sudo install -Dm755 "$tundns_script_src" "$tundns_script_dst"
                sudo install -Dm644 "$tundns_unit_src" "$tundns_unit_dst"
                sudo install -Dm644 "$tundns_udev_src" "$tundns_udev_dst"
                # The old trigger was a per-device enable on tun0 only.
                sudo systemctl disable openvpn3-tun-dns@tun0.service &>/dev/null || true
                sudo systemctl daemon-reload
                udev_reload
                echo -e "  ${GREEN}[configured]${NC} openvpn3-tun-dns DNS hook"
            else
                echo -e "  ${YELLOW}[skipped]${NC} openvpn3-tun-dns DNS hook"
            fi
        fi
    fi

    # layover-greeter via greetd: replaces tty1 getty autologin with the
    # unified Lamproom login screen and Arch rescue session picker.
    if command -v greetd &> /dev/null && command -v agreety &> /dev/null && command -v layover-greeter &> /dev/null; then
        local g_cfg_src="$DOTFILES_DIR/etc/greetd/config.toml"
        local g_cfg_dst="/etc/greetd/config.toml"
        local g_niri_src="$DOTFILES_DIR/etc/greetd/niri-greeter.kdl"
        local g_niri_dst="/etc/greetd/niri-greeter.kdl"
        local g_min_src="$DOTFILES_DIR/etc/lamproom/niri-minimal.kdl"
        local g_min_dst="/etc/lamproom/niri-minimal.kdl"
        local g_pam_src="$DOTFILES_DIR/etc/pam.d/greetd"
        local g_pam_dst="/etc/pam.d/greetd"
        local g_tmp_dst="/etc/tmpfiles.d/lamproom-greeter.conf"
        local g_tmp_content
        g_tmp_content="$(printf '# Generated by dot-files install.sh -s for user %s.\nd /var/lib/lamproom 0755 root root -\nd /var/lib/lamproom/greeter 2750 %s greeter -\nd /var/lib/greetd 0750 greeter greeter -\n' "$USER" "$USER")"
        # lamproom-layover-bin owns the session scripts in /usr/bin and the
        # greeter polkit rule in /usr/share/polkit-1/rules.d; copies in
        # /usr/local/bin or /etc/polkit-1/rules.d would shadow them.
        local g_old=(/usr/local/bin/lamproom-{session,minimal-session,greeter-session} /etc/polkit-1/rules.d/40-lamproom-greeter-power.rules)
        if cmp -s "$g_cfg_src" "$g_cfg_dst" \
            && cmp -s "$g_niri_src" "$g_niri_dst" \
            && cmp -s "$g_min_src" "$g_min_dst" \
            && cmp -s "$g_pam_src" "$g_pam_dst" \
            && [[ -f "$g_tmp_dst" ]] && cmp -s <(printf '%s\n' "$g_tmp_content") "$g_tmp_dst" \
            && ! sudo ls "${g_old[@]}" 2>/dev/null | grep -q . \
            && systemctl is-enabled greetd.service &>/dev/null; then
            echo -e "  ${GREEN}[configured]${NC} layover-greeter (greetd)"
        else
            echo -n -e "  ${YELLOW}[available]${NC} Configure greetd with layover-greeter and replace tty1 autologin? [y/N] "
            if confirm; then
                sudo install -Dm644 "$g_cfg_src" "$g_cfg_dst"
                sudo install -Dm644 "$g_niri_src" "$g_niri_dst"
                sudo install -Dm644 "$g_min_src" "$g_min_dst"
                sudo install -Dm644 "$g_pam_src" "$g_pam_dst"
                printf '%s\n' "$g_tmp_content" | sudo install -Dm644 /dev/stdin "$g_tmp_dst"
                sudo rm -f "${g_old[@]}"
                sudo systemd-sysusers || true
                sudo install -d -m 2750 -o "$USER" -g greeter /var/lib/lamproom/greeter
                sudo install -d -m 0750 -o greeter -g greeter /var/lib/greetd
                sudo systemctl enable greetd.service
                sudo rm -f /etc/systemd/system/getty@tty1.service.d/autologin.conf
                sudo systemctl disable getty@tty1.service &>/dev/null || true
                echo -e "  ${GREEN}[configured]${NC} layover-greeter (greetd enabled for next boot)"
            else
                echo -e "  ${YELLOW}[skipped]${NC} layover-greeter (greetd)"
            fi
        fi
    fi

    # Niri launcher: sets NVIDIA/Wayland env then runs niri-session. tty1 starts
    # it from .bash_profile.
    local niri_src="$DOTFILES_DIR/scripts/niri-launch"
    local niri_dst="/usr/local/bin/niri-launch"
    if [[ -x "$niri_dst" ]] && cmp -s "$niri_src" "$niri_dst"; then
        echo -e "  ${GREEN}[configured]${NC} niri-launch launcher"
    else
        echo -n -e "  ${YELLOW}[available]${NC} Install Niri launcher to $niri_dst? [y/N] "
        if confirm; then
            sudo install -Dm755 "$niri_src" "$niri_dst"
            echo -e "  ${GREEN}[configured]${NC} niri-launch launcher"
        else
            echo -e "  ${YELLOW}[skipped]${NC} niri-launch launcher"
        fi
    fi

    # Hold-to-talk dictation: Niri's bind starts Logbook dictation on F13, this
    # service stops it when the key is let go.
    if command -v logbook &> /dev/null; then
        local ptt_bin_src="$DOTFILES_DIR/usr/local/bin/dictation-release"
        local ptt_bin_dst="/usr/local/bin/dictation-release"
        local ptt_svc_src="$DOTFILES_DIR/etc/systemd/system/dictation-release@.service"
        local ptt_svc_dst="/etc/systemd/system/dictation-release@.service"
        local ptt_udev_src="$DOTFILES_DIR/etc/udev/rules.d/81-dictation-release.rules"
        local ptt_udev_dst="/etc/udev/rules.d/81-dictation-release.rules"
        if cmp -s "$ptt_bin_src" "$ptt_bin_dst" && cmp -s "$ptt_udev_src" "$ptt_udev_dst" \
            && sed "s/__USER__/$USER/g" "$ptt_svc_src" | cmp -s - "$ptt_svc_dst"; then
            echo -e "  ${GREEN}[configured]${NC} hold-to-talk dictation"
        else
            echo -n -e "  ${YELLOW}[available]${NC} Install the hold-to-talk key-release service for dictation? [y/N] "
            if confirm; then
                sudo install -Dm755 "$ptt_bin_src" "$ptt_bin_dst"
                sed "s/__USER__/$USER/g" "$ptt_svc_src" | sudo install -Dm644 /dev/stdin "$ptt_svc_dst"
                sudo install -Dm644 "$ptt_udev_src" "$ptt_udev_dst"
                in_chroot || sudo systemctl daemon-reload
                udev_reload
                in_chroot || sudo udevadm trigger --action=change --subsystem-match=input
                echo -e "  ${GREEN}[configured]${NC} hold-to-talk dictation"
            else
                echo -e "  ${YELLOW}[skipped]${NC} hold-to-talk dictation"
            fi
        fi
    fi

    # NVIDIA app profile — the driver hoards VRAM freed by Wayland compositors
    # in a per-process reuse pool and never trims it (1-2GB/day of window
    # churn). GLVidHeapReuseRatio=0 for Niri makes it return freed buffers
    # immediately. Read at compositor startup, so needs a session restart.
    if [[ -d /proc/driver/nvidia ]] || pacman -Q nvidia-utils &>/dev/null; then
        local nvprofile_src="$DOTFILES_DIR/etc/nvidia/nvidia-application-profiles-rc.d/50-limit-free-buffer-pool-in-wayland-compositors.json"
        local nvprofile_dst="/etc/nvidia/nvidia-application-profiles-rc.d/50-limit-free-buffer-pool-in-wayland-compositors.json"
        if [[ -f "$nvprofile_dst" ]] && cmp -s "$nvprofile_src" "$nvprofile_dst"; then
            echo -e "  ${GREEN}[configured]${NC} NVIDIA VRAM buffer-pool profile"
        else
            echo -n -e "  ${YELLOW}[available]${NC} Install NVIDIA profile to stop Niri VRAM hoarding? [y/N] "
            if confirm; then
                sudo install -Dm644 "$nvprofile_src" "$nvprofile_dst"
                echo -e "  ${GREEN}[configured]${NC} NVIDIA VRAM buffer-pool profile"
            else
                echo -e "  ${YELLOW}[skipped]${NC} NVIDIA VRAM buffer-pool profile"
            fi
        fi
    fi

    # btusb autosuspend off: autosuspend dropped the UB500 dongle (and the
    # mouse) mid-use and made its firmware download time out at boot. btusb
    # turns autosuspend on itself when it binds, after udev rules run, so this
    # has to be a module option; the old udev rule for it never stuck.
    local btas_src="$DOTFILES_DIR/etc/modprobe.d/btusb-no-autosuspend.conf"
    local btas_dst="/etc/modprobe.d/btusb-no-autosuspend.conf"
    local btas_old="/etc/udev/rules.d/50-bt-adapter-no-autosuspend.rules"
    if cmp -s "$btas_src" "$btas_dst" && [[ ! -e "$btas_old" ]]; then
        echo -e "  ${GREEN}[configured]${NC} btusb autosuspend off"
    else
        echo -n -e "  ${YELLOW}[available]${NC} Turn off btusb autosuspend (drops the mouse, breaks dongle firmware load)? [y/N] "
        if confirm; then
            sudo install -Dm644 "$btas_src" "$btas_dst"
            if [[ -e "$btas_old" ]]; then
                sudo rm -f "$btas_old"
                udev_reload
            fi
            echo -e "  ${GREEN}[configured]${NC} btusb autosuspend off (takes effect when btusb next loads)"
        else
            echo -e "  ${YELLOW}[skipped]${NC} btusb autosuspend off"
        fi
    fi

    # bt-dongle-watchdog: at boot, replug the UB500 in software if its firmware
    # download failed and BlueZ never got a controller.
    local btwd_bin_src="$DOTFILES_DIR/usr/local/bin/bt-dongle-watchdog"
    local btwd_bin_dst="/usr/local/bin/bt-dongle-watchdog"
    local btwd_svc_src="$DOTFILES_DIR/etc/systemd/system/bt-dongle-watchdog.service"
    local btwd_svc_dst="/etc/systemd/system/bt-dongle-watchdog.service"
    if cmp -s "$btwd_bin_src" "$btwd_bin_dst" && cmp -s "$btwd_svc_src" "$btwd_svc_dst" && systemctl is-enabled bt-dongle-watchdog.service &>/dev/null; then
        echo -e "  ${GREEN}[configured]${NC} BT dongle boot watchdog"
    else
        echo -n -e "  ${YELLOW}[available]${NC} Install BT dongle boot watchdog (replugs the UB500 if its firmware fails to load)? [y/N] "
        if confirm; then
            sudo install -Dm755 "$btwd_bin_src" "$btwd_bin_dst"
            sudo install -Dm644 "$btwd_svc_src" "$btwd_svc_dst"
            sudo systemctl daemon-reload
            sudo systemctl enable bt-dongle-watchdog.service
            echo -e "  ${GREEN}[configured]${NC} BT dongle boot watchdog"
        else
            echo -e "  ${YELLOW}[skipped]${NC} BT dongle boot watchdog"
        fi
    fi

    # udev rule: disable the onboard MediaTek MT7925 Bluetooth so BlueZ only
    # sees the UB500 dongle (otherwise the onboard one can become the default
    # controller and peripherals pair to it instead).
    local btonboard_src="$DOTFILES_DIR/etc/udev/rules.d/52-disable-onboard-bt.rules"
    local btonboard_dst="/etc/udev/rules.d/52-disable-onboard-bt.rules"
    if [[ -f "$btonboard_dst" ]] && cmp -s "$btonboard_src" "$btonboard_dst"; then
        echo -e "  ${GREEN}[configured]${NC} Onboard Bluetooth disabled (UB500 only)"
    else
        echo -n -e "  ${YELLOW}[available]${NC} Disable onboard MediaTek Bluetooth so only the UB500 dongle is used? [y/N] "
        if confirm; then
            sudo install -Dm644 "$btonboard_src" "$btonboard_dst"
            udev_reload
            in_chroot || sudo udevadm trigger --action=add --subsystem-match=usb --attr-match=idVendor=13d3 --attr-match=idProduct=3602 || true
            echo -e "  ${GREEN}[configured]${NC} Onboard Bluetooth disabled (UB500 only)"
        else
            echo -e "  ${YELLOW}[skipped]${NC} Onboard Bluetooth disable"
        fi
    fi

    # bt-force-central: udev rule + oneshot that role-switches classic BT links
    # to central. When the Arctis headset reconnects on its own it takes the
    # central role and the RTL8761B dongle, left as peripheral, stutters A2DP
    # audio badly. Needs hcitool (bluez-deprecated-tools).
    local btfc_bin_src="$DOTFILES_DIR/usr/local/bin/bt-force-central"
    local btfc_bin_dst="/usr/local/bin/bt-force-central"
    local btfc_svc_src="$DOTFILES_DIR/etc/systemd/system/bt-force-central.service"
    local btfc_svc_dst="/etc/systemd/system/bt-force-central.service"
    local btfc_udev_src="$DOTFILES_DIR/etc/udev/rules.d/51-bt-force-central.rules"
    local btfc_udev_dst="/etc/udev/rules.d/51-bt-force-central.rules"
    if cmp -s "$btfc_bin_src" "$btfc_bin_dst" && cmp -s "$btfc_svc_src" "$btfc_svc_dst" && cmp -s "$btfc_udev_src" "$btfc_udev_dst"; then
        echo -e "  ${GREEN}[configured]${NC} BT force-central role switch (headset stutter fix)"
    else
        echo -n -e "  ${YELLOW}[available]${NC} Install BT force-central role switch (fixes A2DP stutter when the headset reconnects)? [y/N] "
        if confirm; then
            command -v hcitool >/dev/null || sudo pacman -S --needed --noconfirm bluez-deprecated-tools
            sudo install -Dm755 "$btfc_bin_src" "$btfc_bin_dst"
            sudo install -Dm644 "$btfc_svc_src" "$btfc_svc_dst"
            sudo install -Dm644 "$btfc_udev_src" "$btfc_udev_dst"
            sudo systemctl daemon-reload
            udev_reload
            echo -e "  ${GREEN}[configured]${NC} BT force-central role switch"
        else
            echo -e "  ${YELLOW}[skipped]${NC} BT force-central role switch"
        fi
    fi

    # Godot launchers: run the official builds in /scratch/godot and skip the
    # core dump when 4.7.2 aborts on its way out of --import. In /usr/local/bin
    # so Switchyard's units, which have no ~/.local/bin on PATH, get them too.
    local g godot_ok=true
    for g in godot godot-mono; do
        cmp -s "$DOTFILES_DIR/usr/local/bin/$g" "/usr/local/bin/$g" || godot_ok=false
    done
    if $godot_ok; then
        echo -e "  ${GREEN}[configured]${NC} Godot launchers"
    else
        echo -n -e "  ${YELLOW}[available]${NC} Install the godot and godot-mono launchers to /usr/local/bin? [y/N] "
        if confirm; then
            for g in godot godot-mono; do
                sudo install -Dm755 "$DOTFILES_DIR/usr/local/bin/$g" "/usr/local/bin/$g"
            done
            # The hand-made symlink this replaces would shadow nothing (it is
            # later on PATH) but would confuse; drop it.
            [[ -L "$HOME/.local/bin/godot" ]] && rm -f "$HOME/.local/bin/godot"
            echo -e "  ${GREEN}[configured]${NC} Godot launchers"
        else
            echo -e "  ${YELLOW}[skipped]${NC} Godot launchers"
        fi
    fi

    # Desktop headroom: pin the user's app and background slices (apps, agents,
    # builds) off CPU core 0 so Niri and audio always have a free core, let systemd-oomd
    # monitor -.slice swap and user app/background slices, and enable SysRq keys.
    local headroom_src="$DOTFILES_DIR/etc/systemd/system/user@.service.d/50-desktop-headroom.conf"
    local headroom_dst="/etc/systemd/system/user@.service.d/50-desktop-headroom.conf"
    local cores_app_src="$DOTFILES_DIR/etc/systemd/user/app.slice.d/50-desktop-headroom.conf"
    local cores_app_dst="/etc/systemd/user/app.slice.d/50-desktop-headroom.conf"
    local cores_bg_src="$DOTFILES_DIR/etc/systemd/user/background.slice.d/50-desktop-headroom.conf"
    local cores_bg_dst="/etc/systemd/user/background.slice.d/50-desktop-headroom.conf"
    local oomd_root_src="$DOTFILES_DIR/etc/systemd/system/-.slice.d/50-oomd.conf"
    local oomd_root_dst="/etc/systemd/system/-.slice.d/50-oomd.conf"
    local oomd_app_src="$DOTFILES_DIR/etc/systemd/user/app.slice.d/50-oomd.conf"
    local oomd_app_dst="/etc/systemd/user/app.slice.d/50-oomd.conf"
    local oomd_bg_src="$DOTFILES_DIR/etc/systemd/user/background.slice.d/50-oomd.conf"
    local oomd_bg_dst="/etc/systemd/user/background.slice.d/50-oomd.conf"
    local sysrq_src="$DOTFILES_DIR/etc/sysctl.d/90-sysrq.conf"
    local sysrq_dst="/etc/sysctl.d/90-sysrq.conf"
    if cmp -s "$headroom_src" "$headroom_dst" \
        && cmp -s "$cores_app_src" "$cores_app_dst" \
        && cmp -s "$cores_bg_src" "$cores_bg_dst" \
        && cmp -s "$oomd_root_src" "$oomd_root_dst" \
        && cmp -s "$oomd_app_src" "$oomd_app_dst" \
        && cmp -s "$oomd_bg_src" "$oomd_bg_dst" \
        && cmp -s "$sysrq_src" "$sysrq_dst" \
        && systemctl is-enabled systemd-oomd.service &>/dev/null; then
        echo -e "  ${GREEN}[configured]${NC} desktop headroom (reserved core, systemd-oomd, SysRq)"
    else
        echo -n -e "  ${YELLOW}[available]${NC} Reserve CPU core 0 for the desktop, enable systemd-oomd and SysRq keys? [y/N] "
        if confirm; then
            sudo install -Dm644 "$headroom_src" "$headroom_dst"
            sudo install -Dm644 "$cores_app_src" "$cores_app_dst"
            sudo install -Dm644 "$cores_bg_src" "$cores_bg_dst"
            sudo install -Dm644 "$oomd_root_src" "$oomd_root_dst"
            sudo install -Dm644 "$oomd_app_src" "$oomd_app_dst"
            sudo install -Dm644 "$oomd_bg_src" "$oomd_bg_dst"
            sudo install -Dm644 "$sysrq_src" "$sysrq_dst"
            in_chroot || sudo sysctl -q -p "$sysrq_dst"
            sudo systemctl daemon-reload
            in_chroot || systemctl --user daemon-reload || true
            sudo systemctl enable --now systemd-oomd.service
            echo -e "  ${GREEN}[configured]${NC} desktop headroom (applies to user@ on next login)"
        else
            echo -e "  ${YELLOW}[skipped]${NC} desktop headroom"
        fi
    fi

    # Swap settings for zram: swap early, one page at a time.
    local zram_src="$DOTFILES_DIR/etc/sysctl.d/99-zram.conf"
    local zram_dst="/etc/sysctl.d/99-zram.conf"
    if cmp -s "$zram_src" "$zram_dst"; then
        echo -e "  ${GREEN}[configured]${NC} swap settings for zram"
    elif [[ -f /etc/systemd/zram-generator.conf ]]; then
        echo -n -e "  ${YELLOW}[available]${NC} Tune swap for zram (swap to compressed RAM early)? [y/N] "
        if confirm; then
            sudo install -Dm644 "$zram_src" "$zram_dst"
            in_chroot || sudo sysctl -q -p "$zram_dst"
            echo -e "  ${GREEN}[configured]${NC} swap settings for zram"
        else
            echo -e "  ${YELLOW}[skipped]${NC} swap settings for zram"
        fi
    fi

    # Allow user services bound to the LAN IP (waybill-serve, picture-disc-review)
    # to start before systemd-networkd finishes DHCP on boot.
    local nonlocal_src="$DOTFILES_DIR/etc/sysctl.d/99-nonlocal-bind.conf"
    local nonlocal_dst="/etc/sysctl.d/99-nonlocal-bind.conf"
    if cmp -s "$nonlocal_src" "$nonlocal_dst"; then
        echo -e "  ${GREEN}[configured]${NC} nonlocal IP bind sysctl"
    else
        echo -n -e "  ${YELLOW}[available]${NC} Allow binding LAN IP before DHCP finishes (ip_nonlocal_bind)? [y/N] "
        if confirm; then
            sudo install -Dm644 "$nonlocal_src" "$nonlocal_dst"
            in_chroot || sudo sysctl -q -p "$nonlocal_dst"
            echo -e "  ${GREEN}[configured]${NC} nonlocal IP bind sysctl"
        else
            echo -e "  ${YELLOW}[skipped]${NC} nonlocal IP bind sysctl"
        fi
    fi

    # rime-umount.service — force-unmount the Rime CIFS share early on shutdown
    # so the kernel doesn't block ~180s on the unreachable server (shutdown hang).
    local rime_src="$DOTFILES_DIR/etc/systemd/system/rime-umount.service"
    local rime_dst="/etc/systemd/system/rime-umount.service"
    if [[ -f "$rime_dst" ]] && cmp -s "$rime_src" "$rime_dst" && systemctl is-enabled rime-umount.service &>/dev/null; then
        echo -e "  ${GREEN}[configured]${NC} rime-umount shutdown service"
    else
        echo -n -e "  ${YELLOW}[available]${NC} Install rime-umount shutdown service (avoids CIFS shutdown hang)? [y/N] "
        if confirm; then
            sudo install -Dm644 "$rime_src" "$rime_dst"
            sudo systemctl daemon-reload
            sudo systemctl enable rime-umount.service
            echo -e "  ${GREEN}[configured]${NC} rime-umount shutdown service"
        else
            echo -e "  ${YELLOW}[skipped]${NC} rime-umount shutdown service"
        fi
    fi

    # Disable LLMNR in systemd-resolved so the host doesn't respond to
    # link-local multicast name queries on untrusted networks.
    local llmnr_src="$DOTFILES_DIR/etc/systemd/resolved.conf.d/10-no-llmnr.conf"
    local llmnr_dst="/etc/systemd/resolved.conf.d/10-no-llmnr.conf"
    if [[ -f "$llmnr_dst" ]] && cmp -s "$llmnr_src" "$llmnr_dst"; then
        echo -e "  ${GREEN}[configured]${NC} systemd-resolved LLMNR disabled"
    else
        echo -n -e "  ${YELLOW}[available]${NC} Disable LLMNR in systemd-resolved? [y/N] "
        if confirm; then
            sudo install -Dm644 "$llmnr_src" "$llmnr_dst"
            if ! in_chroot; then
                if ip -o link show 2>/dev/null | grep -qE ': tun[0-9]+:'; then
                    local link_if
                    while read -r link_if; do
                        [[ -n "$link_if" && "$link_if" != "lo" ]] || continue
                        sudo resolvectl llmnr "$link_if" no || true
                    done < <(ip -o link show up 2>/dev/null | awk -F': ' '{print $2}' | cut -d@ -f1)
                else
                    sudo systemctl try-reload-or-restart systemd-resolved
                fi
            fi
            echo -e "  ${GREEN}[configured]${NC} systemd-resolved LLMNR disabled"
        else
            echo -e "  ${YELLOW}[skipped]${NC} systemd-resolved LLMNR"
        fi
    fi

    # Removable drives: mount under /media/<label> (Chrome blocks /run/media)
    # and cap dirty writeback cache at 64 MiB so ejects flush promptly.
    local ud_media_src="$DOTFILES_DIR/etc/udev/rules.d/60-udisks2-media.rules"
    local ud_media_dst="/etc/udev/rules.d/60-udisks2-media.rules"
    local ud_bdi_src="$DOTFILES_DIR/etc/udev/rules.d/61-udisks2-bdi-limit.rules"
    local ud_bdi_dst="/etc/udev/rules.d/61-udisks2-bdi-limit.rules"
    if [[ -f "$ud_media_dst" ]] && cmp -s "$ud_media_src" "$ud_media_dst" \
        && [[ -f "$ud_bdi_dst" ]] && cmp -s "$ud_bdi_src" "$ud_bdi_dst" \
        && [[ -d /media ]]; then
        echo -e "  ${GREEN}[configured]${NC} removable-drive udev rules (/media mount, 64 MiB BDI limit)"
    else
        echo -n -e "  ${YELLOW}[available]${NC} Install removable-drive udev rules (/media mount, 64 MiB BDI limit)? [y/N] "
        if confirm; then
            sudo install -Dm644 "$ud_media_src" "$ud_media_dst"
            sudo install -Dm644 "$ud_bdi_src" "$ud_bdi_dst"
            sudo install -d -m755 /media
            udev_reload
            echo -e "  ${GREEN}[configured]${NC} removable-drive udev rules (/media mount, 64 MiB BDI limit; applies on next plug-in)"
        else
            echo -e "  ${YELLOW}[skipped]${NC} removable-drive udev rules"
        fi
    fi

    # DDC/CI monitor brightness udev rule (Layover): augment upstream
    # 60-ddcutil-i2c.rules so wheel and active desktop users can access GPU
    # /dev/i2c-* buses without exposing motherboard SMBus controllers.
    local ddc_src="$DOTFILES_DIR/etc/udev/rules.d/61-ddcutil-i2c.rules"
    local ddc_dst="/etc/udev/rules.d/61-ddcutil-i2c.rules"
    local ddc_old="/etc/udev/rules.d/60-ddcutil-i2c.rules"
    if [[ -f "$ddc_dst" ]] && cmp -s "$ddc_src" "$ddc_dst" && [[ ! -e "$ddc_old" ]]; then
        echo -e "  ${GREEN}[configured]${NC} DDC/CI monitor brightness udev rule"
    else
        echo -n -e "  ${YELLOW}[available]${NC} Install DDC/CI GPU i2c-dev udev rule for Layover brightness? [y/N] "
        if confirm; then
            sudo rm -f "$ddc_old"
            sudo install -Dm644 "$ddc_src" "$ddc_dst"
            udev_reload
            in_chroot || sudo udevadm trigger --subsystem-match=i2c-dev --subsystem-match=dri || true
            echo -e "  ${GREEN}[configured]${NC} DDC/CI monitor brightness udev rule"
        else
            echo -e "  ${YELLOW}[skipped]${NC} DDC/CI monitor brightness udev rule"
        fi
    fi

    # Chrome default-browser policy: suppress the "isn't your default browser"
    # infobar when lamproom-browser.desktop routes links across profiles.
    # The --no-default-browser-check flag is stripped by Chrome's Profile Picker.
    if command -v google-chrome-stable &> /dev/null; then
        local chrome_pol_src="$DOTFILES_DIR/etc/opt/chrome/policies/managed/default-browser.json"
        local chrome_pol_dst="/etc/opt/chrome/policies/managed/default-browser.json"
        if [[ -f "$chrome_pol_dst" ]] && cmp -s "$chrome_pol_src" "$chrome_pol_dst"; then
            echo -e "  ${GREEN}[configured]${NC} Chrome DefaultBrowserSettingEnabled=false policy"
        else
            echo -n -e "  ${YELLOW}[available]${NC} Install Chrome policy disabling default-browser check (for lamproom-browser)? [y/N] "
            if confirm; then
                sudo install -Dm644 "$chrome_pol_src" "$chrome_pol_dst"
                echo -e "  ${GREEN}[configured]${NC} Chrome DefaultBrowserSettingEnabled=false policy"
            else
                echo -e "  ${YELLOW}[skipped]${NC} Chrome default-browser policy"
            fi
        fi
    fi

    echo ""
    echo -e "${GREEN}System configuration complete!${NC}"
}

# Parse arguments
ACTION="install"
DRY_RUN="false"
PACKAGES=()

while [[ $# -gt 0 ]]; do
    case "$1" in
        -l|--list)
            list_packages
            exit 0
            ;;
        -a|--all)
            PACKAGES=($(get_packages))
            shift
            ;;
        -u|--unstow)
            ACTION="unstow"
            shift
            ;;
        -r|--restow)
            ACTION="restow"
            shift
            ;;
        -s|--setup-system)
            ACTION="system"
            shift
            ;;
        -y|--yes)
            ASSUME_YES="true"
            shift
            ;;
        -n|--dry-run)
            DRY_RUN="true"
            shift
            ;;
        -h|--help)
            usage
            exit 0
            ;;
        -*)
            echo -e "${RED}Unknown option: $1${NC}"
            usage
            exit 1
            ;;
        *)
            PACKAGES+=("$1")
            shift
            ;;
    esac
done

if [[ "$ACTION" == "system" ]]; then
    if [[ "$DRY_RUN" == "true" ]]; then
        echo -e "${RED}Error: -s has no dry run.${NC} Without -y it asks before each change."
        exit 1
    fi
    setup_system
    exit 0
fi

# Check if stow is installed
if ! command -v stow &> /dev/null; then
    echo -e "${RED}Error: GNU Stow is not installed.${NC}"
    echo "Install it with: sudo pacman -S stow"
    exit 1
fi

# If no packages specified, show help
if [[ ${#PACKAGES[@]} -eq 0 ]]; then
    usage
    exit 0
fi

# Validate packages
VALID_PACKAGES=($(get_packages))
for pkg in "${PACKAGES[@]}"; do
    if [[ ! " ${VALID_PACKAGES[*]} " =~ " ${pkg} " ]]; then
        echo -e "${RED}Error: Unknown package '$pkg'${NC}"
        echo "Run '$0 -l' to see available packages."
        exit 1
    fi
done

# Process packages
if [[ "$DRY_RUN" == "true" ]]; then
    echo -e "${YELLOW}Dry-run mode: showing what would be done${NC}"
    echo ""
fi

# One package that conflicts must not stop the rest. Not in an if/|| context,
# so set -e still applies inside.
FAILED=()
for pkg in "${PACKAGES[@]}"; do
    set +e
    ( set -e; stow_package "$pkg" "$ACTION" "$DRY_RUN" )
    (( $? == 0 )) || FAILED+=("$pkg")
    set -e
done

echo ""
if (( ${#FAILED[@]} )); then
    echo -e "${RED}Not done:${NC} ${FAILED[*]}"
    echo "Stow refuses to overwrite a real file. Move the files it names aside, then run this again for those packages."
    exit 1
fi
echo -e "${GREEN}Done!${NC}"

# The bar and the key binds run the suite's apps by name, so without them the
# desktop comes up with dead keys and empty pills. Say so here.
if [[ "$ACTION" != "unstow" && " ${PACKAGES[*]} " =~ \ (gantry|niri)\  ]]; then
    missing=()
    for app in gantry tannoy rh yard waybill broker tablet logbook tender points coupler telegraph lineside layover daypress concourse timetable; do
        command -v "$app" &> /dev/null || missing+=("$app")
    done
    if (( ${#missing[@]} )); then
        echo ""
        echo -e "${YELLOW}Not installed:${NC} ${missing[*]}"
        echo "The bar and the key binds use them. On Arch: ./install.sh paru && paru -Sy --pkgbuilds && paru -S lamproom"
    fi
fi

# Optional private studio repo check bridged through the private notes repo so
# public dot-files never lists private repository names.
if [[ "$ACTION" != "unstow" && "$DRY_RUN" != "true" ]]; then
    if [[ -x "$HOME/Sites/notes/bootstrap/private-repos.sh" ]]; then
        echo ""
        "$HOME/Sites/notes/bootstrap/private-repos.sh" --check || true
    elif [[ ! -d "$HOME/Sites/notes" ]]; then
        echo ""
        echo "Private repos: clone your private notes repo to ~/Sites/notes and run ~/Sites/notes/bootstrap/private-repos.sh"
    fi
fi
