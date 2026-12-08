"""Parser for .play files.

Each non-comment line is tab separated:
    phase  entity  action  start_grid  [targets]  duration%  comment

phase:    s1, s2, ...
entity:   o1.. (offence), d1.. (defence), b1.. (basketball)
targets:  grid codes and/or player labels in square brackets, e.g. [K14,L16] or [o2]
duration: percentage of the phase this action takes; a player's actions in a
          phase run one after another in file order.
"""

import re

GRID_RE = re.compile(r'^[A-Y]\d+$')
PLAYER_RE = re.compile(r'^[od]\d+$')
ENTITY_RE = re.compile(r'^[odb]\d+$')
PHASE_RE = re.compile(r'^s\d+$')

CURVE_LEVELS = [f'{d}:{lvl}' for d in ('cw', 'ccw') for lvl in (1, 2, 3)]
CURVED_CUTS = [f'cut:{c}' for c in CURVE_LEVELS]
CURVED_DRIBBLES = [f'dribble:{c}' for c in CURVE_LEVELS]


def is_grid(target):
    return bool(GRID_RE.match(target))


def is_player(target):
    return bool(PLAYER_RE.match(target))


class PlaybookParser:
    """Parser for basketball playbook files."""

    SINGLE_GRID_ACTIONS = ['cut', 'dribble'] + CURVED_CUTS + CURVED_DRIBBLES
    TWO_GRID_ACTIONS = ['vcut', 'screen', 'screen:slip', 'screen:ghost', 'screen:pop']
    PLAYER_TARGET_ACTIONS = ['pass', 'pass:fake']
    MULTI_PLAYER_TARGET_ACTIONS = ['pass:read']
    LOOK_ACTIONS = ['look']
    EMPTY_TARGET_ACTIONS = ['shoot', 'wait']

    VALID_ACTIONS = (SINGLE_GRID_ACTIONS + TWO_GRID_ACTIONS + PLAYER_TARGET_ACTIONS
                     + MULTI_PLAYER_TARGET_ACTIONS + LOOK_ACTIONS + EMPTY_TARGET_ACTIONS)

    BASKETBALL_PLAYER_TARGET_ACTIONS = ['with_player', 'passed_to']
    BASKETBALL_GRID_TARGET_ACTIONS = ['shot']
    BASKETBALL_ACTIONS = BASKETBALL_PLAYER_TARGET_ACTIONS + BASKETBALL_GRID_TARGET_ACTIONS

    def __init__(self):
        self.plays = {}
        self.errors = []

    def parse_file(self, filename):
        """Parse a playbook file. Returns the plays, or None if there were errors."""
        try:
            with open(filename, 'r', encoding='utf-8') as f:
                text = f.read()
        except OSError as e:
            self.errors.append(f"Error opening file: {e}")
            return None
        return self.parse_text(text)

    def parse_text(self, text):
        """Parse playbook text.

        Returns {phase: {entity: [action, ...]}} with phases in numeric order,
        or None if there were errors (see get_errors()).
        """
        self.plays = {}
        self.errors = []
        for line_number, line in enumerate(text.splitlines(), start=1):
            if '#' in line:
                line = line[:line.index('#')]
            if not line.strip():
                continue
            self._parse_line(line_number, line)

        for phase, players in self.plays.items():
            for player, actions in players.items():
                total = sum(a['duration'] for a in actions)
                if total > 100:
                    self.errors.append(f"Phase {phase}, Player {player}: Total duration percentage exceeds 100% ({total}%)")

        self.plays = dict(sorted(self.plays.items(), key=lambda kv: int(kv[0][1:])))
        return self.plays if not self.errors else None

    def _parse_line(self, line_number, line):
        def error(msg):
            self.errors.append(f"Line {line_number}: {msg}")

        columns = line.strip().split('\t')
        if len(columns) < 6:
            return error(f"Not enough columns. Expected at least 6 tab-separated columns, got {len(columns)}")

        phase, entity, action, start_grid, target_str, duration_str = columns[:6]
        comment = columns[6] if len(columns) > 6 else ""

        if not PHASE_RE.match(phase):
            return error(f"Invalid phase label '{phase}'. Expected format 's' followed by a positive integer.")
        if not ENTITY_RE.match(entity):
            return error(f"Invalid player/ball label '{entity}'. Expected 'o' or 'd' (players) or 'b' (basketballs) "
                         "followed by a positive integer.")

        is_ball = entity.startswith('b')
        if is_ball and action not in self.BASKETBALL_ACTIONS:
            return error(f"Invalid basketball action '{action}'. Must be one of {', '.join(self.BASKETBALL_ACTIONS)}")
        if not is_ball and action not in self.VALID_ACTIONS:
            return error(f"Invalid player action '{action}'. Must be one of {', '.join(self.VALID_ACTIONS)}")

        if not is_grid(start_grid):
            return error(f"Invalid start grid '{start_grid}'. Expected format letter A-Y followed by a number.")

        if not (target_str.startswith('[') and target_str.endswith(']')):
            return error(f"Invalid target format '{target_str}'. Must be enclosed in square brackets.")
        inner = target_str[1:-1]
        targets = [t.strip() for t in inner.split(',')] if inner.strip() else []

        target_error = self._check_targets(is_ball, action, targets)
        if target_error:
            return error(target_error)

        try:
            duration = int(duration_str)
        except ValueError:
            return error(f"Invalid duration percentage '{duration_str}'. Must be an integer.")
        if not 0 <= duration <= 100:
            return error(f"Duration percentage must be between 0 and 100, got {duration}")

        self.plays.setdefault(phase, {}).setdefault(entity, []).append({
            'action': action,
            'start_grid': start_grid,
            'targets': targets,
            'duration': duration,
            'comment': comment,
            'line': line_number,
        })

    def _check_targets(self, is_ball, action, targets):
        """Return an error message if targets don't suit the action, else None."""
        if is_ball:
            if action in self.BASKETBALL_PLAYER_TARGET_ACTIONS:
                if len(targets) != 1 or not is_player(targets[0]):
                    return f"Basketball action '{action}' requires exactly one player label target."
            elif action in self.BASKETBALL_GRID_TARGET_ACTIONS:
                if len(targets) != 1 or not is_grid(targets[0]):
                    return f"Basketball action '{action}' requires exactly one grid code target."
            return None

        if action in self.SINGLE_GRID_ACTIONS:
            if len(targets) != 1 or not is_grid(targets[0]):
                return f"Action '{action}' requires exactly one grid code target."
        elif action in self.TWO_GRID_ACTIONS:
            if len(targets) != 2 or not all(is_grid(t) for t in targets):
                return f"Action '{action}' requires exactly two grid code targets."
        elif action in self.PLAYER_TARGET_ACTIONS:
            if len(targets) != 1 or not is_player(targets[0]):
                return f"Action '{action}' requires exactly one player label target."
        elif action in self.MULTI_PLAYER_TARGET_ACTIONS:
            if len(targets) < 2 or not all(is_player(t) for t in targets):
                return f"Action '{action}' requires at least two player label targets."
        elif action in self.LOOK_ACTIONS:
            if not targets or not all(is_player(t) for t in targets):
                return f"Action '{action}' requires one or more player label targets."
        elif action in self.EMPTY_TARGET_ACTIONS:
            if targets:
                return f"Action '{action}' must have empty target []."
        return None

    def get_errors(self):
        """Return any errors encountered during parsing."""
        return self.errors
