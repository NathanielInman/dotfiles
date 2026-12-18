# The bar, drawn

The animation at the top of the main README and the strips in its widget
table are generated, not screenshots. `build.py` draws the waybar from the
real config, so the pills, the order, the padding and the colors match the
bar on the desk. The panels the bar opens are drawn by the apps themselves:
each app's README hero keeps its panel's code where this build can run it.
The apps' own heroes draw the same bar and the same drawer chrome through
[herokit](#app-heroes-herokit), so every picture in the suite shows one desk.

```sh
python3 docs/bar/build.py                  # writes Pictures/bar/ and the README's generated parts
python3 docs/bar/build.py --check          # writes nothing; says what has drifted
python3 docs/bar/build.py --heroes         # redraws every app's README hero in its own checkout
python3 docs/bar/preview.py 2.5 19.8       # PNGs of the hero at those seconds
python3 docs/bar/preview.py --svg Pictures/bar/widgets/timetable.svg 0 2
```

Needs Python with fontTools, the `ttf-jetbrains-mono-nerd` package (the
bar's glyphs are a subset of JetBrains Mono Nerd Font, embedded in each
SVG), and the apps checked out beside dot-files (`~/Sites/roundhouse` and so
on; `BAR_APPS=<dir>` points somewhere else). `preview.py` also needs
Chrome or Chromium. Set `BAR_FONT` to use another font file.

## What comes from where

| Input | Gives |
|---|---|
| `packages/waybar/.config/waybar/config.jsonc` | The pills (each group, or a module on its own), the module order, the drawer group and which side it opens to, the bar's height, margins and spacing, the workspace glyphs and the window title rewrites. |
| `packages/waybar/.config/waybar/style.css` | The font size, the pill color and border, each module's padding, and every color: `#custom-timetable.soon` colors the clock in its `soon` state, the same rule waybar uses. A class with an `animation` pulses. |
| [`widgets.py`](widgets.py) | What each module prints in each state, its name and the sentence in the README table. |
| [`story.py`](story.py) | The hero's timeline: camera moves, clicks, state changes, panels opening, captions. |
| [`apps.py`](apps.py) | The panels: Roundhouse's drawer, Switchyard's board, Signal Box and broker's request window, Tannoy's player, Logbook's drawer, Timetable's drawer, Tablet's drawer, Waybill's drawer and Layover's drawer, each drawn by the app's own `hero.py`. |
| Each app's `suite.toml` ([`suite.py`](suite.py)) | The README's counts and list of the suite, the suite table (what each lamp shows, what the app replaced, its language, Arch package and stow package) and the install steps. It sits beside the app's `hero.py`. |
| [`scenes.py`](scenes.py) | Which states of each panel the tour shows, which module each springs out of, and the Telegraph popup. |
| [`svgkit.py`](svgkit.py) | The embedded font, the SVG builder and its keyframes. |
| [`bar.py`](bar.py) | The bar itself: config.jsonc, style.css and widgets.py read once and laid out for any states over time. `build.py` and herokit both draw it. |
| [`herokit/`](herokit) | What every app hero draws with: the canonical desk and the real bar, bar-anchor's look read from its source, the drawer widgets, the camera and the open motion. |

The desktop is 1920x1080, so the bar is drawn at waybar's real 15px on a
screen it fits; the camera zooms in to a module or frames an open panel.

## Keeping the README honest

The README's counts, its list of the suite, the widget table and the suite
section are all written by `build.py`, so nothing in them is typed by hand.
`build.py --check` writes nothing and says, one line each, where the repo
has drifted from the bar and the apps:

- a module that runs `<app> bar` with no `suite.toml` for it, or a
  `suite.toml` whose module is not in the bar;
- a module that prints a program's own words (its `exec`) with no
  `max-length`: waybar widens past the screen to fit a long one, and the
  rest of the bar goes with it;
- `fixed-center` left on (waybar's default): it caps each side at half
  the bar, so the right side's words shrink to "..." past the middle even
  with the left side nearly empty, which the overlap check can't see;
- an app whose panel `apps.py` doesn't draw, or that no beat in `story.py`
  clicks or changes;
- an app with no `.gitattributes` holding `* text=auto eol=lf`: a Windows
  runner checks text out as CRLF, so tests that read files byte for byte
  pass on Linux and fail there;
- a directory in `packages/` with no row in the Packages table;
- an app whose Arch package is not in `lamproom-pkgbuilds`;
- a script or program an app replaced (its `retired` list) still named in
  the README or `docs/`, outside a line that says it was replaced;
- a README that `build.py` would write differently;
- an app hero on herokit that still draws its own bar geometry, pills,
  font stack or panel colors (an error), and, as a warning, an app hero
  not on herokit yet;
- and, as a warning only, a desktop screenshot older than the bar's modules.

It runs before each commit once a clone turns the hook on
(`git config core.hooksPath .githooks`; `rebuild/` does it), and each night
at 03:30 as Switchyard's `readme-drift` task (`tasks.d/checks.toml` in the
`switchyard` package). A failed run lights the board, and Switchyard's
`on_finish` hook opens a Waybill alarm that the next green run closes.

Each app's `suite.toml` also lists its `platforms` (where it builds today)
and `planned` (where a port still has to take it); the suite table shows
both, and `--check` wants every app to name its platforms. Each app's own
`.githooks/pre-push` builds every platform it lists, and at 04:00 the
`platform-sweep` task runs all of them through `scripts/check-platforms.sh`,
for the builds that got pushed past a hook.

## Adding an app

Give the app a `suite.toml` beside its `hero.py` (copy one from a sibling:
name, repo, language, its module, the lamp in a sentence, what it retired,
its Arch package, its stow package and what to run after installing), give it
a recipe in [Lamproom/pkgbuilds](https://github.com/Lamproom/pkgbuilds), add its hero to `HEROES` in
`apps.py`, then add its widget and its beats as below. `--check` names
whatever is still missing.

## Adding a widget

1. Add the module to the bar as usual (`config.jsonc`, `style.css`, its
   script). `build.py` now stops and names the module it does not know.
2. Add an entry to `WIDGETS` in `widgets.py`, keyed by the module's name in
   `config.jsonc`:

   ```python
   "custom/weather": Widget(
       "Weather",
       "Today's forecast from wttr.in. Click for the week.",
       f"{WAYBAR}/scripts/weather.sh",
       states={
           "clear": State(" 18°", "clear"),
           "rain": State(" 11°", "rain"),
       },
       default="clear",
   ),
   ```

   A state's text is exactly what the script prints (an empty string hides
   the module, as in waybar), and its class is the one the script sets, so
   the color comes from `style.css`. `tail` is text drawn after it in the
   module's own color (Timetable's date and time), and `art` names a cover
   for the media pill. Write glyphs as `\u` escapes so the file stays
   readable in any editor. `ticking()` makes a counting timer. An entry
   with an empty sentence gets no strip or table row (the drawer's arrow,
   Tannoy's cover).
3. Optionally give it a moment in the hero: add beats to `BEATS` in
   `story.py` (and widen `LOOP` if the story gets longer). A beat can zoom
   the camera to the module, click it, change states and show a caption.
   Put it where the module sits in the bar: the tour runs left to right, and
   `build.py` stops at a click or a panel that goes back. A ring at the top
   left fills once over the loop, so a viewer sees how far along it is.
   Keep the camera to one move per app: frame the panel
   (`camera="panel:weather"`) before its lamp changes and stay there.
   A caption fades in and out on its own, never across another: it cuts to
   one that follows straight on, and leaves with its panel or before the
   camera moves. `build.py` stops if it has too little time to be read, if it
   starts while the camera moves, or if two clicks leave the cursor no time
   to travel.
   Every module must be back in its default state by the end of the loop;
   `build.py` says which one is not. It also stops if a state's text is
   long enough to push the bar's right side into its left.
4. Run `build.py`, look at a few moments with `preview.py`, and commit the
   changed files under `Pictures/bar/` with the README.

## Panels

A beat opens a panel with `open=("tannoy", "song")`, switches it with
`look=("tannoy", "podcast")`, and closes it with `close="tannoy"`. A click
on `"tannoy:chip:Chrome"` lands on a spot the app's own hero names; the
build says which spots a look has when one is wrong. `camera="panel:tannoy"`
frames the panel (open, or opening at that beat) with room for a caption.

Each app's `hero.py` keeps its panel above a line that reads
`# ---- end of the panel ----`, and `apps.py` runs only that part. So a
change to an app's interface goes into its own hero first, and this tour
picks it up on the next build. To show a new state, add a function to
`apps.py` if the app's panel needs one, then a key in `scenes.LOOKS`.

## Scenes

Some beats trigger effects that are not a module or a panel:

- `type`: dictated words appear in the editor.
- `toast` / `toast-dismiss`: a Telegraph popup slides in at the top
  right, styled as Telegraph's `crates/telegraph-board/src/style.css`
  draws one, and out.
- `lights-on` / `lights-off`: the room warms up with the key lights.

A drawer group opens and closes like a module changes state:
`set={"group/desk-drawer": "open"}`, usually with a `hover` on its arrow.

## App heroes (herokit)

Each app's README hero (`docs/assets/hero.py`, Signal Box's
`artwork/hero/hero.py`) is a story on one desk: the suite's Tuesday
afternoon, under the real bar, with the app's drawer opening out of its
own lamp. [`herokit/`](herokit) gives every hero the same bar, the same
drawer chrome and the same motion, so a change to the bar's config, to
bar-anchor's look or to an app's stylesheet reaches every hero on its
next build. Waybill's [hero.py](https://github.com/Lamproom/waybill/blob/main/docs/assets/hero.py)
is the worked example.

