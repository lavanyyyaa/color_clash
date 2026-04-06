# ============================================================
# COLOR CLASH — Game Manager
# State machine controlling game flow
# ============================================================

import time
import cv2
import numpy as np
from config import (
    GameState, DEFAULT_TIMER, TIMER_OPTIONS,
    COLOR_LIST, DEFAULT_COLOR_INDEX, DEFAULT_BRUSH_SIZE,
    CAMERA_WIDTH, CAMERA_HEIGHT,
)
from player import Player
from outline_manager import OutlineManager
from scoring import compute_total_score
from sound_manager import SoundManager
from ui_renderer import UIRenderer
from hand_tracker import HandTracker
from gesture_detector import GestureDetector


class GameManager:
    """Main game state machine."""

    def __init__(self):
        self.state = GameState.MENU

        # Components
        self.outline_mgr = OutlineManager()
        self.sound = SoundManager()
        self.ui = UIRenderer()
        self.tracker = HandTracker()
        self.gesture = GestureDetector()

        # Players
        self.player1 = Player("Player 1", 1)
        self.player2 = Player("Player 2", 2)
        self.current_player = None

        # Game settings
        self.selected_outline = None
        self.total_time = DEFAULT_TIMER
        self.reference_img = None
        self.outline_img = None
        self.colorable_mask = None

        # Timer
        self.start_time = 0
        self.time_left = 0

        # Drawing
        self.current_color_index = DEFAULT_COLOR_INDEX
        self.brush_size = DEFAULT_BRUSH_SIZE
        self.was_drawing = False

        # Countdown
        self.countdown_start = 0
        self.countdown_number = 3

        # Scoring
        self.scoring_start = 0

        # Button rects for the current screen
        self.button_rects = {}

    def update(self, camera_frame):
        """Process one frame. Returns the display image."""
        # Process hand in camera frame
        hand_detected = False
        if camera_frame is not None:
            hand_detected = self.tracker.process(camera_frame)

        # Dispatch to state handler
        handlers = {
            GameState.MENU: self._handle_menu,
            GameState.HOW_TO_PLAY: self._handle_how_to_play,
            GameState.GALLERY: self._handle_gallery,
            GameState.TIMER_SELECT: self._handle_timer_select,
            GameState.COUNTDOWN: self._handle_countdown,
            GameState.PLAYING: self._handle_playing,
            GameState.SWITCH: self._handle_switch,
            GameState.SCORING: self._handle_scoring,
            GameState.RESULTS: self._handle_results,
        }

        handler = handlers.get(self.state, self._handle_menu)
        return handler(camera_frame, hand_detected)

    def handle_key(self, key):
        """Process keyboard input. Returns True if should quit."""
        if key == ord('q') or key == ord('Q'):
            return True

        if self.state == GameState.PLAYING:
            # Color selection with 1-0 keys
            if ord('1') <= key <= ord('9'):
                idx = key - ord('1')
                if idx < len(COLOR_LIST):
                    self.current_color_index = idx
            elif key == ord('0'):
                if 9 < len(COLOR_LIST):
                    self.current_color_index = 9

            # Brush size
            if key == ord('+') or key == ord('='):
                self.brush_size = min(40, self.brush_size + 2)
            if key == ord('-') or key == ord('_'):
                self.brush_size = max(2, self.brush_size - 2)

        if self.state == GameState.SWITCH:
            if key == ord(' '):
                self._start_countdown_for_player(self.player2)

        if self.state == GameState.RESULTS:
            if key == ord('r') or key == ord('R'):
                self._reset_game()

        if self.state == GameState.MENU:
            if key == ord(' ') or key == 13:  # Space or Enter
                self._transition(GameState.GALLERY)

        if self.state == GameState.HOW_TO_PLAY:
            if key == 27 or key == ord('b'):  # ESC or B
                self._transition(GameState.MENU)

        return False

    # =================== STATE HANDLERS ===================

    def _handle_menu(self, camera_frame, hand_detected):
        screen, self.button_rects = self.ui.draw_menu(camera_frame, camera_frame)

        # Check hover-dwell on buttons
        finger = self.tracker.get_fingertip(8) if hand_detected else None
        gesture_name = self.gesture.get_gesture_name(self.tracker.smooth_landmarks) if hand_detected else "No Hand"
        if finger is not None:
            finger = self._scale_finger(finger)

        for btn_id, rect in self.button_rects.items():
            progress, selected = self.gesture.update_hover(btn_id, finger, rect)
            if progress > 0:
                self.ui.draw_hover_progress(screen, rect, progress)
            if selected:
                self.sound.play("select")
                if btn_id == "start":
                    self._transition(GameState.GALLERY)
                elif btn_id == "how_to_play":
                    self._transition(GameState.HOW_TO_PLAY)

        # Draw cursor + trail
        self._draw_screen_cursor(screen, finger, gesture_name)

        return screen

    def _handle_how_to_play(self, camera_frame, hand_detected):
        screen, self.button_rects = self.ui.draw_how_to_play()

        finger = self.tracker.get_fingertip(8) if hand_detected else None
        gesture_name = self.gesture.get_gesture_name(self.tracker.smooth_landmarks) if hand_detected else "No Hand"
        if finger is not None:
            finger = self._scale_finger(finger)

        for btn_id, rect in self.button_rects.items():
            progress, selected = self.gesture.update_hover(btn_id, finger, rect)
            if progress > 0:
                self.ui.draw_hover_progress(screen, rect, progress)
            if selected:
                self.sound.play("select")
                self._transition(GameState.MENU)

        self._draw_screen_cursor(screen, finger, gesture_name)
        return screen

    def _handle_gallery(self, camera_frame, hand_detected):
        thumbnails = self.outline_mgr.get_thumbnails()
        screen, self.button_rects = self.ui.draw_gallery(None, thumbnails)

        finger = self.tracker.get_fingertip(8) if hand_detected else None
        gesture_name = self.gesture.get_gesture_name(self.tracker.smooth_landmarks) if hand_detected else "No Hand"
        if finger is not None:
            finger = self._scale_finger(finger)

        for btn_id, rect in self.button_rects.items():
            progress, selected = self.gesture.update_hover(btn_id, finger, rect)
            if progress > 0:
                self.ui.draw_hover_progress(screen, rect, progress)
            if selected:
                self.sound.play("select")
                if btn_id == "back":
                    self._transition(GameState.MENU)
                elif btn_id.startswith("outline_"):
                    name = btn_id.replace("outline_", "")
                    self._select_outline(name)
                    self._transition(GameState.TIMER_SELECT)

        self._draw_screen_cursor(screen, finger, gesture_name)
        return screen

    def _handle_timer_select(self, camera_frame, hand_detected):
        screen, self.button_rects = self.ui.draw_timer_select()

        finger = self.tracker.get_fingertip(8) if hand_detected else None
        gesture_name = self.gesture.get_gesture_name(self.tracker.smooth_landmarks) if hand_detected else "No Hand"
        if finger is not None:
            finger = self._scale_finger(finger)

        for btn_id, rect in self.button_rects.items():
            progress, selected = self.gesture.update_hover(btn_id, finger, rect)
            if progress > 0:
                self.ui.draw_hover_progress(screen, rect, progress)
            if selected:
                self.sound.play("select")
                secs = int(btn_id.replace("timer_", ""))
                self.total_time = secs
                self._start_countdown_for_player(self.player1)

        self._draw_screen_cursor(screen, finger, gesture_name)
        return screen

    def _handle_countdown(self, camera_frame, hand_detected):
        elapsed = time.time() - self.countdown_start

        if elapsed < 1.0:
            num = 3
        elif elapsed < 2.0:
            num = 2
        elif elapsed < 3.0:
            num = 1
        elif elapsed < 4.0:
            num = "GO!"
        else:
            self._transition(GameState.PLAYING)
            self.start_time = time.time()
            return self._handle_playing(camera_frame, hand_detected)

        # Play beep on transitions
        prev = self.countdown_number
        self.countdown_number = num
        if num != prev:
            if isinstance(num, int):
                self.sound.play("countdown")
            else:
                self.sound.play("go")

        return self.ui.draw_countdown(num)

    def _handle_playing(self, camera_frame, hand_detected):
        # Update timer
        self.time_left = max(0, self.total_time - (time.time() - self.start_time))

        # Time's up?
        if self.time_left <= 0:
            self.sound.play("buzzer")
            self.current_player.save_canvas()
            self.current_player.time_remaining = 0

            if self.current_player == self.player1:
                self._transition(GameState.SWITCH)
                return self._handle_switch(camera_frame, hand_detected)
            else:
                self._transition(GameState.SCORING)
                self.scoring_start = time.time()
                return self._handle_scoring(camera_frame, hand_detected)

        # Tick sound in last 10 seconds
        if self.time_left <= 10 and int(self.time_left * 2) % 2 == 0:
            pass  # Could add tick sound here

        engine = self.current_player.engine
        if engine is None:
            return self.ui.draw_countdown("ERROR")

        # Process gestures — use SMOOTHED landmarks for stability
        landmarks = self.tracker.smooth_landmarks
        gesture_name = self.gesture.get_gesture_name(landmarks)

        is_pinch, _ = self.gesture.is_pinching(landmarks)
        is_fist = self.gesture.is_fist(landmarks)

        current_color = COLOR_LIST[self.current_color_index][1]
        current_color_name = COLOR_LIST[self.current_color_index][0]

        # Dynamic brush size from finger count (2=small, 3=med, 4=large, 5=max)
        if landmarks is not None:
            self.brush_size = self.gesture.get_brush_size(landmarks)

        # Track cursor position in screen coords for the playing screen
        screen_cursor = None

        if is_pinch:
            if not self.was_drawing:
                engine.start_stroke()
                self.was_drawing = True

            # Get draw position (midpoint of pinch) — use smoothed
            draw_pos = self.gesture.get_pinch_midpoint(landmarks)

            # Scale from camera space to canvas space
            if draw_pos is not None:
                canvas_h, canvas_w = engine.h, engine.w
                sx = draw_pos[0] * canvas_w / CAMERA_WIDTH
                sy = draw_pos[1] * canvas_h / CAMERA_HEIGHT
                # Mirror X for natural drawing
                sx = canvas_w - sx
                engine.draw_at((sx, sy), current_color, self.brush_size)
                # Scale cursor to screen coords
                screen_cursor = (int(sx / canvas_w * 1280), int(sy / canvas_h * 720))
        elif is_fist:
            if self.was_drawing:
                engine.end_stroke()
                self.was_drawing = False

            erase_pos = self.tracker.get_fingertip(9)  # Middle finger MCP
            if erase_pos is not None:
                canvas_h, canvas_w = engine.h, engine.w
                sx = erase_pos[0] * canvas_w / CAMERA_WIDTH
                sy = erase_pos[1] * canvas_h / CAMERA_HEIGHT
                sx = canvas_w - sx
                engine.erase_at((sx, sy), self.brush_size + 5)
                screen_cursor = (int(sx / canvas_w * 1280), int(sy / canvas_h * 720))
        else:
            if self.was_drawing:
                engine.end_stroke()
                self.was_drawing = False
            # Show cursor at index fingertip when idle/pointing
            fingertip = self.tracker.get_fingertip(8)
            if fingertip is not None:
                screen_cursor = self._scale_finger(fingertip)

        # Get the display image
        display = engine.get_display_image()

        # Resize to screen size
        screen = cv2.resize(display, (1280, 720))

        # Overlay camera feed (small, top-right)
        if camera_frame is not None:
            cam_h, cam_w = 120, 160
            cam_small = cv2.resize(camera_frame, (cam_w, cam_h))
            cam_small = cv2.flip(cam_small, 1)
            screen[5:5 + cam_h, 1280 - cam_w - 5:1280 - 5] = cam_small

        # Reference image preview (bottom-right corner)
        if self.reference_img is not None:
            ref_h, ref_w = 140, 187  # 4:3 aspect
            ref_small = cv2.resize(self.reference_img, (ref_w, ref_h))
            rx = 1280 - ref_w - 10
            ry = 720 - ref_h - 30
            # Semi-transparent background behind reference
            overlay = screen.copy()
            cv2.rectangle(overlay, (rx - 5, ry - 22), (rx + ref_w + 5, ry + ref_h + 5),
                          (30, 30, 35), -1)
            cv2.addWeighted(overlay, 0.75, screen, 0.25, 0, screen)
            # Draw reference
            screen[ry:ry + ref_h, rx:rx + ref_w] = ref_small
            cv2.rectangle(screen, (rx - 1, ry - 1), (rx + ref_w + 1, ry + ref_h + 1),
                          (255, 160, 40), 1)
            # Label
            cv2.putText(screen, "REFERENCE", (rx + 2, ry - 6),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.4, (180, 180, 180), 1, cv2.LINE_AA)

        # Draw palette
        self.ui.draw_color_palette(screen, self.current_color_index)

        # Draw HUD
        coverage = engine.get_coverage_percent()
        self.ui.draw_game_hud(
            screen,
            self.current_player.name,
            self.time_left,
            self.total_time,
            coverage,
            current_color,
            current_color_name,
            gesture_name,
            self.brush_size,
        )

        # Draw cursor on the game screen
        self.ui.draw_cursor(screen, screen_cursor, gesture_name,
                            self.brush_size, current_color)

        return screen

    def _handle_switch(self, camera_frame, hand_detected):
        p1_display = self.player1.engine.get_display_image() if self.player1.engine else None
        screen, self.button_rects = self.ui.draw_switch_screen(
            p1_display, self.player1.name, self.player2.name
        )

        finger = self.tracker.get_fingertip(8) if hand_detected else None
        gesture_name = self.gesture.get_gesture_name(self.tracker.smooth_landmarks) if hand_detected else "No Hand"
        if finger is not None:
            finger = self._scale_finger(finger)

        for btn_id, rect in self.button_rects.items():
            progress, selected = self.gesture.update_hover(btn_id, finger, rect)
            if progress > 0:
                self.ui.draw_hover_progress(screen, rect, progress)
            if selected:
                self.sound.play("select")
                self._start_countdown_for_player(self.player2)

        self._draw_screen_cursor(screen, finger, gesture_name)
        return screen

    def _handle_scoring(self, camera_frame, hand_detected):
        # Show scoring screen briefly then compute
        elapsed = time.time() - self.scoring_start

        if elapsed < 1.5:
            return self.ui.draw_scoring()

        # Compute scores
        self._compute_scores()
        self.sound.play("victory")
        self._transition(GameState.RESULTS)
        return self._handle_results(camera_frame, hand_detected)

    def _handle_results(self, camera_frame, hand_detected):
        ref = self.reference_img
        screen, self.button_rects = self.ui.draw_results(
            self.player1, self.player2, ref,
            self.selected_outline or "Unknown"
        )

        finger = self.tracker.get_fingertip(8) if hand_detected else None
        gesture_name = self.gesture.get_gesture_name(self.tracker.smooth_landmarks) if hand_detected else "No Hand"
        if finger is not None:
            finger = self._scale_finger(finger)

        for btn_id, rect in self.button_rects.items():
            progress, selected = self.gesture.update_hover(btn_id, finger, rect)
            if progress > 0:
                self.ui.draw_hover_progress(screen, rect, progress)
            if selected:
                self.sound.play("select")
                self._reset_game()

        self._draw_screen_cursor(screen, finger, gesture_name)
        return screen

    # =================== HELPERS ===================

    def _transition(self, new_state):
        """Transition to a new game state."""
        print(f"  State: {self.state} → {new_state}")
        self.state = new_state
        self.gesture.reset_hover()

    def _select_outline(self, name):
        """Select an outline for this game."""
        self.selected_outline = name
        self.outline_img = self.outline_mgr.get_outline(name)
        self.reference_img = self.outline_mgr.get_reference(name)
        self.colorable_mask = self.outline_mgr.get_colorable_mask(name)

    def _start_countdown_for_player(self, player):
        """Start the countdown for a player's turn."""
        self.current_player = player
        player.init_engine(self.outline_img, self.colorable_mask)
        self.current_color_index = DEFAULT_COLOR_INDEX
        self.brush_size = DEFAULT_BRUSH_SIZE
        self.was_drawing = False
        self.countdown_start = time.time()
        self.countdown_number = 3
        self._transition(GameState.COUNTDOWN)

    def _compute_scores(self):
        """Compute final scores for both players."""
        for player in [self.player1, self.player2]:
            if player.final_canvas is None:
                continue

            result = compute_total_score(
                player.final_canvas,
                self.reference_img,
                player.colored_mask,
                self.colorable_mask,
                player.time_remaining,
                self.total_time,
            )

            player.scores = {
                "coverage": result["coverage"],
                "accuracy": result["accuracy"],
                "neatness": result["neatness"],
                "speed": result["speed"],
                "color_match": result["color_match"],
            }
            player.total_score = result["total"]
            player.letter_grade = result["grade"]

    def _reset_game(self):
        """Reset everything for a new game."""
        self.player1.reset()
        self.player2.reset()
        self.selected_outline = None
        self.reference_img = None
        self.outline_img = None
        self.colorable_mask = None
        self.current_player = None
        self.was_drawing = False
        self._transition(GameState.MENU)

    def _scale_finger(self, finger_pos):
        """Scale finger position from camera coords to screen coords."""
        if finger_pos is None:
            return None
        fx, fy = finger_pos
        # Mirror X and scale
        sx = int((1.0 - fx / CAMERA_WIDTH) * 1280)
        sy = int((fy / CAMERA_HEIGHT) * 720)
        return (sx, sy)

    def _scale_trail(self):
        """Scale cursor trail from camera coords to screen coords."""
        raw_trail = self.tracker.get_cursor_trail()
        return [self._scale_finger(p) for p in raw_trail if p is not None]

    def _draw_screen_cursor(self, screen, finger_pos, gesture_name):
        """Draw cursor and trail on any screen (menus, etc.)."""
        # Draw trail
        trail = self._scale_trail()
        self.ui.draw_cursor_trail(screen, trail)
        # Draw cursor
        self.ui.draw_cursor(screen, finger_pos, gesture_name)

    def cleanup(self):
        """Release resources."""
        self.tracker.release()
        self.sound.cleanup()
