# ============================================================
# COLOR CLASH — Player
# Player data class for tracking per-player state
# ============================================================

from drawing_engine import DrawingEngine


class Player:
    """Holds per-player game state."""

    def __init__(self, name, player_num):
        self.name = name
        self.player_num = player_num  # 1 or 2
        self.engine = None        # DrawingEngine instance (set when game starts)
        self.final_canvas = None  # Snapshot after time's up
        self.colored_mask = None  # Snapshot of colored mask
        self.scores = {}          # Dict of metric_name -> score
        self.total_score = 0.0
        self.letter_grade = "F"
        self.time_remaining = 0   # Seconds left when they finished

    def init_engine(self, outline_img, colorable_mask):
        """Create a fresh drawing engine for this player."""
        self.engine = DrawingEngine(outline_img, colorable_mask)

    def save_canvas(self):
        """Save a snapshot of the canvas for scoring."""
        if self.engine is not None:
            self.final_canvas = self.engine.get_canvas_snapshot()
            self.colored_mask = self.engine.get_colored_mask()

    def reset(self):
        """Reset player state for a new game."""
        self.engine = None
        self.final_canvas = None
        self.colored_mask = None
        self.scores = {}
        self.total_score = 0.0
        self.letter_grade = "F"
        self.time_remaining = 0
