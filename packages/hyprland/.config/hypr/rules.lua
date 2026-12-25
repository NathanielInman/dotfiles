-- Window rules

-- Simple floating dialogs
for _, class in ipairs({
  "gnome-calendar",
  "pavucontrol",
  "blueman-manager",
  "yad",
  "hyprland-share-picker",
}) do
  hl.window_rule({ name = "float-" .. class, match = { class = class }, float = true })
end

-- Chrome's "<site> is sharing your screen." bar is its own small floating
-- window with no class. Park it on a special workspace nobody opens; stop
-- sharing from the site instead. Its title names a window or tab when
-- sharing one of those.
hl.window_rule({
  name  = "chrome-share-bar",
  match = { class = "^$", title = "^.+ is sharing (your screen|a window|this tab|a tab)\\.$" },
  workspace = "special:chrome-share-bar silent",
})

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

hl.window_rule({
  name   = "float-nvim",
  match  = { class = "^float-nvim$" },
  float  = true,
  size   = { "(monitor_w*0.6)", "(monitor_h*0.72)" },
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

-- Detect Extract Terminate (Godot): agents record clips and screenshots of it
-- with a real window. Every window of it opens on workspace 10, silently, so
-- none lands on the workspace in use or takes focus; Nate asked for always.
-- Matched by class for the same reason as Detour 33's.
hl.window_rule({
  name  = "dxt-workspace",
  match = { class = "^Detect Extract Terminate$" },
  workspace = "10 silent",
  no_initial_focus = true,
})

-- The Merciful Thing (Godot): every shot: run opens fullscreen with focus, drops
-- to a tile and closes, once per picture. All of its windows open on workspace
-- 10, silently; a run with no capture argument is someone playing, so that one
-- is brought to the workspace in use. It has to work this way round: a rule
-- can't see the command line, and one switched on from window.open_early or
-- window.update_rules is too late to place the window.
hl.window_rule({
  name  = "merciful-workspace",
  match = { class = "^The Merciful Thing$" },
  workspace = "10 silent",
  no_initial_focus = true,
})
hl.on("window.open", function(w)
  if not w or w.class ~= "The Merciful Thing" then return end
  local f = io.open("/proc/" .. w.pid .. "/cmdline", "rb")
  if not f then return end
  local cmd = f:read("a") -- NUL before each argument
  f:close()
  local win = "address:" .. w.address
  local function has(arg) return cmd:find("\0" .. arg, 1, true) end
  if not (has("shot:") or has("profile:") or has("--write-movie")) then
    local here = hl.get_active_workspace()
    if not here then return end
    hl.dispatch(hl.dsp.window.move({ workspace = tostring(here.id), follow = true, window = win }))
    hl.dispatch(hl.dsp.focus({ window = win }))
  end
  -- The rule drops the game's own fullscreen request; a profile needs it too, to
  -- measure the whole screen rather than a tile.
  if not has("shot:") then
    hl.dispatch(hl.dsp.window.fullscreen({ mode = "fullscreen", action = "set", window = win }))
  end
end)

-- Blur belongs to the bar, its drawers, Concourse, Telegraph's popups and Points' volume pop-up (all styled as
-- the bar's pills) only (see decoration.blur in options.lua): no window blurs,
-- so Slack's GTK menus keep no halo.
hl.window_rule({ name = "no-window-blur", match = { class = ".*" }, no_blur = true })
hl.layer_rule({
  name         = "bar-blur",
  match        = { namespace = "^(gantry|waybar|roundhouse|switchyard|broker-board|tannoy|timetable|layover|waybill|tablet|logbook|daypress|tender|telegraph|telegraph-popups|lineside|coupler|concourse|points|points-osd)$" },
  blur         = true,
  ignore_alpha = 0.3,
})
-- Lineside's picker covers each monitor with the frozen frame: it must be
-- there at once, not fade in over the live screen.
hl.layer_rule({ name = "lineside-picker", match = { namespace = "^lineside-picker$" }, no_anim = true })
