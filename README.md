# bball-pb-lang

This project is in two parts.
A language to decribe basketball plays (designed movement of player and ball on a basketball court).
The visual animation of that ball and player movement based on plays decribed in that language

## Setup

```bash
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements.txt   # Windows
```

## Usage

```bash
python bball-pb-lang.py -p highlow.play -a -g
```

- `-p` playbook file, `-a` generate animation frames (into `frames/`), `-g` build `playbook_animation.gif`, `-f N` frames per phase.
- Plays are tab-separated: `phase  player  action  start_grid  [target]  duration%  comment`. See `highlow.play` for an example.

See `IDEAS.md` for the roadmap.
