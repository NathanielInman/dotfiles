"""The suite behind the bar, as the apps describe themselves.

Each app keeps a `suite.toml` beside the hero.py that apps.py runs (its
name, repo, language, bar module, what it replaced, its Arch package, its
stow package and what to run once it is installed). build.py reads them all
and writes the parts of the README that are about the suite: the counts and
the list in the opening bullets, the suite table and the install steps. So a new app, or a
change to one, reaches the README through its own repo, and the README
never holds a count someone has to remember to change.

`problems()` is what `build.py --check` runs: every way the README and the
docs have drifted from the bar and the apps before, as one sentence each.
"""

import re
import subprocess
import tomllib
from dataclasses import dataclass, field, fields
from pathlib import Path

from apps import APPS, HEROES

ROOT = Path(__file__).resolve().parents[2]
README = ROOT / "README.md"
# Where an app keeps its suite.toml: beside its hero.py.
PLACES = ("docs/assets", "artwork/hero")
# Words that make a line about a retired script fine: it says it was replaced.
REPLACED = re.compile(r"replac|retir|in place of|instead of", re.I)
# Docs whose prose is checked for retired names. Generated blocks are skipped.
# The longest any one module of the bar may be, in characters.
MAX_LENGTH = 64
PROSE = ["README.md", "docs/*.md", "docs/bar/README.md", "rebuild/README.md"]
# Apps checked out beside dot-files that are not in the bar yet, and why. The
# checks skip them until the change that puts them in the bar takes them off.
HELD: dict[str, str] = {
}


@dataclass
class App:
    name: str
    repo: str
    language: str
    module: str
    purpose: str
    lamp: str
    retired: list[str]
    stow: str
    package: str  # in Lamproom/pkgbuilds
    setup: list[str]  # once, after installing and stowing
    check: list[str]
    root: Path  # the app's checkout
    hero: Path  # its hero.py
    # Where it builds today, and where a port still has to take it. The suite
    # targets Linux, Windows and macOS.
    platforms: list[str] = field(default_factory=list)
    planned: list[str] = field(default_factory=list)
    # Where it must build, when that is more than where it works: the app's
    # pre-push hook and CI hold it to this list.
    checked: list[str] = field(default_factory=list)
    # Keys in its suite.toml that nothing here reads.
    unknown: list[str] = field(default_factory=list)

    @property
    def slug(self) -> str:
        return self.root.name


def load() -> list[App]:
    """Every suite.toml in the checkouts beside dot-files."""
    out = []
    for place in PLACES:
        for path in sorted(APPS.glob(f"*/{place}/suite.toml")):
            if path.parents[len(Path(place).parts)].name in HELD:
                continue
            data = tomllib.loads(path.read_text(encoding="utf-8"))
            unknown = sorted(set(data) - {f.name for f in fields(App)})
            for key in unknown:
                del data[key]
            out.append(App(**data, unknown=unknown, root=path.parents[len(Path(place).parts)], hero=path.with_name("hero.py")))
    return out


def in_bar_order(apps: list[App], order: list[str]) -> list[App]:
    rank = {m: i for i, m in enumerate(order)}
    return sorted(apps, key=lambda a: rank.get(a.module, len(rank)))


# ------------------------------------------------------------ counting

def _files(root: Path, language: str) -> list[Path]:
    ext = {"Rust": "*.rs", "Go": "*.go"}[language]
    return [p for p in root.rglob(ext) if not {"target", "vendor", "node_modules", ".git"} & set(p.parts)]


