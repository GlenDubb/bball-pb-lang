# bball-pb-lang

This project is in two parts.
A language to describe basketball plays (designed movement of player and ball on a basketball court).
The visual animation of that ball and player movement based on plays described in that language.

## Setup

```bash
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements.txt   # Windows (.venv/bin/python elsewhere)
```

## Usage

```bash
python bball-pb-lang.py plays/highlow.play --gif --video
```

Output goes to `output/` (change with `-o`):

| Flag | Output |
|---|---|
| *(none)* or `-s/--png` | `highlow_s1.png`, `highlow_s2.png`, … one diagram per phase |
| `-g/--gif` | `highlow.gif` animated, pausing at the start of each phase |
| `-v/--video` | `highlow.mp4` |
| `-a/--animate` | every animation frame as a PNG in `highlow_frames/` |
| `--court` | the blank court with grid codes, `court.png` |
| `--check` | validate the play file only |

Other options: `-f N` frames per phase (default 20), `--scale 0.5` to shrink GIF/MP4 output, `--verbose`.
Colours, sizes and timing live in `bballpb/config.py`.

## The .play language

One action per line, **tab separated**. `#` starts a comment.

```
phase  entity  action  start_grid  [targets]  duration%  comment
s2     o1      pass    P11         [o2]       20         Pass to wing
s2     o1      cut     P11         [P19]      80         Relocate
s2     b1      passed_to P11       [o2]       100        Ball
```

- **phase**: `s1`, `s2`, … played in numeric order.
- **entity**: `o1`… offence (circles), `d1`… defence (squares), `b1`… a basketball.
- **start_grid / grid targets**: hex cell codes, row `A`–`Y` (baseline to half court) then column `0`–`30` (left to right). Run with `--court` to see them.
- **duration%**: the share of the phase the action takes. A player's actions in a phase run **one after another** in file order, so the pass above happens in the first 20% and the cut in the remaining 80%.

Players stay where they finished between phases, and appear from the start of the play at the first position they're given.

### Player actions

| Action | Targets | Drawn as |
|---|---|---|
| `cut` | `[grid]` | solid arrow |
| `cut:cw:N`, `cut:ccw:N` | `[grid]` | arrow curving clockwise / counter-clockwise, N = 1–3 (tighter) |
| `vcut` | `[grid,grid]` | V-shaped arrow through the first target |
| `dribble`, `dribble:cw:N`, `dribble:ccw:N` | `[grid]` | wavy arrow |
| `screen` | `[screen_grid,end_grid]` | line ending in a T-bar, then arrow to the end spot if different |
| `screen:slip` / `screen:ghost` / `screen:pop` | `[screen_grid,end_grid]` | screen variants (dashed exit / dashed approach / exit curving away from the hoop) |
| `pass` | `[player]` | dashed arrow |
| `pass:fake` | `[player]` | short dashed line ending in an X |
| `pass:read` | `[player,…]` | a look: the ball handler reads one or more passing options without passing yet. Shaded field-of-vision triangle covering the options |
| `shoot`, `wait` | `[]` | arc with starburst / hourglass |

### Ball actions

| Action | Target | Meaning |
|---|---|---|
| `with_player` | `[player]` | the ball is held by that player |
| `passed_to` | `[player]` | the ball leaves when the holder's `pass` row starts and reaches the player when this row's duration ends |
| `shot` | `[grid]` | the ball leaves when the holder's `shoot` row starts and lands when this row's duration ends |

The ball stays with its holder across phases.

Because the passer's row sets when the ball leaves and the ball row sets when it lands, a short
pass row lets the passer throw and move straight away, while a 100% ball row makes it a lead pass
that meets the receiver at the spot they reach at the end of the phase:

```
s2  o1  pass       P11  [o2]   10   Lead pass to the wing
s2  o1  cut        P11  [P15]  90   Relocate straight away
s2  b1  passed_to  P11  [o2]   100  Arrives with 2
```

## Development

```bash
.venv/Scripts/python -m pytest
.venv/Scripts/ruff check bballpb tests
```

Code lives in `bballpb/`: `parser.py` (the language), `court.py` (court and grid), `geometry.py` (paths),
`timeline.py` (who is where, when), `drawing.py`, `render.py`, `output.py` and `cli.py`.

See `IDEAS.md` for the roadmap.
