#!/usr/bin/env python3
"""Renders moments of the hero (or a widget strip, or any SVG) to PNG with
headless Chrome, to check a change without watching the whole loop.

    python3 docs/bar/preview.py 2.5 8 19.8          # hero at those seconds
    python3 docs/bar/preview.py --svg Pictures/bar/widgets/timetable.svg 0 2
    python3 docs/bar/preview.py --svg ~/Sites/waybill/docs/assets/hero.svg 3.6
    python3 docs/bar/preview.py --panel waybill asked ruled

`--panel APP LOOK...` draws looks of an app's panel alone, at 1:1 on a
dark backdrop, from the PANELS its herokit hero names (APP is a key of
apps.HEROES), to set beside a screenshot of the real drawer. PNGs go to
/tmp/bar-preview, or --out DIR.
"""

import argparse
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def chrome() -> str:
    for name in ("google-chrome-stable", "google-chrome", "chromium", "chromium-browser"):
        if shutil.which(name):
            return name
    raise SystemExit("preview.py needs Chrome or Chromium on PATH")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("times", nargs="+", help="seconds into the loop (with --panel: the looks)")
    ap.add_argument("--svg", default="Pictures/bar/hero.svg")
    ap.add_argument("--panel", metavar="APP", help="draw looks of APP's panel instead (its hero's PANELS)")
    ap.add_argument("--scale", type=float, default=1.0)
    ap.add_argument("--out", default="/tmp/bar-preview")
    args = ap.parse_args()
    if args.panel:
        return panels(args)
    args.times = [float(t) for t in args.times]
    src = (ROOT / os.path.expanduser(args.svg)).read_text(encoding="utf-8")
    head = src.split(">", 1)[0]
    w = float(head.split('width="')[1].split('"')[0])
    h = float(head.split('height="')[1].split('"')[0])
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    stem = Path(args.svg).stem
    # Chrome keeps its sockets in TMPDIR and its profile lock in the profile;
    # both need short paths, so neither follows a long TMPDIR (shot()).
    with tempfile.TemporaryDirectory(dir="/tmp") as tmp:
        for t in args.times:
            # Freeze every animation at t seconds.
            frozen = src.replace(
                "</style>",
                f".a {{ animation-delay: -{t}s !important; animation-play-state: paused !important; }}\n</style>",
                1,
            )
            svg = Path(tmp) / f"{stem}-{t}.svg"
            svg.write_text(frozen, encoding="utf-8")
            png = out / f"{stem}-{t:05.1f}.png"
            shot(svg, png, w, h, args.scale)
            print(png)


def panels(args):
    """Each look of an app's panel as its own PNG, at the panel's size."""
    import sys
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import apps
    from svgkit import Svg
    ns = apps.app(args.panel)
    looks = ns.get("PANELS")
    if not looks:
        raise SystemExit(f"preview.py: {apps.HEROES[args.panel]} has no PANELS; name its looks there "
                         "(docs/bar/README.md, App heroes)")
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    for key in args.times:
        if key not in looks:
            raise SystemExit(f"preview.py: {args.panel} has no look {key!r}; PANELS has {sorted(looks)}")
        d = looks[key]()
        svg = Svg(1.0)
        svg.add(f'<rect width="{d.w}" height="{d.h}" fill="#101215"/>{d.svg}')
        path = out / f"{args.panel}-{key}.svg"
        path.write_text(svg.render(d.w, d.h, f"{args.panel} {key}"), encoding="utf-8")
        png = out / f"{args.panel}-{key}.png"
        shot(path, png, d.w, d.h, args.scale)
        path.unlink()
        print(png)


def shot(svg: Path, png: Path, w: float, h: float, scale: float):
    """One PNG of `svg` at w x h. A fresh profile each time: a reused one
    makes Chrome try to restore the last session and hang."""
    env = {k: v for k, v in os.environ.items() if k != "TMPDIR"}
    profile = tempfile.mkdtemp(prefix="bp-", dir="/tmp")
    try:
        subprocess.run(
            [chrome(), "--headless=new", "--disable-gpu", "--hide-scrollbars", f"--user-data-dir={profile}",
             f"--force-device-scale-factor={scale}", f"--window-size={int(w)},{int(h)}",
             "--virtual-time-budget=3000", f"--screenshot={png}", svg.as_uri()],
            check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env=env, timeout=30,
        )
    finally:
        shutil.rmtree(profile, ignore_errors=True)


if __name__ == "__main__":
    main()
