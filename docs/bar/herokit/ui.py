"""Drawer widgets, laid out the way GTK lays out a drawer and drawn as SVG.

Each widget names its CSS node (`button.act.pick`) and takes every size,
padding, radius and color from `Look`, so a hero's panel is built the way
the app builds its drawer: the same boxes, the same classes, the same
spacing. The composite widgets (`header`, `tabs`, `footer`, `notice`, ...)
are bar-anchor's `widgets.rs`, node for node.

    look = Look(app_css=...)
    panel = Panel(look, "waybill", 460, spacing=10, children=[
        header("WAYBILL", sub="3 to send", status="caution",
               extra=[Button("Open the board", cls="act", valign="center", spot="board")]),
        Label("3 tasks wait on you.", cls="headline", wrap=True, lines=3, hexpand=True),
    ])
    drawn = panel.draw()      # .svg (panel coordinates), .w, .h, .spots

Text is set in the embedded JetBrains Mono Nerd Font (svgkit's), measured
with its real advances and Pango's line height (ascent plus descent,
rounded up to whole pixels), so wrapping and ellipsizing land where GTK's
would with that font.
"""

import math
from dataclasses import dataclass, field

from svgkit import BOLD, REG, esc, shown

from .look import Color, Look, Style

ELLIPSIS = "\u2026"


# ------------------------------------------------------------------ text

def font(bold: bool):
    return BOLD if bold else REG


def line_height(size: float) -> float:
    return size * (REG.ascent + REG.descent)


def css_line_height(st: Style, size: float) -> float | None:
    """A stylesheet's `line-height` (a multiple of the size, or px), or None
    for Pango's own. A web page's panel (Signal Box) sets one; GTK drawers
    don't."""
    v = (st.get("line-height") or "normal").strip()
    if v == "normal":
        return None
    return float(v[:-2]) if v.endswith("px") else float(v) * size


def text_width(s: str, size: float, bold=False, spacing=0.0) -> float:
    return font(bold).width(s, size) + spacing * len(shown(s))


def svg_text(x: float, baseline: float, s: str, size: float, color: Color, bold=False, spacing=0.0,
             anchor="start", extra="") -> str:
    """One <text> in the embedded font. Whichever Svg the panel lands in
    finds it there and embeds its characters."""
    s = shown(s)
    ls = f' letter-spacing="{spacing:g}"' if spacing else ""
    # Pango spreads letter spacing half before and half after each glyph.
    x += spacing / 2
    return (f'<text x="{x:.1f}" y="{baseline:.1f}" font-family="{"barb" if bold else "bar"}" font-size="{size:g}" '
            f'{color.paint()}{ls} text-anchor="{anchor}"{extra}>{esc(s)}</text>')


def fit(s: str, size: float, room: float, bold=False, spacing=0.0) -> str:
    """`s` cut with an ellipsis to fit `room`, as Pango ellipsizes at the end."""
    if text_width(s, size, bold, spacing) <= room + 0.01:
        return s
    while s and text_width(s + ELLIPSIS, size, bold, spacing) > room + 0.01:
        s = s[:-1]
    return s + ELLIPSIS  # Pango keeps a space before the ellipsis


def wrap(s: str, size: float, room: float, bold=False, spacing=0.0, lines: int | None = None) -> list[str]:
    """Pango's word-char wrapping: at spaces, and inside a word only when the
    word alone is wider than the line. With `lines`, the last line ends in an
    ellipsis when the text runs on."""
    out: list[str] = []
    cur = ""
    words = s.split(" ")
    for i, word in enumerate(words):
        cand = word if not cur else f"{cur} {word}"
        if text_width(cand, size, bold, spacing) <= room + 0.01 or not cur and text_width(word, size, bold, spacing) <= room:
            cur = cand
            continue
        if cur:
            out.append(cur)
            cur = ""
        # A word wider than the line breaks between characters.
        while text_width(word, size, bold, spacing) > room + 0.01 and len(word) > 1:
            k = len(word)
            while k > 1 and text_width(word[:k], size, bold, spacing) > room + 0.01:
                k -= 1
            out.append(word[:k])
            word = word[k:]
        cur = word
    if cur or not out:
        out.append(cur)
    if lines is not None and len(out) > lines:
        rest = " ".join(out[lines - 1:])
        out = out[: lines - 1] + [fit(rest, size, room, bold, spacing)]
    return out


