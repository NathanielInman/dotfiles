local mod = "SUPER"

-- Every bind has a description, which Switchyard's Shelf (Super+/) lists
-- and filters on. Under the Lua config `hyprctl binds` can't show what a
-- bind runs, only "HL.Dispatcher(exec_cmd) 33", so the description is the
-- only readable name a bind gets. Words after the "·" are search tags:
-- what you'd type to find the bind when you've forgotten its keys.

-- Applications
hl.bind(mod .. " + Return", hl.dsp.exec_cmd("kitty"), { description = "Terminal · kitty shell console" })
hl.bind(mod .. " + T", hl.dsp.exec_cmd("env NVIM_QUICK=1 kitty --class float-term"), { description = "Floating terminal · kitty shell console popup" })
hl.bind(mod .. " + SHIFT + Return", hl.dsp.exec_cmd("nvim-quick"), { description = "Quick floating editor · nvim neovide scratch edit" })
hl.bind(mod .. " + D", hl.dsp.exec_cmd("concourse"), { description = "App launcher · concourse run open start apps tasks repos" })
-- Switchyard board, centered on the focused monitor (the bar signal opens it above itself)
hl.bind(mod .. " + Y", hl.dsp.exec_cmd("yard toggle --center"), { description = "Switchyard board · tasks builds deploys" })
hl.bind(mod .. " + P", hl.dsp.exec_cmd("lineside region"), { description = "Screenshot a region, two clicks · capture snip print screen lineside" })
hl.bind(mod .. " + CTRL + P", hl.dsp.exec_cmd("lineside monitor --focused"), { description = "Screenshot this monitor · capture print fullscreen lineside" })
hl.bind(mod .. " + SHIFT + P", hl.dsp.exec_cmd("lineside retake"), { description = "Screenshot the last region again, paired with the old one · retake before after lineside" })
hl.bind(mod .. " + ALT + T", hl.dsp.exec_cmd("lineside text --notify"), { description = "Copy the text in a region · ocr read words lineside" })
hl.bind(mod .. " + E", hl.dsp.exec_cmd("thunar"), { description = "File manager · thunar folders explorer browse" })
hl.bind(mod .. " + V", hl.dsp.exec_cmd("concourse files"), { description = "Find files · concourse search open" })
hl.bind(mod .. " + C", hl.dsp.exec_cmd("concourse calc"), { description = "Calculator · concourse math sum" })
-- Clipboard history: Concourse's daemon records it (concourse.service), the box shows it
hl.bind(mod .. " + ALT + V", hl.dsp.exec_cmd("concourse clip"), { description = "Clipboard history · paste copy yank clip" })
hl.bind(mod .. " + N", hl.dsp.exec_cmd("telegraph toggle"), { description = "Notifications drawer · notification history alerts telegraph" })
hl.bind(mod .. " + ALT + B", hl.dsp.exec_cmd("coupler toggle"), { description = "Devices drawer · bluetooth battery headset mouse coupler" })
hl.bind(mod .. " + ALT + K", hl.dsp.exec_cmd("coupler light toggle"), { description = "Key lights on or off · elgato camera lighting coupler" })
hl.bind(mod .. " + Escape", hl.dsp.exec_cmd("hyprlock --immediate-render"), { description = "Lock screen · hyprlock away" })
-- Key bind cheat sheet: Switchyard's shelf lists every bind (shelf.binds)
hl.bind(mod .. " + Slash", hl.dsp.exec_cmd("yard toggle --center"), { description = "Key bind cheat sheet · hotkeys shortcuts keys help" })
-- Each Tab while Alt is held steps to the next window; letting go of Alt switches
hl.bind("ALT + Tab", hl.dsp.exec_cmd("concourse toggle windows --alt-tab"), { description = "Switch windows · window list alt-tab" })
hl.bind("code:191", hl.dsp.exec_cmd("voxtype record start"), { description = "Dictation, hold to talk · voice speech voxtype transcribe" })
hl.bind("code:191", hl.dsp.exec_cmd("voxtype record stop"), { release = true, description = "Dictation, release to type · voice speech voxtype transcribe" })
hl.bind("code:192", hl.dsp.exec_cmd("logbook toggle meeting"), { description = "Record a meeting, transcribed when it stops · audio transcribe notes logbook" })
hl.bind("SHIFT + code:192", hl.dsp.exec_cmd("logbook mark"), { description = "Mark this moment in the meeting · heading transcript logbook" })

-- Window management
hl.bind(mod .. " + Q", hl.dsp.window.close(), { description = "Close window · quit" })              -- graceful close (everyday)
hl.bind(mod .. " + SHIFT + Q", hl.dsp.window.kill(), { description = "Force kill window · quit hung frozen" }) -- force kill (e.g. neovide with unsaved buffers)
hl.bind(mod .. " + F", hl.dsp.window.fullscreen({ mode = "fullscreen", action = "toggle" }), { description = "Fullscreen · maximize" })
hl.bind(mod .. " + SHIFT + Space", hl.dsp.window.float({ action = "toggle" }), { description = "Float or tile window · floating" })

