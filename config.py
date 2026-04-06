# ============================================================
# COLOR CLASH — Configuration & Constants
# ============================================================

import os
import numpy as np

# --- Paths ---
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ASSETS_DIR = os.path.join(BASE_DIR, "assets")
OUTLINES_DIR = os.path.join(ASSETS_DIR, "outlines")
SOUNDS_DIR = os.path.join(ASSETS_DIR, "sounds")

# --- Screen ---
SCREEN_WIDTH = 1280
SCREEN_HEIGHT = 720
CAMERA_WIDTH = 640
CAMERA_HEIGHT = 480

# --- Timer Options (seconds) ---
TIMER_OPTIONS = [30, 60, 90]
DEFAULT_TIMER = 60

# --- Color Palette (BGR format for OpenCV) ---
COLOR_PALETTE = {
    "Red":        (60, 60, 220),
    "Orange":     (30, 120, 240),
    "Yellow":     (30, 220, 240),
    "Green":      (80, 190, 60),
    "Cyan":       (200, 200, 40),
    "Blue":       (200, 100, 40),
    "Purple":     (180, 60, 160),
    "Pink":       (140, 100, 220),
    "Brown":      (50, 90, 140),
    "Black":      (40, 40, 40),
}

# List version for indexing
COLOR_LIST = list(COLOR_PALETTE.items())

# Default selected color
DEFAULT_COLOR_INDEX = 0

# --- Eraser ---
ERASER_COLOR = (255, 255, 255)  # White = restore to blank

# --- Brush ---
MIN_BRUSH_SIZE = 4
MAX_BRUSH_SIZE = 25
DEFAULT_BRUSH_SIZE = 10

# --- Gesture Thresholds ---
PINCH_THRESHOLD = 0.8           # Normalized distance for pinch detection
HOVER_DWELL_TIME = 1.5          # Seconds to hover before selection
FIST_THRESHOLD = 0.15           # All fingertips close to palm = fist

# --- Cursor Smoothing ---
SMOOTHING_FACTOR = 0.4          # EMA alpha (0=max smooth, 1=no smooth). 0.3-0.5 is sweet spot
CURSOR_RADIUS = 14              # Base cursor circle radius
CURSOR_TRAIL_LENGTH = 5         # Number of trail points for motion trail
CURSOR_COLOR_POINT = (255, 200, 100)   # Cyan-ish for pointing
CURSOR_COLOR_DRAW = (80, 220, 100)     # Green for drawing
CURSOR_COLOR_ERASE = (80, 80, 240)     # Red for erasing
CURSOR_COLOR_IDLE = (180, 180, 180)    # Gray for idle

# --- MediaPipe ---
MAX_HANDS = 1
DETECTION_CONFIDENCE = 0.8
TRACKING_CONFIDENCE = 0.3

# --- Scoring Weights ---
SCORE_WEIGHT_COVERAGE = 0.30
SCORE_WEIGHT_ACCURACY = 0.30
SCORE_WEIGHT_NEATNESS = 0.20
SCORE_WEIGHT_SPEED = 0.10
SCORE_WEIGHT_COLOR_MATCH = 0.10

# Minimum coverage needed to earn speed bonus
SPEED_BONUS_COVERAGE_THRESHOLD = 0.5

# --- Letter Grades ---
def get_letter_grade(score):
    if score >= 95: return "S"
    if score >= 85: return "A"
    if score >= 75: return "B+"
    if score >= 70: return "B"
    if score >= 60: return "C+"
    if score >= 55: return "C"
    if score >= 40: return "D"
    return "F"

# --- UI Colors (BGR) ---
UI_BG_DARK = (30, 30, 35)
UI_BG_MEDIUM = (45, 45, 50)
UI_BG_LIGHT = (60, 60, 65)
UI_ACCENT = (255, 160, 40)        # Warm orange accent
UI_ACCENT_GLOW = (255, 200, 100)  # Brighter accent
UI_TEXT_PRIMARY = (255, 255, 255)
UI_TEXT_SECONDARY = (180, 180, 180)
UI_TEXT_DIM = (120, 120, 120)
UI_SUCCESS = (80, 220, 100)
UI_DANGER = (80, 80, 240)
UI_GOLD = (0, 215, 255)
UI_SILVER = (192, 192, 192)

# --- UI Layout ---
BUTTON_HEIGHT = 55
BUTTON_WIDTH = 320
BUTTON_RADIUS = 12
BUTTON_GAP = 20

# Gallery
GALLERY_COLS = 3
GALLERY_THUMB_SIZE = 160
GALLERY_GAP = 30

# Color palette circle on game screen
PALETTE_CIRCLE_RADIUS = 18
PALETTE_CIRCLE_GAP = 10
PALETTE_X_OFFSET = 30
PALETTE_Y_START = 80

# HUD
HUD_HEIGHT = 60
HUD_BAR_WIDTH = 200
HUD_BAR_HEIGHT = 16

# --- Game States ---
class GameState:
    MENU = "MENU"
    GALLERY = "GALLERY"
    TIMER_SELECT = "TIMER_SELECT"
    COUNTDOWN = "COUNTDOWN"
    PLAYING = "PLAYING"
    SWITCH = "SWITCH"
    SCORING = "SCORING"
    RESULTS = "RESULTS"
    HOW_TO_PLAY = "HOW_TO_PLAY"

# --- Outline Names ---
OUTLINE_NAMES = ["star", "house", "fish", "flower", "cat"]