### Using it

```python
import os, sys
sys.dont_write_bytecode = True  # leave no __pycache__ in dot-files
if "herokit" not in sys.modules:  # dot-files' build.py has it loaded already
    sys.path.insert(0, os.path.join(os.environ.get("DOT_FILES", os.path.expanduser("~/Sites/dot-files")), "docs/bar"))
import herokit as kit
```

The kit reads dot-files beside the app (`DOT_FILES=<dir>` for another
checkout) and bar-anchor beside dot-files (`BAR_APPS=<dir>`, as for
`apps.py`). When `build.py` runs a hero's panel it has already loaded its
own copy, so the tour and the panel always share one kit.

A hero file has two halves, split by the `# ---- end of the panel ----`
line that `apps.py` looks for:

- Above it, the panel: a `kit.Look` with the app's stylesheet, a function
  that builds each state of the drawer as a `kit.Panel` and returns a
  `kit.Drawn`, the states the stories show, a `PANELS` dict naming each
  look (`{"asked": lambda: panel(ASKED)}`, for `preview.py --panel`), and
  whatever `apps.py` calls (Waybill keeps `draw_drawer(desk)` returning
  `(svg, height, spots)` and `center(spot)`, so its entry in `apps.py`
  did not change).
- Below it, the story: a `kit.Hero`, the app's own windows, the panel's
  openings, the clicks, and `hero.render()` written to `hero.svg`.

