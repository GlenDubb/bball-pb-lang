"""Half-court image and hex grid.

The court is drawn once into a base image. The hex grid gives every
position a code like 'K14': a row letter (A-Y, top to bottom) and a
column number (0-30, left to right).
"""

import cv2 as cv
import numpy as np

from . import config


def bgr(rgb):
    """Convert a config RGB tuple to the BGR order OpenCV expects."""
    return (rgb[2], rgb[1], rgb[0])


# Court geometry (pixels)
BOUNDARY = 200
COURT_SIZE = {'height': 1400, 'width': 1500}
KEY_SIZE = {'height': 580, 'width': 490}
BASELINE_TO_HOOP = 158
IMAGE_H = COURT_SIZE['height'] + BOUNDARY * 2
IMAGE_W = COURT_SIZE['width'] + BOUNDARY * 2

# Hex grid layout: 25 rows (A-Y) by 31 columns (0-30)
HEX_RADIUS = 37
GRID_ROWS = 25
GRID_COLS = 31


def hex_points(x, y, c_radius):
    apothem = c_radius * np.cos(np.pi / 6)
    pts = np.array([[x - int(apothem / 2), y - apothem],
                    [x + int(apothem / 2), y - apothem],
                    [x + c_radius, y],
                    [x + int(apothem / 2), y + apothem],
                    [x - int(apothem / 2), y + apothem],
                    [x - c_radius, y]], np.int32)
    return pts.reshape((-1, 1, 2))


def grid_layout():
    """Return {grid_code: (x, y)} for every hex cell centre."""
    apothem = HEX_RADIUS * np.cos(np.pi / 6)
    y_step = apothem * 2
    # Columns interlock, so each is offset by radius + the hexagon's half-side
    x_step = int(np.sqrt(np.square(HEX_RADIUS) - np.square(apothem))) + HEX_RADIUS

    grid = {}
    x = 70
    for col in range(GRID_COLS):
        x += x_step
        # Every second column starts half a cell lower so the hexagons interlock
        y = 110 if col % 2 == 0 else 110 + apothem
        for row in range(GRID_ROWS):
            grid[f"{chr(65 + row)}{col}"] = (int(x), int(y + y_step * row))
    return grid


class Court:
    """The court image, its grid and key landmarks."""

    def __init__(self):
        self.grid = grid_layout()
        self.basket = (int(COURT_SIZE['width'] / 2 + BOUNDARY), BOUNDARY + BASELINE_TO_HOOP)
        self.image = self._draw()

    def pos(self, grid_code):
        """Pixel position of a grid code, or None if it is off the grid."""
        return self.grid.get(grid_code)

    def _draw(self):
        img = np.zeros((IMAGE_H, IMAGE_W, 3), dtype=np.uint8)
        img[:] = bgr(config.COURT_COLOR)
        self._draw_grid(img)
        self._draw_lines(img)
        self._draw_labels(img)
        return img

    def _draw_grid(self, img):
        grid_color = bgr(config.GRID_LINE_COLOR)
        darker = tuple(max(0, c - 20) for c in grid_color)
        for code, (x, y) in self.grid.items():
            row = ord(code[0]) - 65
            # Odd rows slightly darker for readability
            color = grid_color if row % 2 == 0 else darker
            cv.polylines(img, [hex_points(x, y, HEX_RADIUS)], True, color,
                         config.GRID_LINE_THICKNESS, cv.LINE_AA)

    def _draw_lines(self, img):
        color = bgr(config.COURT_LINE_COLOR)
        t = config.COURT_LINE_THICKNESS
        b, w, h = BOUNDARY, COURT_SIZE['width'], COURT_SIZE['height']
        cx = int(w / 2 + b)

        # Boundary
        cv.rectangle(img, (b, b), (w + b, h + b), color, t, cv.LINE_AA)
        # Key
        key_left = int(w / 2 - KEY_SIZE['width'] / 2 + b)
        cv.rectangle(img, (key_left, b), (key_left + KEY_SIZE['width'], KEY_SIZE['height'] + b),
                     color, t, cv.LINE_AA)
        # Top of key semicircle
        cv.ellipse(img, (cx, b + KEY_SIZE['height']), (180, 180), 0, 0, 180, color, t)
        # Three point arc (radius 675) and corner lines
        cv.ellipse(img, (cx, b + BASELINE_TO_HOOP), (675, 675), 0, 12, 168, color, t)
        cv.line(img, (b + 90, b), (b + 90, b + 297), color, t, cv.LINE_AA)
        cv.line(img, (b + w - 90, b), (b + w - 90, b + 297), color, t, cv.LINE_AA)
        # Half court circle
        cv.ellipse(img, (cx, b + h), (180, 180), 180, 0, 180, color, t)
        # Charge circle (radius 125)
        cv.ellipse(img, (cx, b + BASELINE_TO_HOOP), (125, 125), 0, 0, 180, color, t)
        # Hoop
        cv.ellipse(img, self.basket, (30, 30), 0, 0, 360, color, 5)

    def _draw_labels(self, img):
        color = bgr(config.GRID_LABEL_COLOR)
        # Column numbers along the top
        for col in range(GRID_COLS):
            x, _ = self.grid[f"A{col}"]
            cv.putText(img, str(col), (x - 5, 50), cv.FONT_HERSHEY_PLAIN,
                       config.GRID_LABEL_FONT_SIZE, color, 2, cv.LINE_AA)
        # Code in every cell
        for code, (x, y) in self.grid.items():
            x_offset = -12 if len(code) == 3 else -8
            cv.putText(img, code, (x + x_offset, y + 5), cv.FONT_HERSHEY_PLAIN,
                       0.8, color, 1, cv.LINE_AA)
        # Row letters down the left, aligned with even columns
        for row in range(GRID_ROWS):
            _, y = self.grid[f"{chr(65 + row)}0"]
            cv.putText(img, chr(65 + row), (30, y + 5), cv.FONT_HERSHEY_PLAIN,
                       1.5, color, 2, cv.LINE_AA)
