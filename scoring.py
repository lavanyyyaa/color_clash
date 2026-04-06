# ============================================================
# COLOR CLASH — Scoring System
# 5 metrics: Coverage, Accuracy, Neatness, Speed, Color Match
# ============================================================

import cv2
import numpy as np
from config import (
    SCORE_WEIGHT_COVERAGE,
    SCORE_WEIGHT_ACCURACY,
    SCORE_WEIGHT_NEATNESS,
    SCORE_WEIGHT_SPEED,
    SCORE_WEIGHT_COLOR_MATCH,
    SPEED_BONUS_COVERAGE_THRESHOLD,
    get_letter_grade,
)


def score_coverage(colored_mask, colorable_mask):
    """
    Coverage: What fraction of the colorable area did the player color?
    Returns 0-100.
    """
    total = np.sum(colorable_mask > 0)
    if total == 0:
        return 0.0
    colored_inside = np.sum((colored_mask > 0) & (colorable_mask > 0))
    return min(100.0, (colored_inside / total) * 100.0)


def score_accuracy(canvas, reference, colorable_mask, colored_mask):
    """
    Accuracy: Color similarity to reference in LAB space.
    Only considers pixels that were actually colored inside the colorable area.
    Returns 0-100.
    """
    # Mask: pixels that are colored AND inside colorable area
    valid = (colored_mask > 0) & (colorable_mask > 0)
    if np.sum(valid) == 0:
        return 0.0

    # Convert to LAB for perceptual color distance
    canvas_lab = cv2.cvtColor(canvas, cv2.COLOR_BGR2LAB).astype(np.float32)
    ref_lab = cv2.cvtColor(reference, cv2.COLOR_BGR2LAB).astype(np.float32)

    # Compute per-pixel distance
    diff = canvas_lab[valid] - ref_lab[valid]
    distances = np.sqrt(np.sum(diff ** 2, axis=1))

    # Normalize: max LAB distance is ~375, but typical mismatches are 50-150
    avg_dist = np.mean(distances)
    # Map: 0 distance = 100%, 100+ distance = 0%
    accuracy = max(0.0, 100.0 - avg_dist)
    return min(100.0, accuracy)


def score_neatness(colored_mask, colorable_mask):
    """
    Neatness: What fraction of coloring stayed inside the lines?
    Returns 0-100.
    """
    total_colored = np.sum(colored_mask > 0)
    if total_colored == 0:
        return 0.0

    colored_outside = np.sum((colored_mask > 0) & (colorable_mask == 0))
    neatness = (1.0 - (colored_outside / total_colored)) * 100.0
    return max(0.0, min(100.0, neatness))


def score_speed(time_remaining, total_time, coverage):
    """
    Speed Bonus: Reward finishing fast, but only if coverage is decent.
    Returns 0-100.
    """
    if coverage < SPEED_BONUS_COVERAGE_THRESHOLD * 100:
        return 0.0
    if total_time <= 0:
        return 0.0
    return min(100.0, (time_remaining / total_time) * 100.0)


def score_color_match(canvas, reference, colorable_mask, colored_mask):
    """
    Color Match: Compare dominant colors in colored regions.
    Uses histogram comparison in HSV space.
    Returns 0-100.
    """
    valid = (colored_mask > 0) & (colorable_mask > 0)
    if np.sum(valid) < 100:
        return 0.0

    # Convert to HSV
    canvas_hsv = cv2.cvtColor(canvas, cv2.COLOR_BGR2HSV)
    ref_hsv = cv2.cvtColor(reference, cv2.COLOR_BGR2HSV)

    # Create mask image for histogram
    mask_img = valid.astype(np.uint8) * 255

    # Calculate histograms (Hue channel, most important for color)
    h_bins = 30
    ranges = [0, 180]
    hist_canvas = cv2.calcHist([canvas_hsv], [0], mask_img, [h_bins], ranges)
    hist_ref = cv2.calcHist([ref_hsv], [0], mask_img, [h_bins], ranges)

    # Normalize
    cv2.normalize(hist_canvas, hist_canvas)
    cv2.normalize(hist_ref, hist_ref)

    # Compare using correlation (1.0 = perfect match)
    similarity = cv2.compareHist(hist_canvas, hist_ref, cv2.HISTCMP_CORREL)

    # Map -1..1 to 0..100
    score = max(0.0, (similarity + 1.0) / 2.0 * 100.0)
    return min(100.0, score)


def compute_total_score(canvas, reference, colored_mask, colorable_mask,
                        time_remaining, total_time):
    """
    Compute all 5 metrics and the weighted total.
    Returns: dict with individual scores, total, and letter grade.
    """
    cov = score_coverage(colored_mask, colorable_mask)
    acc = score_accuracy(canvas, reference, colorable_mask, colored_mask)
    neat = score_neatness(colored_mask, colorable_mask)
    spd = score_speed(time_remaining, total_time, cov)
    clr = score_color_match(canvas, reference, colorable_mask, colored_mask)

    total = (
        cov * SCORE_WEIGHT_COVERAGE +
        acc * SCORE_WEIGHT_ACCURACY +
        neat * SCORE_WEIGHT_NEATNESS +
        spd * SCORE_WEIGHT_SPEED +
        clr * SCORE_WEIGHT_COLOR_MATCH
    )

    return {
        "coverage": round(cov, 1),
        "accuracy": round(acc, 1),
        "neatness": round(neat, 1),
        "speed": round(spd, 1),
        "color_match": round(clr, 1),
        "total": round(total, 1),
        "grade": get_letter_grade(total),
    }