def _head_texts(root: Path, language: str) -> list[str] | None:
    ext = {"Rust": ".rs", "Go": ".go"}[language]
    skip = {"target", "vendor", "node_modules", ".git"}
    res = subprocess.run(["git", "-C", str(root), "ls-tree", "-r", "-z", "HEAD"], capture_output=True, check=False)
    if res.returncode != 0:
        return None
    shas: list[bytes] = []
    for rec in res.stdout.split(b"\0"):
        if not rec:
            continue
        meta, path_b = rec.split(b"\t", 1)
        _mode, obj_type, sha = meta.decode("ascii").split(" ")
        if obj_type != "blob":
            continue
        path = path_b.decode("utf-8", errors="replace")
        if not path.endswith(ext) or (skip & set(Path(path).parts)):
            continue
        shas.append(sha.encode("ascii"))
    if not shas:
        return []
    cat = subprocess.run(
        ["git", "-C", str(root), "cat-file", "--batch"],
        input=b"\n".join(shas) + b"\n",
        capture_output=True,
        check=True,
    )
    buf = cat.stdout
    pos = 0
    texts: list[str] = []
    while pos < len(buf):
        nl = buf.index(b"\n", pos)
        size_bytes = int(buf[pos:nl].rsplit(b" ", 1)[1])
        start = nl + 1
        end = start + size_bytes
        texts.append(buf[start:end].decode("utf-8", errors="replace"))
        pos = end + 1
    return texts


# Crates the apps share from repos of their own, counted with the suite.
SHARED = ["bar-anchor", "gantry"]


def size(apps: list[App]) -> tuple[int, int]:
    """Lines of code and tests across the suite and its shared crates."""
    lines = tests = 0
    trees = [(a.root, a.language) for a in apps] + [(APPS / s, "Rust") for s in SHARED if (APPS / s).is_dir()]
    for root, language in trees:
        texts = _head_texts(root, language)
        if texts is None:
            texts = [p.read_text(encoding="utf-8", errors="replace") for p in _files(root, language)]
        for text in texts:
            lines += text.count("\n")
            tests += len(re.findall(r"#\[(?:tokio::)?test\]" if language == "Rust" else r"^func Test", text, re.M))
    return lines, tests


WORDS = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty".split()


def words(n: int) -> str:
    return WORDS[n] if n < len(WORDS) else str(n)


def listing(items: list[str]) -> str:
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


# ------------------------------------------------------------ the README

def summary(apps: list[App], widgets: int, scripts: int, others: list[str], toured: bool, app_widgets: int | None = None) -> str:
    """The two opening bullets about the suite."""
    aw = len(apps) if app_widgets is None else app_widgets
    langs = {}
    for a in apps:
        langs.setdefault(a.language, []).append(a)
    lines, tests = size(apps)
    if len(langs) == 1:
        built = f"All {words(len(apps))} are {next(iter(langs))}"
    else:
        main = max(langs, key=lambda k: len(langs[k]))
        rest = [f"{a.slug} ({a.name}) is {lang}" if a.slug != a.name.lower() else f"{a.name} is {lang}"
                for lang, xs in langs.items() if lang != main for a in xs]
        built = f"{words(len(langs[main])).capitalize()} are {main} and {listing(rest)}"
    others = ([f"{words(scripts)} shell script{'s' * (scripts != 1)}"] if scripts else []) + others
    suite = listing([f"[{a.name}]({a.repo}) for {a.purpose}" for a in apps])
    if aw == len(apps):
        lead = f"{words(len(apps)).capitalize()} of the bar's {words(widgets)} widgets are apps with their own repos"
    else:
        lead = f"{words(aw).capitalize()} of the bar's {words(widgets)} widgets come from {words(len(apps))} apps with their own repos"
    return (
        f"- **A bar of real programs.** {lead}: a `bar` command that [Gantry](https://github.com/Lamproom/gantry) runs, and a drawer or board that opens from the lamp. "
        f"{built}, over {lines // 10000 * 10000:,} lines and {tests // 100 * 100} tests between them. "
        f"The rest are {listing(others)}, built into Gantry, and the table says what each one needs.\n"
        f"- **[A suite behind the bar](#the-suite).** {suite}. "
        + (
            "The header above tours each lamp in the bar; full drawer walkthroughs are [below](#walkthroughs)."
            if toured
            else "The header above tours most of the lamps in the bar; full drawer walkthroughs are [below](#walkthroughs)."
        )
        + " "
    )


PLATFORM_NAMES = {"linux": "Linux", "windows": "Windows", "macos": "macOS"}


