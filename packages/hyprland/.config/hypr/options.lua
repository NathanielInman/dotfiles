local nord = require("nord")

hl.config({
  -- Scrolling layout: built into Hyprland core since 0.55 (the old
  -- hyprscrolling plugin was dropped; its plugin{} block used the now-ignored
  -- plugin:hyprscrolling namespace).
  scrolling = {
    column_width = 0.5,   -- new columns take half the monitor
    follow_focus = false, -- focus (incl. focus-follows-mouse) never auto-scrolls the viewport
    -- explicit_column_widths defaults to "0.333, 0.5, 0.667, 1.0" (used by colresize +conf/-conf)
  },

  -- The GPU draws the pointer on its own plane (the default), so moving the
  -- mouse doesn't redraw the screen. Older NVIDIA drivers lost the pointer
  -- this way and needed this true; 620.85 is fine (2026-12-17).
  cursor = {
    no_hardware_cursors = false,
  },

  input = {
    numlock_by_default = true,
    repeat_rate = 50,
    repeat_delay = 300,
    follow_mouse = 1,
  },

  general = {
    layout = "scrolling",
    gaps_in = 4,
    gaps_out = 4,
    border_size = 3,
    col = {
      active_border = nord.nord9,
      inactive_border = nord.nord3,
    },
  },

  misc = {
    focus_on_activate = false,
    mouse_move_enables_dpms = true,
    key_press_enables_dpms = true,
    -- If layover-lock crashes the session stays locked; this lets a new one take over
    allow_session_lock_restore = true,
  },

  ecosystem = {
    no_donation_nag = true,
  },

  decoration = {
    rounding = 6,

    -- Blur (on by default in Hyprland) samples the transparent margins of
    -- GTK menu surfaces, producing a smeared "halo" around Slack's dropdowns
    -- (Slack runs --gtk-version=3, so its menus are native GTK). So blur is
    -- on only for layer surfaces: rules.lua turns it off for every window
    -- and on for the bar and its drawers. Popups stay unblurred.
    blur = {
      enabled = true,
      size = 6,
      passes = 2,
      popups = false,
    },
  },

  group = {
    col = {
      border_active = nord.nord9,
      border_inactive = nord.nord3,
    },

    groupbar = {
      enabled = true,
      height = 18,
      font_size = 12,
      font_family = "PragmataPro Liga",
      render_titles = true,
      col = {
        active = nord.nord9,
        inactive = nord.nord3,
      },
      text_color = nord.nord4,
    },
  },

  animations = {
    enabled = true,
  },
})

hl.curve("ease", { type = "bezier", points = { { 0.25, 0.1 }, { 0.25, 1.0 } } })
hl.animation({ leaf = "windows",    enabled = true, speed = 4, bezier = "ease" })
hl.animation({ leaf = "fade",       enabled = true, speed = 4, bezier = "ease" })
hl.animation({ leaf = "workspaces", enabled = true, speed = 4, bezier = "ease" })