### The canonical desk

Every hero shows the moment the suite's hero rests on: a 1920x1080 desk
with the Nord gradient wallpaper and its frost haze, and the bar in the
states `widgets.py` gives as defaults. Today that is Tue Nov 10 at 14:32
with Timetable's `free until 15:00`, Tannoy playing Marlow Fen, Paper
Lanterns with its cover, workspaces 1 to 4 with Chrome, Slack, T3 Code and
Neovide beside kitty (4 active), the window title `~/Sites/ledger`, every
lamp at rest (Signal Box with 6 live grants), the volume at 42% on the
speakers, the mouse at 80%, Steam and the tray. Nothing here is typed by
the hero: change a default in `widgets.py` and every hero follows.

`kit.modules()` gives each module's box on that desk, `(x, y, w, h)`;
`kit.modules({"custom/waybill": "needs"})` gives the boxes with a state
changed (a wider module pushes its neighbours, as in waybar).

### State overrides

`kit.Hero(loop, still, alt, changes={...})` changes modules over the loop,
by their names in `config.jsonc` and their states in `widgets.py`:

```python
hero = kit.Hero(13.0, 3.6, ALT, changes={"custom/waybill": [(1.2, "needs"), (4.9, "calm")]})
```

A state must be one `widgets.py` already has: the bar in a hero is the
real bar, so a new state (Tannoy on another song, a Timetable moment) goes
into `widgets.py` first, where the suite's hero and the widget table see
it too. A drawer group (`group/desk-drawer`) takes `"open"` or `"closed"`.
Layover's, Daypress's and Concourse's lamps wait in that drawer while they
are quiet and show in their own pill otherwise. Both halves follow the one
name (`"custom/layover"`), so a story only sets its state, and opens the
drawer with a `hover` on `custom/desk-handle` before it clicks a quiet one.
Each module must end the loop in the state it starts in, so the loop has
no seam. The kit stops and says which module breaks either rule.