def runs_on(a: App) -> str:
    """"Linux, Windows, macOS", or "Linux (Windows, macOS planned)"."""
    now = listing([PLATFORM_NAMES.get(p, p) for p in a.platforms]).replace(" and ", ", ")
    if a.planned:
        return f"{now} ({', '.join(PLATFORM_NAMES.get(p, p) for p in a.planned)} planned)"
    return now


def section(apps: list[App], app_widgets: int | None = None) -> str:
    """The suite table and the steps that install all of it."""
    aw = len(apps) if app_widgets is None else app_widgets
    if aw == len(apps):
        lead = f"{words(len(apps)).capitalize()} of the widgets are front ends for apps that live in their own repos in the [Lamproom](https://github.com/Lamproom) organization. "
    else:
        lead = f"{words(aw).capitalize()} of the widgets are front ends for {words(len(apps))} apps that live in their own repos in the [Lamproom](https://github.com/Lamproom) organization. "
    rows = ["| App | In the bar | Replaced | Built in | Runs on | Package | Stow here |", "|---|---|---|---|---|---|---|"]
    for a in apps:
        retired = ", ".join(f"`{r}`" for r in a.retired)
        stow = f"`{a.stow}`" if a.stow else ""
        rows.append(f"| [{a.name}]({a.repo}) | {a.lamp} | {retired} | {a.language} | {runs_on(a)} | `{a.package}` | {stow} |")
    out = [
        lead +
        "Each app describes itself in a `suite.toml` beside its README hero, and `docs/bar/build.py` writes this "
        "section from those files, so it changes when an app does.",
        "",
        *rows,
        "",
        "[Lamproom/pkgbuilds](https://github.com/Lamproom/pkgbuilds) holds the Arch package for each app, built from "
        "its releases, and `paru` installs and upgrades from there. The `paru` package here adds that repo to its "
        "config, and `lamproom` pulls in every app:",
        "",
        "```bash",
        "cd ~/Sites/dot-files",
        "./install.sh paru",
        "paru -Sy --pkgbuilds && paru -S lamproom",
        f"./install.sh gantry {' '.join(sorted(a.stow for a in apps if a.stow))}",
        "systemctl --user daemon-reload",
        "```",
        "",
        "`paru -Syu` upgrades them with everything else. For one app, install its package from the table instead of "
        "`lamproom`. To build one from source, or to run one on Windows or macOS, see its README.",
        "",
        "Some apps need a step of their own the first time:",
        "",
        "```bash",
        "# Gantry",
        "systemctl --user enable --now gantry.service",
    ]
    for a in apps:
        if a.setup:
            out += [f"# {a.name}", *a.setup]
    out += ["```", "", "Then check them:", "", "```bash", "lamproom doctor", "lamproom status", "```"]
    return "\n".join(out).rstrip() + "\n"


def _default_branch(root: Path) -> str:
    res = subprocess.run(
        ["git", "-C", str(root), "symbolic-ref", "--short", "refs/remotes/origin/HEAD"],
        capture_output=True, text=True, check=False,
    )
    if res.returncode == 0 and res.stdout.strip():
        return res.stdout.strip().removeprefix("origin/")
    res = subprocess.run(
        ["git", "-C", str(root), "symbolic-ref", "--short", "HEAD"],
        capture_output=True, text=True, check=False,
    )
    if res.returncode == 0 and res.stdout.strip():
        return res.stdout.strip()
    return "main"


def _hero_svg(root: Path, hero_py: Path) -> Path:
    beside = hero_py.with_name("hero.svg")
    return beside if beside.exists() else hero_py.parents[1] / "hero.svg"


def _raw_hero_url(repo: str, root: Path, hero_svg: Path) -> str:
    url_path = repo.split("#", 1)[0].rstrip("/")
    owner_repo = "/".join(url_path.split("/")[-2:])
    branch = _default_branch(root)
    rel = hero_svg.relative_to(root).as_posix()
    return f"https://raw.githubusercontent.com/{owner_repo}/{branch}/{rel}"


