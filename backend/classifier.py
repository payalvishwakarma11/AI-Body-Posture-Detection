"""
classifier.py  —  REAL strict posture classification.

Key design rule:
  is_correct = True ONLY when ALL required conditions pass.
  Any single failed condition → is_correct = False.

Angle reference (from angle_calculator.py):
  back_angle  : degrees from vertical, 0=upright, 90=horizontal
  neck_angle  : degrees from vertical, 0=upright
  avg_knee    : degrees at knee joint, ~180=straight, ~90=bent
  avg_elbow   : degrees at elbow joint, ~180=straight
  avg_hip     : degrees hip-torso-thigh, ~180=standing upright
"""

from dataclasses import dataclass, field
from typing import List, Dict
#heelo i am payal

# ─────────────────────────────────────────────────────────────────────────────

@dataclass
class ClassificationResult:
    exercise:      str       = "unknown"
    posture_score: int       = 0
    is_correct:    bool      = False
    issues:        List[str] = field(default_factory=list)
    corrections:   List[str] = field(default_factory=list)
    stage:         str       = ""
    confidence:    float     = 0.0


def _fail(res: ClassificationResult, pts: int, issue: str, fix: str):
    res.posture_score = max(0, res.posture_score - pts)
    res.issues.append(issue)
    res.corrections.append(fix)


def _avg(a, b):
    return (a + b) / 2


# ─────────────────────────────────────────────────────────────────────────────
# SQUAT
# Correct = user is ACTIVELY squatting (knee 70-110°) with good form.
# Standing with straight legs is NOT "correct squat" — no exercise happening.
# ─────────────────────────────────────────────────────────────────────────────

def _classify_squat(a: Dict) -> ClassificationResult:
    res   = ClassificationResult(exercise="squat", posture_score=100)
    knee  = a["avg_knee"]
    back  = a["back_angle"]
    hip   = a["avg_hip"]

    # ── Phase ──
    if knee > 155:
        res.stage = "standing"
    elif knee > 110:
        res.stage = "descending"
    else:
        res.stage = "bottom"

    # ── Back check — always apply ──
    if back > 55:
        _fail(res, 35, "Severe forward lean — back nearly horizontal",
              "Keep chest up; squat down not forward")
    elif back > 35:
        _fail(res, 22, "Back leaning too far forward",
              "Brace core; keep torso as upright as possible")
    elif back > 20:
        _fail(res, 10, "Slight forward lean in back",
              "Lift your chest slightly and brace your core")

    # ── Squat is only CORRECT at the bottom with right knee angle ──
    if res.stage == "standing":
        # User is just standing — not doing a squat yet
        _fail(res, 50, "Not squatting — stand and begin your squat",
              "Bend your knees and lower your hips to start the squat")

    elif res.stage == "descending":
        # Mid-way down — not correct yet, just give guidance
        if knee > 130:
            _fail(res, 30, "Still too high — keep lowering",
                  "Continue lowering until thighs reach parallel to floor")

    else:  # bottom
        # Depth: correct is 70–110°
        if knee > 110:
            _fail(res, 30, "Squat too shallow — hips not at knee level",
                  "Lower hips until thighs are parallel to the floor")
        elif knee < 60:
            _fail(res, 20, "Over-bent knees — too deep",
                  "Stop when thighs reach parallel; don't go past 60°")

        # Hip engagement at bottom
        if hip > 130:
            _fail(res, 20, "Hips not driving back enough",
                  "Push hips back and down; imagine sitting into a chair behind you")
        elif hip < 45:
            _fail(res, 15, "Hips collapsing too far under",
                  "Stop descent when thighs reach parallel")

    res.is_correct = len(res.issues) == 0
    res.confidence = 0.9
    return res


# ─────────────────────────────────────────────────────────────────────────────
# PUSH-UP
# ─────────────────────────────────────────────────────────────────────────────

