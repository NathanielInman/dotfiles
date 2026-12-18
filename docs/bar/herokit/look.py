"""bar-anchor's look, read from its source: the colors from `src/palette.rs`
and the rules from `src/look.css`, then an app's own stylesheet, resolved
for one widget at a time the way GTK's CSS does (selectors, specificity,
source order, inheritance).

So a change to the drawers' look reaches every hero on its next build, and
an app's own rules (Waybill's `.panel { padding: 14px }`) apply to its hero
as they apply to its drawer. As in GTK, a later stylesheet (a higher
provider priority) wins over an earlier one whatever the specificity.

    look = Look(app_css=APP / "crates/waybill-board/src/style.css")
    s = look.style("window.drawer", "box.panel", "button.act.pick", "label")
    s.color, s.font_size, s.bold, s.background, s.padding, s.radius, ...

A widget is named by its path from the window down: one node per widget,
`type.class.class` with `:state` for a pseudo-class (`button.act:hover`).
"""

import os
import re
from dataclasses import dataclass, field
from functools import cache
from pathlib import Path

# The apps' checkouts, as apps.py finds them: beside dot-files, or BAR_APPS.
APPS = Path(os.environ.get("BAR_APPS", Path(__file__).resolve().parents[3].parent))
ANCHOR = APPS / "bar-anchor"
PALETTE_RS = ANCHOR / "src/palette.rs"
LOOK_CSS = ANCHOR / "src/look.css"

# What the stylesheets leave to GTK 4's default theme (Default-dark.css,
# gtk4 4.24), as far as a drawer shows it. The desk itself runs Nordic,
# which may differ where no stylesheet says otherwise.
THEME = """
button { min-height: 24px; min-width: 16px; padding: 4px 9px; border: 1px solid #1b1b1b; border-radius: 5px; }
flowboxchild { padding: 3px; }
"""

INHERITED = {"color", "font-size", "font-weight", "font-family", "letter-spacing", "font-feature-settings", "line-height"}


# ------------------------------------------------------------------ colors

@dataclass(frozen=True)
class Color:
    r: float
    g: float
    b: float
    a: float = 1.0

    @property
    def hex(self) -> str:
        return "#{:02x}{:02x}{:02x}".format(*(max(0, min(255, round(c))) for c in (self.r, self.g, self.b)))

    def with_alpha(self, a: float) -> "Color":
        return Color(self.r, self.g, self.b, self.a * a)

    def mix(self, other: "Color", t: float) -> "Color":
        return Color(*(x + (y - x) * t for x, y in zip(
            (self.r, self.g, self.b, self.a), (other.r, other.g, other.b, other.a))))

    def paint(self, prop: str = "fill") -> str:
        """As SVG attributes: `fill="#rrggbb"` and its opacity when not opaque."""
        op = "" if self.a >= 0.999 else f' {prop}-opacity="{self.a:.3g}"'
        return f'{prop}="{self.hex}"{op}'

    @staticmethod
    def parse_hex(s: str) -> "Color":
        s = s.lstrip("#")
        if len(s) == 3:
            s = "".join(c * 2 for c in s)
        a = int(s[6:8], 16) / 255 if len(s) == 8 else 1.0
        return Color(int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16), a)


@cache
def palette() -> tuple[dict[str, Color], float]:
    """`palette.rs`'s tokens by their CSS name (`panel`, `tile_hover`, ...),
    and the panel's alpha."""
    if not PALETTE_RS.exists():
        raise SystemExit(f"herokit: {PALETTE_RS} is missing; clone bar-anchor beside dot-files or set BAR_APPS")
    src = PALETTE_RS.read_text(encoding="utf-8")
    consts = {
        name: Color(int(r, 16), int(g, 16), int(b, 16))
        for name, r, g, b in re.findall(
            r"pub const (\w+): Rgb = \(0x([0-9a-f]{2}), 0x([0-9a-f]{2}), 0x([0-9a-f]{2})\);", src, re.I)
    }
    alpha = float(re.search(r"pub const PANEL_ALPHA: f64 = ([\d.]+);", src).group(1))
    table = re.search(r"pub const TOKENS: \[\(&str, Rgb\); \d+\] = \[(.*?)\];", src, re.S).group(1)
    tokens = {css: consts[const] for css, const in re.findall(r'\("(\w+)",\s*(\w+)\)', table)}
    if not tokens:
        raise SystemExit(f"herokit: no TOKENS in {PALETTE_RS}; has palette.rs changed shape?")
    # Opaque, though the app's is see-through: Hyprland blurs what is behind
    # a drawer, so nothing reads through it on the desk. A picture can't blur,
    # and at the app's alpha the text of the windows behind showed.
    tokens["panel"] = tokens["panel"].with_alpha(1.0)
    return tokens, alpha


