import numpy as np
import cv2 as cv
from loguru import logger
import argparse
import re
import sys
import math
import os
import config

# Court Variables

# Define the court size and boundary around the court
boundary = 200
court_size = {'height': 1400, 'width': 1500}

# Use court appearance settings from config file
court_colour = [config.COURT_COLOR[2], config.COURT_COLOR[1], config.COURT_COLOR[0]]  # BGR format for OpenCV
court_line_colour = [config.COURT_LINE_COLOR[2], config.COURT_LINE_COLOR[1], config.COURT_LINE_COLOR[0]]  # BGR format

# Define the key size
key_size = {'height': 580, 'width': 490}
# key_w = 490
# key_h = 580
key_start = (court_size['width'] / 2) - (key_size['width'] / 2) + boundary

# Based on the court size, define the image size
image_h = court_size['height'] + boundary * 2
image_w = court_size['width'] + boundary * 2

# The thickness of the lines on the court
court_line_thickness = config.COURT_LINE_THICKNESS

# Create a blank image with the base court colour
our_image = np.zeros((image_h, image_w, 3), dtype=np.uint8)
# Fill the image with the court colour
our_image[:] = court_colour


# print(img)


def layout_court_boundary(img, boundary, court_size, court_line_thickness):
    # Define the out of bounds points on the court
    pts = np.array([[boundary, boundary], [boundary, court_size['height'] + boundary],
                    [court_size['width'] + boundary, court_size['height'] + boundary],
                    [court_size['width'] + boundary, boundary]], np.int32)
    # Rescape the array to what is expected by cv2
    pts = pts.reshape((-1, 1, 2))
    # print(pts)
    # Use cv to layout the court boundary
    cv.polylines(img, [pts], True, court_line_colour, court_line_thickness, cv.LINE_AA)
    return img


def layout_key_area(img, court_size, key_size, court_line_thickness):
    # Define the key area points on the court

    pts = np.array([[(court_size['width'] / 2) - (key_size['width'] / 2) + boundary, boundary],
                    [(court_size['width'] / 2) - (key_size['width'] / 2) + boundary, key_size['height'] + boundary],
                    [(court_size['width'] / 2) - (key_size['width'] / 2) + boundary + key_size['width'],
                     key_size['height'] + boundary],
                    [(court_size['width'] / 2) - (key_size['width'] / 2) + boundary + key_size['width'], boundary]],
                   np.int32)
    # Rescape the array to what is expected by cv2

    pts = pts.reshape((-1, 1, 2))
    # print(pts)
    # Use cv to layout the key area
    cv.polylines(img, [pts], True, court_line_colour, court_line_thickness, cv.LINE_AA)

    return img


def layout_court_markings(img, boundary, key_size, court_size, court_line_thickness):
    # Top of key semi circle
    cv.ellipse(img, (int((court_size['width'] / 2) + boundary), boundary + key_size['height']), (180, 180), 0, 0, 180,
               court_line_colour, court_line_thickness)
    # Three point line
    # Three point line radius is 675
    cv.ellipse(img, (int((court_size['width'] / 2) + boundary), boundary + 158), (675, 675), 0, 12, 168,
               court_line_colour, court_line_thickness)
    cv.line(img, (boundary + 90, boundary), (boundary + 90, boundary + 297), court_line_colour, court_line_thickness,
            cv.LINE_AA)
    cv.line(img, (boundary + court_size['width'] - 90, boundary), (boundary + court_size['width'] - 90, boundary + 297),
            court_line_colour, court_line_thickness, cv.LINE_AA)
    # Half court circle
    cv.ellipse(img, (int((court_size['width'] / 2) + boundary), boundary + court_size['height']), (180, 180), 180, 0,
               180, court_line_colour, court_line_thickness)
    # Charge circle
    # Radius of charge circle is 125
    baseline_to_hoop = 158
    cv.ellipse(img, (int((court_size['width'] / 2) + boundary), boundary + baseline_to_hoop), (125, 125), 0, 0, 180,
               court_line_colour, court_line_thickness)
    # Hoop location
    # Hoop radius is 30, hoop thickness is 5
    cv.ellipse(img, (int((court_size['width'] / 2) + boundary), boundary + baseline_to_hoop), (30, 30), 0, 0, 360,
               court_line_colour, 5)

    return img


def draw_hex(x, y, c_radius):
    apothem = c_radius * np.cos(np.pi / 6)
    # print(apothem)
    x_adjust = np.square(c_radius) - np.square(apothem)
    x_adjust = int(np.sqrt(x_adjust))
    y_adjust = apothem
    pts = np.array([[x - int(apothem / 2), y - apothem],
                    [x + int(apothem / 2), y - apothem],
                    [x + c_radius, y],
                    [x + int(apothem / 2), y + apothem],
                    [x - int(apothem / 2), y + apothem],
                    [x - c_radius, y]], np.int32)
    pts = pts.reshape((-1, 1, 2))
    # logger.debug(locals())
    return pts


# print(draw_hex(court_size_w/2, court_size_h/2, 100))

# cv.polylines(img, draw_hex(court_size_w/2, court_size_h/2, 37), True, (140,140,140), 3, cv.LINE_AA)
# cv.circle(img, (int(court_size_w/2), int(court_size_h/2)), 37, (0, 0, 255), 2, cv.LINE_AA)

def layout_hex_grid(img, line_thickness=config.GRID_LINE_THICKNESS):
    # Divide the court into hex grids, the layout that fits best is:
    # 25 grids high (A-X)
    # 31 grids wide (0-30)

    c_radius = 37
    grid_count_height = 25
    grid_count_width = 31
    # An apothem is a line segment from the center of a polygon to the middle point of any one side
    apothem = c_radius * np.cos(np.pi / 6)
    # Calculate the y offset for the next hexagon down
    y_adjust = apothem * 2
    # Calculate the x offset for the next column across (trig here, so the hexagons interlock
    x_adjust = np.square(c_radius) - np.square(apothem)
    x_adjust = int(np.sqrt(x_adjust)) + c_radius

    # Starting x cords for the first hexagon
    x_coord = 70
    
    # Store coordinates for later use when drawing labels
    grid_positions = []
    y_coords_even = []
    y_coords_odd = []
    
    # We are writing the hexagons in columns, top to bottom, then left to right
    for i in range(0, grid_count_width):
        # Starting y cords, on every second column, we offset the starting position down so the hexagons interlock
        if (i % 2) == 0:
            y_coord = 110
            if not y_coords_even:
                # Store y coordinates for even columns for row labels
                for j in range(0, grid_count_height):
                    y_coords_even.append(y_coord + y_adjust * j)
        else:
            y_coord = 110 + apothem
            if not y_coords_odd:
                # Store y coordinates for odd columns for row labels
                for j in range(0, grid_count_height):
                    y_coords_odd.append(y_coord + y_adjust * j)

        x_coord = x_coord + x_adjust
        column_positions = []

        for j in range(0, grid_count_height):
            # Get the grid line color from config file
            grid_color = (config.GRID_LINE_COLOR[2], config.GRID_LINE_COLOR[1], config.GRID_LINE_COLOR[0])  # BGR format
            
            # Slightly vary the color based on whether this is an even or odd row for better visibility
            if j % 2 == 0:
                # Use the color as defined in config
                color_to_use = grid_color
            else:
                # Make the color slightly darker for odd rows
                color_to_use = (max(0, grid_color[0] - 20), max(0, grid_color[1] - 20), max(0, grid_color[2] - 20))
                
            # cv.circle(img, (x_ord,y_ord), 37, (0, 0, 255), 1, cv.LINE_AA)
            # logger.debug(draw_hex(x_coord, y_coord, c_radius))
            hex_points = draw_hex(x_coord, y_coord, c_radius)
            cv.polylines(img, [hex_points], True, color_to_use, line_thickness,
                         cv.LINE_AA)
            
            # Store position for later labeling
            column_positions.append((x_coord, y_coord, j))
            y_coord = y_coord + y_adjust
        
        grid_positions.append((i, column_positions))

    return img, grid_positions, y_coords_even


def draw_grid_labels(img, grid_positions, y_coords_even):
    # Add column labels (0-30) along the top
    for i, column_positions in grid_positions:
        if column_positions:  # Check if the column has any positions
            first_pos = column_positions[0]
            x_coord = first_pos[0]
            
            # Add column number at the top
            cv.putText(img, str(i), (int(x_coord) - 5, 50), cv.FONT_HERSHEY_PLAIN,
                      config.GRID_LABEL_FONT_SIZE, 
                      (config.GRID_LABEL_COLOR[2], config.GRID_LABEL_COLOR[1], config.GRID_LABEL_COLOR[0]), 
                      2, cv.LINE_AA)
    
    # Draw cell labels
    for i, column_positions in grid_positions:
        for x_coord, y_coord, j in column_positions:
            # Convert j (row index) to letter (A-X)
            row_letter = chr(65 + j)  # ASCII 'A' starts at 65
            
            # Display coordinates as letter-number (e.g., A10)
            # Center the text by adjusting position right and down
            # Dynamically adjust x position based on label length
            label = row_letter + str(i)
            x_offset = -12 if len(label) == 3 else -8  # Less offset for shorter labels
            cv.putText(img, label, (int(x_coord) + x_offset, int(y_coord) + 5), cv.FONT_HERSHEY_PLAIN,
                       0.8, (config.GRID_LABEL_COLOR[2], config.GRID_LABEL_COLOR[1], config.GRID_LABEL_COLOR[0]), 1, cv.LINE_AA)
    
    # Add row labels (A-X) on the left side
    for j in range(0, min(26, len(y_coords_even))):
        row_letter = chr(65 + j)  # ASCII 'A' starts at 65
        
        # Use the appropriate y-coordinate based on whether we're labeling an even or odd row
        cv.putText(img, row_letter, (30, int(y_coords_even[j]) + 5), cv.FONT_HERSHEY_PLAIN,
                  1.5, (config.GRID_LABEL_COLOR[2], config.GRID_LABEL_COLOR[1], config.GRID_LABEL_COLOR[0]), 2, cv.LINE_AA)

    return img


image_file = 'court2.png'
# Draw the hex grid first, but store positions for later labeling
our_image, grid_positions, y_coords_even = layout_hex_grid(our_image)
# Draw all court elements
our_image = layout_court_boundary(our_image, boundary, court_size, court_line_thickness)
our_image = layout_key_area(our_image, court_size, key_size, court_line_thickness)
our_image = layout_court_markings(our_image, boundary, key_size, court_size, court_line_thickness)
# Draw all labels last so they're on top
our_image = draw_grid_labels(our_image, grid_positions, y_coords_even)

cv.imwrite(image_file, our_image)

frames_per_action = 20

game_action = {1: {'O1':
                       {'action': 'Cut',
                        'type': 'Straight',
                        'start_grid': (20, 5),
                        'end_grid': (10, 4)},
                   'O2':
                       {'action': 'Cut',
                        'type': 'Straight',
                        'start_grid': (27, 10),
                        'end_grid': (12, 7)
                        } 
                   }
               }

for action in game_action.keys():
    logger.debug("Processing action : {}".format(action))
    for game_object in game_action[action].keys():
        logger.debug("Game Object: {}".format(game_action[action][game_object].keys()))
    for frame in range(frames_per_action):
        logger.debug("Processing action, frame : {}, {}".format(action,frame))
        for game_object in game_action[action].keys():
            pass
            # logger.debug("Game Object: {}".format(game_object))



# def create_object_path(object_action):

