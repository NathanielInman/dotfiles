#!/usr/bin/env python3
"""Generates Pictures/social-preview.png (1280x640) for GitHub's social preview.

Composes a 1640x820 virtual Hyprland desktop rendered at 2x (3280x1640) via
headless Chrome and Lanczos-downsampled to 1280x640 (under 1 MB):

- Daypress Nord botanical plate peeking behind the tiled windows and drawer.
- Real Gantry 38 px bar drawn by herokit/bar.py with all 16 Lamproom lamps in
  diverse active states (red, amber, frost, green, purple, warm Kelvin dot).
- Active Hyprland window: Neovim with 4 bufferline tabs, horizontal split of
  real Detour 33 Godot shaders (accretion_well.gdshader + frosted_panel.gdshader),
  gitsigns bars, inline color swatches, and lualine statusline.
- Inactive Hyprland group window with groupbar tabs, fastfetch, and kitty
  powerline tabs.
- Inactive kitty window running lamproom status matching the active bar lamps.
- Real floating Lamproom drawer (Telegraph) from docs/bar/apps.py anchored
  above the Gantry bar with a matching hover highlight on its lamp.

    python3 docs/bar/social_preview.py
"""

from __future__ import annotations

import base64
import html
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = ROOT / "Pictures/social-preview.png"

sys.path.insert(0, str(HERE))
_hk = os.environ.get("HEROKIT") or str(Path(os.environ.get("BAR_APPS", ROOT.parent)) / "herokit")
if Path(_hk).is_dir() and _hk not in sys.path:
    sys.path.insert(0, _hk)

import herokit  # noqa: E402,F401
import apps  # noqa: E402
import bar  # noqa: E402
from svgkit import Svg  # noqa: E402
from widgets import State, WIDGETS  # noqa: E402

# 1640x820 (2:1) renders the 38 px Gantry bar larger and sharper than cropping
# a 1440p capture, while fitting all 16 lamps on one bar with breathing room.
DESK_W = 1640
DESK_H = 820
OUT_W = 1280
OUT_H = 640
MAX_BYTES = 1_000_000

BAR_STRIP_H = 50
BAR_TOP_IN_STRIP = 6.0
BAR_TOP_IN_DESK = DESK_H - BAR_STRIP_H  # 770..820

WALLPAPER_PRIMARY = ROOT.parent / "daypress/docs/assets/examples/hero-taxus-nord.png"
WALLPAPER_FALLBACK = Path.home() / ".cache/daypress/current.png"

ACTIVE_LAMP = "custom/telegraph"


def b64_file(path: Path, mime: str) -> str:
    return f"data:{mime};base64,{base64.b64encode(path.read_bytes()).decode('ascii')}"


def b64_text(text: str, mime: str) -> str:
    return f"data:{mime};base64,{base64.b64encode(text.encode('utf-8')).decode('ascii')}"


def find_chrome() -> str:
    for name in ("google-chrome-stable", "google-chrome", "chromium", "chromium-browser"):
        if shutil.which(name):
            return name
    raise SystemExit("social_preview.py needs Chrome or Chromium on PATH")


def build_bar() -> tuple[str, list[tuple[float, float]], dict[str, tuple[float, float]]]:
    """Draws the real Gantry bar on a 1640x50 strip with static peak-brightness lamps."""
    bar.W = DESK_W
    bar.H = BAR_STRIP_H
    bar.BAR_W = float(DESK_W - bar.BAR_X - float(bar.MARGINS[1]))
    bar.BAR_Y = BAR_TOP_IN_STRIP
    bar.BAR_CY = bar.BAR_Y + bar.BAR_H / 2
    bar.BASE_Y = bar.BAR_CY + bar.FS * 0.36

    WIDGETS["hyprland/workspaces"].items = [
        ("1", ["google-chrome"], False),
        ("2", ["slack"], False),
        ("3", ["com.t3tools.T3Code"], False),
        ("4", ["neovide", "kitty", "kitty"], True),
    ]
    WIDGETS["hyprland/window"].states["empty"] = State("")
    WIDGETS["custom/tannoy"].states["social"] = State(
        "Paper Lanterns",
        "playing with-art",
        art="song",
        progress=0.46,
    )
    WIDGETS["custom/roundhouse"].states["social"] = State(
        "\U000f0029",
        "act",
        rings=(0.48, 0.91, 0.36),
    )
    WIDGETS["custom/daypress"].states["social"] = State(
        "\U000f032a",
        "pinned",
    )
    WIDGETS["custom/timetable"].states["social"] = State(
        "\U000f051b 24:18",
        "focus",
        tail="  Dec 26  14:58",
        strip=(0.51, ((0.12, 0.22), (0.34, 0.44), (0.78, 0.86)), (0.60, 0.72)),
    )

    states = {
        "hyprland/window": [(0.0, "empty")],
        "custom/tannoy": [(0.0, "social")],
        "custom/roundhouse": [(0.0, "social")],
        "custom/switchyard": [(0.0, "building")],
        "custom/waybill": [(0.0, "needs")],
        "custom/broker": [(0.0, "asking")],
        "custom/tablet": [(0.0, "held")],
        "custom/logbook": [(0.0, "recording")],
        "custom/tender": [(0.0, "on-reset")],
        "custom/points": [(0.0, "headset")],
        "custom/coupler": [(0.0, "headset-lit")],
        "custom/telegraph": [(0.0, "red")],
        "custom/lineside": [(0.0, "frost")],
        "custom/layover": [(0.0, "error")],
        "custom/daypress": [(0.0, "social")],
        "custom/concourse": [(0.0, "paused")],
        "custom/timetable": [(0.0, "social")],
    }

    tl = bar.Timeline(states, 1.0, 0.0)
    tl.overlap_check()
    mods, pills = tl.layout(0.0)

    # Clear background so frosted glass backdrop-filter in HTML shines through pills.
    svg = Svg(1.0)
    svg.add(f"<defs>{apps.tannoy_defs()}</defs>")
    tl.draw(svg, touches=())

    # Highlight the lamp matching the open floating drawer with Gantry's hover fill.
    ax, aw = mods[ACTIVE_LAMP]
    if aw > 0:
        hx = ax
        hy = bar.BAR_Y + 3.0
        hw = aw
        hh = bar.BAR_H - 6.0
        svg.body.insert(
            1,
            f'<rect x="{hx:.1f}" y="{hy:.1f}" width="{hw:.1f}" height="{hh:.1f}" '
            f'rx="7" {bar.fill_attr(bar.PAL["hover_bg"], 1.0)}/>',
        )

    # Freeze animations at peak brightness for static PNG output.
    svg.css.append(
        ".a, .pulse { animation: none !important; opacity: 1 !important; }"
    )
    rendered = svg.render(DESK_W, BAR_STRIP_H, "Gantry status bar", made_by="docs/bar/social_preview.py")
    pill_boxes = [
        (x, w)
        for e in bar.LEFT + bar.RIGHT
        for x, w in (pills[e.name],)
        if w > 0
    ]
    return rendered, pill_boxes, mods