NAMED = {"transparent": Color(0, 0, 0, 0), "white": Color(255, 255, 255), "black": Color(0, 0, 0)}


def _split_args(s: str) -> list[str]:
    out, depth, cur = [], 0, ""
    for ch in s:
        if ch == "," and depth == 0:
            out.append(cur.strip())
            cur = ""
            continue
        depth += ch == "("
        depth -= ch == ")"
        cur += ch
    out.append(cur.strip())
    return out


# ------------------------------------------------------------------ selectors

COMPOUND = re.compile(r"([a-zA-Z_*][\w-]*)?((?:[.#:][\w-]+(?:\([^)]*\))?)*)")


@dataclass(frozen=True)
class Node:
    """One widget: its CSS node type, classes, id and states."""
    type: str | None
    classes: frozenset = frozenset()
    ids: frozenset = frozenset()
    states: frozenset = frozenset()

    @staticmethod
    def parse(s: str) -> "Node":
        m = COMPOUND.fullmatch(s.strip())
        if not m:
            raise ValueError(f"herokit: can't read the CSS node {s!r}")
        t = m.group(1)
        rest = re.findall(r"([.#:])([\w-]+(?:\([^)]*\))?)", m.group(2) or "")
        return Node(
            None if t in (None, "*") else t,
            frozenset(v for k, v in rest if k == "."),
            frozenset(v for k, v in rest if k == "#"),
            frozenset(v for k, v in rest if k == ":"),
        )

    def matches(self, sel: "Node") -> bool:
        """Whether this node is matched by the compound selector `sel`."""
        return ((sel.type is None or sel.type == self.type) and sel.classes <= self.classes
                and sel.ids <= self.ids and sel.states <= self.states)


@dataclass
class Rule:
    parts: list[Node]
    prio: int  # the style provider's priority: GTK ranks it above specificity
    spec: tuple[int, int, int]
    order: int
    decls: dict


def _rules(text: str, start: int, prio: int) -> list[Rule]:
    text = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
    text = re.sub(r"@define-color[^;]*;", "", text)
    out = []
    for sels, body in re.findall(r"([^{}]+)\{([^}]*)\}", text):
        decls = {}
        for d in body.split(";"):
            if ":" in d:
                k, v = d.split(":", 1)
                decls[k.strip()] = v.strip()
        for sel in sels.split(","):
            sel = sel.replace(">", " ").strip()
            if not sel or sel.startswith("@"):
                continue
            try:
                parts = [Node.parse(p) for p in sel.split()]
            except ValueError:
                continue  # a selector GTK has and this reader doesn't need
            spec = (sum(len(p.ids) for p in parts), sum(len(p.classes) + len(p.states) for p in parts),
                    sum(p.type is not None for p in parts))
            out.append(Rule(parts, prio, spec, start + len(out), decls))
    return out


def _match(rule: Rule, path: list[Node]) -> bool:
    if not path[-1].matches(rule.parts[-1]):
        return False
    i = len(path) - 2
    for sel in reversed(rule.parts[:-1]):
        while i >= 0 and not path[i].matches(sel):
            i -= 1
        if i < 0:
            return False
        i -= 1
    return True


# ------------------------------------------------------------------ style

def _px(v: str | None, default: float = 0.0) -> float:
    if v is None:
        return default
    v = v.strip()
    if v in ("0", "none", "auto", "normal"):
        return 0.0 if v != "auto" else default
    m = re.match(r"(-?[\d.]+)(px|pt)?", v)
    if not m:
        return default
    # GTK sets type in pt at 96 dpi: 7.5pt is 10px (Roundhouse's stylesheet).
    return float(m.group(1)) * (4 / 3 if m.group(2) == "pt" else 1)


def _box(v: str | None) -> list[float]:
    if not v:
        return [0.0, 0.0, 0.0, 0.0]
    n = [_px(x) for x in v.split()][:4]
    if len(n) == 1:
        return n * 4
    if len(n) == 2:
        return n + n
    if len(n) == 3:
        return n + [n[1]]
    return n