class PlaybookParser:
    """Parser for basketball playbook files."""
    
    # Valid action strings
    VALID_ACTIONS = [
        'cut', 'vcut', 'cut:cw:1', 'cut:cw:2', 'cut:cw:3',
        'cut:ccw:1', 'cut:ccw:2', 'cut:ccw:3',
        'dribble', 'dribble:cw:1', 'dribble:cw:2', 'dribble:cw:3',
        'dribble:ccw:1', 'dribble:ccw:2', 'dribble:ccw:3',
        'screen', 'screen:slip', 'screen:ghost', 'screen:pop',
        'pass', 'pass:fake', 'pass:read', 'shoot', 'wait'
    ]
    
    # Basketball-specific actions
    BASKETBALL_ACTIONS = ['with_player', 'passed_to', 'shot']
    
    # Actions that require specific target formats
    SINGLE_GRID_ACTIONS = ['cut', 'dribble', 'cut:cw:1', 'cut:cw:2', 'cut:cw:3',
                          'cut:ccw:1', 'cut:ccw:2', 'cut:ccw:3',
                          'dribble:cw:1', 'dribble:cw:2', 'dribble:cw:3',
                          'dribble:ccw:1', 'dribble:ccw:2', 'dribble:ccw:3']
    
    TWO_GRID_ACTIONS = ['vcut', 'screen', 'screen:slip', 'screen:ghost', 'screen:pop']
    
    PLAYER_TARGET_ACTIONS = ['pass', 'pass:fake']
    MULTI_PLAYER_TARGET_ACTIONS = ['pass:read']
    EMPTY_TARGET_ACTIONS = ['shoot', 'wait']
    
    # Basketball target actions
    BASKETBALL_PLAYER_TARGET_ACTIONS = ['with_player', 'passed_to']
    BASKETBALL_GRID_TARGET_ACTIONS = ['shot']
    
    def __init__(self):
        self.plays = {}
        self.errors = []
    
    def parse_file(self, filename):
        """Parse a playbook file and return structured play data."""
        try:
            with open(filename, 'r', encoding='utf-8') as f:
                lines = f.readlines()
        except Exception as e:
            self.errors.append(f"Error opening file: {e}")
            return None
        
        # Process each line
        line_number = 0
        for line in lines:
            line_number += 1
            
            # Skip empty lines
            if not line.strip():
                continue
            
            # Remove comments
            if line.strip().startswith('#'):
                continue
                
            # Remove inline comments if present
            if '#' in line:
                line = line[:line.index('#')]
            
            # Skip if line is now empty after comment removal
            if not line.strip():
                continue
            
            # Split by tab
            columns = line.strip().split('\t')
            
            # Validate column count
            if len(columns) < 6:  # At least 6 columns required (comment is optional)
                self.errors.append(f"Line {line_number}: Not enough columns. Expected at least 6, got {len(columns)}")
                continue
            
            # Extract columns
            try:
                phase_label = columns[0]
                player_label = columns[1]
                action = columns[2]
                start_grid = columns[3]
                target_str = columns[4]
                duration_str = columns[5]
                comment = columns[6] if len(columns) > 6 else ""
                
                # Validate phase label (s followed by positive integer)
                if not re.match(r'^s\d+$', phase_label):
                    self.errors.append(f"Line {line_number}: Invalid phase label '{phase_label}'. Expected format 's' followed by a positive integer.")
                    continue
                
                phase_num = int(phase_label[1:])
                
                # Validate player/ball label (o or d or b followed by positive integer)
                if not re.match(r'^[odb]\d+$', player_label):
                    self.errors.append(f"Line {line_number}: Invalid player/ball label '{player_label}'. Expected format 'o' or 'd' for players, 'b' for basketballs, followed by a positive integer.")
                    continue
                
                # Check if this is a basketball entity
                is_basketball = player_label.startswith('b')
                
                # Validate action based on entity type
                if is_basketball:
                    if action not in self.BASKETBALL_ACTIONS:
                        self.errors.append(f"Line {line_number}: Invalid basketball action '{action}'. Must be one of {', '.join(self.BASKETBALL_ACTIONS)}")
                        continue
                elif action not in self.VALID_ACTIONS:
                    self.errors.append(f"Line {line_number}: Invalid player action '{action}'. Must be one of {', '.join(self.VALID_ACTIONS)}")
                    continue
                
                # Validate start grid (letter followed by number)
                if not re.match(r'^[A-Y]\d+$', start_grid):
                    self.errors.append(f"Line {line_number}: Invalid start grid '{start_grid}'. Expected format letter A-Y followed by a number.")
                    continue
                
                # Parse target
                if not target_str.startswith('[') or not target_str.endswith(']'):
                    self.errors.append(f"Line {line_number}: Invalid target format '{target_str}'. Must be enclosed in square brackets.")
                    continue
                
                # Extract target content
                target_content = target_str[1:-1]
                targets = [t.strip() for t in target_content.split(',')] if target_content else []
                
                # Validate target based on entity type and action type
                if is_basketball:
                    # Basketball entity validation
                    if action in self.BASKETBALL_PLAYER_TARGET_ACTIONS:
                        if len(targets) != 1 or not re.match(r'^[od]\d+$', targets[0]):
                            self.errors.append(f"Line {line_number}: Basketball action '{action}' requires exactly one player label target.")
                            continue
                    elif action in self.BASKETBALL_GRID_TARGET_ACTIONS:
                        if len(targets) != 1 or not re.match(r'^[A-Y]\d+$', targets[0]):
                            self.errors.append(f"Line {line_number}: Basketball action '{action}' requires exactly one grid code target.")
                            continue
                else:
                    # Player entity validation
                    if action in self.SINGLE_GRID_ACTIONS:
                        if len(targets) != 1 or not re.match(r'^[A-Y]\d+$', targets[0]):
                            self.errors.append(f"Line {line_number}: Action '{action}' requires exactly one grid code target.")
                            continue
                    elif action in self.TWO_GRID_ACTIONS:
                        if len(targets) != 2 or not all(re.match(r'^[A-Y]\d+$', t) for t in targets):
                            self.errors.append(f"Line {line_number}: Action '{action}' requires exactly two grid code targets.")
                            continue
                    elif action in self.PLAYER_TARGET_ACTIONS:
                        if len(targets) != 1 or not re.match(r'^[od]\d+$', targets[0]):
                            self.errors.append(f"Line {line_number}: Action '{action}' requires exactly one player label target.")
                            continue
                    elif action in self.MULTI_PLAYER_TARGET_ACTIONS:
                        if len(targets) < 2 or not all(re.match(r'^[od]\d+$', t) for t in targets):
                            self.errors.append(f"Line {line_number}: Action '{action}' requires at least two player label targets.")
                            continue
                    elif action in self.EMPTY_TARGET_ACTIONS:
                        if action == 'wait' and targets:
                            self.errors.append(f"Line {line_number}: Action 'wait' must have empty target [].")
                            continue
                
                # Validate duration percentage
                try:
                    duration = int(duration_str)
                    if duration < 0 or duration > 100:
                        self.errors.append(f"Line {line_number}: Duration percentage must be between 0 and 100, got {duration}")
                        continue
                except ValueError:
                    self.errors.append(f"Line {line_number}: Invalid duration percentage '{duration_str}'. Must be an integer.")
                    continue
                
                # Store the validated action
                if phase_label not in self.plays:
                    self.plays[phase_label] = {}
                
                if player_label not in self.plays[phase_label]:
                    self.plays[phase_label][player_label] = []
                
                # Add the action to the player's actions for this phase
                self.plays[phase_label][player_label].append({
                    'action': action,
                    'start_grid': start_grid,
                    'targets': targets,
                    'duration': duration,
                    'comment': comment
                })
                
            except Exception as e:
                self.errors.append(f"Line {line_number}: Error parsing line: {e}")
        
        # Validate total duration percentages per player per phase
        for phase, players in self.plays.items():
            for player, actions in players.items():
                total_duration = sum(action['duration'] for action in actions)
                if total_duration > 100:
                    self.errors.append(f"Phase {phase}, Player {player}: Total duration percentage exceeds 100% ({total_duration}%)")
        
        return self.plays if not self.errors else None
    
    def get_errors(self):
        """Return any errors encountered during parsing."""
        return self.errors


def parse_arguments():
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(description='Basketball Playbook Visualization')
    parser.add_argument('--playbook', '-p', type=str, help='Path to the playbook file')
    parser.add_argument('--animate', '-a', action='store_true', help='Generate animation frames')
    parser.add_argument('--frames', '-f', type=int, default=20, help='Number of animation frames to generate')
    parser.add_argument('--video', '-v', action='store_true', help='Create a video from animation frames')
    parser.add_argument('--gif', '-g', action='store_true', help='Create an animated GIF from animation frames')
    return parser.parse_args()


# Grid code to coordinate conversion functions
def grid_to_coords(grid_code, grid_positions):
    """Convert a grid code (e.g., 'M10') to pixel coordinates."""
    # Extract row letter and column number
    row_letter = grid_code[0]
    col_number = int(grid_code[1:])
    
    # Convert row letter to index (A=0, B=1, etc.)
    row_index = ord(row_letter) - 65  # ASCII 'A' is 65
    
    # Find the column in grid_positions
    for i, column_data in grid_positions:
        if i == col_number:
            # Find the row in this column
            for x, y, j in column_data:
                if j == row_index:
                    return (int(x), int(y))
    
    # If not found, return None
    logger.error(f"Grid code {grid_code} not found in grid positions")
    return None


# Helper functions for drawing actions
def draw_arrow(img, pt1, pt2, color=(0, 0, 255), thickness=2, arrow_size=10):
    """Draw an arrow from pt1 to pt2."""
    # Debug: Check if img is valid
    if img is None:
        logger.error(f"draw_arrow: img is None")
        return img
    if not isinstance(img, np.ndarray):
        logger.error(f"draw_arrow: img is not a numpy array, it's {type(img)}")
        return img
    
    # Debug: Check if points are valid
    if pt1 is None or pt2 is None:
        logger.error(f"draw_arrow: pt1 or pt2 is None: pt1={pt1}, pt2={pt2}")
        return img
    
    # Ensure points are tuples of integers
    try:
        pt1 = (int(pt1[0]), int(pt1[1]))
        pt2 = (int(pt2[0]), int(pt2[1]))
    except Exception as e:
        logger.error(f"draw_arrow: Error converting points to integers: {e}")
        return img
    
    # Debug: Check if color is valid
    if color is None:
        logger.error(f"draw_arrow: color is None")
        color = (0, 0, 255)  # Default to blue if color is None
    
    # Draw the line
    try:
        cv.line(img, pt1, pt2, color, thickness, cv.LINE_AA)
    except Exception as e:
        logger.error(f"draw_arrow: Error drawing line: {e}")
        return img
    
    # Calculate the angle of the line
    try:
        angle = math.atan2(pt2[1] - pt1[1], pt2[0] - pt1[0])
        
        # Calculate the points for the arrowhead
        p1 = (int(pt2[0] - arrow_size * math.cos(angle - math.pi/6)),
              int(pt2[1] - arrow_size * math.sin(angle - math.pi/6)))
        p2 = (int(pt2[0] - arrow_size * math.cos(angle + math.pi/6)),
              int(pt2[1] - arrow_size * math.sin(angle + math.pi/6)))
        
        # Ensure arrowhead points are tuples of integers
        p1 = (int(p1[0]), int(p1[1]))
        p2 = (int(p2[0]), int(p2[1]))
        
        # Draw the arrowhead
        cv.line(img, pt2, p1, color, thickness, cv.LINE_AA)
        cv.line(img, pt2, p2, color, thickness, cv.LINE_AA)
    except Exception as e:
        logger.error(f"draw_arrow: Error drawing arrowhead: {e}")
    
    return img