-- Focus movement
hl.bind(mod .. " + H", hl.dsp.layout("focus l"), { description = "Focus column left · navigate" })
hl.bind(mod .. " + J", hl.dsp.focus({ direction = "d" }), { description = "Focus window below · navigate" })
hl.bind(mod .. " + K", hl.dsp.focus({ direction = "u" }), { description = "Focus window above · navigate" })
hl.bind(mod .. " + L", hl.dsp.layout("focus r"), { description = "Focus column right · navigate" })

-- Window movement
hl.bind(mod .. " + SHIFT + H", hl.dsp.window.move({ direction = "l" }), { description = "Move window left · swap" })
hl.bind(mod .. " + SHIFT + J", hl.dsp.window.move({ direction = "d" }), { description = "Move window down · swap" })
hl.bind(mod .. " + SHIFT + K", hl.dsp.window.move({ direction = "u" }), { description = "Move window up · swap" })
hl.bind(mod .. " + SHIFT + L", hl.dsp.window.move({ direction = "r" }), { description = "Move window right · swap" })

-- Switch workspaces / move window to workspace with mod / mod+SHIFT + [0-9]
for i = 1, 10 do
  local key = i % 10 -- 10 maps to key 0
  hl.bind(mod .. " + " .. key, hl.dsp.focus({ workspace = i }), { description = "Go to workspace " .. i .. " · switch desktop" })
  hl.bind(mod .. " + SHIFT + " .. key, hl.dsp.window.move({ workspace = i, follow = true }), { description = "Move window to workspace " .. i .. " · send desktop" })
end

-- Move workspace to monitor
hl.bind(mod .. " + ALT + bracketright", hl.dsp.workspace.move({ monitor = "+1" }), { description = "Move workspace to next monitor · screen display" })
hl.bind(mod .. " + ALT + bracketleft", hl.dsp.workspace.move({ monitor = "-1" }), { description = "Move workspace to previous monitor · screen display" })

-- Scrolling layout column management
hl.bind(mod .. " + CTRL + L", hl.dsp.layout("move +col"), { description = "Shift column right · reorder tape" })   -- shift column right in the tape
hl.bind(mod .. " + CTRL + H", hl.dsp.layout("move -col"), { description = "Shift column left · reorder tape" })    -- shift column left in the tape
hl.bind(mod .. " + ALT + L", hl.dsp.layout("colresize +conf"), { description = "Widen column · resize grow bigger" })     -- cycle column wider through preset widths
hl.bind(mod .. " + ALT + H", hl.dsp.layout("colresize -conf"), { description = "Narrow column · resize shrink smaller" }) -- cycle column narrower through preset widths
hl.bind(mod .. " + CTRL + F", hl.dsp.layout("fit active"), { description = "Fit column to screen · resize" })
hl.bind(mod .. " + ALT + F", hl.dsp.layout("fit all"), { description = "Fit all columns to screen · resize overview" })
hl.bind(mod .. " + Equal", hl.dsp.layout("colresize +conf"), { description = "Widen column · resize grow bigger" })

-- Bar toggle
hl.bind(mod .. " + B", hl.dsp.exec_cmd("gantry toggle"), { description = "Show or hide the bar · gantry panel" })

-- Media keys. Points (~/Sites/points) shows the volume pop-up.
hl.bind("XF86AudioRaiseVolume", hl.dsp.exec_cmd("points vol +5"), { repeating = true, description = "Volume up · sound audio louder" })
hl.bind("XF86AudioLowerVolume", hl.dsp.exec_cmd("points vol -5"), { repeating = true, description = "Volume down · sound audio quieter" })
hl.bind("XF86AudioMute", hl.dsp.exec_cmd("points mute"), { description = "Mute · sound audio volume" })
hl.bind(mod .. " + M", hl.dsp.exec_cmd("points mute-workspace"), { description = "Mute this workspace's apps, again to unmute · sound audio silence background agents" })
hl.bind("XF86AudioMicMute", hl.dsp.exec_cmd("points mute --input"), { description = "Mute microphone · mic input" })
hl.bind("XF86AudioPlay", hl.dsp.exec_cmd("tannoy play-pause"), { description = "Play or pause · music media tannoy" })
hl.bind("XF86AudioNext", hl.dsp.exec_cmd("tannoy next"), { description = "Next track · music media skip" })
hl.bind("XF86AudioPrev", hl.dsp.exec_cmd("tannoy previous"), { description = "Previous track · music media" })

-- Utilities
hl.bind(mod .. " + R", hl.dsp.exec_cmd("logbook toggle screen"), { description = "Record screen · video capture screencast logbook" })
hl.bind(mod .. " + I", hl.dsp.exec_cmd("lineside colour --notify"), { description = "Pick a color, copied as hex · eyedropper colour lineside" })
hl.bind(mod .. " + O", hl.dsp.exec_cmd("concourse symbols"), { description = "Symbols and emoji · unicode glyph" })

-- Mouse bindings
hl.bind(mod .. " + mouse:272", hl.dsp.window.drag(), { mouse = true, description = "Drag window · move mouse" })
hl.bind(mod .. " + mouse:273", hl.dsp.window.resize(), { mouse = true, description = "Resize window · mouse" })
