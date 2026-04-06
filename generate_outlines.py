# ============================================================
# COLOR CLASH — Outline Generator
# Creates 5 outline images + colored reference images
# Run this once: python generate_outlines.py
# ============================================================

import cv2
import numpy as np
import os
from config import OUTLINES_DIR, SCREEN_WIDTH, SCREEN_HEIGHT

# Canvas size for outlines
W, H = 640, 480
LINE_COLOR = (0, 0, 0)       # Black outlines
BG_COLOR = (255, 255, 255)   # White background
LINE_THICK = 3


def ensure_dir(path):
    os.makedirs(path, exist_ok=True)


def save_pair(name, outline_img, reference_img):
    """Save outline and reference images for a given name."""
    folder = os.path.join(OUTLINES_DIR, name)
    ensure_dir(folder)
    cv2.imwrite(os.path.join(folder, "outline.png"), outline_img)
    cv2.imwrite(os.path.join(folder, "reference.png"), reference_img)
    # Thumbnail
    thumb = cv2.resize(outline_img, (160, 120))
    cv2.imwrite(os.path.join(folder, "thumbnail.png"), thumb)
    print(f"  ✓ Created: {name}")


# --------- STAR ---------
def make_star():
    img = np.full((H, W, 3), 255, dtype=np.uint8)
    ref = img.copy()

    cx, cy = W // 2, H // 2 + 20
    outer_r, inner_r = 160, 65
    points = []
    for i in range(10):
        angle = np.radians(i * 36 - 90)
        r = outer_r if i % 2 == 0 else inner_r
        x = int(cx + r * np.cos(angle))
        y = int(cy + r * np.sin(angle))
        points.append([x, y])

    pts = np.array(points, np.int32).reshape((-1, 1, 2))

    # Outline
    cv2.polylines(img, [pts], True, LINE_COLOR, LINE_THICK)

    # Reference: filled yellow star with orange outline
    cv2.fillPoly(ref, [pts], (30, 220, 240))
    cv2.polylines(ref, [pts], True, (20, 140, 200), LINE_THICK)

    return img, ref


# --------- HOUSE ---------
def make_house():
    img = np.full((H, W, 3), 255, dtype=np.uint8)
    ref = img.copy()

    # Main body
    body = np.array([[160, 200], [480, 200], [480, 420], [160, 420]], np.int32)
    # Roof
    roof = np.array([[140, 200], [320, 60], [500, 200]], np.int32)
    # Door
    door_tl, door_br = (270, 300), (370, 420)
    # Window left
    win_l_tl, win_l_br = (185, 240), (255, 300)
    # Window right
    win_r_tl, win_r_br = (385, 240), (455, 300)

    # Reference colors
    cv2.fillPoly(ref, [body.reshape((-1, 1, 2))], (180, 210, 240))  # Light beige wall
    cv2.fillPoly(ref, [roof.reshape((-1, 1, 2))], (60, 60, 180))    # Red roof
    cv2.rectangle(ref, door_tl, door_br, (60, 120, 160), -1)        # Brown door
    cv2.rectangle(ref, win_l_tl, win_l_br, (230, 220, 160), -1)     # Light blue window
    cv2.rectangle(ref, win_r_tl, win_r_br, (230, 220, 160), -1)

    # Outlines on both
    for canvas in [img, ref]:
        cv2.polylines(canvas, [body.reshape((-1, 1, 2))], True, LINE_COLOR, LINE_THICK)
        cv2.polylines(canvas, [roof.reshape((-1, 1, 2))], True, LINE_COLOR, LINE_THICK)
        cv2.rectangle(canvas, door_tl, door_br, LINE_COLOR, LINE_THICK)
        cv2.rectangle(canvas, win_l_tl, win_l_br, LINE_COLOR, LINE_THICK)
        cv2.rectangle(canvas, win_r_tl, win_r_br, LINE_COLOR, LINE_THICK)
        # Door knob
        cv2.circle(canvas, (355, 365), 5, LINE_COLOR, -1)

    return img, ref