def walkthroughs(apps: list[App]) -> str:
    """Collapsible <details> drawer walkthroughs pointing to each repo's hero.svg."""
    entries = [
        ("Gantry", "https://github.com/Lamproom/gantry", "the bar itself",
         APPS / "gantry", APPS / "gantry/docs/assets/hero.svg"),
        *((a.name, a.repo, a.purpose, a.root, _hero_svg(a.root, a.hero)) for a in apps),
    ]
    out = [
        "Each app draws its own drawer walkthrough on the same Gantry bar. "
        "Expand one below, or click the animation to open its repo.",
        "",
    ]
    for name, repo, purpose, root, hero_svg in entries:
        raw_url = _raw_hero_url(repo, root, hero_svg)
        out += [
            "<details>",
            f"<summary><strong>{name}</strong> - {purpose}</summary>",
            "",
            '<p align="center">',
            f'  <a href="{repo}">',
            f'    <img src="{raw_url}" width="100%" alt="{name} walkthrough">',
            "  </a>",
            "</p>",
            "",
            "</details>",
            "",
        ]
    return "\n".join(out).rstrip() + "\n"


def replace_block(text: str, name: str, body: str) -> str | None:
    start, end = f"<!-- {name}:start -->", f"<!-- {name}:end -->"
    if start not in text or end not in text:
        return None
    a, b = text.index(start) + len(start), text.index(end)
    return text[:a] + "\n" + body + text[b:]


def without_blocks(text: str) -> str:
    """The text with every generated block blanked out, line count kept."""
    def blank(m):
        return "\n" * m.group(0).count("\n")
    return re.sub(r"<!-- ([\w-]+):start -->.*?<!-- \1:end -->", blank, text, flags=re.S)


# ------------------------------------------------------------ checks

def app_modules(config: dict) -> dict[str, str]:
    """Bar modules run by an app's own `bar` command: module -> binary."""
    out = {}
    for name, block in config.items():
        m = re.search(r"([\w-]+) bar$", str(block.get("exec", ""))) if isinstance(block, dict) else None
        if m:
            out[name.split("#", 1)[0]] = m.group(1)
    return out


def packages_table() -> set[str]:
    text = README.read_text(encoding="utf-8")
    m = re.search(r"^## Packages\n(.*?)^## ", text, re.S | re.M)
    return set(re.findall(r"^\|[^|\n]*\| `([\w-]+)` \|", m.group(1) if m else "", re.M))


def retired_mentions(apps: list[App]) -> list[str]:
    out = []
    files = sorted({p for pat in PROSE for p in ROOT.glob(pat)})
    for path in files:
        text = without_blocks(path.read_text(encoding="utf-8"))
        for n, line in enumerate(text.splitlines(), 1):
            if REPLACED.search(line):
                continue
            for a in apps:
                for r in a.retired:
                    if re.search(rf"(?<![\w-]){re.escape(r)}(?![\w-])", line):
                        out.append(f"{path.relative_to(ROOT)}:{n} still mentions {r}, which {a.name} replaced; "
                                   "describe what runs now, or say it was replaced")
    return out


def flatten(config: dict, names: list[str]) -> list[str]:
    """Module names with every group opened up."""
    out = []
    for n in names:
        out += flatten(config, config.get(n, {}).get("modules", [])) if n.startswith("group/") else [n]
    return out


MODULES = ROOT / "Pictures/bar/modules.txt"


def modules_text(config: dict) -> str:
    """The bar's right-hand modules, one per line, groups opened up."""
    return "".join(f"{m}\n" for m in flatten(config, config.get("modules-right", [])))


def screenshot(modules: list[str]) -> str | None:
    """Pictures/desktop.png shows the bar as it was when it was committed:
    the modules.txt of that commit, or the first one written after it."""
    def git(*args):
        return subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, text=True).stdout
    sha = git("log", "-1", "--format=%H", "--", "Pictures/desktop.png").strip()
    if not sha:
        return None
    rel = str(MODULES.relative_to(ROOT))
    raw = git("show", f"{sha}:{rel}")
    if not raw.strip():
        later = git("log", "--reverse", "--format=%H", f"{sha}..HEAD", "--", rel).split()
        raw = git("show", f"{later[0]}:{rel}") if later else ""
    if not raw.strip():
        return None
    was = set(raw.split())
    added = [m for m in modules if "#" not in m and m not in was]
    if added:
        return (f"Pictures/desktop.png predates {listing(added)} in the bar; "
                "retake it and update its alt text in README.md")
    return None