# ------------------------------------------------------------------ widgets

@dataclass
class Ctx:
    look: Look
    out: list = field(default_factory=list)
    spots: dict = field(default_factory=dict)
    rows: list = field(default_factory=list)


class Widget:
    """A widget: its CSS node, and GTK's layout properties."""
    node = "widget"

    def __init__(self, cls: str | tuple | list = (), *, spot: str | None = None, hexpand=False, halign="fill",
                 valign="fill", size=(-1, -1), visible=True, node: str | None = None):
        if isinstance(cls, str):
            cls = cls.split()
        self.cls = list(cls)
        self.spot = spot
        self.hexpand = hexpand
        self.halign = halign
        self.valign = valign
        self.size = size
        self.visible = visible
        if node:
            self.node = node

    # The node as a CSS compound: "button.act.pick"; a class written
    # ":selected" is a state (a pseudo-class) instead.
    def css(self) -> str:
        return self.node + "".join(c if c.startswith(":") else f".{c}" for c in self.cls)

    def style(self, ctx: Ctx, path: tuple) -> Style:
        return ctx.look.style(*path, self.css())

    def frame(self, st: Style) -> tuple[float, float, float, float]:
        """Space around the content: margin, border and padding, (top, right,
        bottom, left)."""
        m, p = st.margin, st.padding
        b = st.border[0]
        bt = max(b, st.border_top[0])
        return (m[0] + bt + p[0], m[1] + b + p[1], m[2] + b + p[2], m[3] + b + p[3])

    # Content sizes, without the frame.
    def content_nat(self, ctx, path) -> float:
        return 0.0

    def content_min(self, ctx, path) -> float:
        return self.content_nat(ctx, path)

    def content_h(self, ctx, path, w) -> float:
        return 0.0

    def draw_content(self, ctx, path, x, y, w, h):
        pass

    # The widget's sizes, with its frame, CSS minimums and size request.
    def nat_w(self, ctx: Ctx, path: tuple) -> float:
        st = self.style(ctx, path)
        t, r, b, l = self.frame(st)
        w = max(self.content_nat(ctx, path + (self.css(),)), st.min_width) + l + r
        return max(w, self.size[0])

    def min_w(self, ctx: Ctx, path: tuple) -> float:
        st = self.style(ctx, path)
        t, r, b, l = self.frame(st)
        w = max(self.content_min(ctx, path + (self.css(),)), st.min_width) + l + r
        return max(w, self.size[0])

    def height(self, ctx: Ctx, path: tuple, w: float) -> float:
        st = self.style(ctx, path)
        t, r, b, l = self.frame(st)
        h = max(self.content_h(ctx, path + (self.css(),), w - l - r), st.min_height) + t + b
        return max(h, self.size[1])

    def draw(self, ctx: Ctx, path: tuple, x: float, y: float, w: float, h: float):
        st = self.style(ctx, path)
        op = st.opacity
        if op < 1:
            ctx.out.append(f'<g opacity="{op:g}">')
        m = st.margin
        bx, by, bw, bh = x + m[3], y + m[0], w - m[1] - m[3], h - m[0] - m[2]
        decorate(ctx, st, bx, by, bw, bh)
        t, r, b, l = self.frame(st)
        self.draw_content(ctx, path + (self.css(),), x + l, y + t, w - l - r, h - t - b)
        if self.spot:
            ctx.spots[self.spot] = (bx, by, bw, bh)
        if op < 1:
            ctx.out.append("</g>")


