"""
Configuration file for the basketball playbook visualization system.
This file contains all the cosmetic settings that can be customized.
"""

# Court appearance settings
COURT_COLOR = (250, 235, 215)  # Light beige color
COURT_LINE_COLOR = (0, 0, 153)   # Dark Blue
COURT_LINE_THICKNESS = 10

# Grid appearance settings
GRID_LINE_COLOR = (200, 200, 200)  # Light gray
GRID_LINE_THICKNESS = 1
GRID_LABEL_COLOR = (200, 200, 200)  # Dark gray
GRID_LABEL_FONT_SIZE = 0.4

# Player icon settings
OFFENSIVE_PLAYER_COLOR = (102, 178, 255)  # Blue
DEFENSIVE_PLAYER_COLOR = (60, 60, 60)    # Dark gray
PLAYER_ICON_SIZE = 30  # Diameter in pixels
PLAYER_LABEL_COLOR = (0, 0, 0)    # Black
PLAYER_LABEL_FONT_SIZE = 2

# Action line settings
ACTION_LINE_COLORS = {
    'cut': (0, 0, 0),        # Black
    'screen': (0, 153, 0),     # Dark Green
    'dribble': (0,0, 153),    # Dark Blue
    'pass': (153, 153, 0),     # Yellow
    'look': (110, 110, 110),   # Gray
    'default': (255, 255, 255)  # White (default)
}
ACTION_LINE_THICKNESS = 6
ACTION_ARROW_SIZE = 30

# Basketball icon settings
BASKETBALL_COLOR = (210, 105, 30)  # Brown
BASKETBALL_LINE_COLOR = (0, 0, 0)  # Black
BASKETBALL_SIZE = 25  # Diameter in pixels
BASKETBALL_DISTANCE = 30  # Distance from player icon (0 means directly beside)

# Play label settings (for future implementation)
PLAY_LABEL_COLOR = (0, 0, 0)  # Black
PLAY_LABEL_FONT_SIZE = 0.8
PLAY_LABEL_BACKGROUND = (255, 255, 255, 128)  # Semi-transparent white

# Animation settings
PHASE_PAUSE_FRAMES = 5  # Number of frames to pause at the beginning of each phase

# Animation timing
FRAME_DURATION_MS = 200  # Time each animation frame is shown (GIF) / 1000 / fps for MP4
FRAMES_PER_PHASE = 20    # Default number of frames rendered per phase

# Ball flight
MIN_BALL_FLIGHT = 0.15   # Minimum fraction of a phase a pass or shot takes to travel