def _classify_pushup(a: Dict) -> ClassificationResult:
    res   = ClassificationResult(exercise="pushup", posture_score=100)
    elbow = a["avg_elbow"]
    back  = a["back_angle"]
    hip   = a["avg_hip"]

    # Phase
    if elbow > 155:
        res.stage = "up"
    elif elbow <= 105:
        res.stage = "down"
    else:
        res.stage = "mid"

    # ── Body plank alignment — MOST CRITICAL ──
    if back > 28:
        _fail(res, 40, "Hips sagging — body not in a straight line",
              "Tighten core and glutes; body must form a straight plank")
    elif back > 16:
        _fail(res, 20, "Slight hip sag — tighten up",
              "Squeeze abs; your hips should stay perfectly level")

    if hip < 148:
        _fail(res, 28, "Hips piked up — body not straight",
              "Lower hips so shoulders, hips, and ankles form a straight line")

    # ── Down phase — depth ──
    if res.stage == "down":
        if elbow > 100:
            _fail(res, 25, "Not going low enough — chest needs to nearly touch floor",
                  "Lower until upper arms are parallel to floor (elbow ~90°)")
        elif elbow < 60:
            _fail(res, 18, "Going too deep or elbows flaring excessively",
                  "Keep elbows at 45° from body; stop when chest almost touches floor")

    # ── Up phase — lockout ──
    elif res.stage == "up":
        if elbow < 145:
            _fail(res, 18, "Arms not fully extended at top",
                  "Push all the way up until arms are nearly straight")

    res.is_correct = len(res.issues) == 0
    res.confidence = 0.9
    return res


# ─────────────────────────────────────────────────────────────────────────────
# BICEP CURL
# ─────────────────────────────────────────────────────────────────────────────

def _classify_bicep_curl(a: Dict) -> ClassificationResult:
    res      = ClassificationResult(exercise="bicep_curl", posture_score=100)
    elbow    = a["avg_elbow"]
    shoulder = _avg(a["left_shoulder"], a["right_shoulder"])
    back     = a["back_angle"]

    if elbow > 150:
        res.stage = "down"
    elif elbow < 55:
        res.stage = "top"
    else:
        res.stage = "curling"

    # Back upright check
    if back > 22:
        _fail(res, 30, "Leaning back to swing the weight",
              "Stand straight; reduce weight if you cannot curl without leaning back")
    elif back > 14:
        _fail(res, 15, "Slight backward lean",
              "Keep torso vertical throughout the curl")

    # Shoulder / elbow stability (elbow pinned to side)
    if shoulder > 75:
        _fail(res, 30, "Shoulder swinging forward — using momentum",
              "Pin your elbow tightly to your side; only the forearm moves")
    elif shoulder > 55:
        _fail(res, 15, "Slight shoulder movement detected",
              "Keep your upper arm still; feel the bicep working")

    # Range of motion
    if res.stage == "top" and elbow > 65:
        _fail(res, 20, "Not completing full curl — didn't reach the top",
              "Curl all the way up; squeeze bicep hard at the top")

    if res.stage == "down" and elbow < 145:
        _fail(res, 15, "Not fully extending arm at the bottom",
              "Lower weight until arm is almost completely straight")

    res.is_correct = len(res.issues) == 0
    res.confidence = 0.85
    return res


# ─────────────────────────────────────────────────────────────────────────────
# SITTING
# ─────────────────────────────────────────────────────────────────────────────

def _classify_sitting(a: Dict) -> ClassificationResult:
    res   = ClassificationResult(exercise="sitting", posture_score=100, stage="seated")
    back  = a["back_angle"]
    neck  = a["neck_angle"]
    tilt  = a["shoulder_tilt"]

    # Back / spine
    if back > 32:
        _fail(res, 40, "Severe slouching — spine badly rounded",
              "Sit up straight now; imagine a string pulling your head toward the ceiling")
    elif back > 18:
        _fail(res, 25, "Slouching — lower back not supported",
              "Sit up; push hips to back of chair and use lumbar support")
    elif back > 11:
        _fail(res, 12, "Slight forward lean in spine",
              "Roll shoulders back and lift chest slightly")

    # Neck / head
    if neck > 32:
        _fail(res, 30, "Severe tech neck — head jutting far forward",
              "Raise your screen to eye level; do chin-tuck exercises")
    elif back > 20:
        _fail(res, 20, "Tech neck — head leaning forward",
              "Pull chin back; ears should be directly above shoulders")
    elif neck > 13:
        _fail(res, 10, "Slight forward head tilt",
              "Keep gaze level; don't look down at screen")

    # Shoulder level
    if tilt > 12:
        _fail(res, 20, "Shoulders significantly uneven",
              "Level your shoulders; check if one armrest is higher")
    elif tilt > 7:
        _fail(res, 10, "Slight shoulder imbalance",
              "Consciously level shoulders; switch mouse hand occasionally")

    res.is_correct = len(res.issues) == 0
    res.confidence = 0.88
    return res