def draw_dashed_line(img, pt1, pt2, color=(0, 0, 255), thickness=2, dash_length=10, gap_length=5):
    """Draw a dashed line from pt1 to pt2."""
    # Calculate the distance and angle of the line
    dx = pt2[0] - pt1[0]
    dy = pt2[1] - pt1[1]
    dist = math.sqrt(dx * dx + dy * dy)
    
    # Calculate the unit vector along the line
    if dist > 0:
        dx, dy = dx / dist, dy / dist
    
    # Draw the dashed line
    step = dash_length + gap_length
    for i in range(0, int(dist), step):
        start = (int(pt1[0] + dx * i), int(pt1[1] + dy * i))
        end = (int(pt1[0] + dx * min(i + dash_length, dist)), int(pt1[1] + dy * min(i + dash_length, dist)))
        cv.line(img, start, end, color, thickness, cv.LINE_AA)
    
    return img


def generate_bezier_points(pt1, pt2, control_pt, num_points=30):
    """Generate points along a quadratic Bezier curve from pt1 to pt2 with control_pt."""
    points = []
    for t in range(num_points + 1):
        t = t / num_points
        # Quadratic Bezier formula: B(t) = (1-t)²P₀ + 2(1-t)tP₁ + t²P₂
        x = (1 - t) * (1 - t) * pt1[0] + 2 * (1 - t) * t * control_pt[0] + t * t * pt2[0]
        y = (1 - t) * (1 - t) * pt1[1] + 2 * (1 - t) * t * control_pt[1] + t * t * pt2[1]
        points.append((int(x), int(y)))
    return points

def get_player_movement_path(action_type, start_pos, end_pos, basket_pos, num_points=20):
    """Get the movement path points for a player action.
    
    For curved cuts, returns Bezier curve points.
    For straight actions, returns linear interpolation points.
    """
    if 'cut:cw:' in action_type or 'cut:ccw:' in action_type or 'dribble:cw:' in action_type or 'dribble:ccw:' in action_type:
        # Extract level from action (e.g., 'cut:cw:3' -> level 3)
        try:
            level = int(action_type.split(':')[-1])
        except (ValueError, IndexError):
            level = 1
        
        # Calculate control point using same logic as drawing functions
        mid_x = (start_pos[0] + end_pos[0]) / 2
        mid_y = (start_pos[1] + end_pos[1]) / 2
        
        # Calculate the perpendicular vector
        basket_dx = basket_pos[0] - mid_x
        basket_dy = basket_pos[1] - mid_y
        
        # Normalize the perpendicular vector
        basket_dist = math.sqrt(basket_dx * basket_dx + basket_dy * basket_dy)
        if basket_dist > 0:
            basket_dx /= basket_dist
            basket_dy /= basket_dist
        
        # Apply proper rotational direction
        if 'ccw' in action_type:
            # Counter-clockwise: rotate 90 degrees counter-clockwise (-dy, dx)
            perp_dx = -basket_dy
            perp_dy = basket_dx
        else:
            # Clockwise: rotate 90 degrees clockwise (dy, -dx)
            perp_dx = basket_dy
            perp_dy = -basket_dx
        
        # Update basket_dx and basket_dy to use the rotational perpendicular
        basket_dx = perp_dx
        basket_dy = perp_dy
        
        # Calculate curve strength using same formula as drawing functions
        curve_strength = 20 * (2 ** level)
        control_x = mid_x + curve_strength * basket_dx
        control_y = mid_y + curve_strength * basket_dy
        control_pt = (int(control_x), int(control_y))
        
        # Generate curve points
        return generate_bezier_points(start_pos, end_pos, control_pt, num_points)
    else:
        # For straight actions, use linear interpolation
        points = []
        for i in range(num_points + 1):
            t = i / num_points
            x = int(start_pos[0] + t * (end_pos[0] - start_pos[0]))
            y = int(start_pos[1] + t * (end_pos[1] - start_pos[1]))
            points.append((x, y))
        return points

def draw_curve(img, pt1, pt2, control_pt, color=(0, 0, 255), thickness=2, num_points=30):
    """Draw a quadratic Bezier curve from pt1 to pt2 with control_pt."""
    # Generate points along the curve
    points = generate_bezier_points(pt1, pt2, control_pt, num_points)
    
    # Draw the curve as a series of lines
    for i in range(len(points) - 1):
        cv.line(img, points[i], points[i + 1], color, thickness, cv.LINE_AA)
    
    return img, points


def draw_wavy_line(img, pt1, pt2, color=(0, 0, 255), thickness=2, wave_height=10, num_waves=5):
    """Draw a wavy (sine wave) line from pt1 to pt2."""
    # Calculate the distance and angle of the line
    dx = pt2[0] - pt1[0]
    dy = pt2[1] - pt1[1]
    dist = math.sqrt(dx * dx + dy * dy)
    angle = math.atan2(dy, dx)
    
    # Calculate the perpendicular direction
    perp_x = -math.sin(angle)
    perp_y = math.cos(angle)
    
    # Generate points along the wavy line
    points = []
    num_points = 50
    for i in range(num_points + 1):
        t = i / num_points
        # Base point along the straight line
        base_x = pt1[0] + t * dx
        base_y = pt1[1] + t * dy
        
        # Add a sine wave perpendicular to the line
        wave = wave_height * math.sin(t * math.pi * 2 * num_waves)
        x = base_x + wave * perp_x
        y = base_y + wave * perp_y
        points.append((int(x), int(y)))
    
    # Draw the wavy line as a series of lines
    for i in range(len(points) - 1):
        cv.line(img, points[i], points[i + 1], color, thickness, cv.LINE_AA)
    
    return img, points


def draw_t_bar(img, position, direction_angle, length=20, color=(0, 0, 255), thickness=2):
    """Draw a T-bar at the given position, perpendicular to the direction angle."""
    # Calculate the perpendicular direction
    perp_angle = direction_angle + math.pi / 2
    
    # Calculate the endpoints of the T-bar
    p1 = (int(position[0] + length/2 * math.cos(perp_angle)), 
          int(position[1] + length/2 * math.sin(perp_angle)))
    p2 = (int(position[0] - length/2 * math.cos(perp_angle)), 
          int(position[1] - length/2 * math.sin(perp_angle)))
    
    # Draw the T-bar
    cv.line(img, p1, p2, color, thickness, cv.LINE_AA)
    
    return img


def draw_circle_end(img, position, radius=5, color=(0, 0, 255), thickness=2):
    """Draw a circle at the given position."""
    cv.circle(img, position, radius, color, thickness, cv.LINE_AA)
    return img


def draw_x_mark(img, position, size=10, color=(0, 0, 255), thickness=2):
    """Draw an X mark at the given position."""
    p1 = (position[0] - size, position[1] - size)
    p2 = (position[0] + size, position[1] + size)
    p3 = (position[0] - size, position[1] + size)
    p4 = (position[0] + size, position[1] - size)
    
    cv.line(img, p1, p2, color, thickness, cv.LINE_AA)
    cv.line(img, p3, p4, color, thickness, cv.LINE_AA)
    
    return img


def draw_starburst(img, position, size=15, color=(0, 0, 255), thickness=2):
    """Draw a starburst (star) at the given position."""
    num_points = 8
    outer_radius = size
    inner_radius = size / 2
    
    points = []
    for i in range(num_points * 2):
        angle = i * math.pi / num_points
        radius = outer_radius if i % 2 == 0 else inner_radius
        x = position[0] + radius * math.cos(angle)
        y = position[1] + radius * math.sin(angle)
        points.append((int(x), int(y)))
    
    # Connect the points to form a star
    for i in range(len(points)):
        cv.line(img, points[i], points[(i + 1) % len(points)], color, thickness, cv.LINE_AA)
    
    return img


def draw_hourglass(img, position, size=15, color=(0, 0, 255), thickness=2):
    """Draw an hourglass icon at the given position."""
    # Top triangle
    p1 = (position[0] - size, position[1] - size)
    p2 = (position[0] + size, position[1] - size)
    p3 = position
    
    # Bottom triangle
    p4 = (position[0] - size, position[1] + size)
    p5 = (position[0] + size, position[1] + size)
    
    # Draw the hourglass
    cv.line(img, p1, p2, color, thickness, cv.LINE_AA)  # Top line
    cv.line(img, p1, p3, color, thickness, cv.LINE_AA)  # Top-left to center
    cv.line(img, p2, p3, color, thickness, cv.LINE_AA)  # Top-right to center
    cv.line(img, p3, p4, color, thickness, cv.LINE_AA)  # Center to bottom-left
    cv.line(img, p3, p5, color, thickness, cv.LINE_AA)  # Center to bottom-right
    cv.line(img, p4, p5, color, thickness, cv.LINE_AA)  # Bottom line
    
    return img


# Specific drawing functions for each action type

# Use action line settings from config file
ACTION_THICKNESS = config.ACTION_LINE_THICKNESS

# Helper function to get the appropriate color for each action type
def get_action_color(action_type):
    """Get the appropriate color for the given action type from the config file."""
    # Extract the base action type (e.g., 'cut' from 'cut:basket:1')
    base_action = action_type.split(':')[0]
    
    # Get the color from the config file, or use default if not found
    if base_action in config.ACTION_LINE_COLORS:
        color_rgb = config.ACTION_LINE_COLORS[base_action]
    else:
        color_rgb = config.ACTION_LINE_COLORS['default']
    
    # Convert from RGB to BGR for OpenCV
    return (color_rgb[2], color_rgb[1], color_rgb[0])

# Movement actions
def draw_cut(img, start_pos, end_pos, color=None, thickness=ACTION_THICKNESS):
    """Draw a straight solid arrow (cut)."""
    if color is None:
        color = get_action_color('cut')
    return draw_arrow(img, start_pos, end_pos, color, thickness)


def draw_vcut(img, start_pos, mid_pos, end_pos, color=None, thickness=ACTION_THICKNESS):
    """Draw a V-shaped cut with two segments and one arrowhead."""
    if color is None:
        color = get_action_color('cut')
    # Draw first segment (no arrowhead)
    cv.line(img, start_pos, mid_pos, color, thickness)
    # Draw second segment with arrowhead
    return draw_arrow(img, mid_pos, end_pos, color, thickness)


def draw_cut_cw(img, start_pos, end_pos, basket_pos, level, color=None, thickness=ACTION_THICKNESS):
    if color is None:
        color = get_action_color('cut')
    """Draw a curved arrow bending in a clockwise direction."""
    # Calculate the midpoint between start and end
    mid_x = (start_pos[0] + end_pos[0]) / 2
    mid_y = (start_pos[1] + end_pos[1]) / 2
    
    # Calculate the vector from start to end
    dx = end_pos[0] - start_pos[0]
    dy = end_pos[1] - start_pos[1]
    
    # Calculate the perpendicular vector for clockwise direction
    # For clockwise: rotate the movement vector 90 degrees clockwise
    # If movement vector is (dx, dy), clockwise perpendicular is (dy, -dx)
    perp_dx = dy
    perp_dy = -dx
    
    # Normalize the perpendicular vector
    perp_dist = math.sqrt(perp_dx * perp_dx + perp_dy * perp_dy)
    if perp_dist > 0:
        perp_dx /= perp_dist
        perp_dy /= perp_dist
    
    # Adjust the control point based on the level (1, 2, or 3)
    # Higher level means tighter curve
    # Level 1: 40px, Level 2: 80px, Level 3: 160px for better gradient
    curve_strength = 20 * (2 ** level)
    control_x = mid_x + curve_strength * perp_dx
    control_y = mid_y + curve_strength * perp_dy
    control_pt = (int(control_x), int(control_y))
    
    # Draw the curved arrow
    img, points = draw_curve(img, start_pos, end_pos, control_pt, color, thickness)
    
    # Add arrowhead at the end
    if len(points) >= 2:
        # Get the last two points to calculate the direction for the arrowhead
        p1 = points[-2]
        p2 = points[-1]
        angle = math.atan2(p2[1] - p1[1], p2[0] - p1[0])
        
        # Draw the arrowhead
        arrow_size = 12  # Slightly larger arrowhead for thicker lines
        a1 = (int(p2[0] - arrow_size * math.cos(angle - math.pi/6)),
              int(p2[1] - arrow_size * math.sin(angle - math.pi/6)))
        a2 = (int(p2[0] - arrow_size * math.cos(angle + math.pi/6)),
              int(p2[1] - arrow_size * math.sin(angle + math.pi/6)))
        
        cv.line(img, p2, a1, color, thickness, cv.LINE_AA)
        cv.line(img, p2, a2, color, thickness, cv.LINE_AA)
    
    return img


