-- Window rules

-- Simple floating dialogs
for _, class in ipairs({
  "gnome-calendar",
  "galculator",
  "pavucontrol",
  "blueman-manager",
  "yad",
  "hyprland-share-picker",
}) do
  hl.window_rule({ name = "float-" .. class, match = { class = class }, float = true })
end

hl.window_rule({
  name  = "portal-gtk",
  match = { class = "xdg-desktop-portal-gtk" },
  float  = true,
  size   = { "(monitor_w*0.5)", "(monitor_h*0.6)" },
  center = true,
})

hl.window_rule({
  name  = "float-term",
  match = { class = "float-term" },
  float  = true,
  size   = { "(monitor_w*0.6)", "(monitor_h*0.6)" },
  center = true,
})

-- Blender's temporary File Browser window (native Wayland) always maps at
-- its 320x240 minimum under Hyprland: Blender commits before it has sent its
-- real size, so the compositor's initial configure answers with the min-size
-- hint. Upstream: https://projects.blender.org/blender/blender/issues/162315
-- Force a usable size until Blender fixes GHOST_WindowWayland.
hl.window_rule({
  name  = "blender-filebrowser",
  -- Matched at map time, when the title is still the initial "File Browser".
  match = { class = "blender", title = "^(File Browser|Blender File View)$" },
  float  = true,
  size   = { "(monitor_w*0.6)", "(monitor_h*0.7)" },
  center = true,
})

-- Android emulator: tiling squashes its fixed phone aspect ratio and pads the
-- leftover space with a grey background. Float both its windows (device +
-- control toolbar share class "Emulator") and center only the device window;
-- the emulator docks the toolbar to it. No size rule: let it keep phone size.
hl.window_rule({ name = "emulator-float", match = { class = "Emulator" }, float = true })
hl.window_rule({
  name  = "emulator-center",
  match = { class = "Emulator", title = "Android Emulator" },
  center = true,
})

-- Steam Friends List: narrow floating panel above the bottom-right tray
-- instead of taking half a monitor on the scrolling tape.
hl.window_rule({
  name  = "steam-friends-float",
  match = { class = "^steam$", initial_title = "^Friends List$" },
  float = true,
  size  = { 360, 760 },
  move  = "(monitor_w-window_w-10) (monitor_h-window_h-48)",
})

hl.window_rule({ name = "zoom-workspace", match = { class = "zoom" }, workspace = "2" })
hl.window_rule({
  name  = "zoom-no-steal-focus",
  match = { class = "zoom", title = "zoom" },
  suppress_event = "activate",
})
hl.window_rule({ name = "slack-workspace", match = { class = "^[Ss]lack$" }, workspace = "2" })
hl.window_rule({ name = "discord-workspace", match = { class = "discord" }, workspace = "3" })
hl.window_rule({ name = "t3code-workspace", match = { class = "com.t3tools.T3Code" }, workspace = "4" })
hl.window_rule({ name = "waybill-workspace", match = { class = "io.github.nathanielinman.Waybill" }, workspace = "6" })

-- Detour 33 (Godot): agents run the game with a real window for perf runs and
-- screenshots. Keep it on workspace 9, silently, so it never lands on the
-- workspace in use or takes focus. Matched by class: Godot sets it to the
-- project name at map time, while the title starts as "Godot" and is renamed
-- to "Detour 33 (DEBUG)" only after mapping, too late for a rule.
hl.window_rule({
  name  = "detour33-workspace",
  match = { class = "^Detour 33$" },
  workspace = "9 silent",
  no_initial_focus = true,
})

-- Blur belongs to the bar, its drawers, Walker, swaync and SwayOSD (all styled as
-- the bar's pills) only (see decoration.blur in options.lua): no window blurs,
-- so Slack's GTK menus keep no halo.
hl.window_rule({ name = "no-window-blur", match = { class = ".*" }, no_blur = true })
hl.layer_rule({
  name         = "bar-blur",
  match        = { namespace = "^(waybar|roundhouse|switchyard|broker-board|tannoy|timetable|layover|waybill|tablet|logbook|daypress|tender|walker|swaync-notification-window|swaync-control-center|swayosd)$" },
  blur         = true,
  ignore_alpha = 0.3,
})
