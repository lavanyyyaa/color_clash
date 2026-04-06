# ============================================================
# COLOR CLASH — Hand Tracker
# Wraps MediaPipe Hands with a clean API
# ============================================================

import cv2
import mediapipe as mp
from config import MAX_HANDS, DETECTION_CONFIDENCE, TRACKING_CONFIDENCE


class HandTracker:
    """Wraps MediaPipe Hands for clean frame-by-frame hand tracking."""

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
        self.pixel_landmarks = None  # Landmarks in pixel coords
        self.hand_detected = False

    def process(self, frame):
        """Process a BGR frame, returns True if a hand was detected."""
        h, w, _ = frame.shape
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = self.hands.process(rgb)

        self.hand_detected = False
        self.landmarks = None
        self.pixel_landmarks = None

        if results.multi_hand_landmarks:
            hand = results.multi_hand_landmarks[0]
            self.landmarks = hand.landmark
            self.hand_detected = True

            # Convert to pixel coordinates
            self.pixel_landmarks = []
            for lm in hand.landmark:
                px = int(lm.x * w)
                py = int(lm.y * h)
                self.pixel_landmarks.append((px, py))

        return self.hand_detected

    def draw_hand(self, frame):
        """Draw hand skeleton on the frame."""
        if not self.hand_detected or self.landmarks is None:
            return

        # Reconstruct NormalizedLandmarkList for drawing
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
        """Get pixel position of a fingertip. Default: index finger (8)."""
        if self.pixel_landmarks is None:
            return None
        return self.pixel_landmarks[finger_id]

    def get_landmark(self, lm_id):
        """Get pixel position of any landmark by ID."""
        if self.pixel_landmarks is None:
            return None
        return self.pixel_landmarks[lm_id]

    def get_bounding_box(self):
        """Get bounding box (x1,y1), (x2,y2) around detected hand."""
        if self.pixel_landmarks is None:
            return None, None

        xs = [p[0] for p in self.pixel_landmarks]
        ys = [p[1] for p in self.pixel_landmarks]
        return (min(xs), min(ys)), (max(xs), max(ys))

    def release(self):
        """Release MediaPipe resources."""
        self.hands.close()
