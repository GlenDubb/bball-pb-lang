# bball-pb-lang — Ideas & Future Work

## Output & Media

- **MP4 Video Output** — Replace animated GIF as the primary output format. MP4 offers smaller file sizes, better color depth (no 256-color limit), and broader playback support. The `--video` flag already exists but only writes a single phase; extend it to handle multi-phase plays with inter-phase pauses like the GIF path does.
- **Resolution / Quality Options** — Allow configurable output resolution (e.g. 720p, 1080p) and frame rate via CLI flags or `config.py`.
- **SVG / Vector Export** — Export individual phase diagrams as SVG for use in documents, presentations, and print.

## Web-Based GUI Editor

- **Interactive Court Editor** — Browser-based UI (React + Canvas/SVG) where coaches can drag players, draw cuts/screens/passes visually, and see the `.play` file generated automatically.
- **Live Preview** — Real-time animated preview in the browser as the play is built, eliminating the render-then-view cycle.
- **Play Library / Save & Load** — Save plays to local storage or a backend, organize into playbooks, tag and search.
- **Shareable Links** — Encode a play into a URL so it can be shared and opened directly in the editor.
- **Export from GUI** — One-click export to MP4, GIF, PNG, SVG, or `.play` file from the web UI.

## Language & Parser

- **Defensive Player Actions** — Add support for defensive player movement, positioning, and assignments (e.g. `d1 guard o2`, `d3 help`).
- **Conditional / Read Actions** — Express "if/then" reads (e.g. "if defender goes over the screen, cut backdoor; otherwise, pop").
- **Named Plays & Includes** — Allow naming a play (`play: Horns Flare`) and including/referencing sub-plays or common setups.
- **Full-Court Support** — Extend the court model and grid to support full-court plays (press breaks, transition).
- **Timing & Tempo** — Richer timing model beyond `duration%` — e.g. absolute seconds, sync points between players.
- **Formal Grammar / LSP** — Define a formal grammar (PEG / ANTLR) for the `.play` format and build a Language Server Protocol implementation for IDE syntax highlighting, autocomplete, and validation.

## Visualization & Animation

- **Curve Tightness Improvements** — Increase curve strength gradient for `cw`/`ccw` levels so level 3 produces visibly tighter arcs than level 1.
- **Curved Player Movement** — Players should follow the actual Bezier curve path during animation for `cut:cw:X` and `cut:ccw:X`, not move in straight lines.
- **Playback Controls** — Frame-by-frame step, play/pause, speed slider, and phase jump when viewing animations.
- **Trail / Ghost Effect** — Show a fading trail or ghost images behind moving players to convey motion on static diagrams.
- **Defensive Player Icons** — Distinct visual style for defensive players (currently squares; consider X markers or different shapes for clarity at small sizes).
- **Court Orientation** — Option to render from different perspectives (sideline, baseline, full-court top-down).
- **Phase Labels / Annotations** — Overlay phase names, play titles, and coach notes on the output.

## Code Quality & Architecture

- **Refactor Main File** — `bball-pb-lang.py` is ~2,300 lines. Split into modules: `court.py`, `drawing.py`, `parser.py`, `animation.py`, `cli.py`.
- **Unit Tests** — Add tests for the parser, grid-to-coordinate conversion, and drawing functions.
- **CI / Linting** — Set up a basic CI pipeline with linting (ruff/flake8) and test runs.

## Stretch Goals

- **3D Court View** — Render plays in a 3D perspective using Three.js or similar.
- **Play Comparison** — Side-by-side or overlay view to compare two variations of a play.
- **Import from Video** — Use pose estimation / tracking to extract player positions from game film and generate `.play` files.
- **Mobile App** — Lightweight mobile viewer/editor for on-court use.
