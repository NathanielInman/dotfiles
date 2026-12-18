#!/usr/bin/env bash
# Phase 3, run by 20-chroot.sh as the user (runuser -l) inside the chroot:
# stow dot-files, shell plugins, rustup, paru and every AUR package, cargo
# tools and the other per-user installs. Everything that doesn't need a
# running desktop, so first boot lands in a working Hyprland.
set -uo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SRC="$(dirname "$HERE")"
# shellcheck source=lib.sh
source "$HERE/lib.sh"
# shellcheck source=config.sh
source "$HERE/config.sh"

MAKEFLAGS="-j$(nproc)"
export MAKEFLAGS
export PNPM_HOME="$HOME/.local/share/pnpm"
export PATH="$HOME/.local/bin:$HOME/.cargo/bin:$PNPM_HOME/bin:$PATH"

clone_once() { [[ -d "$2/.git" ]] || git clone -q --depth=1 "$1" "$2"; }

do_stow_core() {
    # zsh's .zshrc is what starts Hyprland on tty1, so without these two the
    # first boot lands at a bare prompt.
    "$SRC/install.sh" zsh hyprland
}

do_stow_rest() {
    local p bad=()
    [[ -e "$HOME/.gitconfig" ]] || : > "$HOME/.gitconfig"
    for p in $STOW_PACKAGES; do
        [[ $p == zsh || $p == hyprland ]] && continue
        "$SRC/install.sh" "$p" || bad+=("$p")
    done
    (( ${#bad[@]} == 0 )) || followup "Stow failed for: ${bad[*]} (usually a file already in the way). Rerun \`./install.sh <pkg>\` and move the conflict aside."
}

do_ohmyzsh() {
    # Not the installer: it replaces the stowed .zshrc.
    clone_once https://github.com/ohmyzsh/ohmyzsh.git "$HOME/.oh-my-zsh"
    clone_once https://github.com/zsh-users/zsh-syntax-highlighting.git "$HOME/.oh-my-zsh/custom/plugins/zsh-syntax-highlighting"
    clone_once https://github.com/zsh-users/zsh-autosuggestions "$HOME/.oh-my-zsh/custom/plugins/zsh-autosuggestions"
}

do_vim() {
    git clone -q https://github.com/VundleVim/Vundle.vim.git "$HOME/.vim/bundle/Vundle.vim" 2>/dev/null || true
    timeout 600 vim -E -s +PluginInstall +qall < /dev/null || true
    [[ -d "$HOME/.vim/bundle/Vundle.vim" ]]
}

do_broot() {
    # What `broot --install` does, minus editing the stowed shell rc files.
    mkdir -p "$HOME/.config/broot/launcher/bash"
    broot --print-shell-function bash > "$HOME/.config/broot/launcher/bash/br"
    broot --set-install-state installed
}

do_rustup() {
    # Before any AUR build, so nothing pulls in the conflicting `rust` package.
    rustup default stable
}

do_paru() {
    command -v paru >/dev/null && return 0
    local d
    d=$(mktemp -d)
    git clone -q https://aur.archlinux.org/paru-bin.git "$d/paru-bin"
    git -C "$d/paru-bin" checkout -q "$(awk '$1 == "paru-bin" { print $3 }' "$SRC/pkglist/aur.lock")"
    (cd "$d/paru-bin" && makepkg -si --noconfirm)
    rm -rf "$d"
}

do_aur() {
    command -v paru >/dev/null || { echo "paru is missing"; return 1; }
    local p base commit dir flags failed=() unpinned=()
    dir=$(mktemp -d)
    # Dependencies that are themselves from the AUR come first in the lock, or
    # paru would fetch today's version of them.
    for p in $(awk '!/^#/ { print $1 }' "$SRC/pkglist/aur.lock"); do
        [[ $p == paru-bin ]] && continue
        pacman -Q "$p" &>/dev/null && continue
        # --removemake: --noconfirm answers paru's "remove make dependencies?"
        # with no, which left 25 orphans after the 2026-11 reinstall.
        flags=(--needed --noconfirm --skipreview --removemake)
        # openvpn3's dbus test aborts in makepkg's sandbox; the build is fine.
        [[ $p == openvpn3 ]] && flags+=(--mflags --nocheck)
        grep -qx "$p" "$SRC/pkglist/aur.txt" || flags+=(--asdeps)
        # Nobody reads a PKGBUILD here, so build the commit the old machine was
        # running rather than whatever the AUR serves today.
        read -r base commit < <(awk -v p="$p" '$1 == p { print $2, $3 }' "$SRC/pkglist/aur.lock") || true
        echo "--- AUR: $p ${commit:-}"
        if [[ -z "${commit:-}" || $commit == - ]]; then
            unpinned+=("$p")
            paru -S "${flags[@]}" "$p" || failed+=("$p")
        else
            { [[ -d "$dir/$base" ]] || git clone -q "https://aur.archlinux.org/$base.git" "$dir/$base"; } \
                && git -C "$dir/$base" checkout -q "$commit" \
                && paru -Bi "${flags[@]}" "$dir/$base" || failed+=("$p")
        fi
    done
    if (( ${#unpinned[@]} )); then
        followup "AUR packages built from whatever the AUR served, because pkglist/aur.lock has no commit for them: ${unpinned[*]}."
    fi
    if (( ${#failed[@]} )); then
        followup "AUR packages that failed at the commit in pkglist/aur.lock (often a source that has moved on): ${failed[*]}. Retry each with \`paru -S <pkg>\`, reading the PKGBUILD diff it shows (heavy ones under lowprio)."
    fi
}

do_suite() {
    # The apps behind the bar, from github.com/Lamproom/pkgbuilds, which the
    # stowed paru.conf names.
    paru -Sy --pkgbuilds --noconfirm
    paru -S --needed --noconfirm lamproom
}

do_cargo() {
    cargo install --locked rusti-cal melt tidy-viewer pueue cargo-update cargo-cache cargo-xwin wasm-bindgen-cli
}

do_pnpm() {
    pnpm env use --global lts
}

do_sdcv() {
    [[ -d /usr/share/stardict/dic/stardict-dictd_www.dict.org_gcide-2.4.2 ]] && return 0
    local t
    t=$(mktemp)
    curl -fsSL -o "$t" https://web.archive.org/web/20200630200122/http://download.huzheng.org/dict.org/stardict-dictd_www.dict.org_gcide-2.4.2.tar.bz2
    echo "7ce3072763a896897f2c4d23db88619ddf11f043b1f4ae58e764f1a861690537  $t" | sha256sum -c --quiet
    sudo mkdir -p /usr/share/stardict/dic
    sudo tar -xjf "$t" -C /usr/share/stardict/dic/
    rm -f "$t"
}

do_claude() {
    # Native per-user install: self-updating ~/.local/bin/claude.
    [[ -x "$HOME/.local/bin/claude" ]] && return 0
    curl -fsSL https://claude.ai/install.sh | bash
}

do_pipx() {
    pipx install trcli
}

do_mime() {
    local m
    for m in application/javascript application/json application/x-shellscript text/english text/plain \
             text/x-c text/x-c++ text/x-c++hdr text/x-c++src text/x-chdr text/x-csrc text/x-java \
             text/x-makefile text/x-moc text/x-pascal text/x-tcl text/x-text text/xml; do
        xdg-mime default neovide.desktop "$m"
    done
    # Without these a folder opens in kitty and most pictures in Chrome.
    xdg-mime default thunar.desktop inode/directory
    for m in image/png image/jpeg image/gif image/webp image/tiff image/avif image/heif image/svg+xml; do
        xdg-mime default org.gnome.gthumb.desktop "$m"
    done
}

do_orphans() {
    # Last, so it catches leftovers from every step above: build tools that
    # an AUR package or cargo pulled in and nothing needs any more. Anything
    # wanted for itself belongs in pkglist/, which installs it explicitly.
    local o
    o=$(pacman -Qdtq) || { echo "no orphans"; return 0; }
    echo "removing orphans: $(echo $o)"
    sudo pacman -Rns --noconfirm $o
}

do_system_files() {
    # hypr-launch, NVIDIA profile, Bluetooth fixes, headroom, rime-umount, VPN
    # DNS hook. Chroot-safe; anything needing D-Bus is deferred to first boot.
    "$SRC/install.sh" -y -s
}

# ---------------------------------------------------------------- main

rb_init chroot-user "$RB_LOG_DIR"
step critical stow_core "Stow zsh and hyprland" do_stow_core
step minor stow_rest "Stow the other dot-files packages" do_stow_rest
step minor ohmyzsh "oh-my-zsh and its plugins" do_ohmyzsh
step minor vim "Vundle and vim plugins" do_vim
step minor broot "broot's br launcher" do_broot
step minor rustup "rustup stable toolchain" do_rustup
step minor paru "Build paru-bin" do_paru
step minor aur "AUR packages from pkglist/aur.txt" do_aur
step minor suite "The apps behind the bar (Lamproom/pkgbuilds)" do_suite
step minor system_files "install.sh -y -s (system-level files)" do_system_files
step minor cargo "cargo tools" do_cargo
step minor pnpm "pnpm LTS node" do_pnpm
step minor sdcv "sdcv dictionary" do_sdcv
step minor claude "Claude Code native install" do_claude
step minor pipx "trcli via pipx" do_pipx
step minor mime "Default apps (xdg-mime)" do_mime
step minor orphans "Remove orphaned build dependencies" do_orphans
rb_summary
