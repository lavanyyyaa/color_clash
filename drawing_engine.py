# ============================================================
# COLOR CLASH — Drawing Engine
# Canvas management, brush drawing, erasing, flood fill
# ============================================================

import cv2
import numpy as np
from config import ERASER_COLOR, DEFAULT_BRUSH_SIZE


class DrawingEngine:
    """Manages a drawable canvas overlaid on an outline image."""

    def __init__(self, outline_img, colorable_mask=None):
        """
        outline_img: BGR image with black lines on white background
        colorable_mask: binary mask of areas that can be colored (white regions)
        """
        self.outline = outline_img.copy()
        self.h, self.w = outline_img.shape[:2]

        # Canvas stores the player's coloring — starts transparent (all white)
        self.canvas = np.full((self.h, self.w, 3), 255, dtype=np.uint8)

        # Track which pixels have been colored (for scoring)
        self.colored_mask = np.zeros((self.h, self.w), dtype=np.uint8)

        # Colorable mask (white areas between outlines)
        if colorable_mask is not None:
            self.colorable_mask = colorable_mask
        else:
            # Auto-generate: white pixels in outline
            gray = cv2.cvtColor(outline_img, cv2.COLOR_BGR2GRAY)
            self.colorable_mask = (gray > 200).astype(np.uint8) * 255

        # Previous draw point (for line interpolation)
        self.prev_point = None
        self.is_drawing = False

    def start_stroke(self):
        """Call when drawing starts (pinch detected)."""
        self.prev_point = None
        self.is_drawing = True

    def end_stroke(self):
        """Call when drawing stops (pinch released)."""
        self.prev_point = None
        self.is_drawing = False

    def draw_at(self, point, color, thickness=DEFAULT_BRUSH_SIZE):
        """
        Draw at a point with given color and thickness.
        Interpolates from previous point to avoid gaps.
        """
        if point is None:
            return

        x, y = int(point[0]), int(point[1])

        # Clamp to canvas bounds
        x = max(0, min(self.w - 1, x))
        y = max(0, min(self.h - 1, y))

        if self.prev_point is not None:
            # Interpolate between previous and current point
            cv2.line(self.canvas, self.prev_point, (x, y), color, thickness)
            cv2.line(self.colored_mask, self.prev_point, (x, y), 255, thickness)
        else:
            cv2.circle(self.canvas, (x, y), thickness // 2, color, -1)
            cv2.circle(self.colored_mask, (x, y), thickness // 2, 255, -1)

        self.prev_point = (x, y)

    def erase_at(self, point, radius=20):
        """Erase (restore to white) at a point."""
        if point is None:
            return

        x, y = int(point[0]), int(point[1])
        x = max(0, min(self.w - 1, x))
        y = max(0, min(self.h - 1, y))

        cv2.circle(self.canvas, (x, y), radius, ERASER_COLOR, -1)
        cv2.circle(self.colored_mask, (x, y), radius, 0, -1)
        self.prev_point = (x, y)

    def flood_fill_at(self, point, color):
        """Flood fill a region at the given point with the given color."""
        if point is None:
            return

        x, y = int(point[0]), int(point[1])
        x = max(0, min(self.w - 1, x))
        y = max(0, min(self.h - 1, y))

        # Only fill if the target pixel is white-ish (unfilled)
        pixel = self.canvas[y, x]
        if np.mean(pixel) < 200:
            return  # Already colored

        mask = np.zeros((self.h + 2, self.w + 2), dtype=np.uint8)
        cv2.floodFill(self.canvas, mask, (x, y), color,
                      loDiff=(20, 20, 20), upDiff=(20, 20, 20))

        # Update colored mask
        filled = mask[1:-1, 1:-1] * 255
        self.colored_mask = cv2.bitwise_or(self.colored_mask, filled)

    def get_display_image(self):
        """
        Compose the final display: outline on top of canvas.
        The outline lines (dark pixels) are drawn over the coloring.
        """
        display = self.canvas.copy()

        # Draw outline on top (only the black lines)
        gray = cv2.cvtColor(self.outline, cv2.COLOR_BGR2GRAY)
        line_mask = (gray < 80)

        display[line_mask] = self.outline[line_mask]

        return display

    def get_canvas_snapshot(self):
        """Get a copy of the current canvas for scoring."""
        return self.canvas.copy()

    def get_colored_mask(self):
        """Get binary mask of colored pixels."""
        return self.colored_mask.copy()

    def get_coverage_percent(self):
        """Quick coverage calculation for HUD display."""
        total_colorable = np.sum(self.colorable_mask > 0)
        if total_colorable == 0:
            return 0.0
        colored_inside = np.sum(
            (self.colored_mask > 0) & (self.colorable_mask > 0)
        )
        return (colored_inside / total_colorable) * 100.0

    def reset(self):
        """Clear all coloring."""
        self.canvas = np.full((self.h, self.w, 3), 255, dtype=np.uint8)
        self.colored_mask = np.zeros((self.h, self.w), dtype=np.uint8)
        self.prev_point = None
        self.is_drawing = False
