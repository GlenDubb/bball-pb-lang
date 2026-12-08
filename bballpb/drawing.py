"""Drawing of action lines, players and the ball."""

import math
from itertools import pairwise

import cv2 as cv
import numpy as np

from . import config
from .court import bgr
from .geometry import action_path, as_int, bezier, lerp

THICKNESS = config.ACTION_LINE_THICKNESS
ARROW = config.ACTION_ARROW_SIZE
PLAYER_RADIUS = int(config.PLAYER_ICON_SIZE * 0.4 * 4)


def action_color(action):
    base = action.split(':')[0]
    if base == 'vcut':
        base = 'cut'
    return bgr(config.ACTION_LINE_COLORS.get(base, config.ACTION_LINE_COLORS['default']))


# --- Primitives -------------------------------------------------------------

def polyline(img, points, color, thickness=THICKNESS):
    pts = [as_int(p) for p in points]
    for a, b in pairwise(pts):
        cv.line(img, a, b, color, thickness, cv.LINE_AA)


def arrowhead(img, tail, tip, color, thickness=THICKNESS, size=ARROW):
    """Open arrowhead at `tip`, pointing in the direction tail->tip."""
    angle = math.atan2(tip[1] - tail[1], tip[0] - tail[0])
    tip_i = as_int(tip)
    for side in (-1, 1):
        a = angle + side * math.pi / 6
        cv.line(img, tip_i, as_int((tip[0] - size * math.cos(a), tip[1] - size * math.sin(a))),
                color, thickness, cv.LINE_AA)


def _heading_tail(points):
    """A point far enough back along the path to give a stable arrow direction."""
    tip = points[-1]
    for p in reversed(points[:-1]):
        if math.dist(p, tip) > 5:
            return p
    return points[0]


def arrow_path(img, points, color, thickness=THICKNESS, size=ARROW):
    polyline(img, points, color, thickness)
    if len(points) >= 2 and points[0] != points[-1]:
        arrowhead(img, _heading_tail(points), points[-1], color, thickness, size)


def dashed(img, p0, p1, color, thickness=THICKNESS, dash=10, gap=5):
    dist = math.dist(p0, p1)
    d = 0.0
    while d < dist:
        cv.line(img, as_int(lerp(p0, p1, d / dist)), as_int(lerp(p0, p1, min(d + dash, dist) / dist)),
                color, thickness, cv.LINE_AA)
        d += dash + gap


def wavy(img, points, color, thickness=THICKNESS, wave_height=8, num_waves=5):
    """Sine wave running along a polyline (dribble)."""
    dense = []
    for a, b in pairwise(points):
        steps = max(2, int(math.dist(a, b) / 4))
        dense += [lerp(a, b, i / steps) for i in range(steps)]
    dense.append(points[-1])
    total = sum(math.dist(a, b) for a, b in pairwise(dense)) or 1
    out, travelled = [], 0.0
    for i, p in enumerate(dense):
        if i:
            travelled += math.dist(dense[i - 1], p)
        q = dense[min(i + 1, len(dense) - 1)]
        r = dense[max(i - 1, 0)]
        dx, dy = q[0] - r[0], q[1] - r[1]
        n = math.hypot(dx, dy) or 1
        w = wave_height * math.sin(travelled / total * math.pi * 2 * num_waves)
        out.append((p[0] - dy / n * w, p[1] + dx / n * w))
    polyline(img, out, color, thickness)


