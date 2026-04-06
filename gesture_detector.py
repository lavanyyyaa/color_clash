# ============================================================
# COLOR CLASH — Gesture Detector
# Interprets hand landmarks into game actions
# ============================================================

import math
import time
from config import PINCH_THRESHOLD, HOVER_DWELL_TIME, MIN_BRUSH_SIZE, MAX_BRUSH_SIZE


def _distance(a, b):
    """Euclidean distance between two (x,y) points."""
    return math.sqrt((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2)


class GestureDetector:
    """Detects gestures from hand landmarks and tracks hover-dwell state."""

    def __init__(self):
        # Hover-dwell tracking per button
        self.hover_targets = {}    # {button_id: {"start": time, "pos": (x,y)}}
        self.last_selected = None  # Last button selected by dwell

    def is_pinching(self, landmarks):
        """
        Check if thumb tip and index tip are close (pinch gesture).
        Uses thumb tip-to-base as reference distance for normalization.
        Returns: (is_pinching: bool, pinch_ratio: float)
        """
        if landmarks is None or len(landmarks) < 21:
            return False, 0.0

        thumb_tip = landmarks[4]
        index_tip = landmarks[8]
        thumb_base = landmarks[3]

        ref_d = _distance(thumb_tip, thumb_base)
        if ref_d < 1:
            return False, 0.0

        d = _distance(thumb_tip, index_tip)
        ratio = d / ref_d

        return ratio < PINCH_THRESHOLD, ratio

    def is_fist(self, landmarks):
        """
        Check if all fingertips are curled (fist gesture).
        Compares each fingertip to its MCP joint distance vs wrist-to-middle-MCP.
        """
        if landmarks is None or len(landmarks) < 21:
            return False

        wrist = landmarks[0]
        middle_mcp = landmarks[9]
        ref_d = _distance(wrist, middle_mcp)
        if ref_d < 1:
            return False

        tips = [landmarks[8], landmarks[12], landmarks[16], landmarks[20]]  # 4 fingers
        mcps = [landmarks[5], landmarks[9], landmarks[13], landmarks[17]]

        curled_count = 0
        for tip, mcp in zip(tips, mcps):
            tip_to_wrist = _distance(tip, wrist)
            mcp_to_wrist = _distance(mcp, wrist)
            if tip_to_wrist < mcp_to_wrist * 1.1:
                curled_count += 1

        return curled_count >= 3

    def is_pointing(self, landmarks):
        """
        Check if only index finger is extended (pointing gesture).
        Index tip should be far from palm, other tips should be close.
        """
        if landmarks is None or len(landmarks) < 21:
            return False

        wrist = landmarks[0]
        ref_d = _distance(wrist, landmarks[9])
        if ref_d < 1:
            return False

        index_tip = landmarks[8]
        index_mcp = landmarks[5]

        # Index must be extended
        index_extended = _distance(index_tip, wrist) > _distance(index_mcp, wrist) * 1.3

        # Other fingers curled
        other_tips = [landmarks[12], landmarks[16], landmarks[20]]
        other_mcps = [landmarks[9], landmarks[13], landmarks[17]]
        curled = 0
        for tip, mcp in zip(other_tips, other_mcps):
            if _distance(tip, wrist) < _distance(mcp, wrist) * 1.2:
                curled += 1

        return index_extended and curled >= 2

    def get_brush_size(self, landmarks):
        """
        Calculate brush size based on distance between thumb and index.
        Wider spread = bigger brush.
        """
        if landmarks is None or len(landmarks) < 21:
            return (MIN_BRUSH_SIZE + MAX_BRUSH_SIZE) // 2

        thumb_tip = landmarks[4]
        index_tip = landmarks[8]
        thumb_base = landmarks[3]

        ref_d = _distance(thumb_tip, thumb_base)
        if ref_d < 1:
            return MIN_BRUSH_SIZE

        d = _distance(thumb_tip, index_tip)
        ratio = d / ref_d

        # Map ratio 0.3–2.0 → MIN–MAX brush size
        t = max(0.0, min(1.0, (ratio - 0.3) / 1.7))
        size = int(MIN_BRUSH_SIZE + t * (MAX_BRUSH_SIZE - MIN_BRUSH_SIZE))

        return size

    def get_pinch_midpoint(self, landmarks):
        """Get the midpoint between thumb and index tip (draw position)."""
        if landmarks is None or len(landmarks) < 21:
            return None

        thumb_tip = landmarks[4]
        index_tip = landmarks[8]
        mx = (thumb_tip[0] + index_tip[0]) // 2
        my = (thumb_tip[1] + index_tip[1]) // 2
        return (mx, my)

    # --------- Hover-Dwell for UI Selection ---------

    def update_hover(self, button_id, finger_pos, button_rect):
        """
        Track hover-dwell progress for a button.
        button_rect: (x, y, w, h)
        Returns: progress (0.0 to 1.0), True if just selected
        """
        bx, by, bw, bh = button_rect

        if finger_pos is None:
            self.hover_targets.pop(button_id, None)
            return 0.0, False

        fx, fy = finger_pos

        # Check if finger is inside button
        if bx <= fx <= bx + bw and by <= fy <= by + bh:
            if button_id not in self.hover_targets:
                self.hover_targets[button_id] = {"start": time.time()}

            elapsed = time.time() - self.hover_targets[button_id]["start"]
            progress = min(1.0, elapsed / HOVER_DWELL_TIME)

            if progress >= 1.0:
                # Selection triggered
                self.hover_targets.pop(button_id)
                self.last_selected = button_id
                return 1.0, True

            return progress, False
        else:
            # Finger left the button
            self.hover_targets.pop(button_id, None)
            return 0.0, False

    def reset_hover(self):
        """Reset all hover tracking."""
        self.hover_targets.clear()
        self.last_selected = None

    def get_gesture_name(self, landmarks):
        """Get a human-readable name for the current gesture."""
        if landmarks is None:
            return "No Hand"

        is_pinch, _ = self.is_pinching(landmarks)
        if is_pinch:
            return "DRAWING"

        if self.is_fist(landmarks):
            return "ERASING"

        if self.is_pointing(landmarks):
            return "POINTING"

        return "IDLE"