# ─────────────────────────────────────────────────────────────────────────────
# STANDING
# ─────────────────────────────────────────────────────────────────────────────

def _classify_standing(a: Dict) -> ClassificationResult:
    res   = ClassificationResult(exercise="standing", posture_score=100, stage="standing")
    back  = a["back_angle"]
    neck  = a["neck_angle"]
    knee  = a["avg_knee"]
    tilt  = a["shoulder_tilt"]

    if back > 22:
        _fail(res, 35, "Back is not straight — leaning or rounded",
              "Stand tall: shoulders back, core lightly braced, chin level")
    elif back > 12:
        _fail(res, 20, "Slight forward lean",
              "Imagine a plumb line from ear to shoulder to hip to ankle")

    if neck > 22:
        _fail(res, 25, "Head jutting forward",
              "Retract chin gently; ears should be directly over shoulders")
    elif neck > 14:
        _fail(res, 14, "Slight forward head position",
              "Draw chin back slightly and lift crown of head")

    if knee < 158:
        _fail(res, 20, "Knees are bent — not fully upright",
              "Straighten legs; distribute weight evenly on both feet")

    if tilt > 10:
        _fail(res, 15, "Shoulders uneven — possible hip hike",
              "Stand evenly on both feet; relax and level shoulders")
    elif tilt > 6:
        _fail(res, 8, "Slight shoulder imbalance",
              "Shift weight to other foot and relax both shoulders equally")

    res.is_correct = len(res.issues) == 0
    res.confidence = 0.88
    return res


# ─────────────────────────────────────────────────────────────────────────────
# SHOULDER PRESS
# ─────────────────────────────────────────────────────────────────────────────

def _classify_shoulder_press(a: Dict) -> ClassificationResult:
    res      = ClassificationResult(exercise="shoulder_press", posture_score=100)
    elbow    = a["avg_elbow"]
    back     = a["back_angle"]
    shoulder = _avg(a["left_shoulder"], a["right_shoulder"])

    if elbow < 100:
        res.stage = "down"
    elif elbow > 155:
        res.stage = "up"
    else:
        res.stage = "pressing"

    # Back arch
    if back > 25:
        _fail(res, 35, "Lower back arching excessively",
              "Brace core hard before pressing; reduce weight if needed")
    elif back > 15:
        _fail(res, 20, "Slight lower back arch",
              "Tuck pelvis slightly and tighten abs throughout the press")

    # Start position
    if res.stage == "down":
        if elbow > 110:
            _fail(res, 20, "Elbows too high — wrists above elbows",
                  "Start with elbows at 90° at ear level")
        elif elbow < 75:
            _fail(res, 20, "Elbows dropping too low",
                  "Bring elbows up to ear level before starting press")

    # Overhead lockout
    if res.stage == "up" and elbow < 150:
        _fail(res, 20, "Not fully locking out overhead",
              "Press all the way up until arms are fully extended")

    res.is_correct = len(res.issues) == 0
    res.confidence = 0.85
    return res


# ─────────────────────────────────────────────────────────────────────────────
# Auto-detect
# ─────────────────────────────────────────────────────────────────────────────

def _auto_detect(a: Dict) -> str:
    knee  = a["avg_knee"]
    elbow = a["avg_elbow"]
    hip   = a["avg_hip"]
    back  = a["back_angle"]

    if knee < 130 and hip < 130:        return "squat"
    if elbow < 140 and back < 25 and hip > 155:  return "pushup"
    if elbow < 140 and back < 20 and hip > 140:  return "bicep_curl"
    if hip < 110 and 60 < knee < 130:   return "sitting"
    return "standing"


# ─────────────────────────────────────────────────────────────────────────────
# Public API
# ─────────────────────────────────────────────────────────────────────────────

_CLASSIFIERS = {
    "squat":          _classify_squat,
    "pushup":         _classify_pushup,
    "bicep_curl":     _classify_bicep_curl,
    "sitting":        _classify_sitting,
    "standing":       _classify_standing,
    "shoulder_press": _classify_shoulder_press,
}


def classify(angles: dict, selected_exercise: str = "auto") -> ClassificationResult:
    exercise = _auto_detect(angles) if selected_exercise == "auto" else selected_exercise
    fn       = _CLASSIFIERS.get(exercise, _classify_standing)
    result   = fn(angles)
    result.exercise      = exercise
    result.posture_score = max(0, min(100, result.posture_score))
    return result