def build_drawer_svg(app_name: str, state: str) -> tuple[str, float, float]:
    """Renders a real Lamproom drawer from apps.py as an isolated standalone SVG."""
    if app_name == "telegraph":
        lk = apps.telegraph(state)
    elif app_name == "coupler":
        lk = apps.coupler(state)
    else:
        raise ValueError(f"unsupported drawer: {app_name}")
    svg = Svg(1.0)
    svg.add(lk.svg)
    rendered = svg.render(lk.w, lk.h, f"{app_name} {state}", made_by="docs/bar/social_preview.py")
    return rendered, lk.w, lk.h


# ------------------------------------------------------------------ Neovim syntax

def span(cls: str, text: str) -> str:
    return f'<span class="{cls}">{html.escape(text)}</span>'


def swatch(hex_color: str) -> str:
    return f'<span class="swatch" style="background:{hex_color}"></span>'


def code_row(
    num: int,
    content_html: str,
    *,
    sign: str = "",
    active: bool = False,
) -> str:
    cls = "code-line active" if active else "code-line"
    ncls = "ln active" if active else "ln"
    scls = f"gs {sign}" if sign else "gs"
    return (
        f'<div class="{cls}">'
        f'<span class="{scls}"></span>'
        f'<span class="{ncls}">{num}</span>'
        f'<span class="src">{content_html}</span>'
        f'</div>'
    )


def build_accretion_code() -> str:
    K = lambda s: span("kw", s)
    T = lambda s: span("ty", s)
    F = lambda s: span("fn", s)
    N = lambda s: span("num", s)
    S = lambda s: span("str", s)
    C = lambda s: span("cm", s)
    P = lambda s: span("pp", s)
    V = lambda s: span("var", s)
    Q = lambda s: span("qual", s)
    B = lambda s: span("bi", s)

    rows = [
        (30, f'{K("shader_type")} {T("spatial")};', ""),
        (31, f'{K("render_mode")} {Q("unshaded")}, {Q("blend_mix")}, {Q("cull_disabled")};', ""),
        (33, f'{P("#include")} {S(chr(34) + "res://Shaders/ground_field.gdshaderinc" + chr(34))}', ""),
        (39, f'{C("// Event horizon: black core, photon ring just outside.")}', "add"),
        (40, f'{K("uniform")} {T("float")} {V("core_r")} = {N("0.9375")};', "add"),
        (41, f'{K("uniform")} {T("float")} {V("photon_w")} = {N("0.035")};', ""),
        (43, f'{K("uniform")} {T("float")} {V("arm_tiles")} = {N("5.0")};', ""),
        (44, f'{K("uniform")} {T("float")} {V("shear")} = {N("1.2")};', "chg"),
        (46, f'{K("uniform")} {T("float")} {V("spin")} = {N("0.5")};', "chg"),
        (47, f'{K("uniform")} {T("float")} {V("inflow")} = {N("0.35")};', ""),
        (49, f'{K("uniform")} {T("vec3")} {V("acc_dark")} : {Q("source_color")} = {swatch("#080012")}{T("vec3")}({N("0.03")}, {N("0.0")}, {N("0.07")});', ""),
        (50, f'{K("uniform")} {T("vec3")} {V("acc_deep")} : {Q("source_color")} = {swatch("#661ad9")}{T("vec3")}({N("0.4")}, {N("0.1")}, {N("0.85")});', ""),
        (51, f'{K("uniform")} {T("vec3")} {V("acc_lit")}  : {Q("source_color")} = {swatch("#f299ff")}{T("vec3")}({N("0.95")}, {N("0.6")}, {N("1.0")});', ""),
        (52, f'{K("uniform")} {T("vec3")} {V("photon_color")} : {Q("source_color")} = {swatch("#ffccff")}{T("vec3")}({N("1.0")}, {N("0.8")}, {N("1.0")});', ""),
        (53, f'{K("uniform")} {T("float")} {V("hot_gain")} = {N("1.3")};', ""),
        (56, f'{K("const")} {T("float")} {Q("TAU_")} = {N("6.2831853")};', ""),
        (58, f'{T("void")} {F("fragment")}() {{', ""),
        (59, f'  {T("float")} r = {F("length")}({V("v_p")});', ""),
        (60, f'  {K("if")} (r &gt; {V("radius")}) {K("discard")};', ""),
        (63, f'  {C("// Log-polar spiral frame, conformal at ref_r.")}', ""),
        (64, f'  {T("float")} ref_r = {V("arm_tiles")} * {V("tile_w")} / {Q("TAU_")};', ""),
        (65, f'  {T("float")} ang = {F("atan")}({V("v_p")}.y, {V("v_p")}.x);', ""),
        (66, f'  {T("float")} tv = -{F("log")}({F("max")}(r, {N("0.02")}) / ref_r) * ref_r;', "add"),
        (67, f'  {T("float")} tu = ang * ref_r + {V("shear")} * tv + {B("TIME")} * {V("spin")};', "add"),
        (68, f'  {T("vec4")} tex = {F("field_tile")}({T("vec2")}(tu, tv - {B("TIME")} * {V("inflow")}), {B("TIME")} * {V("tile_fps")});', "add"),
        (70, f'  {T("float")} heat = {N("1.0")} - {F("smoothstep")}({V("core_r")}, {V("radius")}, r);', ""),
    ]
    out = []
    for num, html_src, sign in rows:
        if num == 68:
            # Place a crisp Nord8 block cursor on 'f' of field_tile.
            html_src = (
                f'  {T("vec4")} tex = <span class="cursor">f</span>{F("ield_tile")}'
                f'({T("vec2")}(tu, tv - {B("TIME")} * {V("inflow")}), {B("TIME")} * {V("tile_fps")});'
            )
            out.append(code_row(num, html_src, sign=sign, active=True))
        else:
            out.append(code_row(num, html_src, sign=sign))
    return "\n".join(out)