def vision_cone(img, eye, targets, color, alpha=0.25):
    """Shaded field-of-vision triangle from `eye` wide enough to take in every target."""
    angles = [math.atan2(t[1] - eye[1], t[0] - eye[0]) for t in targets]
    # Measure the spread around the first target so angles don't wrap at +/-pi
    rel = [math.remainder(a - angles[0], math.tau) for a in angles]
    margins = [math.atan2(PLAYER_RADIUS * 1.5, max(math.dist(eye, t), 1)) for t in targets]
    lo = min(r - m for r, m in zip(rel, margins, strict=True))
    hi = max(r + m for r, m in zip(rel, margins, strict=True))
    mid, half = angles[0] + (lo + hi) / 2, (hi - lo) / 2
    # Push the far edge out until every target sits inside the triangle
    reach = max(math.dist(eye, t) * math.cos(math.remainder(a - mid, math.tau))
                for t, a in zip(targets, angles, strict=True)) + PLAYER_RADIUS * 1.5
    side = reach / math.cos(half)
    tri = [as_int(eye)] + [as_int((eye[0] + side * math.cos(mid + s * half), eye[1] + side * math.sin(mid + s * half)))
                           for s in (-1, 1)]
    overlay = img.copy()
    cv.fillPoly(overlay, [np.array(tri, np.int32)], color, cv.LINE_AA)
    cv.addWeighted(overlay, alpha, img, 1 - alpha, 0, dst=img)
    cv.polylines(img, [np.array(tri, np.int32)], True, color, max(1, THICKNESS // 3), cv.LINE_AA)


def t_bar(img, pos, angle, color, length=30, thickness=THICKNESS):
    perp = angle + math.pi / 2
    dx, dy = length / 2 * math.cos(perp), length / 2 * math.sin(perp)
    cv.line(img, as_int((pos[0] + dx, pos[1] + dy)), as_int((pos[0] - dx, pos[1] - dy)),
            color, thickness, cv.LINE_AA)


def x_mark(img, pos, color, size=12, thickness=THICKNESS):
    x, y = as_int(pos)
    cv.line(img, (x - size, y - size), (x + size, y + size), color, thickness, cv.LINE_AA)
    cv.line(img, (x - size, y + size), (x + size, y - size), color, thickness, cv.LINE_AA)


def starburst(img, pos, color, size=18, thickness=THICKNESS):
    pts = []
    for i in range(16):
        r = size if i % 2 == 0 else size / 2
        a = i * math.pi / 8
        pts.append((pos[0] + r * math.cos(a), pos[1] + r * math.sin(a)))
    polyline(img, pts + pts[:1], color, thickness)


def hourglass(img, pos, color, size=18, thickness=THICKNESS):
    x, y = pos
    polyline(img, [(x - size, y - size), (x + size, y - size), (x, y), (x - size, y + size),
                   (x + size, y + size), (x, y), (x - size, y - size)], color, thickness)


# --- Actions ----------------------------------------------------------------

def _screen(img, action, start, targets, basket, color):
    screen_pos = targets[0]
    angle = math.atan2(screen_pos[1] - start[1], screen_pos[0] - start[0])
    if action == 'screen:ghost':
        # Dashed approach that stops short of the screen
        dashed(img, start, lerp(start, screen_pos, 0.9), color)
    else:
        polyline(img, [start, screen_pos], color)
    t_bar(img, screen_pos, angle, color)

    if len(targets) < 2 or targets[1] == screen_pos:
        return
    exit_path = action_path(action, start, targets, basket)[1:]
    if action == 'screen:slip':
        dashed(img, screen_pos, targets[1], color)
        arrowhead(img, screen_pos, targets[1], color)
    else:
        arrow_path(img, exit_path, color)


def draw_action(img, action, start, targets, basket):
    """Draw one action's line. `targets` are pixel positions, including
    resolved player targets for passes."""
    color = action_color(action)
    base = action.split(':')[0]

    if base in ('cut', 'vcut') and targets:
        arrow_path(img, action_path(action, start, targets, basket), color)
    elif base == 'dribble' and targets:
        path = action_path(action, start, targets, basket)
        if len(path) == 2:
            path = [lerp(path[0], path[1], i / 30) for i in range(31)]
        wavy(img, path, color)
        arrowhead(img, _heading_tail(path), path[-1], color)
    elif base == 'screen' and targets:
        _screen(img, action, start, targets, basket, color)
    elif action == 'pass' and targets:
        dashed(img, start, targets[0], color)
        arrowhead(img, start, targets[0], color, size=ARROW * 2 // 3)
    elif action == 'pass:fake' and targets:
        fake_end = lerp(start, targets[0], 0.6)
        dashed(img, start, fake_end, color)
        x_mark(img, fake_end, color)
    elif action == 'pass:read' and targets:
        vision_cone(img, start, targets, color)
    elif action == 'shoot':
        top = (start[0], start[1] - 40)
        polyline(img, bezier(start, top, (start[0] + 20, start[1] - 20)), color)
        starburst(img, (top[0], top[1] - 10), color)
    elif action == 'wait':
        hourglass(img, start, color)
    return img


# --- Players and ball -------------------------------------------------------

def _label(img, pos, text):
    font, scale = cv.FONT_HERSHEY_SIMPLEX, config.PLAYER_LABEL_FONT_SIZE
    w, h = cv.getTextSize(text, font, scale, 3)[0]
    cv.putText(img, text, (pos[0] - w // 2, pos[1] + h // 2), font, scale,
               bgr(config.PLAYER_LABEL_COLOR), 3, cv.LINE_AA)


def draw_player(img, pos, label):
    """Offence as circles, defence as squares, each with the player number."""
    p = as_int(pos)
    r = PLAYER_RADIUS
    if label.startswith('o'):
        cv.circle(img, p, r, bgr(config.OFFENSIVE_PLAYER_COLOR), -1, cv.LINE_AA)
        cv.circle(img, p, r, (0, 0, 0), 3, cv.LINE_AA)
    else:
        cv.rectangle(img, (p[0] - r, p[1] - r), (p[0] + r, p[1] + r), bgr(config.DEFENSIVE_PLAYER_COLOR), -1)
        cv.rectangle(img, (p[0] - r, p[1] - r), (p[0] + r, p[1] + r), (0, 0, 0), 3)
    _label(img, p, label[1:])
    return img


def draw_basketball(img, pos, size=config.BASKETBALL_SIZE):
    p = as_int(pos)
    line = bgr(config.BASKETBALL_LINE_COLOR)
    cv.circle(img, p, size, bgr(config.BASKETBALL_COLOR), -1, cv.LINE_AA)
    cv.circle(img, p, size, line, 1, cv.LINE_AA)
    cv.line(img, (p[0] - size, p[1]), (p[0] + size, p[1]), line, 1, cv.LINE_AA)
    cv.line(img, (p[0], p[1] - size), (p[0], p[1] + size), line, 1, cv.LINE_AA)
    cv.ellipse(img, p, (size, size // 2), 0, 0, 360, line, 1, cv.LINE_AA)
    return img