def unbounded(config: dict) -> list[str]:
    """Modules that print a program's own words with no limit on them. waybar
    widens past the screen to fit, so one long name hides the rest of the
    bar. A module whose format is only an icon is as long as the icon."""
    out = []
    for name, m in config.items():
        if not name.startswith("custom/") or "exec" not in m:
            continue
        if not re.search(r"\{(text)?(:[^}]*)?\}", m.get("format", "{}")):
            continue
        n = m.get("max-length")
        if not isinstance(n, int) or isinstance(n, bool) or not 0 < n <= MAX_LENGTH:
            out.append(name)
    return out


def checks_out_lf(root: Path) -> bool:
    """The app pins LF checkout. Every app targets Windows, whose runners
    check text out as CRLF unless .gitattributes says otherwise."""
    attrs = root / ".gitattributes"
    return attrs.is_file() and any(
        line.split()[:1] == ["*"] and "eol=lf" in line.split()
        for line in attrs.read_text(encoding="utf-8").splitlines()
    )


# What a hero that draws its own bar or drawer chrome has in it: its own
# bar geometry, pills, font stack or panel colors. A hero on herokit gets
# all of these from the kit.
OWN_CHROME = [
    (re.compile(r"^\s*BAR_[YH]\s*=", re.M), "its own bar geometry (BAR_Y / BAR_H)"),
    (re.compile(r"^\s*def pill\(", re.M), "its own pills"),
    (re.compile(r"JetBrains Mono, DejaVu Sans Mono"), "the viewer's system monospace instead of the embedded font"),
    (re.compile(r"^\s*(PANEL|PANEL_LINE|PILL|PILL_LINE)\s*(,\s*\w+\s*)*=\s*[\"(]#?", re.M),
     "its own panel or pill colors"),
]
USES_KIT = re.compile(r"^\s*(import herokit|from herokit import)", re.M)


def hero_chrome(heroes: dict[str, Path]) -> tuple[list[str], list[str]]:
    """(errors, warnings) for the app heroes' bars and drawer chrome. A hero
    not on herokit yet is a warning; one on herokit that still draws its
    own bar or chrome is an error, since the two would drift apart."""
    errors, warnings = [], []
    for name, path in sorted(heroes.items()):
        if not path.exists():
            continue
        src = path.read_text(encoding="utf-8")
        own = [what for pat, what in OWN_CHROME if pat.search(src)]
        where = path.relative_to(APPS) if path.is_relative_to(APPS) else path
        if not USES_KIT.search(src):
            warnings.append(f"{where} draws its own bar and drawer chrome instead of Lamproom/herokit; "
                            "move it onto the kit (docs/bar/README.md, App heroes)")
        elif own:
            errors.append(f"{where} uses herokit but still draws {', '.join(own)}; take them from the kit")
    return errors, warnings


def gantry_catalog_ids() -> set[str]:
    cat = APPS / "bar-anchor/src/catalog.rs"
    if cat.is_file():
        src = cat.read_text(encoding="utf-8")
        ids = set()
        for block in re.findall(r"AppSpec\s*\{(.*?)\n\s*\},", src, re.S):
            if "role: AppRole::Lamp" not in block:
                continue
            idm = re.search(r'id:\s*"([^"]+)"', block)
            if idm:
                ids.add(idm.group(1))
        if ids:
            return ids
    disc = APPS / "gantry/crates/gantry-core/src/discover.rs"
    if not disc.is_file():
        return set()
    return set(re.findall(r'LamproomSpec\s*\{\s*id:\s*"([^"]+)"', disc.read_text(encoding="utf-8")))


COUNTS = re.compile(r"over ([\d,]+) lines and (\d+) tests between them")