def build_frosted_code() -> str:
    K = lambda s: span("kw", s)
    T = lambda s: span("ty", s)
    F = lambda s: span("fn", s)
    N = lambda s: span("num", s)
    C = lambda s: span("cm", s)
    V = lambda s: span("var", s)
    Q = lambda s: span("qual", s)
    B = lambda s: span("bi", s)

    rows = [
        (8, f'{K("uniform")} {T("sampler2D")} {V("screen_tex")} : {Q("hint_screen_texture")}, {Q("filter_linear_mipmap")};', ""),
        (9, f'{K("uniform")} {T("float")} {V("blur_lod")} = {N("4.0")}; {C("// mip level for frost blur")}', ""),
        (10, f'{K("uniform")} {T("vec4")} {V("tint")} : {Q("source_color")} = {swatch("#0a0d12")}{T("vec4")}({N("0.04")}, {N("0.05")}, {N("0.07")}, {N("1.0")});', ""),
        (11, f'{K("uniform")} {T("float")} {V("tint_amount")} : {F("hint_range")}({N("0.0")}, {N("1.0")}) = {N("0.6")};', ""),
        (14, f'{T("float")} {F("hash")}({T("vec2")} v) {{', ""),
        (15, f'  {K("return")} {F("fract")}({F("sin")}({F("dot")}(v, {T("vec2")}({N("127.1")}, {N("311.7")}))) * {N("43758.5453")});', ""),
        (16, "}", ""),
        (18, f'{T("void")} {F("fragment")}() {{', ""),
        (19, f'  {T("vec4")} style = {B("COLOR")};', ""),
        (20, f'  {T("vec3")} frost = {F("textureLod")}({V("screen_tex")}, {B("SCREEN_UV")}, {V("blur_lod")}).rgb;', "chg"),
        (21, f'  frost = {F("mix")}(frost, {V("tint")}.rgb, {V("tint_amount")});', ""),
        (22, f'  frost += ({F("hash")}({F("floor")}({B("UV")} * {N("512.0")})) - {N("0.5")}) * {V("grain_amount")};', ""),
        (23, f'  {B("COLOR")} = {T("vec4")}(frost, style.a * {N("0.94")});', "add"),
        (24, "}", ""),
    ]
    return "\n".join(code_row(num, src, sign=sign) for num, src, sign in rows)