`hero.module(name, t)` is a module's `(x, w)` at `t` and
`hero.anchor(name, t)` its middle: where a click on it lands and where
its panel springs from.

### The camera and the canvas

Every app hero is 1200x675 (16:9, the desk's shape). The bar is never
redrawn smaller or shortened: the camera shows a crop of the real desk,
`kit.View(x, y, w)` being `w` desk pixels across from `(x, y)`, so the
bar's left end, say, can fall outside the picture but what shows is
waybar's own layout. A view is at most 1200 desk pixels across
(`kit.MIN_ZOOM` = 1): GitHub shows a README hero about 880 px wide, which
puts the bar's 15 px text at 11 px or more. `kit.frame(x0, y0, x1, y1)`
fits a box with a margin, and `hero.view(v, t)` moves the camera at `t`
(0.7 s, eased) for a hero that travels.

While the bar is in the picture, a resting view's left and right edges
fall in the gaps between pills (or at the desk's edge), through every
state the loop shows. `render()` sees to it: an edge that would cut a pill
slides to the nearest clear gap, up to 80 px, so a new module in the bar
doesn't break the heroes. It stops, and says what to move, when no gap is
near enough or when the slide would cut a window or drawer the view showed
whole.

A change to the bar changes every app's hero. `build.py --check` (the
pre-commit hook) draws them all, fails on one that no longer builds and
warns about the ones that show an older bar; `build.py --heroes` redraws
those, and each repo commits its own `hero.svg`.

### The drawer

`kit.Look(app_css=APP / "crates/<board>/src/style.css")` reads
bar-anchor's `src/palette.rs` (the `@ba_` tokens and the panel's alpha)
and `src/look.css`, then the app's own stylesheet, and resolves a
widget's style the way GTK does: selectors with descendants, classes and
pseudo-classes, specificity, source order, inheritance, and, above all,
provider priority (the app's stylesheet beats look.css whatever the
specificity, so Waybill's `.lamp { font-size: 11px }` wins over
`.header .lamp`). What both leave to GTK (a plain button's padding and
minimum height) comes from GTK 4's default theme (`THEME` in
`herokit/look.py`). `look.style("window.drawer", "box.panel",
"button.act.pick")` returns the computed style when a hero needs a raw
value; `look.token("caution")` a palette color.

