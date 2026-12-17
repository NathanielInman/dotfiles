hl.on("hyprland.start", function()
  -- Session plumbing
  hl.exec_cmd("dbus-update-activation-environment --systemd WAYLAND_DISPLAY XDG_CURRENT_DESKTOP XDG_SESSION_TYPE")
  hl.exec_cmd("systemctl --user import-environment WAYLAND_DISPLAY XDG_CURRENT_DESKTOP XDG_SESSION_TYPE")
  hl.exec_cmd("systemctl --user start hyprland-session.target")

  -- Dark mode lives in dconf, not in ~/.config/gtk-*/settings.ini.
  -- xdg-desktop-portal-gtk reads color-scheme from here, and Electron/Chromium
  -- apps (T3 Code, Slack, Discord) follow the portal for native context menus.
  -- Without it they fall back to white menus. Re-applied each login so a fresh
  -- machine is dark without a manual step.
  hl.exec_cmd("gsettings set org.gnome.desktop.interface color-scheme 'prefer-dark'")
  hl.exec_cmd("gsettings set org.gnome.desktop.interface gtk-theme 'Nordic'")

  -- waybar runs as a systemd user service (enabled via `systemctl --user
  -- enable waybar`) so Restart=on-failure revives it if it segfaults, e.g.
  -- after an in-place glibc upgrade invalidates its mapped libraries.
  hl.exec_cmd("systemctl --user start waybar.service")

  -- Batteries, Bluetooth and the key lights are Coupler's: coupler.service
  -- under graphical-session.target, in place of blueman-applet.
  hl.exec_cmd("awww-daemon")
  hl.exec_cmd("sleep 1 && ~/.local/bin/daypress apply")
  -- Idle (the saver at 15 minutes, lock and screens off at an hour) is
  -- Layover's: layover.service under graphical-session.target.
  -- swayosd-server occasionally segfaults; relaunch it so volume/mute keys keep working
  hl.exec_cmd("bash -c 'until swayosd-server; do sleep 1; done'")
  -- The launcher is Concourse: concourse.service keeps clipboard history and
  -- the file index, and the box starts on the first Super+D.
  -- voxtype runs as a systemd user service (voxtype.service, enabled via
  -- `systemctl --user enable voxtype`) so it restarts if PipeWire drops it

  -- App launches per workspace
  -- Chrome flags (wayland, restore-last-session) live in ~/.config/chrome-flags.conf
  hl.exec_cmd("google-chrome-stable", { workspace = "1 silent" })
  hl.exec_cmd("slack", { workspace = "2 silent" })
  hl.exec_cmd("discord", { workspace = "3 silent" })
  hl.exec_cmd("t3code", { workspace = "4 silent" })
  hl.exec_cmd("~/.config/hypr/scripts/neovide-autostart.sh ~/Sites/notes/dt_frontend_todos.md", { workspace = "5 silent" })
  -- Waybill (~/Sites/waybill) is the task board and lives on workspace 6 for
  -- good; the bar lamp and its drawer bring this same window forward
  hl.exec_cmd("~/.local/bin/waybill-board", { workspace = "6 silent" })
end)
