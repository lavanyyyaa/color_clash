# ============================================================
# COLOR CLASH — UI Renderer
# Draws all game screens using OpenCV primitives
# ============================================================

import cv2
import numpy as np
import time
import math
from config import (
    SCREEN_WIDTH, SCREEN_HEIGHT,
    UI_BG_DARK, UI_BG_MEDIUM, UI_BG_LIGHT,
    UI_ACCENT, UI_ACCENT_GLOW, UI_TEXT_PRIMARY, UI_TEXT_SECONDARY, UI_TEXT_DIM,
    UI_SUCCESS, UI_DANGER, UI_GOLD, UI_SILVER,
    BUTTON_HEIGHT, BUTTON_WIDTH, BUTTON_RADIUS, BUTTON_GAP,
    GALLERY_COLS, GALLERY_THUMB_SIZE, GALLERY_GAP,
    PALETTE_CIRCLE_RADIUS, PALETTE_CIRCLE_GAP, PALETTE_X_OFFSET, PALETTE_Y_START,
    HUD_HEIGHT, HUD_BAR_WIDTH, HUD_BAR_HEIGHT,
    COLOR_LIST, TIMER_OPTIONS,
    CURSOR_RADIUS, CURSOR_COLOR_POINT, CURSOR_COLOR_DRAW,
    CURSOR_COLOR_ERASE, CURSOR_COLOR_IDLE,
)