def draw_cut_ccw(img, start_pos, end_pos, basket_pos, level, color=None, thickness=ACTION_THICKNESS):
    if color is None:
        color = get_action_color('cut')
    """Draw a curved arrow bending in a counter-clockwise direction."""
    # Calculate the midpoint between start and end
    mid_x = (start_pos[0] + end_pos[0]) / 2
    mid_y = (start_pos[1] + end_pos[1]) / 2
    
    # Calculate the vector from start to end
    dx = end_pos[0] - start_pos[0]
    dy = end_pos[1] - start_pos[1]
    
    # Calculate the perpendicular vector for counter-clockwise direction
    # For counter-clockwise: rotate the movement vector 90 degrees counter-clockwise
    # If movement vector is (dx, dy), counter-clockwise perpendicular is (-dy, dx)
    perp_dx = -dy
    perp_dy = dx
    
    # Normalize the perpendicular vector
    perp_dist = math.sqrt(perp_dx * perp_dx + perp_dy * perp_dy)
    if perp_dist > 0:
        perp_dx /= perp_dist
        perp_dy /= perp_dist
    
    # Adjust the control point based on the level (1, 2, or 3)
    # Higher level means tighter curve
    # Level 1: 40px, Level 2: 80px, Level 3: 160px for better gradient
    curve_strength = 20 * (2 ** level)
    control_x = mid_x + curve_strength * perp_dx
    control_y = mid_y + curve_strength * perp_dy
    control_pt = (int(control_x), int(control_y))
    
    # Draw the curved arrow
    img, points = draw_curve(img, start_pos, end_pos, control_pt, color, thickness)
    
    # Add arrowhead at the end
    if len(points) >= 2:
        # Get the last two points to calculate the direction for the arrowhead
        p1 = points[-2]
        p2 = points[-1]
        angle = math.atan2(p2[1] - p1[1], p2[0] - p1[0])
        
        # Draw the arrowhead
        arrow_size = 12  # Slightly larger arrowhead for thicker lines
        a1 = (int(p2[0] - arrow_size * math.cos(angle - math.pi/6)),
              int(p2[1] - arrow_size * math.sin(angle - math.pi/6)))
        a2 = (int(p2[0] - arrow_size * math.cos(angle + math.pi/6)),
              int(p2[1] - arrow_size * math.sin(angle + math.pi/6)))
        
        cv.line(img, p2, a1, color, thickness, cv.LINE_AA)
        cv.line(img, p2, a2, color, thickness, cv.LINE_AA)
    
    return img


# Dribble actions
def draw_dribble(img, start_pos, end_pos, color=None, thickness=ACTION_THICKNESS, wave_height=8, num_waves=5):
    """Draw a wavy line (sine wave) with an arrowhead for dribble."""
    if color is None:
        color = get_action_color('dribble')
    # Draw the wavy line with arrowhead - draw_wavy_line returns (img, points), we only want img
    result_img, _ = draw_wavy_line(img, start_pos, end_pos, color, thickness, wave_height, num_waves)
    return result_img


def draw_dribble_cw(img, start_pos, end_pos, basket_pos, level, color=None, thickness=ACTION_THICKNESS):
    if color is None:
        color = get_action_color('dribble')
    """Draw a wavy line curved in a clockwise direction for dribble:cw."""
    # Calculate the midpoint between start and end
    mid_x = (start_pos[0] + end_pos[0]) / 2
    mid_y = (start_pos[1] + end_pos[1]) / 2
    
    # Calculate the vector from start to end
    dx = end_pos[0] - start_pos[0]
    dy = end_pos[1] - start_pos[1]
    
    # Calculate the perpendicular vector for clockwise direction
    # For clockwise: rotate the movement vector 90 degrees clockwise
    # If movement vector is (dx, dy), clockwise perpendicular is (dy, -dx)
    perp_dx = dy
    perp_dy = -dx
    
    # Normalize the perpendicular vector
    perp_dist = math.sqrt(perp_dx * perp_dx + perp_dy * perp_dy)
    if perp_dist > 0:
        perp_dx /= perp_dist
        perp_dy /= perp_dist
    
    # Adjust the control point based on the level (1, 2, or 3)
    # Higher level means tighter curve
    # Level 1: 40px, Level 2: 80px, Level 3: 160px for better gradient
    curve_strength = 20 * (2 ** level)
    control_x = mid_x + curve_strength * perp_dx
    control_y = mid_y + curve_strength * perp_dy
    control_pt = (int(control_x), int(control_y))
    
    # Generate points along the curved path
    points = []
    num_points = 50
    for t in range(num_points + 1):
        t = t / num_points
        # Quadratic Bezier formula
        x = (1 - t) * (1 - t) * start_pos[0] + 2 * (1 - t) * t * control_pt[0] + t * t * end_pos[0]
        y = (1 - t) * (1 - t) * start_pos[1] + 2 * (1 - t) * t * control_pt[1] + t * t * end_pos[1]
        points.append((int(x), int(y)))
    
    # Draw wavy line along the curved path
    for i in range(len(points) - 1):
        # For each segment, add a small sine wave perpendicular to the path
        p1 = points[i]
        p2 = points[i+1]
        
        # Calculate the direction of this segment
        seg_dx = p2[0] - p1[0]
        seg_dy = p2[1] - p1[1]
        seg_len = math.sqrt(seg_dx * seg_dx + seg_dy * seg_dy)
        
        if seg_len > 0:
            # Calculate perpendicular direction
            perp_dx = -seg_dy / seg_len
            perp_dy = seg_dx / seg_len
            
            # Add a sine wave effect
            wave = 5 * math.sin(i / len(points) * math.pi * 10)
            
            # Calculate the wavy points
            wavy_p1 = (int(p1[0] + wave * perp_dx), int(p1[1] + wave * perp_dy))
            wavy_p2 = (int(p2[0] + wave * perp_dx), int(p2[1] + wave * perp_dy))
            
            # Draw the wavy segment
            cv.line(img, wavy_p1, wavy_p2, color, thickness, cv.LINE_AA)
    
    # Add arrowhead at the end
    if len(points) >= 2:
        p1 = points[-2]
        p2 = points[-1]
        angle = math.atan2(p2[1] - p1[1], p2[0] - p1[0])
        
        arrow_size = 12  # Slightly larger arrowhead for thicker lines
        a1 = (int(p2[0] - arrow_size * math.cos(angle - math.pi/6)),
              int(p2[1] - arrow_size * math.sin(angle - math.pi/6)))
        a2 = (int(p2[0] - arrow_size * math.cos(angle + math.pi/6)),
              int(p2[1] - arrow_size * math.sin(angle + math.pi/6)))
        
        cv.line(img, p2, a1, color, thickness, cv.LINE_AA)
        cv.line(img, p2, a2, color, thickness, cv.LINE_AA)
    
    return img


def draw_dribble_ccw(img, start_pos, end_pos, basket_pos, level, color=None, thickness=ACTION_THICKNESS):
    if color is None:
        color = get_action_color('dribble')
    """Draw a wavy line curved in a counter-clockwise direction for dribble:ccw."""
    # Calculate the midpoint between start and end
    mid_x = (start_pos[0] + end_pos[0]) / 2
    mid_y = (start_pos[1] + end_pos[1]) / 2
    
    # Calculate the vector from start to end
    dx = end_pos[0] - start_pos[0]
    dy = end_pos[1] - start_pos[1]
    
    # Calculate the perpendicular vector for counter-clockwise direction
    # For counter-clockwise: rotate the movement vector 90 degrees counter-clockwise
    # If movement vector is (dx, dy), counter-clockwise perpendicular is (-dy, dx)
    perp_dx = -dy
    perp_dy = dx
    
    # Normalize the perpendicular vector
    perp_dist = math.sqrt(perp_dx * perp_dx + perp_dy * perp_dy)
    if perp_dist > 0:
        perp_dx /= perp_dist
        perp_dy /= perp_dist
    
    # Adjust the control point based on the level (1, 2, or 3)
    # Higher level means tighter curve
    # Level 1: 40px, Level 2: 80px, Level 3: 160px for better gradient
    curve_strength = 20 * (2 ** level)
    control_x = mid_x + curve_strength * perp_dx
    control_y = mid_y + curve_strength * perp_dy
    control_pt = (int(control_x), int(control_y))
    
    # Generate points along the curved path
    points = []
    num_points = 50
    for t in range(num_points + 1):
        t = t / num_points
        # Quadratic Bezier formula
        x = (1 - t) * (1 - t) * start_pos[0] + 2 * (1 - t) * t * control_pt[0] + t * t * end_pos[0]
        y = (1 - t) * (1 - t) * start_pos[1] + 2 * (1 - t) * t * control_pt[1] + t * t * end_pos[1]
        points.append((int(x), int(y)))
    
    # Draw wavy line along the curved path
    for i in range(len(points) - 1):
        # For each segment, add a small sine wave perpendicular to the path
        p1 = points[i]
        p2 = points[i+1]
        
        # Calculate the direction of this segment
        seg_dx = p2[0] - p1[0]
        seg_dy = p2[1] - p1[1]
        seg_len = math.sqrt(seg_dx * seg_dx + seg_dy * seg_dy)
        
        if seg_len > 0:
            # Calculate perpendicular direction
            perp_dx = -seg_dy / seg_len
            perp_dy = seg_dx / seg_len
            
            # Add a sine wave effect
            wave = 5 * math.sin(i / len(points) * math.pi * 10)
            
            # Calculate the wavy points
            wavy_p1 = (int(p1[0] + wave * perp_dx), int(p1[1] + wave * perp_dy))
            wavy_p2 = (int(p2[0] + wave * perp_dx), int(p2[1] + wave * perp_dy))
            
            # Draw the wavy segment
            cv.line(img, wavy_p1, wavy_p2, color, thickness, cv.LINE_AA)
    
    # Add arrowhead at the end
    if len(points) >= 2:
        p1 = points[-2]
        p2 = points[-1]
        angle = math.atan2(p2[1] - p1[1], p2[0] - p1[0])
        
        arrow_size = 12  # Slightly larger arrowhead for thicker lines
        a1 = (int(p2[0] - arrow_size * math.cos(angle - math.pi/6)),
              int(p2[1] - arrow_size * math.sin(angle - math.pi/6)))
        a2 = (int(p2[0] - arrow_size * math.cos(angle + math.pi/6)),
              int(p2[1] - arrow_size * math.sin(angle + math.pi/6)))
        
        cv.line(img, p2, a1, color, thickness, cv.LINE_AA)
        cv.line(img, p2, a2, color, thickness, cv.LINE_AA)
    
    return img


# Screen actions
def draw_screen(img, start_pos, screen_pos, color=None, thickness=ACTION_THICKNESS):
    if color is None:
        color = get_action_color('screen')
    """Draw a straight line ending with a T-bar for screen."""
    # Draw the line from start to screen position
    cv.line(img, start_pos, screen_pos, color, thickness, cv.LINE_AA)
    
    # Calculate the angle of the line
    angle = math.atan2(screen_pos[1] - start_pos[1], screen_pos[0] - start_pos[0])
    
    # Draw the T-bar at the screen position
    return draw_t_bar(img, screen_pos, angle, 30, color, thickness)