def decorate(ctx: Ctx, st: Style, x, y, w, h):
    """A widget's background, border and inset ring, as CSS paints them."""
    bg = st.background
    bw, bc = st.border
    rx = min(st.radius, h / 2, w / 2)
    if bg:
        ctx.out.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx:g}" {bg.paint()}/>')
    if bw and bc and bc.a > 0:
        ctx.out.append(f'<rect x="{x + bw / 2:.1f}" y="{y + bw / 2:.1f}" width="{w - bw:.1f}" height="{h - bw:.1f}" '
                       f'rx="{max(0, rx - bw / 2):g}" fill="none" {bc.paint("stroke")} stroke-width="{bw:g}"/>')
    tw, tc = st.border_top
    if tw and tc and not bw:
        ctx.out.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{tw:g}" {tc.paint()}/>')
    ring = st.inset_ring
    if ring:
        rw, rc = ring
        ctx.out.append(f'<rect x="{x + rw / 2:.1f}" y="{y + rw / 2:.1f}" width="{w - rw:.1f}" height="{h - rw:.1f}" '
                       f'rx="{max(0, rx - rw / 2):g}" fill="none" {rc.paint("stroke")} stroke-width="{rw:g}"/>')


Span = tuple  # (text, color or None, bold or None)


class Label(Widget):
    """A GTK label. `text` is a string, or spans: (text, color, bold) where
    color is a palette token ("caution"), "#rrggbb" or None for the label's
    own, as Pango markup colors a run; a fourth item, True, sets the run in
    italics (oblique: the embedded font has no italic face). `wrap` wraps at words (at most
    `lines` lines, the last ellipsized); `ellipsize` cuts one line to fit;
    `max_chars` is GTK's max-width-chars."""
    node = "label"

    def __init__(self, text: str | list, cls=(), *, wrap=False, lines: int | None = None, ellipsize=False,
                 xalign=0.0, max_chars: int | None = None, **kw):
        super().__init__(cls, **kw)
        self.spans: list[Span] = [(text, None, None)] if isinstance(text, str) else [
            (s[0], s[1] if len(s) > 1 else None, s[2] if len(s) > 2 else None) for s in text]
        self.italic = [False] * len(self.spans) if isinstance(text, str) else [len(s) > 3 and bool(s[3]) for s in text]
        self.text = "".join(s[0] for s in self.spans)
        self.wrap, self.lines, self.ellipsize = wrap, lines, ellipsize
        self.xalign, self.max_chars = xalign, max_chars
        if not self.text:
            self.visible = self.visible and False

    def _font(self, ctx, path) -> tuple[float, bool, float]:
        st = ctx.look.style(*path)
        return st.font_size, st.bold, st.letter_spacing

    def _width(self, ctx, path) -> float:
        size, bold, sp = self._font(ctx, path)
        return sum(text_width(t, size, b if b is not None else bold, sp) for t, _, b in self.spans)

    def content_nat(self, ctx, path):
        w = self._width(ctx, path)
        if self.max_chars:
            size = self._font(ctx, path)[0]
            # Pango's approximate character width: the digit's advance.
            w = min(w, self.max_chars * REG.width("0", size))
        return w

    def content_min(self, ctx, path):
        if self.ellipsize or self.wrap:
            size, bold, sp = self._font(ctx, path)
            return text_width(ELLIPSIS, size, bold, sp)
        return self.content_nat(ctx, path)

    def _lines(self, ctx, path, w) -> list[str]:
        size, bold, sp = self._font(ctx, path)
        if self.wrap:
            return wrap(self.text, size, w, bold, sp, self.lines)
        if self.ellipsize:
            return [fit(self.text, size, w, bold, sp)]
        return [self.text]

    def content_h(self, ctx, path, w):
        size = self._font(ctx, path)[0]
        css = css_line_height(ctx.look.style(*path), size)
        if css is not None:  # a browser stacks line boxes without rounding
            return css * len(self._lines(ctx, path, w))
        return math.ceil(line_height(size) * len(self._lines(ctx, path, w)))

    def draw_content(self, ctx, path, x, y, w, h):
        st = ctx.look.style(*path)
        size, bold, sp = st.font_size, st.bold, st.letter_spacing
        lines = self._lines(ctx, path, w)
        lh = line_height(size)
        block = math.ceil(lh * len(lines))
        css = css_line_height(st, size)
        if css is not None:  # CSS line boxes: the glyphs centered in each (half-leading)
            block = css * len(lines)
            y += (css - lh) / 2
            lh = css
        top = y + (h - block) / 2  # GTK centers a label's text in its allocation
        # Each line's runs: the spans, cut where the lines broke.
        at = 0
        for i, line in enumerate(lines):
            lw = text_width(line, size, bold, sp)
            cx = x + (w - lw) * self.xalign
            base = top + lh * i + REG.ascent * size
            for text, color, b, italic in self._runs(at, line):
                c = st.color if color is None else _color(ctx.look, color)
                bb = bold if b is None else b
                if text:
                    ctx.out.append(svg_text(cx, base, text, size, c, bb, sp,
                                            extra=' font-style="italic"' if italic else ""))
                cx += text_width(text, size, bb, sp)
            at += len(line) + 1

    def _runs(self, at: int, line: str):
        """The spans' pieces that make up `line`, which starts at character
        `at` of the text (an ellipsis keeps the last run's look)."""
        out, pos = [], 0
        body = line[:-1] if line.endswith(ELLIPSIS) and not self.text[at:].startswith(line) else line
        for (text, color, b), italic in zip(self.spans, self.italic):
            a, z = pos, pos + len(text)
            pos = z
            lo, hi = max(a, at), min(z, at + len(body))
            if lo < hi:
                out.append([self.text[lo:hi], color, b, italic])
        if body != line:
            if out:
                out[-1][0] += ELLIPSIS
            else:
                out.append([ELLIPSIS, None, None, False])
        return out


