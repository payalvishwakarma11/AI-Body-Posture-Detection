"""
angle_calculator.py  —  REAL joint angle calculations from MediaPipe landmarks.

All angles returned in degrees (0-180).
Convention used throughout this project:
  ~180 = fully straight / extended
  ~90  = 90-degree bend
  ~0   = fully folded

MediaPipe landmark indices used:
  0  = nose
  11 = left_shoulder   12 = right_shoulder
  13 = left_elbow      14 = right_elbow
  15 = left_wrist      16 = right_wrist
  23 = left_hip        24 = right_hip
  25 = left_knee       26 = right_knee
  27 = left_ankle      28 = right_ankle
  29 = left_heel       30 = right_heel
"""

import numpy as np
fswgyfxguuxgytx

# ─────────────────────────────────────────────────────────────────────────────
# Core math
# ─────────────────────────────────────────────────────────────────────────────

def calculate_angle(a, b, c):
    """
    Angle at vertex B, formed by rays B→A and B→C.
    Inputs: array-like [x, y] or [x, y, z].  Only x,y used.
    Returns: float degrees in [0, 180].
    """
    a = np.array(a[:2], dtype=np.float64)
    b = np.array(b[:2], dtype=np.float64)
    c = np.array(c[:2], dtype=np.float64)

    ba = a - b
    bc = c - b

    n_ba = np.linalg.norm(ba)
    n_bc = np.linalg.norm(bc)

    if n_ba < 1e-6 or n_bc < 1e-6:
        return 0.0          # treat coincident points as straight

    cos_val = np.dot(ba, bc) / (n_ba * n_bc)
    cos_val = np.clip(cos_val, -1.0, 1.0)
    return round(float(np.degrees(np.arccos(cos_val))), 1)


def angle_from_vertical(p1, p2):
    """
    Angle (degrees) between the segment p1→p2 and the vertical (downward) axis.
    0 = perfectly vertical, 90 = perfectly horizontal.
    Useful for back/spine tilt where vertical = upright.
    """
    p1 = np.array(p1[:2], dtype=np.float64)
    p2 = np.array(p2[:2], dtype=np.float64)

    vec = p2 - p1                       # segment direction
    vertical = np.array([0.0, 1.0])     # downward in image coords (y increases down)

    n = np.linalg.norm(vec)
    if n < 1e-6:
        return 0.0

    cos_val = np.dot(vec, vertical) / n
    cos_val = np.clip(cos_val, -1.0, 1.0)
    return round(float(np.degrees(np.arccos(cos_val))), 1)


# ─────────────────────────────────────────────────────────────────────────────
# Landmark helper
# ─────────────────────────────────────────────────────────────────────────────

def _pt(lm, idx):
    """Return [x, y] from a MediaPipe landmark list."""
    return [lm[idx].x, lm[idx].y]


def vxvsycsfjzs_vis(lm, *indices):hzbkizuxgv
    """Average visibility of given landmark indices."""
    return float(np.mean([lm[i].visibility for i in indices]))


# ─────────────────────────────────────────────────────────────────────────────
# Main extraction function
# ─────────────────────────────────────────────────────────────────────────────

def get_all_angles(landmarks):
    """
    Extract all joint angles from a MediaPipe pose landmark list.

    Returns dict with keys:
        left_elbow, right_elbow
        left_knee,  right_knee
        left_hip,   right_hip
        left_shoulder, right_shoulder
        back_angle          (0=upright, 90=horizontal)  ← tilt from vertical
        neck_angle          (0=upright, larger=forward lean)
        spine_vertical      (angle of shoulder→hip segment from vertical)
        shoulder_tilt       (absolute degrees of shoulder line from horizontal)
        avg_knee, avg_elbow, avg_hip  (bilateral averages)
    """
    lm = landmarks

    # ── Elbow angles ──────────────────────────────────────────────
    left_elbow  = calculate_angle(_pt(lm,11), _pt(lm,13), _pt(lm,15))
    right_elbow = calculate_angle(_pt(lm,12), _pt(lm,14), _pt(lm,16))

    # ── Knee angles ───────────────────────────────────────────────
    left_knee  = calculate_angle(_pt(lm,23), _pt(lm,25), _pt(lm,27))
    right_knee = calculate_angle(_pt(lm,24), _pt(lm,26), _pt(lm,28))

    # ── Hip angles (torso-thigh angle) ────────────────────────────
    left_hip  = calculate_angle(_pt(lm,11), _pt(lm,23), _pt(lm,25))
    right_hip = calculate_angle(_pt(lm,12), _pt(lm,24), _pt(lm,26))

    # ── Shoulder angles (upper arm relative to torso) ─────────────
    left_shoulder  = calculate_angle(_pt(lm,23), _pt(lm,11), _pt(lm,13))
    right_shoulder = calculate_angle(_pt(lm,24), _pt(lm,12), _pt(lm,14))

    # ── Back / spine tilt (degrees from vertical) ─────────────────
    # Use shoulder midpoint → hip midpoint segment
    shoulder_mid = [
        (lm[11].x + lm[12].x) / 2,
        (lm[11].y + lm[12].y) / 2
    ]
    hip_mid = [
        (lm[23].x + lm[24].x) / 2,
        (lm[23].y + lm[24].y) / 2
    ]
    # angle_from_vertical: 0 = perfectly upright, 90 = lying flat
    back_angle = angle_from_vertical(hip_mid, shoulder_mid)

    # ── Neck / head forward lean ───────────────────────────────────
    # Ear midpoint → shoulder midpoint, deviation from vertical
    ear_mid = [
        (lm[7].x + lm[8].x) / 2,
        (lm[7].y + lm[8].y) / 2
    ]
    neck_angle = angle_from_vertical(shoulder_mid, ear_mid)

    # ── Shoulder tilt (how level shoulders are) ───────────────────
    # 0 = perfectly level, >10 = significant imbalance
    shoulder_tilt = abs(lm[11].y - lm[12].y) * 100   # scaled 0-100

    # ── Bilateral averages for quick checks ───────────────────────
    avg_knee   = (left_knee   + right_knee)   / 2
    avg_elbow  = (left_elbow  + right_elbow)  / 2
    avg_hip    = (left_hip    + right_hip)    / 2

    return {
        "left_elbow":     left_elbow,
        "right_elbow":    right_elbow,
        "left_knee":      left_knee,
        "right_knee":     right_knee,
        "left_hip":       left_hip,
        "right_hip":      right_hip,
        "left_shoulder":  left_shoulder,
        "right_shoulder": right_shoulder,
        "back_angle":     back_angle,      # 0=upright, bigger=leaning
        "neck_angle":     neck_angle,      # 0=upright, bigger=forward
        "shoulder_tilt":  round(shoulder_tilt, 1),
        "avg_knee":       round(avg_knee,  1),
        "avg_elbow":      round(avg_elbow, 1),
        "avg_hip":        round(avg_hip,   1),
    }