The widgets build a panel the way the app builds its drawer, node for
node, and lay it out like a GTK box (natural widths, hexpand, minimums,
ellipsizing and word wrapping in the embedded font's real advances and
Pango's line height):

| herokit | bar-anchor / GTK |
|---|---|
| `kit.Panel(look, app, width, children, spacing)` | the `.panel` box in `window.drawer.<app>`, with look.css's shadow |
| `kit.header(brand, sub=, status=, chip=, extra=[...])` | `widgets::Header` (lamp, brand over sub, chip, then what the app appends) |
| `kit.tabs(items, active)` | `widgets::Tabs` (items as names or `(name, count, alert)`; spots `tab:<name>`) |
| `kit.footer(hints=[(key, what)])`, `text=`, `toast=` | `widgets::Footer` |
| `kit.notice(text, tone)`, `offline=True` | `widgets::Notice` |
| `kit.Spark(values, width=, height=, status=, slots=)` | `widgets::Spark` |
| `kit.Meter(value, top, status=)` | `widgets::meter` |
| `kit.lamp`, `kit.chip`, `kit.badge`, `kit.key_badge`, `kit.hint`, `kit.section` | `.lamp`, `.header .chip`, `.badge`, `widgets::key_badge`, `.hint`, `.section` |
| `kit.tile`, `kit.row`, `kit.well`, `kit.strip`, `kit.actions`, `kit.menu` | `.tile`, `.row`, `.well`, `.strip`, `.actions` buttons, `.menu` |
| `kit.Label`, `kit.HBox`, `kit.VBox`, `kit.Button`, `kit.Space` | `gtk::Label` (spans for markup colors, `wrap`, `lines`, `ellipsize`, `max_chars`), `gtk::Box`, `gtk::Button` |

Any widget takes CSS classes (`"act pick"`, `":selected"` for a state),
`hexpand`, `halign`, `valign`, `size=(w, h)` (`set_size_request`) and
`spot="name"`, which records its box for the story to click.
`Panel.draw()` returns a `kit.Drawn`: the SVG in the panel's own
coordinates, its size and its spots.

Text in a panel is set in the embedded JetBrains Mono Nerd Font, like the
bar, so a hero looks the same on every OS. (The desk itself sets the bar
and the drawers in PragmataPro, which can't be embedded; JetBrains Mono is
the free stand-in everywhere.)

### Motion

`hero.panel(anchor, [(t, drawn), ...], t_open, t_close)` places a drawer
as bar-anchor's `place.rs` does for a bottom bar (centered on the anchor,
10 px from the screen's sides, 8 px above the bar, a taller look growing
upward) and opens it with `motion.rs`'s panel spring: the panel unfolds
out of the anchor (a clip from 45% of its size, never a scaled panel),
rises 26 px and fades in over the same spring (stiffness 340, damping 24),
its shadow coming in as it lands; it closes with the 170 ms ease. Looks
swap in place with a cut, and nothing of a panel paints on the bar's strip
(Hyprland reserves it). The tour's panels move the same way. A panel is drawn
opaque: the desk blurs what is behind one, which a picture can't.
For a change that snaps, put two points `svgkit.CUT` apart: they step, with no
blend between them. The returned `Placed` gives a spot's point at a time
(`drawer.point("option:0", t)`), `hero.click(t, target)` moves the cursor
there with a ripple (a module also gets waybar's hover), and
`hero.press(drawer, spot, t)` flashes a button under the click. Rows do
not stagger in (Roundhouse and Switchyard's drawers do; a hero that wants
it still has to draw it).

`hero.window(x, y, w, h, title)` draws a window with the suite hero's
chrome; its contents go through `hero.svg.text(...)` in desk coordinates.
`hero.render()` draws the ring that fills once over the loop in the top left
corner (keep text out of the first 43 px each way) and returns the finished
SVG: pure CSS animation, so GitHub plays it in an `<img>`, and a still at
`still` for reduced motion.

### Checking a hero against its drawer

A hero's panel should be the real drawer, not a drawing of it. Render the
drawer headless and set it beside the kit's panel:

```sh
mkdir -p /tmp/check/cfg/bar-anchor
# The drawer in the kit's font, so the two line up glyph for glyph.
echo 'window.drawer { font-family: "JetBrainsMono Nerd Font Propo", monospace; }' > /tmp/check/cfg/bar-anchor/style.css
gtk4-broadwayd :9 &
XDG_CONFIG_HOME=/tmp/check/cfg GDK_BACKEND=broadway BROADWAY_DISPLAY=:9 waybill-board --drawer --shot /tmp/check/real.png
python3 docs/bar/preview.py --panel waybill asked --out /tmp/check
magick /tmp/check/real.png /tmp/check/waybill-asked.png +append /tmp/check/side.png
```

Each board has its own way to a screenshot (`--shot`, `--render`,
`--demo`; see its README). To show the hero's exact state rather than the
demo's, give the real app the hero's data: for Waybill, a scratch
Taskwarrior list (`TASKRC` pointing at a taskrc whose `data.location` is
scratch, and the same `XDG_CONFIG_HOME` with a `waybill/config.toml`)
holding the hero's tasks, filed with the real commands (`waybill add`,
`waybill ask`, `waybill rule`). Waybill's hero matched the real drawer's
height to the pixel in both states, and a difference image
(`magick a.png b.png -compose difference -composite`) showed only glyph
antialiasing. What the hero's words say (tallies, sort order, the line a
click flashes) comes from that run or from the app's source, never from
memory. Delete the scratch folder after.