def _color(look: Look, c: str) -> Color:
    if c.startswith("#"):
        return Color.parse_hex(c)
    return look.token(c)


class Box(Widget):
    """A GTK box: children in a row ("h") or a column ("v"), `spacing`
    apart; extra width goes to children with hexpand, and when there is too
    little each child gives up its natural width down to its minimum."""
    node = "box"

    def __init__(self, orient: str, children: list, spacing=0.0, cls=(), *, homogeneous=False, **kw):
        super().__init__(cls, **kw)
        self.orient = orient
        self.children = [c for c in children if c is not None]
        self.spacing = spacing
        self.homogeneous = homogeneous

    def shown(self):
        return [c for c in self.children if c.visible]

    def content_nat(self, ctx, path):
        kids = self.shown()
        if not kids:
            return 0.0
        ws = [c.nat_w(ctx, path) for c in kids]
        if self.orient == "h":
            if self.homogeneous:
                return max(ws) * len(ws) + self.spacing * (len(ws) - 1)
            return sum(ws) + self.spacing * (len(ws) - 1)
        return max(ws)

    def content_min(self, ctx, path):
        kids = self.shown()
        if not kids:
            return 0.0
        ws = [c.min_w(ctx, path) for c in kids]
        if self.orient == "h":
            return sum(ws) + self.spacing * (len(ws) - 1)
        return max(ws)

    def widths(self, ctx, path, w) -> list[float]:
        """Each child's width in a row `w` wide."""
        kids = self.shown()
        room = w - self.spacing * (len(kids) - 1)
        if self.homogeneous:
            return [room / len(kids)] * len(kids)
        nat = [c.nat_w(ctx, path) for c in kids]
        if sum(nat) <= room:
            extra = room - sum(nat)
            grow = [i for i, c in enumerate(kids) if c.hexpand]
            for i in grow:
                nat[i] += extra / len(grow)
            return nat
        # GTK's natural allocation: everyone gets their minimum, then the
        # rest goes to whoever is furthest from natural, smallest gap first.
        mins = [c.min_w(ctx, path) for c in kids]
        out = list(mins)
        left = max(0.0, room - sum(mins))
        order = sorted(range(len(kids)), key=lambda i: nat[i] - mins[i])
        for k, i in enumerate(order):
            give = min(nat[i] - mins[i], left / (len(order) - k))
            out[i] += give
            left -= give
        return out

    def content_h(self, ctx, path, w):
        kids = self.shown()
        if not kids:
            return 0.0
        if self.orient == "h":
            return max(c.height(ctx, path, cw) for c, cw in zip(kids, self.widths(ctx, path, w)))
        hs = [c.height(ctx, path, self._child_w(ctx, path, c, w)) for c in kids]
        return sum(hs) + self.spacing * (len(hs) - 1)

    def _child_w(self, ctx, path, c, w):
        return w if c.halign == "fill" else min(w, c.nat_w(ctx, path))

    def draw_content(self, ctx, path, x, y, w, h):
        kids = self.shown()
        if not kids:
            return
        if self.orient == "h":
            cx = x
            for c, cw in zip(kids, self.widths(ctx, path, w)):
                # A child that doesn't fill its slot sits in it by halign.
                own = cw if c.halign == "fill" else min(cw, c.nat_w(ctx, path))
                ox = {"fill": 0, "start": 0, "end": cw - own}.get(c.halign, (cw - own) / 2)
                ch = h if c.valign == "fill" else min(h, c.height(ctx, path, own))
                cy = {"start": y, "end": y + h - ch}.get(c.valign, y + (h - ch) / 2)
                c.draw(ctx, path, cx + ox, cy, own, ch)
                cx += cw + self.spacing
            return
        cy = y
        for c in kids:
            cw = self._child_w(ctx, path, c, w)
            ch = c.height(ctx, path, cw)
            cx = {"fill": x, "start": x, "end": x + w - cw}.get(c.halign, x + (w - cw) / 2)
            c.draw(ctx, path, cx, cy, cw, ch)
            cy += ch + self.spacing


