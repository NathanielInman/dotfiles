#!/usr/bin/env bash
# Legacy autostart and toolkit env parity for Niri sessions started without
# the Rust lamproom-session manager (niri-launch or layover-greeter's wrapper).
# No-op when LAMPROOM_SESSION_ID is set.

[[ -z "${LAMPROOM_SESSION_ID:-}" ]] || exit 0

export CLUTTER_BACKEND=wayland
export GDK_BACKEND="wayland,x11"
export QT_AUTO_SCREEN_SCALE_FACTOR=1
export QT_QPA_PLATFORM="wayland;xcb"
export QT_QPA_PLATFORMTHEME=qt6ct
export QT_WAYLAND_DISABLE_WINDOWDECORATION=1
export XCURSOR_THEME=Adwaita
export XCURSOR_SIZE=24

systemctl --user set-environment \
    CLUTTER_BACKEND="$CLUTTER_BACKEND" \
    GDK_BACKEND="$GDK_BACKEND" \
    QT_AUTO_SCREEN_SCALE_FACTOR="$QT_AUTO_SCREEN_SCALE_FACTOR" \
    QT_QPA_PLATFORM="$QT_QPA_PLATFORM" \
    QT_QPA_PLATFORMTHEME="$QT_QPA_PLATFORMTHEME" \
    QT_WAYLAND_DISABLE_WINDOWDECORATION="$QT_WAYLAND_DISABLE_WINDOWDECORATION" \
    XCURSOR_THEME="$XCURSOR_THEME" \
    XCURSOR_SIZE="$XCURSOR_SIZE" \
    >/dev/null 2>&1 || true

gsettings set org.gnome.desktop.interface color-scheme prefer-dark &
gsettings set org.gnome.desktop.interface gtk-theme Nordic &
(sleep 1 && daypress apply) &
python3 "$HOME/.config/niri/scripts/merciful-watcher.py" &

# Login GUI apps run in app.slice scopes.
systemd-run --user --scope --quiet --collect --slice=app.slice -- google-chrome-stable &
systemd-run --user --scope --quiet --collect --slice=app.slice -- slack &
systemd-run --user --scope --quiet --collect --slice=app.slice -- serein &
systemd-run --user --scope --quiet --collect --slice=app.slice -- t3code &
systemd-run --user --scope --quiet --collect --slice=app.slice -- "$HOME/.config/niri/scripts/neovide-autostart.sh" --dir "$HOME/Sites/notes" --listen nvim-notes.sock &
systemd-run --user --scope --quiet --collect --slice=app.slice -- waybill-board &