# --------- FISH ---------
def make_fish():
    img = np.full((H, W, 3), 255, dtype=np.uint8)
    ref = img.copy()

    cx, cy = W // 2 - 20, H // 2

    # Body ellipse
    body_axes = (150, 90)

    # Tail triangle
    tail = np.array([[cx + 120, cy], [cx + 220, cy - 80], [cx + 220, cy + 80]], np.int32)

    # Eye
    eye_center = (cx - 60, cy - 20)

    # Fin (top)
    fin = np.array([[cx - 20, cy - 80], [cx + 30, cy - 150], [cx + 60, cy - 70]], np.int32)

    # Reference colors
    cv2.ellipse(ref, (cx, cy), body_axes, 0, 0, 360, (220, 160, 40), -1)   # Blue body
    cv2.fillPoly(ref, [tail.reshape((-1, 1, 2))], (200, 120, 30))           # Darker blue tail
    cv2.fillPoly(ref, [fin.reshape((-1, 1, 2))], (180, 140, 50))            # Fin
    cv2.circle(ref, eye_center, 15, (255, 255, 255), -1)                     # White eye
    cv2.circle(ref, eye_center, 7, (30, 30, 30), -1)                         # Black pupil

    # Outlines
    for canvas in [img, ref]:
        cv2.ellipse(canvas, (cx, cy), body_axes, 0, 0, 360, LINE_COLOR, LINE_THICK)
        cv2.polylines(canvas, [tail.reshape((-1, 1, 2))], True, LINE_COLOR, LINE_THICK)
        cv2.polylines(canvas, [fin.reshape((-1, 1, 2))], True, LINE_COLOR, LINE_THICK)
        cv2.circle(canvas, eye_center, 15, LINE_COLOR, LINE_THICK)
        cv2.circle(canvas, eye_center, 7, LINE_COLOR, -1)
        # Mouth
        cv2.ellipse(canvas, (cx - 130, cy + 10), (15, 10), 0, -40, 40, LINE_COLOR, LINE_THICK)
        # Scales (decorative lines)
        cv2.ellipse(canvas, (cx, cy), (80, 50), 0, -30, 30, LINE_COLOR, 2)
        cv2.ellipse(canvas, (cx + 20, cy + 20), (60, 40), 0, -30, 30, LINE_COLOR, 2)

    return img, ref


# --------- FLOWER ---------
def make_flower():
    img = np.full((H, W, 3), 255, dtype=np.uint8)
    ref = img.copy()

    cx, cy = W // 2, 180
    petal_r = 55
    center_r = 35

    # Petal positions (6 petals around center)
    petal_centers = []
    for i in range(6):
        angle = np.radians(i * 60 - 90)
        px = int(cx + 70 * np.cos(angle))
        py = int(cy + 70 * np.sin(angle))
        petal_centers.append((px, py))

    # Stem
    stem_top = (cx, cy + center_r + 40)
    stem_bot = (cx, 440)

    # Leaves
    leaf_l = np.array([[cx, 320], [cx - 80, 280], [cx - 20, 340]], np.int32)
    leaf_r = np.array([[cx, 360], [cx + 80, 320], [cx + 20, 380]], np.int32)

    # Reference colors
    for pc in petal_centers:
        cv2.circle(ref, pc, petal_r, (200, 130, 220), -1)   # Pink petals
    cv2.circle(ref, (cx, cy), center_r, (40, 210, 240), -1)  # Yellow center
    cv2.line(ref, stem_top, stem_bot, (50, 160, 50), 8)       # Green stem
    cv2.fillPoly(ref, [leaf_l.reshape((-1, 1, 2))], (60, 180, 60))
    cv2.fillPoly(ref, [leaf_r.reshape((-1, 1, 2))], (60, 180, 60))

    # Outlines
    for canvas in [img, ref]:
        for pc in petal_centers:
            cv2.circle(canvas, pc, petal_r, LINE_COLOR, LINE_THICK)
        cv2.circle(canvas, (cx, cy), center_r, LINE_COLOR, LINE_THICK)
        cv2.line(canvas, stem_top, stem_bot, LINE_COLOR, LINE_THICK)
        cv2.polylines(canvas, [leaf_l.reshape((-1, 1, 2))], True, LINE_COLOR, LINE_THICK)
        cv2.polylines(canvas, [leaf_r.reshape((-1, 1, 2))], True, LINE_COLOR, LINE_THICK)

    return img, ref