def HBox(children, spacing=0.0, cls=(), **kw) -> Box:
    return Box("h", children, spacing, cls, **kw)


def VBox(children, spacing=0.0, cls=(), **kw) -> Box:
    return Box("v", children, spacing, cls, **kw)


class Button(Box):
    """A GTK button: a label (or any child) in a `button` node."""
    node = "button"

    def __init__(self, child, cls=(), *, label_kw: dict | None = None, **kw):
        if isinstance(child, str):
            child = Label(child, xalign=0.5, **(label_kw or {}))
        super().__init__("h", [child], 0, cls, **kw)

    def widths(self, ctx, path, w):
        # A button holds one child and gives it all of its room; the
        # child's halign places it there.
        return [w]


class Spark(Widget):
    """bar-anchor's `Spark`: a line over a faint fill, a dot on the newest
    value, a hairline along the bottom; `status` colors it (`.spark.go`)."""
    node = "drawingarea"

    def __init__(self, values, *, width=-1, height=30, status="go", slots=0, top=None, **kw):
        super().__init__(["spark", status], size=(width, height), **kw)
        self.values, self.slots, self.top = list(values), slots, top

    def draw_content(self, ctx, path, x, y, w, h):
        c = ctx.look.style(*path).color
        n = len(self.values)
        if n < 2:
            return
        top = self.top or max(self.values) * 1.15 or 1e-9
        step = w / (max(n, self.slots) - 1)
        x0 = w - step * (n - 1)
        pts = [(x + x0 + step * i, y + h - 1 - min(1.0, max(0.0, v / top)) * (h - 3)) for i, v in enumerate(self.values)]
        line = " ".join(f"{px:.1f},{py:.1f}" for px, py in pts)
        ctx.out.append(f'<path d="M{x:.1f},{y + h - 0.5:.1f} H{x + w:.1f}" {c.with_alpha(0.08).paint("stroke")} stroke-width="1"/>')
        ctx.out.append(f'<path d="M{pts[0][0]:.1f},{y + h:.1f} L{line} L{pts[-1][0]:.1f},{y + h:.1f} Z" {c.with_alpha(0.16).paint()}/>')
        ctx.out.append(f'<path d="M{line}" fill="none" {c.with_alpha(0.95).paint("stroke")} stroke-width="1.5"/>')
        lx, ly = pts[-1]
        ctx.out.append(f'<circle cx="{lx - 1.5:.1f}" cy="{ly:.1f}" r="2.2" {c.with_alpha(0.95).paint()}/>')


class Meter(Widget):
    """bar-anchor's `meter`: a level bar, `value` of `top`, in `status`."""
    node = "levelbar"

    def __init__(self, value: float, top: float = 1.0, *, status="frost", width=-1, **kw):
        super().__init__(["meter", status], size=(width, -1), **kw)
        self.value, self.top = value, top

    def content_h(self, ctx, path, w):
        return ctx.look.style(*path, "trough").min_height

    def draw_content(self, ctx, path, x, y, w, h):
        tr = ctx.look.style(*path, "trough")
        th = tr.min_height
        ty = y + (h - th) / 2
        decorate(ctx, tr, x, ty, w, th)
        over = self.value > self.top
        cls = "block.filled" if not over else "block.filled"
        fill = ctx.look.style(*path[:-1], path[-1] + (".over" if over else ""), "trough", cls)
        fw = w * max(0.0, min(1.0, self.value / self.top if self.top else 0))
        if fw > 0:
            decorate(ctx, fill, x, ty, max(fw, th), th)


