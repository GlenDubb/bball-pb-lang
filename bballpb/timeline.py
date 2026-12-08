"""Where every player and ball is at any moment of a play.

Time within a phase runs from 0.0 to 1.0. Each player's actions in a phase
run one after another, each taking its duration% of the phase. Players keep
their positions between phases, and are shown from the start of the play at
the first position they are given.
"""

from dataclasses import dataclass, field

from loguru import logger

from . import config
from .geometry import action_path, lerp, point_along
from .parser import is_grid


@dataclass
class Segment:
    """One player action placed on the phase's time axis."""
    action: dict
    t0: float
    t1: float
    path: list  # pixel points the player follows
    catch_t: float = None  # for a pass: when the ball reaches the receiver

    @property
    def end(self):
        return self.path[-1]


@dataclass
class BallEvent:
    kind: str           # 'with' | 'pass' | 'shot'
    t0: float
    t1: float
    receiver: str = None  # player label for 'with' / 'pass'
    target: tuple = None  # pixel position for 'shot'
    origin: tuple = None  # pixel position the ball leaves from if nobody holds it


@dataclass
class BallState:
    holder: str = None   # player holding the ball
    at: tuple = None     # resting position when nobody holds it

    @property
    def visible(self):
        return self.holder is not None or self.at is not None


@dataclass
class PhasePlan:
    label: str
    actions: dict                     # entity -> [action dict] (as parsed)
    start: dict                       # player -> position at phase start
    segments: dict = field(default_factory=dict)  # player -> [Segment]
    ball_start: dict = field(default_factory=dict)  # ball -> BallState
    ball_events: dict = field(default_factory=dict)  # ball -> [BallEvent]
    hand_offset: tuple = (0, 0)

    def player_pos(self, player, t):
        pos = self.start[player]
        for seg in self.segments.get(player, []):
            if t < seg.t0:
                return pos
            if t < seg.t1:
                return point_along(seg.path, (t - seg.t0) / (seg.t1 - seg.t0))
            pos = seg.end
        return pos

    def players(self):
        return list(self.start)

    def end_positions(self):
        return {p: self.player_pos(p, 1.0) for p in self.start}

    def hand_pos(self, player, t):
        """Where a ball held by `player` is drawn."""
        x, y = self.player_pos(player, t)
        return (x + self.hand_offset[0], y + self.hand_offset[1])

    def ball_at(self, ball, t):
        """(position, holder) of a ball at time t; position is None if not on court yet."""
        state = self.ball_start.get(ball, BallState())
        holder, at = state.holder, state.at
        for ev in self.ball_events.get(ball, []):
            if t < ev.t0:
                break
            if ev.kind == 'with':
                holder, at = ev.receiver, None
                continue
            src = self.hand_pos(holder, ev.t0) if holder else (ev.origin or at)
            dst = self.hand_pos(ev.receiver, ev.t1) if ev.kind == 'pass' else ev.target
            if t < ev.t1 and src is not None:
                return lerp(src, dst, (t - ev.t0) / (ev.t1 - ev.t0)), None
            holder, at = (ev.receiver, None) if ev.kind == 'pass' else (None, dst)
        if holder:
            return self.hand_pos(holder, t), holder
        return at, None

    def ball_end_state(self, ball):
        pos, holder = self.ball_at(ball, 1.0)
        return BallState(holder=holder, at=None if holder else pos)

    def target_positions(self, seg, court):
        """Pixel positions for an action's targets. Player targets resolve to
        where that player is when the action finishes, or for a pass, where
        they catch the ball."""
        when = seg.catch_t if seg.catch_t is not None else seg.t1
        positions = []
        for target in seg.action['targets']:
            if is_grid(target):
                positions.append(court.pos(target))
            elif target in self.start:
                positions.append(self.player_pos(target, when))
        return [p for p in positions if p is not None]


def _place(actions):
    """Yield (action, t0, t1) laying actions end to end by duration%."""
    t = 0.0
    for action in actions:
        t0 = t
        t = min(1.0, t + action['duration'] / 100)
        yield action, t0, t


class Timeline:
    """All phases of a play, ready to be sampled for rendering."""

    def __init__(self, plays, court):
        self.court = court
        radius = int(config.PLAYER_ICON_SIZE * 0.4 * 4)
        self.hand_offset = (radius + config.BASKETBALL_DISTANCE, 0)
        self.phases = []
        self._build(plays)

    def _build(self, plays):
        # Every player is on court from the start, at the first spot they're given
        positions = {}
        for phase in plays.values():
            for entity, actions in phase.items():
                if not entity.startswith('b') and entity not in positions:
                    positions[entity] = self.court.pos(actions[0]['start_grid'])

        balls = {}
        for label, phase in plays.items():
            plan = PhasePlan(label=label, actions=phase, start={},
                             hand_offset=self.hand_offset)

            for player, pos in positions.items():
                actions = phase.get(player)
                if actions:
                    given = self.court.pos(actions[0]['start_grid'])
                    if pos is not None and given != pos:
                        logger.warning(f"{label} line {actions[0]['line']}: {player} starts at "
                                       f"{actions[0]['start_grid']}, but ended the previous phase elsewhere")
                    pos = given
                plan.start[player] = pos

            for player in plan.start:
                plan.segments[player] = self._player_segments(phase.get(player, []))

            for entity in phase:
                if entity.startswith('b'):
                    balls.setdefault(entity, BallState())
            for ball, state in balls.items():
                plan.ball_start[ball] = state
                plan.ball_events[ball] = self._ball_events(plan, ball, phase.get(ball, []))

            positions = plan.end_positions()
            balls = {b: plan.ball_end_state(b) for b in balls}
            self.phases.append(plan)

    def _player_segments(self, actions):
        segments = []
        for action, t0, t1 in _place(actions):
            start = self.court.pos(action['start_grid'])
            grid_targets = [self.court.pos(t) for t in action['targets'] if is_grid(t)]
            path = action_path(action['action'], start, grid_targets, self.court.basket)
            segments.append(Segment(action, t0, t1, path))
        return segments

    def _ball_events(self, plan, ball, actions):
        """Turn ball rows into timed events.

        A pass or shot leaves when the holder's matching pass/shoot row starts
        and arrives when the ball row's own duration ends, so a 100% ball row
        is a lead pass that meets the receiver where they finish the phase.
        """
        events = []
        holder = plan.ball_start[ball].holder
        for action, t0, t1 in _place(actions):
            kind = action['action']
            target = action['targets'][0]
            if kind in ('with_player', 'passed_to') and target not in plan.start:
                logger.warning(f"{plan.label} line {action['line']}: ball given to unknown player {target}")
                continue
            if kind == 'with_player':
                events.append(BallEvent('with', t0, t0, receiver=target))
                holder = target
                continue

            want = 'pass' if kind == 'passed_to' else 'shoot'
            thrown_by = None
            for seg in plan.segments.get(holder, []):
                if seg.action['action'] == want and (want == 'shoot' or target in seg.action['targets']):
                    thrown_by = seg
                    t0, t1 = seg.t0, max(seg.t1, t1)
                    break
            t1 = min(1.0, max(t1, t0 + config.MIN_BALL_FLIGHT))
            t0 = min(t0, t1 - config.MIN_BALL_FLIGHT)
            if thrown_by:
                thrown_by.catch_t = t1
            origin = self.court.pos(action['start_grid'])

            if kind == 'passed_to':
                events.append(BallEvent('pass', t0, t1, receiver=target, origin=origin))
                holder = target
            else:
                events.append(BallEvent('shot', t0, t1, target=self.court.pos(target), origin=origin))
                holder = None
        return events