def draw_screen_slip(img, start_pos, screen_pos, end_pos, color=None, thickness=ACTION_THICKNESS):
    if color is None:
        color = get_action_color('screen')
    """Draw a T-bar at screen_pos and then a dashed arrow to end_pos for screen:slip."""
    # Draw the line from start to screen position
    cv.line(img, start_pos, screen_pos, color, thickness, cv.LINE_AA)
    
    # Calculate the angle of the line
    angle = math.atan2(screen_pos[1] - start_pos[1], screen_pos[0] - start_pos[0])
    
    # Draw the T-bar at the screen position
    img = draw_t_bar(img, screen_pos, angle, 30, color, thickness)
    
    # Draw a dashed line from screen position to end position
    img = draw_dashed_line(img, screen_pos, end_pos, color, thickness)
    
    # Add arrowhead at the end
    angle = math.atan2(end_pos[1] - screen_pos[1], end_pos[0] - screen_pos[0])
    arrow_size = 12  # Slightly larger arrowhead for thicker lines
    a1 = (int(end_pos[0] - arrow_size * math.cos(angle - math.pi/6)),
          int(end_pos[1] - arrow_size * math.sin(angle - math.pi/6)))
    a2 = (int(end_pos[0] - arrow_size * math.cos(angle + math.pi/6)),
          int(end_pos[1] - arrow_size * math.sin(angle + math.pi/6)))
    
    cv.line(img, end_pos, a1, color, thickness, cv.LINE_AA)
    cv.line(img, end_pos, a2, color, thickness, cv.LINE_AA)
    
    return img


def draw_screen_ghost(img, start_pos, screen_pos, end_pos, color=None, thickness=ACTION_THICKNESS):
    if color is None:
        color = get_action_color('screen')
    """Draw a dashed line stopping short of T-bar, then solid arrow to end_pos for screen:ghost."""
    # Calculate the vector from start to screen position
    dx = screen_pos[0] - start_pos[0]
    dy = screen_pos[1] - start_pos[1]
    dist = math.sqrt(dx * dx + dy * dy)
    
    # Calculate a point slightly before the screen position (90% of the way)
    if dist > 0:
        pre_screen_x = start_pos[0] + 0.9 * dx
        pre_screen_y = start_pos[1] + 0.9 * dy
        pre_screen_pos = (int(pre_screen_x), int(pre_screen_y))
        
        # Draw a dashed line from start to just before the screen position
        img = draw_dashed_line(img, start_pos, pre_screen_pos, color, thickness)
        
        # Calculate the angle of the line
        angle = math.atan2(dy, dx)
        
        # Draw the T-bar at the screen position
        img = draw_t_bar(img, screen_pos, angle, 30, color, thickness)
        
        # Draw a solid arrow from screen position to end position
        img = draw_arrow(img, screen_pos, end_pos, color, thickness)
    
    return img


def draw_screen_pop(img, start_pos, screen_pos, end_pos, basket_pos, color=None, thickness=ACTION_THICKNESS):
    if color is None:
        color = get_action_color('screen')
    """Draw a line with T-bar, followed by solid arrow angling away from hoop for screen:pop."""
    # Draw the line from start to screen position
    cv.line(img, start_pos, screen_pos, color, thickness, cv.LINE_AA)
    
    # Calculate the angle of the line
    angle = math.atan2(screen_pos[1] - start_pos[1], screen_pos[0] - start_pos[0])
    
    # Draw the T-bar at the screen position
    img = draw_t_bar(img, screen_pos, angle, 30, color, thickness)
    
    # Calculate the vector from screen to end position
    dx = end_pos[0] - screen_pos[0]
    dy = end_pos[1] - screen_pos[1]
    
    # Calculate the vector from screen to basket
    basket_dx = basket_pos[0] - screen_pos[0]
    basket_dy = basket_pos[1] - screen_pos[1]
    
    # Check if the end position is already angling away from the basket
    # by calculating the dot product of the two vectors
    dot_product = dx * basket_dx + dy * basket_dy
    
    # If dot product is negative, the vectors are pointing in opposite directions
    # which means the end position is already angling away from the basket
    if dot_product < 0:
        # Draw a solid arrow from screen position to end position
        img = draw_arrow(img, screen_pos, end_pos, color, thickness)
    else:
        # Need to adjust the end position to angle away from the basket
        # Calculate the perpendicular vector pointing away from the basket
        basket_dist = math.sqrt(basket_dx * basket_dx + basket_dy * basket_dy)
        if basket_dist > 0:
            # Normalize and invert to point away
            away_dx = -basket_dx / basket_dist
            away_dy = -basket_dy / basket_dist
            
            # Calculate a control point that's away from the basket
            mid_x = (screen_pos[0] + end_pos[0]) / 2
            mid_y = (screen_pos[1] + end_pos[1]) / 2
            
            control_x = mid_x + 50 * away_dx
            control_y = mid_y + 50 * away_dy
            control_pt = (int(control_x), int(control_y))
            
            # Draw a curved arrow from screen position to end position
            img, points = draw_curve(img, screen_pos, end_pos, control_pt, color, thickness)
            
            # Add arrowhead at the end
            if len(points) >= 2:
                p1 = points[-2]
                p2 = points[-1]
                angle = math.atan2(p2[1] - p1[1], p2[0] - p1[0])
                
                arrow_size = 12  # Slightly larger arrowhead for thicker lines
                a1 = (int(p2[0] - arrow_size * math.cos(angle - math.pi/6)),
                      int(p2[1] - arrow_size * math.sin(angle - math.pi/6)))
                a2 = (int(p2[0] - arrow_size * math.cos(angle + math.pi/6)),
                      int(p2[1] - arrow_size * math.sin(angle + math.pi/6)))
                
                cv.line(img, p2, a1, color, thickness, cv.LINE_AA)
                cv.line(img, p2, a2, color, thickness, cv.LINE_AA)
        else:
            # Fallback to straight arrow if we can't calculate the direction
            img = draw_arrow(img, screen_pos, end_pos, color, thickness)
    
    return img


# Ball actions
def draw_pass(img, start_pos, end_pos, color=None, thickness=ACTION_THICKNESS):
    if color is None:
        color = get_action_color('pass')
    """Draw a dotted straight line with a small open arrowhead for pass."""
    # Draw a dashed line for the pass
    img = draw_dashed_line(img, start_pos, end_pos, color, thickness)
    
    # Add a small open arrowhead at the end
    angle = math.atan2(end_pos[1] - start_pos[1], end_pos[0] - start_pos[0])
    arrow_size = 10  # Slightly larger arrowhead for thicker lines
    
    # Calculate arrowhead points
    a1 = (int(end_pos[0] - arrow_size * math.cos(angle - math.pi/6)),
          int(end_pos[1] - arrow_size * math.sin(angle - math.pi/6)))
    a2 = (int(end_pos[0] - arrow_size * math.cos(angle + math.pi/6)),
          int(end_pos[1] - arrow_size * math.sin(angle + math.pi/6)))
    
    # Draw the open arrowhead (just the two lines, not filled)
    cv.line(img, end_pos, a1, color, thickness, cv.LINE_AA)
    cv.line(img, end_pos, a2, color, thickness, cv.LINE_AA)
    
    return img


def draw_pass_fake(img, start_pos, end_pos, color=None, thickness=ACTION_THICKNESS):
    if color is None:
        color = get_action_color('pass')
    """Draw a short dotted line that ends in an X symbol for pass:fake."""
    # Calculate the vector from start to end
    dx = end_pos[0] - start_pos[0]
    dy = end_pos[1] - start_pos[1]
    dist = math.sqrt(dx * dx + dy * dy)
    
    # Calculate a point 60% of the way from start to end
    if dist > 0:
        fake_end_x = start_pos[0] + 0.6 * dx
        fake_end_y = start_pos[1] + 0.6 * dy
        fake_end_pos = (int(fake_end_x), int(fake_end_y))
        
        # Draw a dashed line from start to the fake end position
        img = draw_dashed_line(img, start_pos, fake_end_pos, color, thickness)
        
        # Draw an X mark at the fake end position
        img = draw_x_mark(img, fake_end_pos, 12, color, thickness)  # Slightly larger X mark for thicker lines
    
    return img


def draw_pass_read(img, start_pos, end_positions, color=None, thickness=ACTION_THICKNESS):
    if color is None:
        color = get_action_color('pass')
    """Draw multiple faint dotted lines with circles at the ends for pass:read."""
    # Use a more transparent color for the read lines
    faint_color = (int(color[0] * 0.7), int(color[1] * 0.7), int(color[2] * 0.7))
    
    # Draw a dotted line to each potential receiver
    for end_pos in end_positions:
        # Draw a dashed line with larger gaps for a more faint appearance
        img = draw_dashed_line(img, start_pos, end_pos, faint_color, thickness, 5, 10)
        
        # Draw a circle at the end
        img = draw_circle_end(img, end_pos, 8, faint_color, thickness)  # Slightly larger circle for thicker lines
    
    return img


def draw_shoot(img, start_pos, color=None, thickness=ACTION_THICKNESS):
    if color is None:
        color = get_action_color('default')  # Using default color for shoot action
    """Draw a short upward arc ending in a starburst for shoot."""
    # Calculate the end position for the arc (above the start position)
    arc_height = 40
    arc_end_pos = (start_pos[0], start_pos[1] - arc_height)
    
    # Calculate a control point for the arc (to the right of the midpoint)
    control_x = start_pos[0] + 20
    control_y = start_pos[1] - arc_height / 2
    control_pt = (int(control_x), int(control_y))
    
    # Draw the arc
    img, _ = draw_curve(img, start_pos, arc_end_pos, control_pt, color, thickness)
    
    # Draw a starburst at the end of the arc
    starburst_pos = (arc_end_pos[0], arc_end_pos[1] - 10)
    img = draw_starburst(img, starburst_pos, 18, color, thickness)  # Slightly larger starburst for thicker lines
    
    return img


# Wait action
def draw_wait(img, position, color=None, thickness=ACTION_THICKNESS):
    if color is None:
        color = get_action_color('default')  # Using default color for wait action
    """Draw an hourglass icon for wait action."""
    return draw_hourglass(img, position, 18, color, thickness)  # Slightly larger hourglass for thicker lines