class Space(Widget):
    """An empty widget that takes the room it is given (GTK's spring)."""

    def __init__(self, **kw):
        kw.setdefault("hexpand", True)
        super().__init__(**kw)


# ------------------------------------------------------------------ bar-anchor's widgets

def lamp(status="idle", **kw) -> Label:
    return Label("\u25cf", ["lamp", status], valign="center", **kw)


def header(brand: str, *, sub: str = "", status="idle", chip: str = "", extra=(), spot=None) -> Box:
    """`widgets::Header`: a lamp, the app's name over a line about its
    state, a chip that names the state, then whatever the app appends."""
    who = VBox([Label(brand, "brand"), Label(sub, "sub", ellipsize=True)], 0, hexpand=True, valign="center")
    return HBox([lamp(status), who, Label(chip, ["chip", status], valign="center"), *extra], 10, "header", spot=spot)


def tabs(items: list, active: str, *, scroll=False, spot_prefix="tab") -> Box:
    """`widgets::Tabs`: one button per tab, the active one marked, each with
    an optional count and alert. `items` are names, or (name, count, alert);
    each tab's spot is "tab:<name lowercased>"."""
    buttons = []
    for it in items:
        name, count, alert = (it, None, False) if isinstance(it, str) else (list(it) + [None, False])[:3]
        inside = HBox([Label(name), Label("" if count is None else str(count), "count"),
                       Label("!" if alert else "", "alert")], 0, halign="center")
        buttons.append(Button(inside, ["active"] if name == active else [],
                              spot=f"{spot_prefix}:{name.lower()}"))
    return HBox(buttons, 2, "tabs", homogeneous=not scroll)


def footer(hints: list[tuple[str, str]] | None = None, text: str = "", toast: str = "", error=False) -> Box:
    """`widgets::Footer`: the keys that work here (key, what), or a sentence,
    or for a moment a toast."""
    if toast:
        return VBox([Label(toast, ["toast"] + (["error"] if error else []), wrap=True)], 0, "footer")
    if text:
        return VBox([Label(text, wrap=True)], 0, "footer")
    row = []
    for i, (k, what) in enumerate(hints or []):
        if i:
            row.append(Label(" \u00b7 ", "sep"))
        row.append(Label(k, "key"))
        row.append(Label(f" {what}", ellipsize=True))
    return VBox([HBox(row, 0)], 0, "footer")


def notice(text: str, tone="info", offline=False) -> Label:
    """`widgets::Notice`: a passing line (dim, red for an error), or the
    strip shown while the daemon is away."""
    if offline:
        return Label(text, ["strip", "offline"], wrap=True)
    return Label(text, ["notice"] + (["error"] if tone == "error" else []), wrap=True)


def strip(text: str, tone: str = "") -> Label:
    """A notice across the panel (`.strip`, `.strip.caution`, `.strip.stop`)."""
    return Label(text, ["strip"] + ([tone] if tone else []), wrap=True)


def chip(text: str, status="idle", cls=(), **kw) -> Label:
    cls = [cls] if isinstance(cls, str) else list(cls)
    return Label(text, ["chip", status, *cls], valign="center", **kw)


def badge(text: str, status: str = "", **kw) -> Label:
    return Label(text, ["badge"] + ([status] if status else []), valign="center", **kw)


def key_badge(key: str, **kw) -> Label:
    return Label(key, ["badge", "key"], valign="center", **kw)


def hint(key: str, **kw) -> Label:
    return Label(key, "hint", valign="center", **kw)


def tile(children, spacing=6, status: str = "", orient="v", **kw) -> Box:
    return Box(orient, children, spacing, ["tile"] + ([status] if status else []), **kw)


def row(children, spacing=8, selected=False, **kw) -> Box:
    return HBox(children, spacing, ["row"] + (["selected"] if selected else []), **kw)


