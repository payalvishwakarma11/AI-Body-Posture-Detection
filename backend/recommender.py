"""
recommender.py
--------------
Generates contextual recommendations and session analytics.
"""

from collections import deque
from dataclasses import dataclass, field
from typing import List


@dataclass
class SessionStats:
    total_frames:   int = 0
    correct_frames: int = 0
    rep_count:      int = 0
    avg_score:      float = 0.0
    accuracy:       float = 0.0   # % frames with correct posture


class Recommender:
    """
    Tracks session history and produces:
      • Tip of the moment (based on current issues)
      • Long-term recommendations (based on recurring problems)
      • Session stats
    """

    # Warm-up / general tips per exercise
    WARM_UP_TIPS = {
        "squat":          "Warm up with bodyweight squats before adding load.",
        "pushup":         "Stretch wrists and shoulders before push-ups.",
        "bicep_curl":     "Warm up with light resistance bands before curling.",
        "sitting":        "Stand and stretch every 30 minutes to prevent fatigue.",
        "standing":       "Wear supportive footwear and keep weight evenly distributed.",
        "shoulder_press": "Warm up rotator cuff with band pull-aparts first.",
    }

    def __init__(self, history_length: int = 60):
        # Rolling window of recent issue strings
        self._issue_history: deque[str] = deque(maxlen=history_length)
        self._score_history: deque[float] = deque(maxlen=history_length)
        self._stats = SessionStats()
        self._prev_stage: str = ""

    # ──────────────────────────────────────────────────────────────

    def update(self, result) -> None:
        """Feed latest ClassificationResult into the recommender."""
        self._stats.total_frames += 1
        if result.is_correct:
            self._stats.correct_frames += 1

        self._score_history.append(result.posture_score)
        for issue in result.issues:
            self._issue_history.append(issue)

        # Rep counting: detect stage flip (e.g. "up" → "down" → "up")
        if result.stage and result.stage != self._prev_stage:
            if self._prev_stage in ("down", "bottom") and result.stage in ("up", "standing"):
                self._stats.rep_count += 1
            self._prev_stage = result.stage

        # Running averages
        if self._score_history:
            self._stats.avg_score = round(sum(self._score_history) / len(self._score_history), 1)
        if self._stats.total_frames > 0:
            self._stats.accuracy = round(
                100 * self._stats.correct_frames / self._stats.total_frames, 1
            )

    def get_top_recommendations(self, exercise: str, n: int = 3) -> List[str]:
        """
        Return up to *n* personalised recommendations based on
        the most frequent issues in the rolling window.
        """
        if not self._issue_history:
            tip = self.WARM_UP_TIPS.get(exercise, "Focus on controlled movement.")
            return [tip]

        # Count issue frequencies
        freq: dict[str, int] = {}
        for issue in self._issue_history:
            freq[issue] = freq.get(issue, 0) + 1

        # Sort by frequency (most common first)
        sorted_issues = sorted(freq.items(), key=lambda x: x[1], reverse=True)
        top_issues = [issue for issue, _ in sorted_issues[:n]]

        # Map issues → actionable tips
        recs = []
        for issue in top_issues:
            tip = _ISSUE_TO_TIP.get(issue)
            if tip and tip not in recs:
                recs.append(tip)

        if not recs:
            recs.append(self.WARM_UP_TIPS.get(exercise, "Great effort — keep going!"))

        return recs[:n]

    def get_stats(self) -> SessionStats:
        return self._stats

    def reset(self):
        self._issue_history.clear()
        self._score_history.clear()
        self._stats = SessionStats()
        self._prev_stage = ""


# ──────────────────────────────────────────────────────────────────────────────
# Issue → Tip mapping
# ──────────────────────────────────────────────────────────────────────────────

_ISSUE_TO_TIP = {
    "Back is leaning too far forward":
        "Strengthen your core and glutes to support an upright torso during squats.",
    "Squat depth is too shallow":
        "Work on hip flexor and ankle mobility to achieve full squat depth.",
    "Knees are collapsing inward / over-flexed":
        "Use a resistance band around your knees to improve knee tracking.",
    "Hips are dropping too low":
        "Practice box squats to develop awareness of correct depth.",
    "Hips are sagging / back is bent":
        "Build core strength with planks to maintain a rigid plank line during push-ups.",
    "Not going low enough":
        "Try incline push-ups first to build strength through full range of motion.",
    "Elbows flaring too wide":
        "Keep elbows at 45° — think of a diamond shape between your hands.",
    "Shoulder is swinging — using momentum":
        "Reduce weight and focus on slow, controlled curls with a 2-second hold at the top.",
    "Leaning back to lift the weight":
        "Lower the weight; perform curls seated to eliminate torso swing.",
    "Not completing full curl range":
        "Fully extend the elbow at the bottom and squeeze the bicep at the top.",
    "Slouching — back is bent forward":
        "Strengthen upper back and core; consider an ergonomic chair with lumbar support.",
    "Head is tilted forward (tech neck)":
        "Raise monitor to eye level; add chin-tuck exercises to your routine.",
    "Shoulders are uneven":
        "Check desk height; add single-arm rows to correct muscle imbalance.",
    "Back is not straight":
        "Practice wall-stand posture: heels, glutes, back, and head all touching the wall.",
    "Head is tilted forward":
        "Do chin-tuck exercises: gently retract chin while keeping eyes level.",
    "Knees slightly bent — may indicate imbalance":
        "Strengthen quads and hamstrings with leg extensions and curls.",
    "Arching lower back excessively":
        "Brace your core before each press; avoid excessive weight.",
    "Elbows dropped below 90°":
        "Start from a rack or lower the starting position to maintain safe elbow angle.",
}