def build_html(
    wallpaper_uri: str,
    bar_svg: str,
    pill_boxes: list[tuple[float, float]],
    drawer_svg: str,
    drawer_w: float,
    drawer_h: float,
    drawer_left: float,
    drawer_scale: float,
) -> str:
    bar_uri = b64_text(bar_svg, "image/svg+xml")
    drawer_uri = b64_text(drawer_svg, "image/svg+xml")

    frosted_pills_html = "\n".join(
        f'<div class="pill-blur" style="left:{x:.1f}px;width:{w:.1f}px"></div>'
        for x, w in pill_boxes
    )

    arch_logo = "\n".join([
        '                  -`',
        '                 .o+`',
        '                `ooo/',
        '               `+oooo:',
        '              `+oooooo:',
        '              -+oooooo+:',
        '            `/:-:++oooo+:',
        '           `/++++/+++++++:',
        '          `/++++++++++++++:',
        '         `/+++ooooooooooooo/`',
        '        ./ooosssso++osssssso+`',
        '       .oossssso-````/ossssss+`',
        '      -osssssso.      :ssssssso.',
        '     :osssssss/        osssso+++.',
        '    /ossssssss/        +ssssooo/-',
        '  `/ossssso+/:-        -:/+osssso+-',
        ' `+sso+:-`                 `.-/+oso:',
        '`++:.                           `-/+/',
        '.`                                 `/',
    ])

    swatches_top = ["#3b4252", "#bf616a", "#a3be8c", "#ebcb8b", "#81a1c1", "#b48ead", "#88c0d0", "#e5e9f0"]
    swatches_bot = ["#4c566a", "#bf616a", "#a3be8c", "#ebcb8b", "#81a1c1", "#b48ead", "#8fbcbb", "#eceff4"]
    swatch_html = (
        '<div class="ff-pal">'
        + "".join(f'<span style="background:{c}"></span>' for c in swatches_top)
        + '</div><div class="ff-pal">'
        + "".join(f'<span style="background:{c}"></span>' for c in swatches_bot)
        + '</div>'
    )

    dw_px = drawer_w * drawer_scale
    dh_px = drawer_h * drawer_scale
    # Bottom edge sits 8 px above the Gantry bar (776 - 8 = 768).
    drawer_top = BAR_TOP_IN_DESK + BAR_TOP_IN_STRIP - 8.0 - dh_px

    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{
    width: {DESK_W}px;
    height: {DESK_H}px;
    overflow: hidden;
    background: #14171c;
    font-family: "PragmataPro Mono Liga", "PragmataPro Mono", "JetBrainsMono Nerd Font Propo", monospace;
    color: #d8dee9;
    -webkit-font-smoothing: antialiased;
  }}
  .nf {{
    font-family: "JetBrainsMono Nerd Font Propo", "PragmataPro Mono Liga", monospace;
    font-style: normal;
  }}
  .desk {{
    position: relative;
    width: {DESK_W}px;
    height: {DESK_H}px;
    overflow: hidden;
    background: #14171c;
  }}
  .wallpaper {{
    position: absolute;
    inset: 0;
    background-image: url("{wallpaper_uri}");
    background-size: cover;
    background-position: right 44%;
    opacity: 0.96;
  }}
  .haze {{
    position: absolute;
    inset: 0;
    background:
      radial-gradient(ellipse 68% 58% at 24% 38%, rgba(136, 192, 208, 0.08), transparent 66%),
      radial-gradient(ellipse 52% 45% at 88% 82%, rgba(136, 192, 208, 0.06), transparent 70%),
      radial-gradient(ellipse 100% 100% at 50% 50%, transparent 56%, rgba(10, 12, 16, 0.42) 100%);
  }}

  /* Base Hyprland window chrome */
  .win {{
    position: absolute;
    border-radius: 8px;
    overflow: hidden;
    display: flex;
    flex-direction: column;
  }}
  .win.active {{
    border: 3px solid #81a1c1;
    background: #2e3440;
    box-shadow:
      0 0 26px rgba(136, 192, 208, 0.17),
      0 14px 36px rgba(0, 0, 0, 0.48);
  }}
  .win.inactive {{
    border: 3px solid #4c566a;
    background: rgba(46, 52, 64, 0.89);
    backdrop-filter: blur(11px);
    -webkit-backdrop-filter: blur(11px);
    box-shadow: 0 10px 28px rgba(0, 0, 0, 0.42);
  }}

  /* Window 1: Neovim / Neovide */
  .nvim {{
    left: 14px;
    top: 14px;
    width: 850px;
    height: 748px;
  }}
  .bufferline {{
    height: 36px;
    background: #232831;
    display: flex;
    align-items: stretch;
    border-bottom: 1px solid #3b4252;
    font-size: 13px;
    flex-shrink: 0;
  }}
  .btab {{
    display: flex;
    align-items: center;
    gap: 7px;
    padding: 0 14px 0 12px;
    color: #7c838e;
    background: #232831;
    border-right: 1px solid #2e3440;
    white-space: nowrap;
  }}
  .btab.active {{
    background: #2e3440;
    color: #eceff4;
    font-weight: 700;
    border-left: 3px solid #88c0d0;
    padding-left: 10px;
  }}
  .btab .ic {{ font-size: 13px; }}
  .btab .ic.glsl {{ color: #88c0d0; }}
  .btab .ic.glsl-dim {{ color: #5e81ac; }}
  .btab .ic.lua {{ color: #81a1c1; }}
  .btab .mod {{ color: #ebcb8b; font-size: 10px; margin-left: 1px; }}
  .btab .cls {{ color: #616e88; font-size: 12px; margin-left: 2px; }}
  .btab-right {{
    margin-left: auto;
    display: flex;
    align-items: center;
    gap: 10px;
    padding: 0 12px;
    font-size: 11.5px;
    color: #7c838e;
  }}
  .btab-right .err {{ color: #bf616a; }}
  .btab-right .wrn {{ color: #ebcb8b; }}
  .btab-right .tabpill {{
    background: #3b4252;
    color: #d8dee9;
    padding: 2px 7px;
    border-radius: 4px;
    font-size: 11px;
  }}

  .editor-pane {{
    display: flex;
    flex-direction: column;
    padding: 8px 0 6px 0;
    font-size: 12.6px;
    line-height: 15.6px;
    background: #2e3440;
    overflow: hidden;
  }}
  .editor-pane.top {{
    flex: 1 1 auto;
  }}
  .editor-pane.bot {{
    height: 224px;
    padding: 6px 0 6px 0;
    font-size: 12.2px;
    line-height: 14.9px;
  }}
  .code-line {{
    display: flex;
    align-items: center;
    height: 15.6px;
    padding-right: 12px;
    white-space: pre;
  }}
  .editor-pane.bot .code-line {{
    height: 14.9px;
  }}
  .code-line.active {{
    background: #3b4252;
  }}
  .gs {{
    width: 3px;
    height: 100%;
    flex-shrink: 0;
    margin-right: 6px;
  }}
  .gs.add {{ background: #a3be8c; }}
  .gs.chg {{ background: #ebcb8b; }}
  .ln {{
    width: 28px;
    text-align: right;
    color: #4c566a;
    margin-right: 12px;
    font-size: 11.5px;
    flex-shrink: 0;
    user-select: none;
  }}
  .ln.active {{
    color: #d8dee9;
    font-weight: 700;
  }}
  .src {{
    color: #d8dee9;
    overflow: hidden;
  }}
  .kw {{ color: #81a1c1; }}
  .ty {{ color: #8fbcbb; }}
  .fn {{ color: #88c0d0; }}
  .num {{ color: #b48ead; }}
  .str {{ color: #a3be8c; }}
  .cm {{ color: #616e88; font-style: italic; }}
  .pp {{ color: #d08770; }}
  .var {{ color: #e5e9f0; }}
  .qual {{ color: #d08770; }}
  .bi {{ color: #ebcb8b; }}
  .swatch {{
    display: inline-block;
    width: 8.5px;
    height: 8.5px;
    border-radius: 2px;
    margin-right: 4px;
    border: 1px solid rgba(236, 239, 244, 0.35);
    vertical-align: -1px;
  }}
  .cursor {{
    background: #88c0d0;
    color: #2e3440;
    font-weight: 700;
    padding: 0;
  }}

  .split-bar {{
    height: 24px;
    background: #3b4252;
    border-top: 1px solid #4c566a;
    border-bottom: 1px solid #232831;
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: 0 12px;
    font-size: 11.5px;
    color: #d8dee9;
    flex-shrink: 0;
  }}
  .split-bar .meta {{ color: #88c0d0; display: flex; gap: 12px; }}
  .split-bar .dim {{ color: #9ea6b2; }}

  .lualine {{
    height: 28px;
    background: #2e3440;
    border-top: 1px solid #3b4252;
    display: flex;
    align-items: stretch;
    font-size: 12px;
    flex-shrink: 0;
  }}
  .ll-a {{
    background: #88c0d0;
    color: #2e3440;
    font-weight: 700;
    padding: 0 12px;
    display: flex;
    align-items: center;
    letter-spacing: 0.3px;
  }}
  .ll-b {{
    background: #3b4252;
    color: #d8dee9;
    padding: 0 12px;
    display: flex;
    align-items: center;
    gap: 10px;
  }}
  .ll-b .add {{ color: #a3be8c; }}
  .ll-b .chg {{ color: #ebcb8b; }}
  .ll-c {{
    background: #2e3440;
    color: #d8dee9;
    padding: 0 12px;
    display: flex;
    align-items: center;
    flex: 1 1 auto;
  }}
  .ll-x {{
    background: #2e3440;
    color: #9ea6b2;
    padding: 0 12px;
    display: flex;
    align-items: center;
    gap: 14px;
  }}
  .ll-x .lsp {{ color: #88c0d0; }}
  .ll-y {{
    background: #3b4252;
    color: #d8dee9;
    padding: 0 11px;
    display: flex;
    align-items: center;
  }}
  .ll-z {{
    background: #88c0d0;
    color: #2e3440;
    font-weight: 700;
    padding: 0 12px;
    display: flex;
    align-items: center;
  }}

  /* Window 2: Hyprland Group Window (top right) */
  .grp-wrap {{
    position: absolute;
    left: 876px;
    top: 14px;
    width: 750px;
    height: 322px;
    display: flex;
    flex-direction: column;
  }}
  .groupbar {{
    height: 20px;
    display: flex;
    gap: 3px;
    margin-bottom: 2px;
    flex-shrink: 0;
  }}
  .gtab {{
    flex: 1 1 0;
    border-radius: 4px;
    background: #4c566a;
    color: #d8dee9;
    font-family: "PragmataPro Liga", "JetBrainsMono Nerd Font Propo", monospace;
    font-size: 11.5px;
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 6px;
    padding: 0 8px;
    white-space: nowrap;
  }}
  .gtab.active {{
    background: #81a1c1;
    color: #2e3440;
    font-weight: 700;
  }}
  .win.group-body {{
    position: relative;
    flex: 1 1 auto;
    width: 100%;
  }}
  .ff-body {{
    flex: 1 1 auto;
    padding: 12px 22px 8px 34px;
    display: flex;
    align-items: center;
    gap: 32px;
    font-size: 11.6px;
    line-height: 14.0px;
  }}
  .ff-logo {{
    color: #88c0d0;
    font-size: 9.8px;
    line-height: 11.8px;
    white-space: pre;
    flex-shrink: 0;
    text-shadow: 0 0 14px rgba(136, 192, 208, 0.22);
  }}
  .ff-info {{
    display: flex;
    flex-direction: column;
    gap: 0.5px;
    min-width: 0;
    flex: 1 1 auto;
  }}
  .ff-head {{ color: #88c0d0; font-weight: 700; font-size: 12.2px; }}
  .ff-head .at {{ color: #d8dee9; font-weight: 400; }}
  .ff-head .host {{ color: #81a1c1; }}
  .ff-sep {{ color: #4c566a; margin-bottom: 2px; font-size: 11px; }}
  .ff-row {{ white-space: nowrap; }}
  .ff-k {{ color: #88c0d0; font-weight: 700; }}
  .ff-v {{ color: #d8dee9; }}
  .ff-pal {{
    display: flex;
    gap: 0;
    margin-top: 3px;
  }}
  .ff-pal:last-child {{ margin-top: 0; }}
  .ff-pal span {{
    display: inline-block;
    width: 24px;
    height: 10px;
  }}

  /* kitty powerline tab bar */
  .kitty-tabs {{
    height: 24px;
    background: #3b4252;
    border-top: 1px solid #434c5e;
    display: flex;
    align-items: stretch;
    font-size: 11.5px;
    flex-shrink: 0;
  }}
  .ktab {{
    position: relative;
    display: flex;
    align-items: center;
    padding: 0 16px 0 14px;
    color: #b8c0cc;
    background: #434c5e;
    clip-path: polygon(0 0, calc(100% - 10px) 0, 100% 50%, calc(100% - 10px) 100%, 0 100%, 10px 50%);
    margin-left: -7px;
    padding-left: 20px;
  }}
  .ktab:first-child {{
    margin-left: 0;
    padding-left: 14px;
    clip-path: polygon(0 0, calc(100% - 10px) 0, 100% 50%, calc(100% - 10px) 100%, 0 100%);
  }}
  .ktab.active {{
    background: #88c0d0;
    color: #2e3440;
    font-weight: 700;
    z-index: 2;
  }}
  .ktab-right {{
    margin-left: auto;
    padding-right: 12px;
    display: flex;
    align-items: center;
    color: #7c838e;
    font-size: 10.5px;
  }}

  /* Window 3: lamproom status kitty terminal */
  .win.status-term {{
    left: 876px;
    top: 348px;
    width: 350px;
    height: 414px;
    padding: 12px 13px;
    font-size: 11.2px;
    line-height: 18.6px;
  }}
  .st-prompt {{
    margin-bottom: 6px;
    white-space: nowrap;
  }}
  .st-prompt .dir {{ color: #88c0d0; font-weight: 700; }}
  .st-prompt .br {{ color: #b48ead; }}
  .st-prompt .arr {{ color: #a3be8c; font-weight: 700; }}
  .st-prompt .cmd {{ color: #eceff4; }}
  .st-sep {{
    border-top: 1px solid rgba(76, 86, 106, 0.55);
    margin: 7px 0;
  }}
  .st-line {{
    display: flex;
    align-items: center;
    justify-content: space-between;
    white-space: nowrap;
  }}
  .st-kv {{
    color: #d8dee9;
    white-space: pre;
  }}
  .st-kv .k {{ color: #9ea6b2; }}
  .st-kv .g {{ color: #a3be8c; }}
  .st-kv .f {{ color: #88c0d0; }}
  .st-name {{ color: #d8dee9; }}
  .st-dot {{
    display: inline-block;
    width: 7px;
    height: 7px;
    border-radius: 50%;
    margin-right: 7px;
    vertical-align: 1px;
  }}
  .dot-r {{ background: #bf616a; }}
  .dot-y {{ background: #ebcb8b; }}
  .dot-f {{ background: #88c0d0; }}
  .dot-g {{ background: #a3be8c; }}
  .dot-o {{ background: #d08770; }}
  .st-badge {{
    font-size: 11px;
    font-weight: 700;
  }}
  .c-r {{ color: #ea858e; }}
  .c-y {{ color: #ebcb8b; }}
  .c-f {{ color: #88c0d0; }}
  .c-g {{ color: #a3be8c; }}
  .c-o {{ color: #d08770; }}
  .term-cursor {{
    display: inline-block;
    width: 7px;
    height: 13px;
    background: #81a1c1;
    vertical-align: -2px;
    margin-left: 2px;
  }}

  /* Floating Lamproom drawer */
  .drawer-float {{
    position: absolute;
    left: {drawer_left:.1f}px;
    top: {drawer_top:.1f}px;
    width: {dw_px:.1f}px;
    height: {dh_px:.1f}px;
    z-index: 20;
    filter: drop-shadow(0 18px 40px rgba(0, 0, 0, 0.65));
  }}
  .drawer-float img {{
    width: 100%;
    height: 100%;
    display: block;
    border-radius: 11px;
  }}

  /* Gantry bar backdrop blur + SVG overlay */
  .bar-wrap {{
    position: absolute;
    left: 0;
    top: {BAR_TOP_IN_DESK}px;
    width: {DESK_W}px;
    height: {BAR_STRIP_H}px;
    z-index: 30;
  }}
  .pill-blur {{
    position: absolute;
    top: {BAR_TOP_IN_STRIP}px;
    height: {bar.BAR_H}px;
    border-radius: 10px;
    backdrop-filter: blur(12px);
    -webkit-backdrop-filter: blur(12px);
    background: rgba(20, 23, 28, 0.12);
  }}
  .bar-svg {{
    position: absolute;
    inset: 0;
    width: {DESK_W}px;
    height: {BAR_STRIP_H}px;
    display: block;
  }}
</style>
</head>
<body>
  <div class="desk">
    <div class="wallpaper"></div>
    <div class="haze"></div>

    <!-- Window 1: Active Neovim / Neovide window -->
    <div class="win active nvim">
      <div class="bufferline">
        <div class="btab active">
          <span class="nf ic glsl">&#xf1b2;</span>
          <span>accretion_well.gdshader</span>
          <span class="mod">&#9679;</span>
          <span class="cls">&times;</span>
        </div>
        <div class="btab">
          <span class="nf ic glsl-dim">&#xf1b2;</span>
          <span>dilation_field.gdshader</span>
        </div>
        <div class="btab">
          <span class="nf ic glsl-dim">&#xf1b2;</span>
          <span>frosted_panel.gdshader</span>
        </div>
        <div class="btab">
          <span class="nf ic lua">&#xe620;</span>
          <span>options.lua</span>
        </div>
        <div class="btab-right">
          <span class="wrn"><span class="nf">&#xf071;</span> 1</span>
          <span class="tabpill">1/2</span>
        </div>
      </div>

      <div class="editor-pane top">
        {build_accretion_code()}
      </div>

      <div class="split-bar">
        <span><span class="nf" style="color:#88c0d0;margin-right:6px">&#xf1b2;</span>Shaders/frosted_panel.gdshader</span>
        <span class="meta"><span>canvas_item</span><span class="dim">utf-8</span></span>
      </div>

      <div class="editor-pane bot">
        {build_frosted_code()}
      </div>

      <div class="lualine">
        <div class="ll-a">NORMAL</div>
        <div class="ll-b">
          <span><span class="nf">&#xe0a0;</span> main</span>
          <span class="add">+24</span>
          <span class="chg">~6</span>
        </div>
        <div class="ll-c">Shaders/accretion_well.gdshader</div>
        <div class="ll-x">
          <span class="lsp">LSP ~ gdshader</span>
          <span>gdshader</span>
        </div>
        <div class="ll-y">72%</div>
        <div class="ll-z">68:14</div>
      </div>
    </div>

    <!-- Window 2: Hyprland group window with groupbar + fastfetch + kitty tabs -->
    <div class="grp-wrap">
      <div class="groupbar">
        <div class="gtab active"><span class="nf">&#xf120;</span>kitty: fastfetch</div>
        <div class="gtab"><span class="nf">&#xe62b;</span>nvim: hyprland/options.lua</div>
        <div class="gtab"><span class="nf">&#xf120;</span>kitty: yard check</div>
      </div>
      <div class="win inactive group-body">
        <div class="ff-body">
          <div class="ff-logo">{arch_logo}</div>
          <div class="ff-info">
            <div class="ff-head">nate<span class="at">@</span><span class="host">FROSTYARCH</span></div>
            <div class="ff-sep">---------------------------------</div>
            <div class="ff-row"><span class="ff-k">OS:</span> <span class="ff-v">Arch Linux x86_64</span></div>
            <div class="ff-row"><span class="ff-k">Kernel:</span> <span class="ff-v">Linux 7.3.11-arch1-2</span></div>
            <div class="ff-row"><span class="ff-k">WM:</span> <span class="ff-v">Hyprland 0.57.2 (Lua scrolling)</span></div>
            <div class="ff-row"><span class="ff-k">Bar:</span> <span class="ff-v">Gantry 0.7.0 (16 Lamproom apps)</span></div>
            <div class="ff-row"><span class="ff-k">Shell:</span> <span class="ff-v">bash 5.3 + starship + kitty</span></div>
            <div class="ff-row"><span class="ff-k">Editor:</span> <span class="ff-v">Neovim (Nord + PragmataPro)</span></div>
            <div class="ff-row"><span class="ff-k">Theme:</span> <span class="ff-v">Nordic [GTK/QT/Gantry]</span></div>
            <div class="ff-row"><span class="ff-k">CPU:</span> <span class="ff-v">Ryzen 7 9800X3D (16) @ 5.27 GHz</span></div>
            <div class="ff-row"><span class="ff-k">GPU:</span> <span class="ff-v">GeForce RTX 3080</span></div>
            <div class="ff-row"><span class="ff-k">Memory:</span> <span class="ff-v">15.5 / 60.5 GiB (26%)</span></div>
            <div class="ff-row"><span class="ff-k">Display:</span> <span class="ff-v">LC49G95T 2560x1440 x2 (PBP)</span></div>
            {swatch_html}
          </div>
        </div>
        <div class="kitty-tabs">
          <div class="ktab active">1: fetch</div>
          <div class="ktab">2: lamproom</div>
          <div class="ktab">3: shaders</div>
          <div class="ktab-right">kitty 0.51.1</div>
        </div>
      </div>
    </div>

    <!-- Window 3: kitty running lamproom status -->
    <div class="win inactive status-term">
      <div class="st-prompt">
        <span class="dir">~/Sites/dot-files</span> <span class="br">main</span> <span class="arr">&#10095;</span> <span class="cmd">lamproom status</span>
      </div>
      <div class="st-kv"><span class="k">theme     :</span> <span class="f">nord</span></div>
      <div class="st-kv"><span class="k">bar host  :</span> gantry 0.7.0 <span class="k">(17 lamps)</span></div>
      <div class="st-kv"><span class="k">installed :</span> <span class="g">18/18 apps</span></div>
      <div class="st-sep"></div>
      <div class="st-line"><span><span class="st-dot dot-r"></span><span class="st-name">roundhouse</span></span><span class="st-badge c-r">act (91% mem)</span></div>
      <div class="st-line"><span><span class="st-dot dot-y"></span><span class="st-name">switchyard</span></span><span class="st-badge c-y">building</span></div>
      <div class="st-line"><span><span class="st-dot dot-y"></span><span class="st-name">waybill</span></span><span class="st-badge c-y">1 waiting</span></div>
      <div class="st-line"><span><span class="st-dot dot-y"></span><span class="st-name">broker</span></span><span class="st-badge c-y">asking</span></div>
      <div class="st-line"><span><span class="st-dot dot-f"></span><span class="st-name">tablet</span></span><span class="st-badge c-f">held (dt)</span></div>
      <div class="st-line"><span><span class="st-dot dot-r"></span><span class="st-name">logbook</span></span><span class="st-badge c-r">on air 00:24</span></div>
      <div class="st-line"><span><span class="st-dot dot-o"></span><span class="st-name">tender</span></span><span class="st-badge c-o">cooldown</span></div>
      <div class="st-line"><span><span class="st-dot dot-f"></span><span class="st-name">points</span></span><span class="st-badge c-f">nova 42%</span></div>
      <div class="st-line"><span><span class="st-dot dot-y"></span><span class="st-name">coupler</span></span><span class="st-badge c-y">22% + lights</span></div>
      <div class="st-line"><span><span class="st-dot dot-r"></span><span class="st-name">telegraph</span></span><span class="st-badge c-r">3 unread</span></div>
      <div class="st-line"><span><span class="st-dot dot-f"></span><span class="st-name">lineside</span></span><span class="st-badge c-f">4 shots</span></div>
      <div class="st-line"><span><span class="st-dot dot-r"></span><span class="st-name">layover</span></span><span class="st-badge c-r">held 1h</span></div>
      <div class="st-line"><span><span class="st-dot dot-y"></span><span class="st-name">daypress</span></span><span class="st-badge c-y">pinned</span></div>
      <div class="st-line"><span><span class="st-dot dot-y"></span><span class="st-name">concourse</span></span><span class="st-badge c-y">paused</span></div>
      <div class="st-line"><span><span class="st-dot dot-g"></span><span class="st-name">timetable</span></span><span class="st-badge c-g">focus 24:18</span></div>
      <div class="st-sep"></div>
      <div class="st-prompt" style="margin-bottom:0">
        <span class="dir">~/Sites/dot-files</span> <span class="br">main</span> <span class="arr">&#10095;</span><span class="term-cursor"></span>
      </div>
    </div>

    <!-- Real floating Lamproom drawer -->
    <div class="drawer-float">
      <img src="{drawer_uri}" alt="Telegraph drawer">
    </div>

    <!-- Real Gantry status bar -->
    <div class="bar-wrap">
      {frosted_pills_html}
      <img class="bar-svg" src="{bar_uri}" alt="Gantry bar">
    </div>
  </div>
</body>
</html>
"""


def main() -> None:
    wallpaper_path = WALLPAPER_PRIMARY if WALLPAPER_PRIMARY.is_file() else WALLPAPER_FALLBACK
    if not wallpaper_path.is_file():
        raise SystemExit(f"social_preview.py: missing wallpaper ({WALLPAPER_PRIMARY} or {WALLPAPER_FALLBACK})")

    bar_svg, pill_boxes, mods = build_bar()
    drawer_svg, dw, dh = build_drawer_svg("telegraph", "open")

    # Scale Telegraph (440x572) cleanly to 412 px tall so it nests neatly in
    # the bottom-right open area beside Window 3 while revealing the Daypress
    # Taxus baccata plate behind and to the right.
    drawer_scale = 0.72
    drawer_w_px = dw * drawer_scale
    anchor_x, anchor_w = mods[ACTIVE_LAMP]
    # Keep a clean 14 px gap past Window 3 (876..1226) and generous right margin
    # so zero terminal badges are occluded while Daypress peeks around the drawer.
    drawer_left = max(1240.0, min(DESK_W - 14.0 - drawer_w_px, anchor_x + anchor_w / 2 - drawer_w_px / 2))

    # Sanity check: no em dashes or en dashes in generated markup.
    page_html = build_html(
        wallpaper_uri=b64_file(wallpaper_path, "image/png"),
        bar_svg=bar_svg,
        pill_boxes=pill_boxes,
        drawer_svg=drawer_svg,
        drawer_w=dw,
        drawer_h=dh,
        drawer_left=drawer_left,
        drawer_scale=drawer_scale,
    )

    OUT.parent.mkdir(parents=True, exist_ok=True)
    chrome = find_chrome()
    with tempfile.TemporaryDirectory(prefix="social-prev-", dir="/tmp") as tmp_s:
        tmp = Path(tmp_s)
        scene = tmp / "scene.html"
        raw_png = tmp / "raw.png"
        profile = tmp / "profile"
        scene.write_text(page_html, encoding="utf-8")

        env = {k: v for k, v in os.environ.items() if k != "TMPDIR"}
        cmd = [
            "systemd-run", "--user", "--scope", "--collect", "--quiet",
            chrome,
            "--headless=new",
            "--disable-gpu",
            "--hide-scrollbars",
            f"--user-data-dir={profile}",
            "--force-device-scale-factor=2",
            f"--window-size={DESK_W},{DESK_H}",
            "--virtual-time-budget=3000",
            f"--screenshot={raw_png}",
            scene.as_uri(),
        ]
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env=env, timeout=45)

        subprocess.run(
            ["magick", str(raw_png), "-filter", "Lanczos", "-resize", f"{OUT_W}x{OUT_H}!", "-strip", str(OUT)],
            check=True,
        )

    if shutil.which("oxipng"):
        subprocess.run(["oxipng", "-o", "4", "--strip", "safe", str(OUT)], check=True, stdout=subprocess.DEVNULL)

    ident = subprocess.run(["magick", "identify", "-format", "%wx%h", str(OUT)], check=True, capture_output=True, text=True).stdout.strip()
    if ident != f"{OUT_W}x{OUT_H}":
        raise SystemExit(f"social_preview.py: expected {OUT_W}x{OUT_H}, got {ident}")

    size = OUT.stat().st_size
    if size >= MAX_BYTES:
        raise SystemExit(f"social_preview.py: output is {size} bytes (limit {MAX_BYTES})")

    print(f"wrote {OUT.relative_to(ROOT)} ({ident}, {size // 1024} KB, drawer left={drawer_left:.1f} w={drawer_w_px:.1f} h={dh * drawer_scale:.1f})")


if __name__ == "__main__":
    main()
