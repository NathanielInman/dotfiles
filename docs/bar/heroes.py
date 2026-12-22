"""The apps' own README heroes, held to the bar.

Every app hero draws the real bar through herokit, so a change to the bar
changes seventeen pictures in seventeen repos (the 16 apps plus Gantry).
`build.py --check` runs each one's hero.py without writing anything and says
which no longer build (an error: the change to the bar broke it) and which
show an older bar (a warning). `build.py --heroes` redraws them all in their
checkouts, for each repo to commit.
"""

import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path

from apps import APPS, HEROES

ALL_HEROES = {**HEROES, "gantry": "gantry/docs/assets/hero.py"}

HERE = Path(__file__).resolve().parent

# Runs hero.py (argv 1) as it runs by hand, but hands its hero.svg to stdout
# instead of the disk: the path on the first line, the picture after it.
RUNNER = """
import pathlib, runpy, sys
write, stdout = pathlib.Path.write_text, sys.stdout
sys.stdout = sys.stderr
def catch(self, data, *args, **kw):
    if self.name != "hero.svg":
        return write(self, data, *args, **kw)
    stdout.write(f"{self.resolve()}\\n{data}")
    return len(data)
pathlib.Path.write_text = catch
hero = sys.argv[1]
sys.path.insert(0, str(pathlib.Path(hero).parent))
sys.argv = [hero]
runpy.run_path(hero, run_name="__main__")
"""


@dataclass
class Drawn:
    name: str
    path: Path | None = None  # the hero.svg it would write
    svg: str = ""
    error: str = ""

    @property
    def stale(self) -> bool:
        return not self.error and (not self.path.exists() or self.path.read_text(encoding="utf-8") != self.svg)


def draw(name: str) -> Drawn:
    env = {**os.environ, "DOT_FILES": str(HERE.parents[1]), "BAR_APPS": str(APPS), "PYTHONIOENCODING": "utf-8"}
    try:
        res = subprocess.run([sys.executable, "-B", "-c", RUNNER, str((APPS / ALL_HEROES[name]).resolve())],
                             capture_output=True, encoding="utf-8", env=env, timeout=60)
    except subprocess.TimeoutExpired:
        return Drawn(name, error="still drawing after 60 s")
    if res.returncode or "\n" not in res.stdout:
        said = res.stderr.strip().splitlines()
        return Drawn(name, error=said[-1] if said else "it wrote no hero.svg")
    path, svg = res.stdout.split("\n", 1)
    return Drawn(name, Path(path), svg)


def draw_all() -> list[Drawn]:
    """Every app's hero as it would be drawn now. A hero that is not checked
    out is left out (apps.py says so when the tour needs it)."""
    names = [n for n, h in ALL_HEROES.items() if (APPS / h).exists()]
    with ThreadPoolExecutor(8) as pool:
        return list(pool.map(draw, names))


def problems() -> tuple[list[str], list[str]]:
    """(errors, warnings) for `build.py --check`."""
    drawn = draw_all()
    errors = [f"{ALL_HEROES[d.name]} no longer builds with this bar: {d.error}" for d in drawn if d.error]
    stale = [d.name for d in drawn if d.stale]
    warnings = [f"the README heroes of {', '.join(stale)} show an older bar; run python3 docs/bar/build.py --heroes "
                "and commit each hero.svg"] if stale else []
    return errors, warnings


def redraw() -> int:
    """Writes every stale hero.svg; returns the exit code."""
    failed = 0
    for d in draw_all():
        if d.error:
            failed = 1
            print(f"error: {ALL_HEROES[d.name]}: {d.error}", file=sys.stderr)
        elif d.stale:
            d.path.write_text(d.svg, encoding="utf-8")
            print(f"redrew {d.path.relative_to(APPS.resolve())}")
    return failed
