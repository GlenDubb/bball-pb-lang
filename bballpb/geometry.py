"""Path geometry shared by drawing and animation.

Drawing an action's line and moving a player along it use the same
points, so players always travel exactly along the arrows.
"""

import math
from itertools import pairwise


def lerp(p0, p1, t):
    return (p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t)


def bezier(p0, p2, ctrl, num_points=30):
    """Points along a quadratic Bezier curve from p0 to p2."""
    points = []
    for i in range(num_points + 1):
        t = i / num_points
        x = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * ctrl[0] + t ** 2 * p2[0]
        y = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * ctrl[1] + t ** 2 * p2[1]
        points.append((x, y))
    return points


def curve_control(start, end, direction, level):
    """Control point bending a start->end path clockwise ('cw') or counter-clockwise ('ccw').

    Higher levels bend further: 40px, 80px, 160px off the midpoint.
    """
    dx, dy = end[0] - start[0], end[1] - start[1]
    # Image y runs downward, so (dy, -dx) is a clockwise bend on screen
    px, py = (dy, -dx) if direction == 'cw' else (-dy, dx)
    length = math.hypot(px, py)
    if length:
        px, py = px / length, py / length
    strength = 20 * (2 ** level)
    mid = lerp(start, end, 0.5)
    return (mid[0] + strength * px, mid[1] + strength * py)


def pop_control(screen_pos, end_pos, basket):
    """Control point for a screen:pop exit, or None if the exit already heads away from the basket."""
    dx, dy = end_pos[0] - screen_pos[0], end_pos[1] - screen_pos[1]
    bx, by = basket[0] - screen_pos[0], basket[1] - screen_pos[1]
    dist = math.hypot(bx, by)
    if dx * bx + dy * by < 0 or not dist:
        return None
    mid = lerp(screen_pos, end_pos, 0.5)
    return (mid[0] - 50 * bx / dist, mid[1] - 50 * by / dist)


def straight(p0, p1):
    return [p0, p1]


def action_path(action, start, targets, basket):
    """The polyline a player follows for an action.

    `targets` are pixel positions (grid targets only; player targets are
    not movement). Stationary actions return just [start].
    """
    parts = action.split(':')
    base = parts[0]

    if base in ('cut', 'dribble') and targets:
        if len(parts) == 3:
            ctrl = curve_control(start, targets[0], parts[1], int(parts[2]))
            return bezier(start, targets[0], ctrl)
        return straight(start, targets[0])

    if base == 'vcut' and len(targets) >= 2:
        return [start, targets[0], targets[1]]

    if base == 'screen' and targets:
        path = [start, targets[0]]
        if len(targets) >= 2 and targets[1] != targets[0]:
            ctrl = pop_control(targets[0], targets[1], basket) if action == 'screen:pop' else None
            if ctrl:
                path += bezier(targets[0], targets[1], ctrl)[1:]
            else:
                path.append(targets[1])
        return path

    return [start]


def point_along(path, u):
    """Point at fraction u (0..1) of the way along a polyline, by distance."""
    if len(path) == 1 or u <= 0:
        return path[0]
    if u >= 1:
        return path[-1]
    lengths = [math.dist(a, b) for a, b in pairwise(path)]
    total = sum(lengths)
    if not total:
        return path[-1]
    remaining = u * total
    for (a, b), seg in zip(pairwise(path), lengths, strict=True):
        if remaining <= seg and seg:
            return lerp(a, b, remaining / seg)
        remaining -= seg
    return path[-1]


def as_int(p):
    return (int(round(p[0])), int(round(p[1])))