@dataclass
class Style:
    """A widget's computed style: what the drawing needs of it."""
    props: dict
    look: "Look" = field(repr=False)

    def __getitem__(self, k):
        return self.props.get(k)

    def get(self, k, default=None):
        return self.props.get(k, default)

    @property
    def color(self) -> Color:
        return self.look.color(self.props.get("color", "@ba_fg"), None)

    @property
    def font_size(self) -> float:
        return _px(self.props.get("font-size"), 13.0)

    @property
    def bold(self) -> bool:
        w = self.props.get("font-weight", "normal")
        return w in ("bold", "bolder") or (w.isdigit() and int(w) >= 600)

    @property
    def letter_spacing(self) -> float:
        return _px(self.props.get("letter-spacing"))

    @property
    def opacity(self) -> float:
        v = self.props.get("opacity")
        return float(v) if v else 1.0

    def _side(self, prop: str) -> list[float]:
        sides = _box(self.props.get(prop))
        for i, s in enumerate(("top", "right", "bottom", "left")):
            v = self.props.get(f"{prop}-{s}")
            if v is not None:
                sides[i] = _px(v)
        return sides

    @property
    def padding(self) -> list[float]:
        """top, right, bottom, left"""
        return self._side("padding")

    @property
    def margin(self) -> list[float]:
        return self._side("margin")

    @property
    def min_height(self) -> float:
        return _px(self.props.get("min-height"))

    @property
    def min_width(self) -> float:
        return _px(self.props.get("min-width"))

    @property
    def radius(self) -> float:
        return _px((self.props.get("border-radius") or "0").split()[0])

    @property
    def background(self) -> Color | None:
        v = self.props.get("background-color") or self.props.get("background")
        if not v or v.startswith(("none", "url", "linear", "image")):
            return None
        c = self.look.color(v, self.color)
        return c if c.a > 0 else None

    def _border(self, side: str | None = None) -> tuple[float, Color | None]:
        width, color, style = 0.0, None, "solid"
        for key in ("border", f"border-{side}" if side else None):
            v = self.props.get(key) if key else None
            if v is None:
                continue
            if v.strip() in ("none", "0"):
                width, color = 0.0, None
                continue
            for tok in _tokens(v):
                if re.fullmatch(r"-?[\d.]+(px)?", tok):
                    width = _px(tok)
                elif tok in ("solid", "dashed", "dotted", "none", "hidden"):
                    style = tok
                else:
                    color = self.look.color(tok, self.color)
            if style in ("none", "hidden"):
                width = 0.0
        if not side:
            if self.props.get("border-width") is not None:
                width = _px(self.props["border-width"].split()[0])
            if self.props.get("border-color") is not None:
                color = self.look.color(self.props["border-color"], self.color)
            if self.props.get("border-style") in ("none", "hidden"):
                width = 0.0
        return width, color

    @property
    def border(self) -> tuple[float, Color | None]:
        """The border all round: (width, color)."""
        return self._border()

    @property
    def border_top(self) -> tuple[float, Color | None]:
        return self._border("top")

    @property
    def inset_ring(self) -> tuple[float, Color] | None:
        """`box-shadow: inset 0 0 0 Npx color`, a ring drawn inside the edge."""
        v = self.props.get("box-shadow") or ""
        m = re.match(r"inset\s+0\s+0\s+0\s+([\d.]+)px\s+(.+)$", v.strip())
        return (float(m.group(1)), self.look.color(m.group(2), self.color)) if m else None

    @property
    def shadows(self) -> list[tuple[float, float, float, float, Color]]:
        """Outer box-shadows as (dx, dy, blur, spread, color)."""
        v = self.props.get("box-shadow") or ""
        out = []
        for part in _split_args(v):
            if not part or part.startswith(("inset", "none")):
                continue
            toks = _tokens(part)
            nums = [_px(t) for t in toks if re.fullmatch(r"-?[\d.]+(px)?", t)]
            color = next((t for t in toks if not re.fullmatch(r"-?[\d.]+(px)?", t)), "black")
            nums += [0.0] * (4 - len(nums))
            out.append((*nums[:4], self.look.color(color, self.color)))
        return out


def _tokens(v: str) -> list[str]:
    """A CSS value's words, keeping function calls whole."""
    out, depth, cur = [], 0, ""
    for ch in v.strip():
        if ch.isspace() and depth == 0:
            if cur:
                out.append(cur)
            cur = ""
            continue
        depth += ch == "("
        depth -= ch == ")"
        cur += ch
    if cur:
        out.append(cur)
    return out