def drifted(text: str, fresh: str) -> bool:
    """Whether the README says something `fresh` doesn't. Its line and test
    counts may lag: "over 380,000 lines" stays true as the suite grows, so
    they only count as drift once they are too high or a quarter behind."""
    old, new = COUNTS.search(text), COUNTS.search(fresh)
    if old and new:
        pairs = [(int(a.replace(",", "")), int(b.replace(",", ""))) for a, b in zip(old.groups(), new.groups())]
        if all(b * 3 / 4 <= a <= b for a, b in pairs):
            text = text[:old.start()] + new[0] + text[old.end():]
    return text != fresh


def problems(apps, config, beats, fresh: str) -> tuple[list[str], list[str]]:
    """(errors, warnings). Errors fail `build.py --check`; warnings are
    reported but need a person (a screenshot)."""
    errors, warnings = [], []
    if not (ROOT / "packages/gantry/.config/gantry/gantry.toml").is_file():
        errors.append("packages/gantry/.config/gantry/gantry.toml is missing")
    catalog = gantry_catalog_ids()
    for a in apps:
        for key in a.unknown:
            errors.append(f"{a.root.name}/suite.toml has {key}, which docs/bar/suite.py does not read")
        if not a.platforms:
            errors.append(f"{a.root.name}/suite.toml has no platforms; list where it builds today")
        if a.module not in config:
            errors.append(f"{a.root.name}/suite.toml names {a.module}, which is not in Gantry's layout")
        lamp_id = a.module.split("/", 1)[-1]
        if catalog and lamp_id not in catalog:
            errors.append(f"bar-anchor catalog.rs has no lamp spec for {lamp_id} ({a.name})")
        if a.hero.resolve() not in {(APPS / h).resolve() for h in HEROES.values()}:
            errors.append(f"apps.py does not draw {a.name}'s panel; add {a.hero.relative_to(APPS)} to HEROES")
        touched = any(
            a.module in b.set or getattr(b, "focus", None) == a.module or getattr(b, "click", None) == a.module
            for b in beats
        )
        if not touched:
            errors.append(f"story.py: no beat focuses or changes {a.module}, so the tour skips {a.name}")
        if not _hero_svg(a.root, a.hero).is_file():
            errors.append(f"{a.root.name} has no hero.svg beside {a.hero.relative_to(APPS)} or one directory up")
        if not checks_out_lf(a.root):
            errors.append(f"{a.root.name} has no .gitattributes with `* text=auto eol=lf`, so a Windows "
                          f"checkout turns its text CRLF and byte-for-byte tests fail there; copy waybill's")
    gantry_hero = APPS / "gantry/docs/assets/hero.svg"
    if not gantry_hero.is_file():
        errors.append("gantry/docs/assets/hero.svg is missing")
    have = {p.name for p in (ROOT / "packages").iterdir() if p.is_dir()}
    listed = packages_table()
    for p in sorted(have - listed):
        errors.append(f"README.md: packages/{p} has no row in the Packages table")
    for p in sorted(listed - have):
        errors.append(f"README.md: the Packages table lists {p}, which is not in packages/")
    pkgbuilds = APPS / "lamproom-pkgbuilds"
    for a in apps:
        if pkgbuilds.is_dir() and not (pkgbuilds / a.package / "PKGBUILD").is_file():
            errors.append(f"{a.root.name}/suite.toml names {a.package}, which is not in lamproom-pkgbuilds")
        if a.stow and a.stow not in have:
            errors.append(f"{a.root.name}/suite.toml stows {a.stow}, which is not in packages/")
    errors += retired_mentions(apps)
    text = README.read_text(encoding="utf-8")
    for name in ("bar-widgets", "bar-walkthroughs", "suite-summary", "suite"):
        if f"<!-- {name}:start -->" not in text or f"<!-- {name}:end -->" not in text:
            errors.append(f"README.md has lost its <!-- {name}:start --> / <!-- {name}:end --> markers")
    if drifted(text, fresh):
        errors.append("README.md is out of date with the bar or the apps; run python3 docs/bar/build.py")
    shot = screenshot(flatten(config, config.get("modules-right", [])))
    if shot:
        warnings.append(shot)
    all_heroes = {**{name: APPS / h for name, h in HEROES.items()}, "gantry": APPS / "gantry/docs/assets/hero.py"}
    e, w = hero_chrome(all_heroes)
    errors += e
    warnings += w
    return errors, warnings