# Player icons
def draw_basketball(img, position, size=config.BASKETBALL_SIZE):
    """Draw a basketball icon at the given position."""
    # Use basketball colors from config
    ball_color = (config.BASKETBALL_COLOR[2], config.BASKETBALL_COLOR[1], config.BASKETBALL_COLOR[0])  # BGR format
    line_color = (config.BASKETBALL_LINE_COLOR[2], config.BASKETBALL_LINE_COLOR[1], config.BASKETBALL_LINE_COLOR[0])  # BGR format
    
    # Ensure position is a tuple of integers
    if position is None:
        logger.warning(f"Invalid position for basketball")
        return img
    
    # Convert position coordinates to integers
    position = (int(position[0]), int(position[1]))
    
    # Draw the basketball (filled circle)
    cv.circle(img, position, size, ball_color, -1)  # -1 for filled circle
    
    # Draw the black border
    cv.circle(img, position, size, line_color, 1)
    
    # Draw the characteristic lines on the basketball
    # Horizontal line
    cv.line(img, (position[0] - size, position[1]), (position[0] + size, position[1]), line_color, 1, cv.LINE_AA)
    # Vertical line
    cv.line(img, (position[0], position[1] - size), (position[0], position[1] + size), line_color, 1, cv.LINE_AA)
    # Curved line (top half)
    cv.ellipse(img, position, (size, size//2), 0, 0, 180, line_color, 1, cv.LINE_AA)
    # Curved line (bottom half)
    cv.ellipse(img, position, (size, size//2), 0, 180, 360, line_color, 1, cv.LINE_AA)
    
    return img

def draw_offensive_player(img, position, player_label, cell_size=config.PLAYER_ICON_SIZE, has_ball=False):
    """Draw an offensive player as an orange circle with the player number."""
    # Debug: Check if img is valid
    if img is None:
        logger.error(f"draw_offensive_player: img is None for player {player_label}")
        return img
    if not isinstance(img, np.ndarray):
        logger.error(f"draw_offensive_player: img is not a numpy array, it's {type(img)} for player {player_label}")
        return img
    
    # Use offensive player color from config
    color = (config.OFFENSIVE_PLAYER_COLOR[2], config.OFFENSIVE_PLAYER_COLOR[1], config.OFFENSIVE_PLAYER_COLOR[0])  # BGR format
    
    # Ensure position is a tuple of integers
    if position is None:
        logger.warning(f"Invalid position for player {player_label}")
        return img
    
    # Convert position coordinates to integers
    try:
        position = (int(position[0]), int(position[1]))
    except Exception as e:
        logger.error(f"draw_offensive_player: Error converting position to integers: {e} for player {player_label}")
        return img
    
    # Draw a filled circle - 4 times larger
    radius = int(cell_size * 0.4 * 4)  # Size to match grid cells, 4x larger
    try:
        cv.circle(img, position, radius, color, -1)  # -1 for filled circle
    except Exception as e:
        logger.error(f"draw_offensive_player: Error drawing circle: {e} for player {player_label}")
        return img
    
    # Draw a black border
    cv.circle(img, position, radius, (0, 0, 0), 3)  # Thicker border for larger icon
    
    # Add the player number/label
    if player_label.startswith('o'):
        player_num = player_label[1:]  # Extract number after 'o'
        font = cv.FONT_HERSHEY_SIMPLEX
        font_scale = config.PLAYER_LABEL_FONT_SIZE  # Use font size from config
        text_size = cv.getTextSize(player_num, font, font_scale, 3)[0]
        text_x = position[0] - text_size[0] // 2
        text_y = position[1] + text_size[1] // 2
        label_color = (config.PLAYER_LABEL_COLOR[2], config.PLAYER_LABEL_COLOR[1], config.PLAYER_LABEL_COLOR[0])  # BGR format
        cv.putText(img, player_num, (text_x, text_y), font, font_scale, label_color, 3, cv.LINE_AA)
    
    # If this player has the ball, draw a basketball icon next to them
    if has_ball:
        # Position the ball beside the player using the configured distance
        ball_pos = (position[0] + radius + config.BASKETBALL_DISTANCE, position[1])
        img = draw_basketball(img, ball_pos, size=config.BASKETBALL_SIZE)
    
    return img


def draw_defensive_player(img, position, player_label, cell_size=config.PLAYER_ICON_SIZE):
    """Draw a defensive player as a blue square with the player number."""
    # Use defensive player color from config
    color = (config.DEFENSIVE_PLAYER_COLOR[2], config.DEFENSIVE_PLAYER_COLOR[1], config.DEFENSIVE_PLAYER_COLOR[0])  # BGR format
    
    # Ensure position is a tuple of integers
    if position is None:
        logger.warning(f"Invalid position for player {player_label}")
        return img
    
    # Convert position coordinates to integers
    position = (int(position[0]), int(position[1]))
    
    # Calculate square size to match grid cells - 4 times larger
    half_size = int(cell_size * 0.4 * 4)  # 4x larger
    top_left = (position[0] - half_size, position[1] - half_size)
    bottom_right = (position[0] + half_size, position[1] + half_size)
    
    # Draw a filled square
    cv.rectangle(img, top_left, bottom_right, color, -1)  # -1 for filled rectangle
    
    # Draw a black border
    cv.rectangle(img, top_left, bottom_right, (0, 0, 0), 3)  # Thicker border for larger icon
    
    # Add the player number/label
    if player_label.startswith('d'):
        player_num = player_label[1:]  # Extract number after 'd'
        font = cv.FONT_HERSHEY_SIMPLEX
        font_scale = config.PLAYER_LABEL_FONT_SIZE  # Use font size from config
        text_size = cv.getTextSize(player_num, font, font_scale, 3)[0]
        text_x = position[0] - text_size[0] // 2
        text_y = position[1] + text_size[1] // 2
        label_color = (config.PLAYER_LABEL_COLOR[2], config.PLAYER_LABEL_COLOR[1], config.PLAYER_LABEL_COLOR[0])  # BGR format
        cv.putText(img, player_num, (text_x, text_y), font, font_scale, label_color, 3, cv.LINE_AA)
    
    return img


def draw_player(img, position, player_label, cell_size=config.PLAYER_ICON_SIZE):
    """Draw a player icon based on the player label (o for offensive, d for defensive)."""
    # Debug: Check if img is valid
    if img is None:
        logger.error(f"draw_player: img is None")
        return img
    if not isinstance(img, np.ndarray):
        logger.error(f"draw_player: img is not a numpy array, it's {type(img)}")
        return img
    
    # Debug: Check if position is valid
    if position is None:
        logger.error(f"draw_player: position is None for player {player_label}")
        return img
    
    # Debug: Check player_label
    logger.debug(f"draw_player: Drawing player {player_label} at position {position}")
    
    if player_label.startswith('o'):
        return draw_offensive_player(img, position, player_label, cell_size)
    elif player_label.startswith('d'):
        return draw_defensive_player(img, position, player_label, cell_size)
    elif player_label.startswith('b'):
        # Basketball entities are drawn separately
        pass
    return img  # Return unchanged if not a recognized player type


def draw_basketball_action(img, action_type, start_pos, target_pos, color=(0, 102, 204), thickness=3):
    """Draw a basketball action on the court image based on its type and positions."""
    # If we couldn't find coordinates, return without drawing
    if not start_pos or not target_pos:
        logger.warning(f"Missing coordinates for basketball action {action_type}: start={start_pos}, target={target_pos}")
        return img
    
    # Ensure positions are tuples of integers
    start_pos = (int(start_pos[0]), int(start_pos[1]))
    target_pos = (int(target_pos[0]), int(target_pos[1]))
    
    # Draw basketball at the start position
    img = draw_basketball(img, start_pos)
    
    # Handle different basketball action types
    if action_type == 'with_player':
        # No need to draw anything else, the ball is already drawn at the player's position
        pass
    elif action_type == 'passed_to':
        # Draw a dotted line with an arrowhead for a pass
        img = draw_dashed_line(img, start_pos, target_pos, color, thickness)
        
        # Calculate the angle of the line
        angle = math.atan2(target_pos[1] - start_pos[1], target_pos[0] - start_pos[0])
        
        # Calculate arrowhead points
        arrow_size = 15
        a1 = (int(target_pos[0] - arrow_size * math.cos(angle - math.pi/6)),
              int(target_pos[1] - arrow_size * math.sin(angle - math.pi/6)))
        a2 = (int(target_pos[0] - arrow_size * math.cos(angle + math.pi/6)),
              int(target_pos[1] - arrow_size * math.sin(angle + math.pi/6)))
        
        # Draw the arrowhead
        cv.line(img, target_pos, a1, color, thickness, cv.LINE_AA)
        cv.line(img, target_pos, a2, color, thickness, cv.LINE_AA)
    elif action_type == 'shot':
        # Draw an arc with a starburst at the end for a shot
        # Calculate a control point for the arc (above the midpoint)
        mid_x = (start_pos[0] + target_pos[0]) / 2
        mid_y = (start_pos[1] + target_pos[1]) / 2
        control_pt = (int(mid_x), int(mid_y - 50))  # Control point above the midpoint
        
        # Draw the arc
        img, _ = draw_curve(img, start_pos, target_pos, control_pt, color, thickness)
        
        # Draw a starburst at the target position (basket)
        img = draw_starburst(img, target_pos, 18, color, thickness)
    
    return img


# Action visualization functions
def draw_action(img, action_type, start_pos, target_positions, basket_pos):
    """Draw an action on the court image based on its type and positions."""
    # Debug: Check if img is valid
    if img is None:
        logger.error(f"draw_action: img is None for action {action_type}")
        return img
    if not isinstance(img, np.ndarray):
        logger.error(f"draw_action: img is not a numpy array, it's {type(img)} for action {action_type}")
        return img
    
    # If we couldn't find coordinates, return without drawing
    if not start_pos or (not target_positions and not action_type.startswith('wait') and not action_type.startswith('shoot')):
        logger.warning(f"Missing coordinates for action {action_type}: start={start_pos}, targets={target_positions}")
        return img
        
    # Ensure start_pos is a tuple of integers
    start_pos = (int(start_pos[0]), int(start_pos[1]))
    
    # Ensure basket_pos is a tuple of integers
    if basket_pos:
        basket_pos = (int(basket_pos[0]), int(basket_pos[1]))
    
    # Ensure all target positions are tuples of integers
    processed_targets = []
    for pos in target_positions:
        if pos:
            processed_targets.append((int(pos[0]), int(pos[1])))
    target_positions = processed_targets
    
    # Handle different action types
    action_parts = action_type.split(':')
    base_action = action_parts[0]
    
    if base_action == 'cut':
        if len(action_parts) == 1:
            # Simple cut
            if target_positions:
                result = draw_cut(img, start_pos, target_positions[0])
                # Debug: Check if result is valid
                if not isinstance(result, np.ndarray):
                    logger.error(f"draw_action: draw_cut returned {type(result)} instead of numpy array")
                    # Return the original image if the result is not valid
                    return img
                img = result
        elif len(action_parts) >= 2:
            if action_parts[1] == 'vcut':
                # V-cut with a midpoint
                if len(target_positions) >= 2:
                    mid_pos = target_positions[0]
                    end_pos = target_positions[1]
                    result = draw_vcut(img, start_pos, mid_pos, end_pos)
                    # Debug: Check if result is valid
                    if not isinstance(result, np.ndarray):
                        logger.error(f"draw_action: draw_vcut returned {type(result)} instead of numpy array")
                        # Return the original image if the result is not valid
                        return img
                    img = result
                elif target_positions:
                    # If only one target, calculate a midpoint
                    end_pos = target_positions[0]
                    mid_x = (start_pos[0] + end_pos[0]) / 2
                    mid_y = (start_pos[1] + end_pos[1]) / 2 + 50  # Offset to create a V
                    mid_pos = (int(mid_x), int(mid_y))
                    img = draw_vcut(img, start_pos, mid_pos, end_pos)
            elif action_parts[1] == 'cw' and len(action_parts) == 3:
                # Cut curving in a clockwise direction with level
                level = int(action_parts[2])
                if target_positions:
                    result = draw_cut_cw(img, start_pos, target_positions[0], basket_pos, level)
                    # Debug: Check if result is valid
                    if not isinstance(result, np.ndarray):
                        logger.error(f"draw_action: draw_cut_cw returned {type(result)} instead of numpy array")
                        # Return the original image if the result is not valid
                        return img
                    img = result
            elif action_parts[1] == 'ccw' and len(action_parts) == 3:
                # Cut curving in a counter-clockwise direction with level
                level = int(action_parts[2])
                if target_positions:
                    result = draw_cut_ccw(img, start_pos, target_positions[0], basket_pos, level)
                    # Debug: Check if result is valid
                    if not isinstance(result, np.ndarray):
                        logger.error(f"draw_action: draw_cut_ccw returned {type(result)} instead of numpy array")
                        # Return the original image if the result is not valid
                        return img
                    img = result
    
    elif base_action == 'dribble':
        if len(action_parts) == 1:
            # Simple dribble
            if target_positions:
                result = draw_dribble(img, start_pos, target_positions[0])
                # Debug: Check if result is valid
                if not isinstance(result, np.ndarray):
                    logger.error(f"draw_action: draw_dribble returned {type(result)} instead of numpy array")
                    # Return the original image if the result is not valid
                    return img
                img = result
        elif len(action_parts) >= 2:
            if action_parts[1] == 'cw' and len(action_parts) == 3:
                # Dribble curving in a clockwise direction with level
                level = int(action_parts[2])
                if target_positions:
                    img = draw_dribble_cw(img, start_pos, target_positions[0], basket_pos, level)
            elif action_parts[1] == 'ccw' and len(action_parts) == 3:
                # Dribble curving in a counter-clockwise direction with level
                level = int(action_parts[2])
                if target_positions:
                    img = draw_dribble_ccw(img, start_pos, target_positions[0], basket_pos, level)
    
    elif base_action == 'screen':
        if len(action_parts) == 1:
            # Simple screen
            if target_positions:
                img = draw_screen(img, start_pos, target_positions[0])
        elif len(action_parts) == 2:
            if action_parts[1] == 'slip':
                # Screen and slip
                if len(target_positions) >= 2:
                    screen_pos = target_positions[0]
                    end_pos = target_positions[1]
                    img = draw_screen_slip(img, start_pos, screen_pos, end_pos)
                elif target_positions:
                    # If only screen position, use a default end position
                    screen_pos = target_positions[0]
                    end_x = screen_pos[0] + 50
                    end_y = screen_pos[1] - 50
                    end_pos = (end_x, end_y)
                    img = draw_screen_slip(img, start_pos, screen_pos, end_pos)
            elif action_parts[1] == 'ghost':
                # Ghost screen
                if len(target_positions) >= 2:
                    screen_pos = target_positions[0]
                    end_pos = target_positions[1]
                    img = draw_screen_ghost(img, start_pos, screen_pos, end_pos)
                elif target_positions:
                    # If only screen position, use a default end position
                    screen_pos = target_positions[0]
                    end_x = screen_pos[0] + 50
                    end_y = screen_pos[1] - 50
                    end_pos = (end_x, end_y)
                    img = draw_screen_ghost(img, start_pos, screen_pos, end_pos)
            elif action_parts[1] == 'pop':
                # Screen and pop
                if len(target_positions) >= 2:
                    screen_pos = target_positions[0]
                    end_pos = target_positions[1]
                    img = draw_screen_pop(img, start_pos, screen_pos, end_pos, basket_pos)
                elif target_positions:
                    # If only screen position, use a default end position
                    screen_pos = target_positions[0]
                    end_x = screen_pos[0] + 50
                    end_y = screen_pos[1] - 50
                    end_pos = (end_x, end_y)
                    img = draw_screen_pop(img, start_pos, screen_pos, end_pos, basket_pos)
    
    elif base_action == 'pass':
        if len(action_parts) == 1:
            # Simple pass
            if target_positions:
                img = draw_pass(img, start_pos, target_positions[0])
        elif len(action_parts) == 2:
            if action_parts[1] == 'fake':
                # Fake pass
                if target_positions:
                    img = draw_pass_fake(img, start_pos, target_positions[0])
            elif action_parts[1] == 'read':
                # Read pass (multiple options)
                if target_positions:
                    img = draw_pass_read(img, start_pos, target_positions)
    
    elif base_action == 'shoot':
        # Shoot action
        img = draw_shoot(img, start_pos)
    
    elif base_action == 'wait':
        # Wait action
        img = draw_wait(img, start_pos)
    
    return img


# Main execution
if __name__ == "__main__":
    # Parse command line arguments
    args = parse_arguments()
    
    # Generate the court image
    image_file = 'court2.png'
    our_image, grid_positions, y_coords_even = layout_hex_grid(our_image)
    our_image = layout_court_boundary(our_image, boundary, court_size, court_line_thickness)
    our_image = layout_key_area(our_image, court_size, key_size, court_line_thickness)
    our_image = layout_court_markings(our_image, boundary, key_size, court_size, court_line_thickness)
    our_image = draw_grid_labels(our_image, grid_positions, y_coords_even)
    
    # If a playbook file is provided, parse it
    if args.playbook:
        logger.info(f"Parsing playbook file: {args.playbook}")
        parser = PlaybookParser()
        plays = parser.parse_file(args.playbook)
        
        if parser.get_errors():
            logger.error("Errors found in playbook file:")
            for error in parser.get_errors():
                logger.error(f"  {error}")
            sys.exit(1)
        
        logger.info(f"Successfully parsed playbook with {len(plays)} phases")
        for phase, players in plays.items():
            logger.info(f"Phase {phase}: {len(players)} players")
            for player, actions in players.items():
                logger.info(f"  Player {player}: {len(actions)} actions")
                
        # For now, just visualize the first phase as an example
        if plays:
            first_phase = list(plays.keys())[0]
            phase_image = our_image.copy()
            logger.info(f"Visualizing phase {first_phase}")
            
            def visualize_phase(img, phase_data, grid_positions, animate=False, num_frames=20):
                """Visualize a complete phase of the playbook on the court image.
                
                Args:
                    img: The court image to draw on
                    phase_data: Dictionary of player actions for this phase
                    grid_positions: List of grid positions
                    animate: If True, generate a sequence of frames showing the animation
                    num_frames: Number of frames to generate for the animation
                    
                Returns:
                    If animate=False: A single image with all actions drawn
                    If animate=True: A list of images showing the animation frames
                """
                # Get the basket position (center of court, near the baseline)
                image_h, image_w = img.shape[:2]
                boundary = 158  # Same as in the layout_court function
                basket_pos = (int(image_w / 2), boundary + 158)  # Using the baseline_to_hoop value
                
                # Create a dictionary mapping grid codes to coordinates
                grid_pos_dict = {}
                
                # Iterate through columns (0-30)
                for col_num, column_data in grid_positions:
                    # Iterate through positions in this column
                    for x, y, row_idx in column_data:
                        # Convert row index to letter (0=A, 1=B, etc.)
                        row_letter = chr(65 + row_idx)  # ASCII 'A' is 65
                        # Create grid code (e.g., 'A10')
                        grid_code = f"{row_letter}{col_num}"
                        # Store coordinates for this grid code
                        grid_pos_dict[grid_code] = (x, y)
                
                # If not animating, just draw the static image
                if not animate:
                    return visualize_phase_static(img.copy(), phase_data, grid_pos_dict, basket_pos)
                
                # For animation, we need to track player and basketball positions over time
                frames = []
                player_start_positions = {}  # Starting positions for each player
                player_end_positions = {}    # Ending positions for each player
                basketball_start_positions = {}  # Starting positions for each basketball
                basketball_end_positions = {}    # Ending positions for each basketball
                basketball_actions = {}          # Actions for each basketball
                
                # Get starting positions for all players and basketballs
                for entity, actions in phase_data.items():
                    if actions:  # Check if entity has any actions
                        start_grid = actions[0]['start_grid']  # Get starting position from first action
                        # Convert grid code to pixel coordinates
                        if start_grid in grid_pos_dict:
                            start_pos = grid_pos_dict[start_grid]
                            if entity.startswith('b'):  # Basketball entity
                                basketball_start_positions[entity] = start_pos
                                basketball_actions[entity] = actions
                                logger.debug(f"Recorded basketball {entity} position {start_pos} from grid {start_grid}")
                            else:  # Player entity
                                player_start_positions[entity] = start_pos
                                logger.debug(f"Recorded player {entity} position {start_pos} from grid {start_grid}")
                
                # Get ending positions for all players and basketballs
                for entity, actions in phase_data.items():
                    if not actions:  # Skip if entity has no actions
                        continue
                        
                    # The end position is the target of the last action
                    last_action = actions[-1]
                    targets = last_action['targets']
                    
                    if entity.startswith('b'):  # Basketball entity
                        if targets:  # If there's at least one target
                            target = targets[0]  # Take the first target
                            if re.match(r'^[A-Y]\d+$', target):  # Grid code
                                if target in grid_pos_dict:
                                    basketball_end_positions[entity] = grid_pos_dict[target]
                                else:
                                    # If target is not a valid grid position, keep the basketball at its starting position
                                    basketball_end_positions[entity] = basketball_start_positions.get(entity, (0, 0))
                            elif re.match(r'^[od]\d+$', target):  # Player reference
                                # If target is a player, the ball will end up with that player
                                # We'll need to update this position later when we know all player end positions
                                basketball_end_positions[entity] = None  # Placeholder, will be updated
                        else:
                            # If no target, keep the basketball at its starting position
                            basketball_end_positions[entity] = basketball_start_positions.get(entity, (0, 0))
                    else:  # Player entity
                        if targets:  # If there's at least one target
                            target = targets[0]  # Take the first target
                            if re.match(r'^[A-Y]\d+$', target):  # Grid code
                                if target in grid_pos_dict:
                                    player_end_positions[entity] = grid_pos_dict[target]
                                else:
                                    # If target is not a valid grid position, keep the player at their starting position
                                    player_end_positions[entity] = player_start_positions.get(entity, (0, 0))
                            else:
                                # If target is not a grid position, keep the player at their starting position
                                player_end_positions[entity] = player_start_positions.get(entity, (0, 0))
                        else:
                            # If no target, keep the player at their starting position
                            player_end_positions[entity] = player_start_positions.get(entity, (0, 0))
                
                # Update basketball end positions that reference players
                for ball, end_pos in basketball_end_positions.items():
                    if end_pos is None:  # This ball's end position references a player
                        # Find the target player from the last action
                        last_action = basketball_actions[ball][-1]
                        target = last_action['targets'][0]  # First target is the player reference
                        
                        # Set the ball's end position to the player's end position
                        if target in player_end_positions:
                            basketball_end_positions[ball] = player_end_positions[target]
                        else:
                            # If player not found, use the ball's start position
                            basketball_end_positions[ball] = basketball_start_positions.get(ball, (0, 0))
                
                # Generate frames showing player and basketball movement over time
                frames = []
                for frame in range(num_frames):
                    # Create a copy of the base image for this frame
                    frame_img = img.copy()
                    # Debug: Check if frame_img is valid
                    if not isinstance(frame_img, np.ndarray):
                        logger.error(f"visualize_phase: frame_img is not a numpy array after copy, it's {type(frame_img)}")
                    else:
                        logger.debug(f"visualize_phase: frame_img is a numpy array with shape {frame_img.shape}")
                    progress = frame / (num_frames - 1) if num_frames > 1 else 1.0
                    
                    # First draw all action lines (full paths) for each frame
                    for player, actions in phase_data.items():
                        if not player.startswith('b'):  # Only draw action lines for players, not basketballs
                            for action in actions:
                                action_type = action['action']
                                start_grid = action['start_grid']
                                targets = action['targets']
                                
                                # Convert grid codes to pixel positions
                                start_pos = grid_pos_dict.get(start_grid, (0, 0))
                                target_positions = []
                                
                                for target in targets:
                                    if re.match(r'^[A-Y]\d+$', target):  # Grid code
                                        if target in grid_pos_dict:
                                            target_positions.append(grid_pos_dict[target])
                                    elif re.match(r'^[od]\d+$', target):  # Player reference
                                        if target in player_end_positions:
                                            target_positions.append(player_end_positions[target])
                                        elif target in player_start_positions:
                                            target_positions.append(player_start_positions[target])
                                
                                # Draw the action line
                                if target_positions:
                                    # Debug: Check frame_img before calling draw_action
                                    if not isinstance(frame_img, np.ndarray):
                                        logger.error(f"visualize_phase: Before draw_action, frame_img is not a numpy array, it's {type(frame_img)}")
                                    else:
                                        logger.debug(f"visualize_phase: Before draw_action, frame_img is a numpy array with shape {frame_img.shape}")
                                    
                                    # Call draw_action
                                    result_img = draw_action(frame_img, action_type, start_pos, target_positions, basket_pos)
                                    
                                    # Debug: Check result_img after calling draw_action
                                    if not isinstance(result_img, np.ndarray):
                                        logger.error(f"visualize_phase: After draw_action, result_img is not a numpy array, it's {type(result_img)}")
                                    else:
                                        logger.debug(f"visualize_phase: After draw_action, result_img is a numpy array with shape {result_img.shape}")
                                    
                                    frame_img = result_img
                    
                    # Calculate player positions for this frame
                    current_player_positions = {}
                    for player in player_start_positions.keys():
                        if player in player_end_positions:
                            # Get start and end positions
                            start_pos = player_start_positions[player]
                            end_pos = player_end_positions[player]
                            
                            # Get the player's action to determine movement type
                            player_action_type = None
                            if player in phase_data and phase_data[player]:
                                player_action_type = phase_data[player][0]['action']
                            
                            if player_action_type:
                                # Get movement path points (curved or straight)
                                path_points = get_player_movement_path(player_action_type, start_pos, end_pos, basket_pos, num_frames)
                                
                                # Get position for this frame from the path
                                frame_index = min(frame, len(path_points) - 1)
                                current_player_positions[player] = path_points[frame_index]
                            else:
                                # Fallback to linear interpolation if no action found
                                current_x = int(start_pos[0] + progress * (end_pos[0] - start_pos[0]))
                                current_y = int(start_pos[1] + progress * (end_pos[1] - start_pos[1]))
                                current_player_positions[player] = (current_x, current_y)
                    
                    # Calculate basketball positions for this frame
                    current_basketball_positions = {}
                    for ball in basketball_start_positions.keys():
                        if ball in basketball_end_positions:
                            # Get start and end positions
                            start_pos = basketball_start_positions[ball]
                            end_pos = basketball_end_positions[ball]
                            
                            # Calculate position for this frame (linear interpolation)
                            current_x = int(start_pos[0] + progress * (end_pos[0] - start_pos[0]))
                            current_y = int(start_pos[1] + progress * (end_pos[1] - start_pos[1]))
                            current_basketball_positions[ball] = (current_x, current_y)
                    
                    # Draw players at their current positions
                    for player, pos in current_player_positions.items():
                        cell_size = 30  # Approximate size of a grid cell
                        frame_img = draw_player(frame_img, pos, player, cell_size)
                    
                    # Find which player has the basketball for each basketball entity
                    for ball, ball_actions in basketball_actions.items():
                        for action in ball_actions:
                            if action['action'] == 'with_player':
                                target_player = action['targets'][0]  # Get the player who has the ball
                                
                                # If the player is in the current positions, place the ball beside them
                                if target_player in current_player_positions:
                                    player_pos = current_player_positions[target_player]
                                    # Calculate the radius using the same formula as draw_offensive_player
                                    # This matches the actual drawn player size (4x larger)
                                    cell_size = 30  # Same as used for drawing players
                                    radius = int(cell_size * 0.4 * 4)  # 4 times larger to match actual player icon
                                    # Position the ball beside the player using the configured distance
                                    ball_pos = (player_pos[0] + radius + config.BASKETBALL_DISTANCE, player_pos[1])
                                    frame_img = draw_basketball(frame_img, ball_pos, size=config.BASKETBALL_SIZE)
                                else:
                                    # If player not found, use the ball's calculated position
                                    if ball in current_basketball_positions:
                                        frame_img = draw_basketball(frame_img, current_basketball_positions[ball], size=15)
                            elif ball in current_basketball_positions:
                                # For other basketball actions (passed_to, shot), use the calculated position
                                frame_img = draw_basketball(frame_img, current_basketball_positions[ball], size=15)
                    
                    # Add frame number to the image
                    cv.putText(frame_img, f"Frame {frame+1}/{num_frames}", (10, 30), 
                               cv.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 0), 2, cv.LINE_AA)
                    
                    # Add this frame to the list
                    frames.append(frame_img)
                    logger.debug(f"Generated animation frame {frame}")
                
                return frames
            
            
            def visualize_phase_static(img, phase_data, grid_pos_dict, basket_pos):
                """Create a static visualization of a phase (all actions at once)."""
                # Keep track of player positions after all actions
                player_positions = {}
                basketball_positions = {}
                basketball_actions = {}
                
                # First, process all player and basketball actions
                for entity, actions in phase_data.items():
                    if not actions:  # Skip if entity has no actions
                        continue
                    
                    # Get the starting position for this entity
                    start_grid = actions[0]['start_grid']
                    if start_grid in grid_pos_dict:
                        start_pos = grid_pos_dict[start_grid]
                        # Store the entity's position
                        if entity.startswith('b'):  # Basketball entity
                            basketball_positions[entity] = start_pos
                            basketball_actions[entity] = actions
                        else:  # Player entity
                            player_positions[entity] = start_pos
                    else:
                        logger.warning(f"Could not find coordinates for grid {start_grid}")
                        continue
                    
                    # Only process player actions here, basketball actions will be processed later
                    if not entity.startswith('b'):
                        # Process each action for this player
                        for action_data in actions:
                            action_type = action_data['action']
                            targets = action_data['targets']
                            
                            # Convert target grids to coordinates
                            target_positions = []
                            for target in targets:
                                if re.match(r'^[A-Y]\d+$', target):  # Grid code
                                    if target in grid_pos_dict:
                                        target_positions.append(grid_pos_dict[target])
                                    else:
                                        logger.warning(f"Could not find coordinates for grid {target}")
                                        target_positions.append(None)
                                elif re.match(r'^[odb]\d+$', target):  # Player or basketball reference
                                    # Try to find the referenced entity's position
                                    if target in player_positions:
                                        target_positions.append(player_positions[target])
                                    elif target in basketball_positions:
                                        target_positions.append(basketball_positions[target])
                                    else:
                                        logger.warning(f"Could not find position for entity {target}")
                                        # Entity reference not found - use a default position
                                        target_positions.append((400, 400))  # Placeholder
                            
                            # Draw the action
                            logger.info(f"Drawing {action_type} for {entity} from {start_grid} to {targets}")
                            img = draw_action(img, action_type, start_pos, target_positions, basket_pos)
                
                # Now draw all player icons at their positions after all actions are drawn
                for player, pos in player_positions.items():
                    # Draw the player icon
                    cell_size = 30  # Approximate size of a grid cell
                    img = draw_player(img, pos, player, cell_size)
                    logger.info(f"Drew player {player} icon at position {pos}")
                
                # Process basketball actions after player icons are drawn
                for ball, actions in basketball_actions.items():
                    # Process each action for this basketball
                    for action_data in actions:
                        action_type = action_data['action']
                        targets = action_data['targets']
                        start_pos = basketball_positions[ball]
                        
                        # Convert target to coordinates
                        target_pos = None
                        if targets:
                            target = targets[0]
                            if re.match(r'^[A-Y]\d+$', target):  # Grid code
                                if target in grid_pos_dict:
                                    target_pos = grid_pos_dict[target]
                                else:
                                    logger.warning(f"Could not find coordinates for grid {target}")
                            elif re.match(r'^[od]\d+$', target):  # Player reference
                                # Try to find the referenced player's position
                                if target in player_positions:
                                    target_pos = player_positions[target]
                                else:
                                    logger.warning(f"Could not find position for player {target}")
                                    # Player reference not found - use a default position
                                    target_pos = (400, 400)  # Placeholder
                        
                        # Draw the basketball action
                        logger.info(f"Drawing basketball action {action_type} for {ball} from {start_pos} to {target_pos}")
                        img = draw_basketball_action(img, action_type, start_pos, target_pos)
                
                return img
            
            
            animate = args.animate
            num_frames = args.frames
            
            if animate:
                # Generate animation frames for all phases
                all_frames = []
                phase_start_frames = []  # Track the starting frame of each phase
                frame_count = 0
                
                # Process each phase in order
                for phase in sorted(plays.keys()):
                    logger.info(f"Generating {num_frames} animation frames for phase {phase}")
                    # Create a fresh phase image for each phase
                    current_phase_image = our_image.copy()
                    # Generate frames for this phase
                    phase_frames = visualize_phase(current_phase_image, plays[phase], grid_positions, animate=True, num_frames=num_frames)
                    # Record the starting frame index of this phase
                    phase_start_frames.append(frame_count)
                    # Add frames to the collection
                    all_frames.extend(phase_frames)
                    frame_count += len(phase_frames)
                
                # Save each frame
                os.makedirs("frames", exist_ok=True)
                for i, frame in enumerate(all_frames):
                    frame_file = f"frames/frame_{i:03d}.png"
                    cv.imwrite(frame_file, frame)
                    logger.info(f"Saved animation frame to {frame_file}")
                
                # Store phase information for GIF creation
                num_phases = len(plays.keys())
                total_frames = len(all_frames)
                
                # Create a video from the frames
                if args.video:
                    try:
                        import cv2
                        frame = cv2.imread("frames/frame_000.png")
                        height, width, layers = frame.shape
                        
                        video_file = f"phase_{first_phase}.mp4"
                        fourcc = cv2.VideoWriter_fourcc(*'mp4v')
                        video = cv2.VideoWriter(video_file, fourcc, 5, (width, height))
                        
                        for i in range(num_frames):
                            frame_file = f"frames/frame_{i:03d}.png"
                            frame = cv2.imread(frame_file)
                            video.write(frame)
                        
                        video.release()
                        logger.info(f"Created animation video: {video_file}")
                    except Exception as e:
                        logger.error(f"Failed to create video: {e}")
                
                # Create an animated GIF from the frames
                if args.gif:
                    try:
                        # Try to import PIL for GIF creation
                        try:
                            from PIL import Image
                        except ImportError:
                            logger.error("PIL library not found. Installing...")
                            import subprocess
                            subprocess.check_call([sys.executable, "-m", "pip", "install", "Pillow"])
                            from PIL import Image
                        
                        # Read all frames
                        pil_frames = []
                        durations = []
                        
                        # Process each frame
                        for i in range(total_frames):
                            frame_file = f"frames/frame_{i:03d}.png"
                            img = Image.open(frame_file)
                            pil_frames.append(img)
                            
                            # Check if this is the start of a phase
                            if i in phase_start_frames:
                                # Add longer duration for pause at the start of each phase
                                durations.append(config.PHASE_PAUSE_FRAMES * 200)  # Duration in milliseconds (5 * 200ms = 1 second)
                                logger.info(f"Adding pause at frame {i} (start of a new phase)")
                            else:
                                # Normal duration for other frames
                                durations.append(200)  # 200ms per frame
                        
                        # Save as GIF with variable frame durations
                        gif_file = "playbook_animation.gif"
                        pil_frames[0].save(
                            gif_file,
                            save_all=True,
                            append_images=pil_frames[1:],
                            duration=durations,
                            loop=0  # Loop forever
                        )
                        logger.info(f"Created animated GIF with {num_phases} phases and pauses at the start of each phase: {gif_file}")
                    except Exception as e:
                        logger.error(f"Failed to create GIF: {e}")
            else:
                # Just create a static visualization
                phase_image = visualize_phase(phase_image, plays[first_phase], grid_positions)
                
                # Save the phase visualization
                phase_image_file = f"phase_{first_phase}.png"
                cv.imwrite(phase_image_file, phase_image)
                logger.info(f"Saved phase visualization to {phase_image_file}")
    
    # Save the court image
    cv.imwrite(image_file, our_image)
    
    if not args.playbook:
        logger.info("No playbook file provided. Use --playbook or -p to specify a file.")

# Legacy code for reference
'''
frames_per_action = 20

game_action = {1: {'O1':
                       {'action': 'Cut',
                        'type': 'Straight',
                        'start_grid': (20, 5),
                        'end_grid': (10, 4)},
                    'O2':
                        {'action': 'Cut',
                         'type': 'Straight',
                         'start_grid': (27, 10),
                         'end_grid': (12, 7)
                         } 
                    }
               }

for action in game_action.keys():
    logger.debug("Processing action : {}".format(action))
    for game_object in game_action[action].keys():
        logger.debug("Game Object: {}".format(game_action[action][game_object].keys()))
    for frame in range(frames_per_action):
        logger.debug("Processing action, frame : {}, {}".format(action,frame))
        for game_object in game_action[action].keys():
            pass
            # logger.debug("Game Object: {}".format(game_object))
'''

# def create_object_path(object_action):