class Look:
    """The drawers' shared look, then `app_css` (a path or CSS text) on top,
    as GTK loads them. `defines` adds @define-color names an app sets at
    runtime (Waybill's @wb_ colors). With `shared=False` only `app_css`
    applies (the palette's tokens still resolve): for a panel that is a web
    page loading neither GTK's theme nor look.css (Signal Box's ui.html)."""

    def __init__(self, app_css: Path | str | None = None, defines: dict[str, str] | None = None, shared=True):
        if not LOOK_CSS.exists():
            raise SystemExit(f"herokit: {LOOK_CSS} is missing; clone bar-anchor beside dot-files or set BAR_APPS")
        self.tokens, self.panel_alpha = palette()
        self.defines: dict[str, str] = {f"ba_{k}": v.hex for k, v in self.tokens.items()}
        sheets = [THEME, LOOK_CSS.read_text(encoding="utf-8")] if shared else []
        if app_css is not None:
            text = app_css.read_text(encoding="utf-8") if isinstance(app_css, Path) else app_css
            sheets.append(text)
        for text in sheets:
            self.defines.update(dict(re.findall(r"@define-color\s+([\w-]+)\s+([^;]+);", text)))
        self.defines.update(defines or {})
        self.rules: list[Rule] = []
        # GTK's providers: the theme, then look.css at APPLICATION priority,
        # then the app's own stylesheet at APPLICATION + 1. A rule from a
        # higher provider wins whatever its specificity, so Waybill's
        # `.lamp { font-size: 11px }` beats look.css's `.header .lamp`.
        for prio, text in enumerate(sheets):
            self.rules += _rules(text, len(self.rules), prio)
        self.rules.sort(key=lambda r: (r.prio, r.spec, r.order))

    def token(self, name: str) -> Color:
        """A palette token by its CSS name: `look.token("caution")`."""
        return self.tokens[name]

    def color(self, v: str, current: Color | None) -> Color:
        v = v.strip()
        if v == "currentColor":
            return current or self.tokens["fg"]
        if v in NAMED:
            return NAMED[v]
        if v.startswith("#"):
            return Color.parse_hex(v)
        if v.startswith("@"):
            name = v[1:]
            if name == "ba_panel":
                return self.tokens["panel"]
            if name not in self.defines:
                raise SystemExit(f"herokit: the stylesheets use @{name}, which nothing defines; pass it in defines=")
            return self.color(self.defines[name], current)
        m = re.fullmatch(r"(\w+)\((.*)\)", v, re.S)
        if m:
            fn, args = m.group(1), _split_args(m.group(2))
            if fn == "alpha":
                return self.color(args[0], current).with_alpha(float(args[1]))
            if fn == "mix":
                return self.color(args[0], current).mix(self.color(args[1], current), float(args[2]))
            if fn in ("rgb", "rgba"):
                n = [float(a) for a in args]
                return Color(n[0], n[1], n[2], n[3] if len(n) > 3 else 1.0)
            if fn == "shade":
                c, k = self.color(args[0], current), float(args[1])
                return Color(c.r * k, c.g * k, c.b * k, c.a)
        raise SystemExit(f"herokit: can't read the color {v!r}")

    def _specified(self, path: list[Node]) -> dict:
        out = {}
        for r in self.rules:
            if _match(r, path):
                out.update(r.decls)
        return out

    def style(self, *path: str) -> Style:
        """The computed style of the last node in `path` (CSS node strings
        from the window down, or one string of them with spaces)."""
        if len(path) == 1 and " " in path[0]:
            path = tuple(path[0].split())
        return self._style(tuple(path))

    @cache  # noqa: B019 (a Look lives as long as the build)
    def _style(self, path: tuple[str, ...]) -> Style:
        nodes = [Node.parse(p) for p in path]
        props: dict = {"color": "@ba_fg", "font-size": "13px", "font-weight": "normal"}
        for i in range(len(nodes)):
            spec = self._specified(nodes[: i + 1])
            props = {k: v for k, v in props.items() if k in INHERITED}
            # currentColor in an inherited color means the parent's color
            if spec.get("color") in ("currentColor", "inherit"):
                spec = {**spec, "color": props["color"]}
            props.update(spec)
        return Style(props, self)