# --------- CAT FACE ---------
def make_cat():
    img = np.full((H, W, 3), 255, dtype=np.uint8)
    ref = img.copy()

    cx, cy = W // 2, H // 2 + 30

    # Head
    head_r = 140

    # Ears (triangles)
    ear_l = np.array([[cx - 110, cy - 100], [cx - 60, cy - 200], [cx - 20, cy - 110]], np.int32)
    ear_r = np.array([[cx + 110, cy - 100], [cx + 60, cy - 200], [cx + 20, cy - 110]], np.int32)

    # Inner ears
    ear_l_in = np.array([[cx - 95, cy - 115], [cx - 62, cy - 180], [cx - 35, cy - 120]], np.int32)
    ear_r_in = np.array([[cx + 95, cy - 115], [cx + 62, cy - 180], [cx + 35, cy - 120]], np.int32)

    # Eyes
    eye_l = (cx - 50, cy - 20)
    eye_r = (cx + 50, cy - 20)

    # Nose
    nose = np.array([[cx, cy + 20], [cx - 12, cy + 38], [cx + 12, cy + 38]], np.int32)

    # Reference
    cv2.circle(ref, (cx, cy), head_r, (200, 215, 230), -1)       # Light gray head
    cv2.fillPoly(ref, [ear_l.reshape((-1, 1, 2))], (200, 215, 230))
    cv2.fillPoly(ref, [ear_r.reshape((-1, 1, 2))], (200, 215, 230))
    cv2.fillPoly(ref, [ear_l_in.reshape((-1, 1, 2))], (180, 180, 220))  # Pink inner ear
    cv2.fillPoly(ref, [ear_r_in.reshape((-1, 1, 2))], (180, 180, 220))
    cv2.circle(ref, eye_l, 20, (50, 180, 50), -1)                # Green eyes
    cv2.circle(ref, eye_r, 20, (50, 180, 50), -1)
    cv2.circle(ref, eye_l, 8, (20, 20, 20), -1)                  # Pupils
    cv2.circle(ref, eye_r, 8, (20, 20, 20), -1)
    cv2.fillPoly(ref, [nose.reshape((-1, 1, 2))], (140, 140, 200))  # Pink nose

    # Outlines
    for canvas in [img, ref]:
        cv2.circle(canvas, (cx, cy), head_r, LINE_COLOR, LINE_THICK)
        cv2.polylines(canvas, [ear_l.reshape((-1, 1, 2))], True, LINE_COLOR, LINE_THICK)
        cv2.polylines(canvas, [ear_r.reshape((-1, 1, 2))], True, LINE_COLOR, LINE_THICK)
        cv2.polylines(canvas, [ear_l_in.reshape((-1, 1, 2))], True, LINE_COLOR, 2)
        cv2.polylines(canvas, [ear_r_in.reshape((-1, 1, 2))], True, LINE_COLOR, 2)
        cv2.circle(canvas, eye_l, 20, LINE_COLOR, LINE_THICK)
        cv2.circle(canvas, eye_r, 20, LINE_COLOR, LINE_THICK)
        cv2.circle(canvas, eye_l, 8, LINE_COLOR, -1)
        cv2.circle(canvas, eye_r, 8, LINE_COLOR, -1)
        cv2.polylines(canvas, [nose.reshape((-1, 1, 2))], True, LINE_COLOR, LINE_THICK)
        # Mouth
        cv2.ellipse(canvas, (cx - 15, cy + 38), (15, 12), 0, 0, 180, LINE_COLOR, 2)
        cv2.ellipse(canvas, (cx + 15, cy + 38), (15, 12), 0, 0, 180, LINE_COLOR, 2)
        # Whiskers
        cv2.line(canvas, (cx - 50, cy + 30), (cx - 140, cy + 10), LINE_COLOR, 2)
        cv2.line(canvas, (cx - 50, cy + 40), (cx - 140, cy + 40), LINE_COLOR, 2)
        cv2.line(canvas, (cx + 50, cy + 30), (cx + 140, cy + 10), LINE_COLOR, 2)
        cv2.line(canvas, (cx + 50, cy + 40), (cx + 140, cy + 40), LINE_COLOR, 2)

    return img, ref


# ============================================================
# MAIN — Generate all outlines
# ============================================================

if __name__ == "__main__":
    print("Generating outline assets...")
    ensure_dir(OUTLINES_DIR)

    generators = {
        "star": make_star,
        "house": make_house,
        "fish": make_fish,
        "flower": make_flower,
        "cat": make_cat,
    }

    for name, gen_func in generators.items():
        outline, reference = gen_func()
        save_pair(name, outline, reference)

    print(f"\nDone! {len(generators)} outlines created in {OUTLINES_DIR}")
