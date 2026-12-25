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

  -- gantry runs as a systemd user service (enabled via `systemctl --user
  -- enable gantry`) so Restart=on-failure revives it if needed, e.g.
  -- after an in-place glibc upgrade invalidates its mapped libraries.
  hl.exec_cmd("systemctl --user start gantry.service")

  -- Batteries, Bluetooth and the key lights are Coupler's: coupler.service
  -- under graphical-session.target, in place of blueman-applet.
  hl.exec_cmd("awww-daemon")
  hl.exec_cmd("sleep 1 && daypress apply")
  -- Idle (the saver at 15 minutes, lock and screens off at an hour) is
  -- Layover's: layover.service under graphical-session.target.
  -- The volume pop-up is Points': points.service under graphical-session.target.
  -- The launcher is Concourse: concourse.service keeps clipboard history and
  -- the file index, and the box starts on the first Super+D.
  -- voxtype runs as a systemd user service (voxtype.service, enabled via
  -- `systemctl --user enable voxtype`) so it restarts if PipeWire drops it

  -- App launches per workspace.
  -- Run each GUI app in its own systemd user scope under app.slice (matching
  -- Concourse) so all processes (including Electron zygotes, GPU processes,
  -- and renderers) inherit user@.service's CPU core-0 headroom rule and
  -- app.slice's systemd-oomd watch instead of staying in session-N.scope.
  local function scoped(cmd)
    return "systemd-run --user --scope --quiet --collect --slice=app.slice -- " .. cmd
  end

  -- Chrome flags (wayland, restore-last-session) live in ~/.config/chrome-flags.conf
  hl.exec_cmd(scoped("google-chrome-stable"), { workspace = "1 silent" })
  hl.exec_cmd(scoped("slack"), { workspace = "2 silent" })
  hl.exec_cmd(scoped("discord"), { workspace = "3 silent" })
  hl.exec_cmd(scoped("t3code"), { workspace = "4 silent" })
  -- Start in ~/Sites/notes with no file arg so auto-session restores the notes
  -- session directly (and falls back to Snacks.dashboard if no session exists yet).
  hl.exec_cmd(scoped("~/.config/hypr/scripts/neovide-autostart.sh --dir ~/Sites/notes --listen nvim-notes.sock"), { workspace = "5 silent" })
  -- Waybill (~/Sites/waybill) is the task board and lives on workspace 6 for
  -- good; the bar lamp and its drawer bring this same window forward
  hl.exec_cmd(scoped("waybill-board"), { workspace = "6 silent" })
end)