def _draw_rounded_rect(img, pt1, pt2, color, radius=10, thickness=-1):
    """Draw a rounded rectangle."""
    x1, y1 = pt1
    x2, y2 = pt2
    r = min(radius, (x2 - x1) // 2, (y2 - y1) // 2)

    if thickness == -1:
        # Filled
        cv2.rectangle(img, (x1 + r, y1), (x2 - r, y2), color, -1)
        cv2.rectangle(img, (x1, y1 + r), (x2, y2 - r), color, -1)
        cv2.circle(img, (x1 + r, y1 + r), r, color, -1)
        cv2.circle(img, (x2 - r, y1 + r), r, color, -1)
        cv2.circle(img, (x1 + r, y2 - r), r, color, -1)
        cv2.circle(img, (x2 - r, y2 - r), r, color, -1)
    else:
        # Outline only
        cv2.line(img, (x1 + r, y1), (x2 - r, y1), color, thickness)
        cv2.line(img, (x1 + r, y2), (x2 - r, y2), color, thickness)
        cv2.line(img, (x1, y1 + r), (x1, y2 - r), color, thickness)
        cv2.line(img, (x2, y1 + r), (x2, y2 - r), color, thickness)
        cv2.ellipse(img, (x1 + r, y1 + r), (r, r), 180, 0, 90, color, thickness)
        cv2.ellipse(img, (x2 - r, y1 + r), (r, r), 270, 0, 90, color, thickness)
        cv2.ellipse(img, (x1 + r, y2 - r), (r, r), 90, 0, 90, color, thickness)
        cv2.ellipse(img, (x2 - r, y2 - r), (r, r), 0, 0, 90, color, thickness)


def _put_text_centered(img, text, center_x, center_y, font_scale=1.0,
                       color=(255, 255, 255), thickness=2,
                       font=cv2.FONT_HERSHEY_SIMPLEX):
    """Draw text centered at (center_x, center_y)."""
    (tw, th), _ = cv2.getTextSize(text, font, font_scale, thickness)
    x = center_x - tw // 2
    y = center_y + th // 2
    cv2.putText(img, text, (x, y), font, font_scale, color, thickness, cv2.LINE_AA)


def _put_text(img, text, x, y, font_scale=0.6, color=(255, 255, 255),
              thickness=1, font=cv2.FONT_HERSHEY_SIMPLEX):
    """Draw text at (x, y)."""
    cv2.putText(img, text, (x, y), font, font_scale, color, thickness, cv2.LINE_AA)


class UIRenderer:
    """Renders all game screens onto a frame."""

    def __init__(self):
        self.anim_time = 0  # For subtle animations

    def _create_base(self):
        """Create a dark background frame."""
        return np.full((SCREEN_HEIGHT, SCREEN_WIDTH, 3), UI_BG_DARK[0], dtype=np.uint8)

    # =================== MENU SCREEN ===================

    def draw_menu(self, frame, camera_frame=None):
        """Draw the main menu screen."""
        screen = self._create_base()
        cx = SCREEN_WIDTH // 2

        # Title
        _put_text_centered(screen, "COLOR CLASH", cx, 100, 2.5, UI_ACCENT, 4,
                           cv2.FONT_HERSHEY_SIMPLEX)
        _put_text_centered(screen, "Hand-Gesture Coloring Battle!", cx, 150, 0.8,
                           UI_TEXT_SECONDARY, 1)

        # Camera preview (small, in top-right)
        if camera_frame is not None:
            preview = cv2.resize(camera_frame, (200, 150))
            screen[20:170, SCREEN_WIDTH - 220:SCREEN_WIDTH - 20] = preview
            cv2.rectangle(screen, (SCREEN_WIDTH - 222, 18),
                          (SCREEN_WIDTH - 18, 172), UI_ACCENT, 2)

        # Buttons
        buttons = [
            ("START GAME", "start"),
            ("HOW TO PLAY", "how_to_play"),
        ]

        button_rects = {}
        start_y = 250
        for i, (label, btn_id) in enumerate(buttons):
            bx = cx - BUTTON_WIDTH // 2
            by = start_y + i * (BUTTON_HEIGHT + BUTTON_GAP)
            _draw_rounded_rect(screen, (bx, by),
                               (bx + BUTTON_WIDTH, by + BUTTON_HEIGHT),
                               UI_BG_MEDIUM, BUTTON_RADIUS)
            _draw_rounded_rect(screen, (bx, by),
                               (bx + BUTTON_WIDTH, by + BUTTON_HEIGHT),
                               UI_ACCENT, BUTTON_RADIUS, 2)
            _put_text_centered(screen, label, cx, by + BUTTON_HEIGHT // 2,
                               0.8, UI_TEXT_PRIMARY, 2)
            button_rects[btn_id] = (bx, by, BUTTON_WIDTH, BUTTON_HEIGHT)

        # Footer
        _put_text_centered(screen, "Pinch to draw | Point to navigate | Fist to erase",
                           cx, SCREEN_HEIGHT - 50, 0.5, UI_TEXT_DIM, 1)
        _put_text_centered(screen, "Press 'Q' to quit",
                           cx, SCREEN_HEIGHT - 25, 0.5, UI_TEXT_DIM, 1)

        return screen, button_rects

    # =================== GALLERY SCREEN ===================

    def draw_gallery(self, screen_base, thumbnails):
        """Draw the outline selection gallery."""
        screen = self._create_base()
        cx = SCREEN_WIDTH // 2

        _put_text_centered(screen, "Choose an Outline", cx, 50, 1.5, UI_ACCENT, 3)

        button_rects = {}
        n = len(thumbnails)
        cols = min(n, GALLERY_COLS)
        total_w = cols * GALLERY_THUMB_SIZE + (cols - 1) * GALLERY_GAP
        start_x = (SCREEN_WIDTH - total_w) // 2
        start_y = 120

        for i, (name, thumb) in enumerate(thumbnails):
            col = i % cols
            row = i // cols

            tx = start_x + col * (GALLERY_THUMB_SIZE + GALLERY_GAP)
            ty = start_y + row * (GALLERY_THUMB_SIZE + GALLERY_GAP + 40)

            # Resize thumb to fit
            t = cv2.resize(thumb, (GALLERY_THUMB_SIZE, GALLERY_THUMB_SIZE))

            # Draw thumbnail
            screen[ty:ty + GALLERY_THUMB_SIZE, tx:tx + GALLERY_THUMB_SIZE] = t

            # Border
            cv2.rectangle(screen, (tx - 2, ty - 2),
                          (tx + GALLERY_THUMB_SIZE + 2, ty + GALLERY_THUMB_SIZE + 2),
                          UI_ACCENT, 2)

            # Label
            _put_text_centered(screen, name.capitalize(),
                               tx + GALLERY_THUMB_SIZE // 2,
                               ty + GALLERY_THUMB_SIZE + 20,
                               0.6, UI_TEXT_PRIMARY, 1)

            button_rects[f"outline_{name}"] = (tx, ty, GALLERY_THUMB_SIZE, GALLERY_THUMB_SIZE)

        # Back button
        bx = 30
        by = SCREEN_HEIGHT - 70
        bw, bh = 150, 45
        _draw_rounded_rect(screen, (bx, by), (bx + bw, by + bh),
                           UI_BG_MEDIUM, 8)
        _put_text_centered(screen, "< BACK", bx + bw // 2, by + bh // 2,
                           0.6, UI_TEXT_SECONDARY, 1)
        button_rects["back"] = (bx, by, bw, bh)

        return screen, button_rects

    # =================== TIMER SELECT ===================

    def draw_timer_select(self):
        """Draw the timer selection screen."""
        screen = self._create_base()
        cx = SCREEN_WIDTH // 2

        _put_text_centered(screen, "Select Time Limit", cx, 80, 1.5, UI_ACCENT, 3)

        button_rects = {}
        start_y = 200
        for i, secs in enumerate(TIMER_OPTIONS):
            bx = cx - BUTTON_WIDTH // 2
            by = start_y + i * (BUTTON_HEIGHT + BUTTON_GAP)
            _draw_rounded_rect(screen, (bx, by),
                               (bx + BUTTON_WIDTH, by + BUTTON_HEIGHT),
                               UI_BG_MEDIUM, BUTTON_RADIUS)
            _draw_rounded_rect(screen, (bx, by),
                               (bx + BUTTON_WIDTH, by + BUTTON_HEIGHT),
                               UI_ACCENT, BUTTON_RADIUS, 2)
            label = f"{secs} SECONDS"
            _put_text_centered(screen, label, cx, by + BUTTON_HEIGHT // 2,
                               0.8, UI_TEXT_PRIMARY, 2)
            button_rects[f"timer_{secs}"] = (bx, by, BUTTON_WIDTH, BUTTON_HEIGHT)

        return screen, button_rects

    # =================== COUNTDOWN ===================

    def draw_countdown(self, number):
        """Draw the countdown screen (3, 2, 1, GO!)."""
        screen = self._create_base()
        cx, cy = SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2

        if isinstance(number, int) and number > 0:
            text = str(number)
            color = UI_ACCENT
            scale = 5.0
        else:
            text = "GO!"
            color = UI_SUCCESS
            scale = 4.0

        _put_text_centered(screen, text, cx, cy, scale, color, 6,
                           cv2.FONT_HERSHEY_SIMPLEX)

        return screen

    # =================== GAME HUD ===================

    def draw_game_hud(self, screen, player_name, time_left, total_time,
                      coverage, current_color, current_color_name,
                      gesture_name, brush_size):
        """Draw HUD overlay on the game screen."""
        h, w = screen.shape[:2]

        # Top bar background
        overlay = screen.copy()
        cv2.rectangle(overlay, (0, 0), (w, HUD_HEIGHT), UI_BG_DARK, -1)
        cv2.addWeighted(overlay, 0.7, screen, 0.3, 0, screen)

        # Player name
        _put_text(screen, f"Player: {player_name}", 10, 25, 0.6, UI_ACCENT, 2)

        # Timer
        if total_time > 0:
            timer_ratio = max(0, time_left / total_time)
            bar_x = 200
            bar_y = 22
            # Background
            cv2.rectangle(screen, (bar_x, bar_y),
                          (bar_x + HUD_BAR_WIDTH, bar_y + HUD_BAR_HEIGHT),
                          UI_BG_LIGHT, -1)
            # Fill
            fill_w = int(HUD_BAR_WIDTH * timer_ratio)
            bar_color = UI_SUCCESS if timer_ratio > 0.3 else UI_DANGER
            cv2.rectangle(screen, (bar_x, bar_y),
                          (bar_x + fill_w, bar_y + HUD_BAR_HEIGHT),
                          bar_color, -1)
            # Time text
            mins = int(time_left) // 60
            secs = int(time_left) % 60
            _put_text(screen, f"{mins}:{secs:02d}", bar_x + HUD_BAR_WIDTH + 10, 38,
                      0.6, UI_TEXT_PRIMARY, 1)

        # Coverage
        _put_text(screen, f"Coverage: {coverage:.0f}%", 500, 25, 0.5,
                  UI_TEXT_SECONDARY, 1)

        # Current color indicator
        cv2.circle(screen, (650, 30), 12, current_color, -1)
        cv2.circle(screen, (650, 30), 12, UI_TEXT_PRIMARY, 1)
        _put_text(screen, current_color_name, 670, 35, 0.5, UI_TEXT_SECONDARY, 1)

        # Gesture
        _put_text(screen, f"[{gesture_name}]", w - 180, 25, 0.5, UI_ACCENT_GLOW, 1)

        # Brush size indicator
        _put_text(screen, f"Brush: {brush_size}", w - 180, 50, 0.4, UI_TEXT_DIM, 1)

        # Bottom hint
        _put_text(screen, "Pinch=Draw | Fist=Erase | Keys: 1-0=Colors, +/-=Brush, Q=Quit",
                  10, h - 10, 0.4, UI_TEXT_DIM, 1)

    # =================== COLOR PALETTE (side panel) ===================

    def draw_color_palette(self, screen, selected_index):
        """Draw the color palette circles on the left side of the game screen."""
        for i, (name, color) in enumerate(COLOR_LIST):
            cx = PALETTE_X_OFFSET
            cy = PALETTE_Y_START + i * (PALETTE_CIRCLE_RADIUS * 2 + PALETTE_CIRCLE_GAP)
            r = PALETTE_CIRCLE_RADIUS

            # Circle
            cv2.circle(screen, (cx, cy), r, color, -1)

            # Selection highlight
            if i == selected_index:
                cv2.circle(screen, (cx, cy), r + 4, UI_ACCENT_GLOW, 2)

            # Label
            _put_text(screen, name[0], cx + r + 5, cy + 5, 0.35, UI_TEXT_DIM, 1)

    # =================== PLAYER SWITCH ===================

    def draw_switch_screen(self, player1_canvas, player1_name, player2_name):
        """Draw the screen between players."""
        screen = self._create_base()
        cx = SCREEN_WIDTH // 2

        _put_text_centered(screen, "TIME'S UP!", cx, 80, 2.0, UI_DANGER, 4)
        _put_text_centered(screen, f"{player1_name}'s turn is over!",
                           cx, 140, 0.8, UI_TEXT_SECONDARY, 1)

        # Show P1's work (small preview)
        if player1_canvas is not None:
            preview_h = 250
            aspect = player1_canvas.shape[1] / player1_canvas.shape[0]
            preview_w = int(preview_h * aspect)
            preview = cv2.resize(player1_canvas, (preview_w, preview_h))
            px = cx - preview_w // 2
            py = 180
            screen[py:py + preview_h, px:px + preview_w] = preview
            cv2.rectangle(screen, (px - 2, py - 2),
                          (px + preview_w + 2, py + preview_h + 2), UI_ACCENT, 2)

        _put_text_centered(screen, f"{player2_name}, get ready!",
                           cx, 480, 1.2, UI_SUCCESS, 2)

        # Continue button
        bx = cx - BUTTON_WIDTH // 2
        by = 540
        _draw_rounded_rect(screen, (bx, by),
                           (bx + BUTTON_WIDTH, by + BUTTON_HEIGHT),
                           UI_BG_MEDIUM, BUTTON_RADIUS)
        _draw_rounded_rect(screen, (bx, by),
                           (bx + BUTTON_WIDTH, by + BUTTON_HEIGHT),
                           UI_ACCENT, BUTTON_RADIUS, 2)
        _put_text_centered(screen, "CONTINUE (or press SPACE)",
                           cx, by + BUTTON_HEIGHT // 2, 0.7, UI_TEXT_PRIMARY, 2)

        button_rects = {"continue": (bx, by, BUTTON_WIDTH, BUTTON_HEIGHT)}
        return screen, button_rects

    # =================== SCORING ANIMATION ===================

    def draw_scoring(self):
        """Draw a 'Scoring...' screen while results compute."""
        screen = self._create_base()
        cx, cy = SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2

        _put_text_centered(screen, "Calculating Scores...", cx, cy - 20,
                           1.5, UI_ACCENT, 3)

        # Animated dots
        dots = "." * (int(time.time() * 3) % 4)
        _put_text_centered(screen, dots, cx, cy + 40, 2.0, UI_TEXT_SECONDARY, 2)

        return screen

    # =================== RESULTS SCREEN ===================

    def draw_results(self, player1, player2, reference_img, outline_name):
        """Draw the results screen with side-by-side canvases and scores."""
        screen = self._create_base()
        cx = SCREEN_WIDTH // 2

        _put_text_centered(screen, "RESULTS", cx, 40, 1.8, UI_ACCENT, 3)
        _put_text_centered(screen, f'Outline: {outline_name.capitalize()}',
                           cx, 75, 0.6, UI_TEXT_DIM, 1)

        # Side-by-side canvases
        canvas_h = 200
        canvas_w = 267  # 4:3 aspect

        # Player 1 canvas
        if player1.final_canvas is not None:
            p1_img = cv2.resize(player1.final_canvas, (canvas_w, canvas_h))
            p1_x = cx - canvas_w - 30
            p1_y = 95
            screen[p1_y:p1_y + canvas_h, p1_x:p1_x + canvas_w] = p1_img
            cv2.rectangle(screen, (p1_x - 2, p1_y - 2),
                          (p1_x + canvas_w + 2, p1_y + canvas_h + 2),
                          UI_GOLD if player1.total_score >= player2.total_score else UI_SILVER, 2)
            _put_text_centered(screen, player1.name,
                               p1_x + canvas_w // 2, p1_y - 12, 0.6, UI_TEXT_PRIMARY, 1)

        # Player 2 canvas
        if player2.final_canvas is not None:
            p2_img = cv2.resize(player2.final_canvas, (canvas_w, canvas_h))
            p2_x = cx + 30
            p2_y = 95
            screen[p2_y:p2_y + canvas_h, p2_x:p2_x + canvas_w] = p2_img
            cv2.rectangle(screen, (p2_x - 2, p2_y - 2),
                          (p2_x + canvas_w + 2, p2_y + canvas_h + 2),
                          UI_GOLD if player2.total_score >= player1.total_score else UI_SILVER, 2)
            _put_text_centered(screen, player2.name,
                               p2_x + canvas_w // 2, p2_y - 12, 0.6, UI_TEXT_PRIMARY, 1)

        # Reference (small, centered)
        if reference_img is not None:
            ref_h = 100
            ref_w = 133
            ref_img = cv2.resize(reference_img, (ref_w, ref_h))
            rx = cx - ref_w // 2
            ry = 300
            screen[ry:ry + ref_h, rx:rx + ref_w] = ref_img
            _put_text_centered(screen, "Reference", cx, ry - 10, 0.45, UI_TEXT_DIM, 1)

        # Score breakdown
        metrics = ["coverage", "accuracy", "neatness", "speed", "color_match"]
        labels = ["Coverage", "Accuracy", "Neatness", "Speed", "Color Match"]

        table_y = 420
        _put_text(screen, "Metric", 200, table_y, 0.5, UI_TEXT_DIM, 1)
        _put_text(screen, player1.name, 400, table_y, 0.5, UI_TEXT_DIM, 1)
        _put_text(screen, player2.name, 600, table_y, 0.5, UI_TEXT_DIM, 1)

        for i, (key, label) in enumerate(zip(metrics, labels)):
            ty = table_y + 25 + i * 22
            _put_text(screen, label, 200, ty, 0.45, UI_TEXT_SECONDARY, 1)
            p1_val = player1.scores.get(key, 0)
            p2_val = player2.scores.get(key, 0)
            p1_color = UI_SUCCESS if p1_val >= p2_val else UI_TEXT_SECONDARY
            p2_color = UI_SUCCESS if p2_val >= p1_val else UI_TEXT_SECONDARY
            _put_text(screen, f"{p1_val:.0f}", 430, ty, 0.45, p1_color, 1)
            _put_text(screen, f"{p2_val:.0f}", 630, ty, 0.45, p2_color, 1)

        # Total scores + grades
        total_y = table_y + 25 + len(metrics) * 22 + 10
        _put_text(screen, "TOTAL", 200, total_y, 0.6, UI_ACCENT, 2)
        _put_text(screen, f"{player1.total_score:.0f} ({player1.letter_grade})",
                  400, total_y, 0.6,
                  UI_GOLD if player1.total_score >= player2.total_score else UI_SILVER, 2)
        _put_text(screen, f"{player2.total_score:.0f} ({player2.letter_grade})",
                  600, total_y, 0.6,
                  UI_GOLD if player2.total_score >= player1.total_score else UI_SILVER, 2)

        # Winner banner
        winner_y = total_y + 45
        if player1.total_score > player2.total_score:
            winner = player1.name
        elif player2.total_score > player1.total_score:
            winner = player2.name
        else:
            winner = "TIE"

        if winner == "TIE":
            _put_text_centered(screen, "IT'S A TIE!", cx, winner_y, 1.2, UI_ACCENT, 3)
        else:
            _put_text_centered(screen, f"{winner} WINS!", cx, winner_y, 1.2, UI_GOLD, 3)

        # Play again button
        bx = cx - BUTTON_WIDTH // 2
        by = SCREEN_HEIGHT - 70
        _draw_rounded_rect(screen, (bx, by),
                           (bx + BUTTON_WIDTH, by + BUTTON_HEIGHT),
                           UI_BG_MEDIUM, BUTTON_RADIUS)
        _draw_rounded_rect(screen, (bx, by),
                           (bx + BUTTON_WIDTH, by + BUTTON_HEIGHT),
                           UI_ACCENT, BUTTON_RADIUS, 2)
        _put_text_centered(screen, "PLAY AGAIN (or press R)",
                           cx, by + BUTTON_HEIGHT // 2, 0.6, UI_TEXT_PRIMARY, 1)
        button_rects = {"play_again": (bx, by, BUTTON_WIDTH, BUTTON_HEIGHT)}

        return screen, button_rects

    # =================== HOW TO PLAY ===================

    def draw_how_to_play(self):
        """Draw the how to play screen."""
        screen = self._create_base()
        cx = SCREEN_WIDTH // 2

        _put_text_centered(screen, "HOW TO PLAY", cx, 50, 1.5, UI_ACCENT, 3)

        instructions = [
            "1. Choose an outline to color",
            "2. Set the time limit for each player",
            "3. Player 1 colors the outline using hand gestures:",
            "   - PINCH thumb+index to DRAW",
            "   - OPEN hand to STOP drawing",
            "   - Make a FIST to ERASE",
            "   - POINT with index finger to navigate menus",
            "4. When time's up, Player 2 takes their turn",
            "5. Both players are scored on:",
            "   - Coverage (how much you colored)",
            "   - Accuracy (matching the reference colors)",
            "   - Neatness (staying inside the lines)",
            "   - Speed (finishing fast with good coverage)",
            "   - Color Match (using the right colors)",
            "",
            "KEYBOARD CONTROLS:",
            "  1-0 keys = Select colors",
            "  +/- = Change brush size",
            "  Q = Quit",
        ]

        y = 110
        for line in instructions:
            color = UI_TEXT_PRIMARY if not line.startswith("  ") else UI_TEXT_SECONDARY
            if line.startswith("KEYBOARD"):
                color = UI_ACCENT
            _put_text(screen, line, 150, y, 0.5, color, 1)
            y += 28

        # Back button
        bx = cx - 75
        by = SCREEN_HEIGHT - 65
        bw, bh = 150, 45
        _draw_rounded_rect(screen, (bx, by), (bx + bw, by + bh),
                           UI_BG_MEDIUM, 8)
        _draw_rounded_rect(screen, (bx, by), (bx + bw, by + bh),
                           UI_ACCENT, 8, 2)
        _put_text_centered(screen, "BACK", bx + bw // 2, by + bh // 2,
                           0.6, UI_TEXT_PRIMARY, 1)
        button_rects = {"back": (bx, by, bw, bh)}

        return screen, button_rects

    # =================== HOVER PROGRESS ===================

    def draw_hover_progress(self, screen, button_rect, progress):
        """Draw a circular progress indicator on a button being hovered."""
        if progress <= 0:
            return

        bx, by, bw, bh = button_rect
        center = (bx + bw - 25, by + bh // 2)
        radius = 15

        # Background circle
        cv2.circle(screen, center, radius, UI_BG_LIGHT, 2)

        # Progress arc
        start_angle = -90
        end_angle = start_angle + int(360 * progress)
        cv2.ellipse(screen, center, (radius, radius), 0,
                    start_angle, end_angle, UI_ACCENT_GLOW, 3)

    # =================== CURSOR ===================

    def draw_cursor(self, screen, pos, gesture_name, brush_size=10,
                    draw_color=None):
        """
        Draw a visible cursor at the given screen position.
        Different shapes depending on the current gesture.
        """
        if pos is None:
            return

        x, y = int(pos[0]), int(pos[1])
        # Clamp to screen
        x = max(0, min(screen.shape[1] - 1, x))
        y = max(0, min(screen.shape[0] - 1, y))
        r = CURSOR_RADIUS

        if gesture_name == "DRAWING":
            color = CURSOR_COLOR_DRAW
            # Crosshair with brush size preview
            br = max(4, brush_size // 2)
            # Semi-transparent brush preview
            overlay = screen.copy()
            if draw_color is not None:
                cv2.circle(overlay, (x, y), br, draw_color, -1)
                cv2.addWeighted(overlay, 0.3, screen, 0.7, 0, screen)
            # Crosshair lines
            cv2.line(screen, (x - r, y), (x - 4, y), color, 2, cv2.LINE_AA)
            cv2.line(screen, (x + 4, y), (x + r, y), color, 2, cv2.LINE_AA)
            cv2.line(screen, (x, y - r), (x, y - 4), color, 2, cv2.LINE_AA)
            cv2.line(screen, (x, y + 4), (x, y + r), color, 2, cv2.LINE_AA)
            # Center dot
            cv2.circle(screen, (x, y), 2, color, -1, cv2.LINE_AA)

        elif gesture_name == "ERASING":
            color = CURSOR_COLOR_ERASE
            # X shape
            s = r
            cv2.line(screen, (x - s, y - s), (x + s, y + s), color, 2, cv2.LINE_AA)
            cv2.line(screen, (x + s, y - s), (x - s, y + s), color, 2, cv2.LINE_AA)
            # Circle around
            cv2.circle(screen, (x, y), s + 4, color, 1, cv2.LINE_AA)

        elif gesture_name == "POINTING":
            color = CURSOR_COLOR_POINT
            # Ring cursor with dot
            cv2.circle(screen, (x, y), r, color, 2, cv2.LINE_AA)
            cv2.circle(screen, (x, y), 3, color, -1, cv2.LINE_AA)
            # Small directional tick at top
            cv2.line(screen, (x, y - r), (x, y - r - 6), color, 2, cv2.LINE_AA)

        else:  # IDLE or unknown
            color = CURSOR_COLOR_IDLE
            # Simple ring
            cv2.circle(screen, (x, y), r - 2, color, 1, cv2.LINE_AA)
            cv2.circle(screen, (x, y), 2, color, -1, cv2.LINE_AA)

        # Gesture label near cursor
        _put_text(screen, gesture_name, x + r + 6, y - 4, 0.35, color, 1)

    def draw_cursor_trail(self, screen, trail_points, color=None):
        """
        Draw a fading motion trail from recent cursor positions.
        Creates a smooth visual that shows the hand's movement direction.
        """
        if not trail_points or len(trail_points) < 2:
            return

        n = len(trail_points)
        for i in range(1, n):
            # Fade: older points are more transparent / thinner
            alpha = i / n  # 0 → 1 (older → newer)
            thickness = max(1, int(alpha * 3))
            # Color fades from dim to bright
            if color is None:
                c = tuple(int(60 + alpha * 140) for _ in range(3))
            else:
                c = tuple(int(color[j] * alpha * 0.6) for j in range(3))

            pt1 = (int(trail_points[i - 1][0]), int(trail_points[i - 1][1]))
            pt2 = (int(trail_points[i][0]), int(trail_points[i][1]))
            cv2.line(screen, pt1, pt2, c, thickness, cv2.LINE_AA)
