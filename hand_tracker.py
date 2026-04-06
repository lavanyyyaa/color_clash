# ============================================================
# COLOR CLASH — Hand Tracker
# Wraps MediaPipe Hands with a clean API + position smoothing
# ============================================================

import cv2
import mediapipe as mp
from config import (
    MAX_HANDS, DETECTION_CONFIDENCE, TRACKING_CONFIDENCE,
    SMOOTHING_FACTOR, CURSOR_TRAIL_LENGTH,
)


class HandTracker:
    """Wraps MediaPipe Hands for clean frame-by-frame hand tracking
    with EMA (exponential moving average) smoothing for jitter reduction."""

    def __init__(self):
        self.mp_hands = mp.solutions.hands
        self.mp_draw = mp.solutions.drawing_utils
        self.mp_styles = mp.solutions.drawing_styles

        self.hands = self.mp_hands.Hands(
            static_image_mode=False,
            max_num_hands=MAX_HANDS,
            min_detection_confidence=DETECTION_CONFIDENCE,
            min_tracking_confidence=TRACKING_CONFIDENCE,
        )

        self.landmarks = None       # Raw landmarks (normalized)
        self.pixel_landmarks = None  # Landmarks in pixel coords (raw)
        self.smooth_landmarks = None # Smoothed pixel coords (EMA)
        self.hand_detected = False

        # Smoothing state: previous smoothed positions for each landmark
        self._prev_smooth = None   # List of 21 (x, y) smoothed positions
        self._alpha = SMOOTHING_FACTOR

        # Trail: recent cursor positions for motion trail effect
        self._cursor_trail = []    # List of (x, y) positions
        self._trail_max = CURSOR_TRAIL_LENGTH

    def process(self, frame):
        """Process a BGR frame, returns True if a hand was detected."""
        h, w, _ = frame.shape
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = self.hands.process(rgb)

        self.hand_detected = False
        self.landmarks = None
        self.pixel_landmarks = None
        self.smooth_landmarks = None

        if results.multi_hand_landmarks:
            hand = results.multi_hand_landmarks[0]
            self.landmarks = hand.landmark
            self.hand_detected = True

            # Convert to pixel coordinates (raw)
            raw = []
            for lm in hand.landmark:
                px = int(lm.x * w)
                py = int(lm.y * h)
                raw.append((px, py))

            self.pixel_landmarks = raw

            # === EMA Smoothing ===
            if self._prev_smooth is None:
                # First detection: initialize with raw
                self._prev_smooth = list(raw)
            else:
                # Blend: smooth = alpha * raw + (1 - alpha) * prev
                for i in range(len(raw)):
                    sx = self._alpha * raw[i][0] + (1 - self._alpha) * self._prev_smooth[i][0]
                    sy = self._alpha * raw[i][1] + (1 - self._alpha) * self._prev_smooth[i][1]
                    self._prev_smooth[i] = (sx, sy)

            # Convert to int for use
            self.smooth_landmarks = [(int(p[0]), int(p[1])) for p in self._prev_smooth]

            # Update cursor trail (index fingertip = landmark 8)
            tip = self.smooth_landmarks[8]
            self._cursor_trail.append(tip)
            if len(self._cursor_trail) > self._trail_max:
                self._cursor_trail.pop(0)
        else:
            # Hand lost: decay the trail
            if self._cursor_trail:
                self._cursor_trail.pop(0)
            # Keep _prev_smooth so re-detection is smooth
            # (will snap to new position via EMA)

        return self.hand_detected

    def draw_hand(self, frame):
        """Draw hand skeleton on the frame."""
        if not self.hand_detected or self.landmarks is None:
            return

        import mediapipe as mp
        landmark_list = mp.framework.formats.landmark_pb2.NormalizedLandmarkList()
        for lm in self.landmarks:
            new_lm = landmark_list.landmark.add()
            new_lm.x = lm.x
            new_lm.y = lm.y
            new_lm.z = lm.z

        self.mp_draw.draw_landmarks(
            frame,
            landmark_list,
            self.mp_hands.HAND_CONNECTIONS,
            self.mp_styles.get_default_hand_landmarks_style(),
            self.mp_styles.get_default_hand_connections_style(),
        )

    def get_fingertip(self, finger_id=8):
        """Get SMOOTHED pixel position of a fingertip. Default: index finger (8)."""
        if self.smooth_landmarks is None:
            return None
        return self.smooth_landmarks[finger_id]

    def get_raw_fingertip(self, finger_id=8):
        """Get raw (unsmoothed) pixel position of a fingertip."""
        if self.pixel_landmarks is None:
            return None
        return self.pixel_landmarks[finger_id]

    def get_landmark(self, lm_id):
        """Get SMOOTHED pixel position of any landmark by ID."""
        if self.smooth_landmarks is None:
            return None
        return self.smooth_landmarks[lm_id]

    def get_cursor_trail(self):
        """Get the recent cursor trail positions for rendering."""
        return list(self._cursor_trail)

    def get_bounding_box(self):
        """Get bounding box (x1,y1), (x2,y2) around detected hand."""
        pts = self.smooth_landmarks or self.pixel_landmarks
        if pts is None:
            return None, None

        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        return (min(xs), min(ys)), (max(xs), max(ys))

    def release(self):
        """Release MediaPipe resources."""
        self.hands.close()
