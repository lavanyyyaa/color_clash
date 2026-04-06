# ============================================================
# COLOR CLASH — Main Entry Point
# Launch the game: python main.py
# ============================================================

import cv2
import sys
import os

# Add project dir to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config import SCREEN_WIDTH, SCREEN_HEIGHT, CAMERA_WIDTH, CAMERA_HEIGHT
from game_manager import GameManager


def main():
    print("=" * 50)
    print("  COLOR CLASH — Hand-Gesture Coloring Battle!")
    print("=" * 50)
    print()

    # Open camera
    print("Opening camera...")
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("ERROR: Could not open camera!")
        print("Make sure a webcam is connected.")
        sys.exit(1)

    cap.set(cv2.CAP_PROP_FRAME_WIDTH, CAMERA_WIDTH)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, CAMERA_HEIGHT)
    print(f"  Camera opened: {int(cap.get(3))}x{int(cap.get(4))}")

    # Create game manager
    print("Initializing game...")
    game = GameManager()
    print()
    print("Game ready! Window should appear shortly.")
    print("Controls: Point to navigate | Pinch to draw | Keyboard Q to quit")
    print()

    # Create window
    window_name = "Color Clash"
    cv2.namedWindow(window_name, cv2.WINDOW_NORMAL)
    cv2.resizeWindow(window_name, SCREEN_WIDTH, SCREEN_HEIGHT)

    try:
        while True:
            ret, frame = cap.read()
            if not ret:
                print("Camera read failed, retrying...")
                continue

            # Resize camera frame to expected dimensions
            frame = cv2.resize(frame, (CAMERA_WIDTH, CAMERA_HEIGHT))

            # Update game
            display = game.update(frame)

            if display is not None:
                # Ensure display is the right size
                if display.shape[:2] != (SCREEN_HEIGHT, SCREEN_WIDTH):
                    display = cv2.resize(display, (SCREEN_WIDTH, SCREEN_HEIGHT))

                cv2.imshow(window_name, display)

            # Handle keyboard
            key = cv2.waitKey(1) & 0xFF
            if key != 255:
                should_quit = game.handle_key(key)
                if should_quit:
                    break

    except KeyboardInterrupt:
        print("\nInterrupted by user.")
    finally:
        print("Cleaning up...")
        game.cleanup()
        cap.release()
        cv2.destroyAllWindows()
        print("Goodbye!")


if __name__ == "__main__":
    main()
