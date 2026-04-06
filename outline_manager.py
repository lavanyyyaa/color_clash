# ============================================================
# COLOR CLASH — Outline Manager
# Loads outline images, references, thumbnails from assets
# ============================================================

import cv2
import numpy as np
import os
from config import OUTLINES_DIR, OUTLINE_NAMES


class OutlineManager:
    """Manages loading and serving outline images for the game."""

    def __init__(self):
        self.outlines = {}  # name -> {"outline": img, "reference": img, "thumbnail": img, "mask": mask}
        self._load_all()

    def _load_all(self):
        """Load all outline assets from disk."""
        for name in OUTLINE_NAMES:
            folder = os.path.join(OUTLINES_DIR, name)
            outline_path = os.path.join(folder, "outline.png")
            ref_path = os.path.join(folder, "reference.png")
            thumb_path = os.path.join(folder, "thumbnail.png")

            if not os.path.exists(outline_path):
                print(f"  ⚠ Missing outline for '{name}', skipping")
                continue

            outline = cv2.imread(outline_path)
            reference = cv2.imread(ref_path) if os.path.exists(ref_path) else outline.copy()
            thumbnail = cv2.imread(thumb_path) if os.path.exists(thumb_path) else cv2.resize(outline, (160, 120))

            # Pre-compute colorable mask: white areas inside the outline
            mask = self._compute_colorable_mask(outline)

            self.outlines[name] = {
                "outline": outline,
                "reference": reference,
                "thumbnail": thumbnail,
                "mask": mask,
            }
            print(f"  ✓ Loaded outline: {name}")

    def _compute_colorable_mask(self, outline_img):
        """
        Compute a mask of the colorable (white) regions inside the outline.
        Uses flood fill from edges to find background, then inverts.
        """
        gray = cv2.cvtColor(outline_img, cv2.COLOR_BGR2GRAY)
        h, w = gray.shape

        # Threshold: lines are dark, colorable area is white
        _, binary = cv2.threshold(gray, 200, 255, cv2.THRESH_BINARY)

        # Flood fill from the corners to mark the outer background
        flood_mask = np.zeros((h + 2, w + 2), dtype=np.uint8)
        seed_points = [(0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1)]

        fill_img = binary.copy()
        for sx, sy in seed_points:
            if fill_img[sy, sx] == 255:
                cv2.floodFill(fill_img, flood_mask, (sx, sy), 128)

        # Colorable = white pixels that are NOT background (128)
        # They are the inner white regions
        colorable = np.zeros_like(binary)
        colorable[(binary == 255) & (fill_img != 128)] = 255

        return colorable

    def get_names(self):
        """Get list of available outline names."""
        return list(self.outlines.keys())

    def get_thumbnails(self):
        """Get list of (name, thumbnail_img) tuples."""
        return [(name, data["thumbnail"]) for name, data in self.outlines.items()]

    def get_outline(self, name):
        """Get the outline image for a given name."""
        if name in self.outlines:
            return self.outlines[name]["outline"].copy()
        return None

    def get_reference(self, name):
        """Get the reference (colored) image for a given name."""
        if name in self.outlines:
            return self.outlines[name]["reference"].copy()
        return None

    def get_colorable_mask(self, name):
        """Get the colorable region mask."""
        if name in self.outlines:
            return self.outlines[name]["mask"].copy()
        return None

    def is_loaded(self):
        """Check if at least one outline was loaded."""
        return len(self.outlines) > 0