def well(children, spacing=0, **kw) -> Box:
    return VBox(children, spacing, "well", **kw)


def actions(buttons, spacing=6, **kw) -> Box:
    """A row of buttons in `.actions`: Button(text, "primary" / "danger" /
    "active")."""
    return HBox(buttons, spacing, "actions", **kw)


def menu(title: str, rows: list[tuple[str, str]], selected: int | None = None, **kw) -> Box:
    """A `.menu`: a title, then rows of (text, key)."""
    items = [HBox([Label(t, hexpand=True), Label(k, "key", valign="center")] if k else [Label(t)], 8, node="row",
                  cls=[":selected"] if i == selected else [])
             for i, (t, k) in enumerate(rows)]
    return VBox([Label(title, "title"), VBox(items, 0, node="list")], 0, "menu", **kw)


def section(text: str) -> Label:
    return Label(text, "section")


# ------------------------------------------------------------------ the panel

_ids = 0


@dataclass
class Drawn:
    """One state of a panel: SVG with (0, 0) at the panel's top left, its
    size, the spots a story can click, as (x, y, w, h), and the top-level
    rows' vertical spans (for a staggered open)."""
    svg: str
    w: float
    h: float
    spots: dict
    rows: list

    def center(self, spot: str) -> tuple[float, float]:
        x, y, w, h = self.spots[spot]
        return x + w / 2, y + h / 2


class Panel:
    """A drawer's panel: `.panel` in `window.drawer.<app>`, `width` wide (the
    drawer's WIDTH), its children in a column `spacing` apart, as tall as
    they need (up to `max_h`)."""

    def __init__(self, look: Look, app: str, width: float, children: list, spacing=0.0, cls=("panel",),
                 max_h: float | None = None):
        self.look, self.app, self.width, self.max_h = look, app, width, max_h
        self.box = VBox(children, spacing, list(cls))

    def draw(self) -> Drawn:
        global _ids
        _ids += 1
        ctx = Ctx(self.look)
        path = (f"window.drawer.{self.app}",)
        h = self.box.height(ctx, path, self.width)
        if self.max_h:
            h = min(h, self.max_h)
        st = self.box.style(ctx, path)
        fid = f"ba-shadow-{_ids}"
        shadows = st.shadows
        defs = []
        under = []
        rx = st.radius
        for i, (dx, dy, blur, spread, c) in enumerate(shadows):
            if blur:
                pad = blur * 1.5 + abs(dy) + spread
                defs.append(f'<filter id="{fid}-{i}" x="{-pad:.0f}" y="{-pad:.0f}" width="{self.width + 2 * pad:.0f}" '
                            f'height="{h + 2 * pad:.0f}" filterUnits="userSpaceOnUse">'
                            f'<feGaussianBlur stdDeviation="{blur / 2:g}"/></filter>')
                under.append(f'<rect x="{dx - spread:g}" y="{dy - spread:g}" width="{self.width + 2 * spread:g}" '
                             f'height="{h + 2 * spread:g}" rx="{rx + spread:g}" {c.paint()} filter="url(#{fid}-{i})"/>')
            elif spread:
                under.append(f'<rect x="{-spread / 2:g}" y="{-spread / 2:g}" width="{self.width + spread:g}" '
                             f'height="{h + spread:g}" rx="{rx + spread / 2:g}" fill="none" {c.paint("stroke")} '
                             f'stroke-width="{spread:g}"/>')
        self.box.draw(ctx, path, 0, 0, self.width, h)
        # The rows: each top-level child's span, for a staggered open.
        rows = []
        cy = self.frame_top(ctx, path)
        for c in self.box.shown():
            ch = c.height(ctx, path + (self.box.css(),), self.width - sum(self.box.frame(st)[1::2]))
            rows.append((cy, cy + ch))
            cy += ch + self.box.spacing
        svg = (f"<defs>{''.join(defs)}</defs>" if defs else "") + "".join(under) + "".join(ctx.out)
        return Drawn(svg, self.width, h, ctx.spots, rows)

    def frame_top(self, ctx, path) -> float:
        return self.box.frame(self.box.style(ctx, path))[0]
