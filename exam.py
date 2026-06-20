import json
import logging
from pathlib import Path

logger = logging.getLogger(__name__)

_BASE = Path(__file__).resolve().parent / "data"

# ── Tense-based exams (original) ──────────────────────────────
try:
    with open(_BASE / "exams.json", "r", encoding="utf-8") as f:
        _exams: dict = json.load(f)
except (FileNotFoundError, json.JSONDecodeError) as e:
    logger.error(f"Failed to load exams.json: {e}")
    _exams = {}

# ── Comprehensive full exams ───────────────────────────────────
try:
    with open(_BASE / "full_exams.json", "r", encoding="utf-8") as f:
        _full_exams: dict = json.load(f)
except (FileNotFoundError, json.JSONDecodeError) as e:
    logger.error(f"Failed to load full_exams.json: {e}")
    _full_exams = {}

# Ordered list of full exam keys
FULL_EXAM_KEYS: list[str] = [f"exam_{i}" for i in range(1, 11)]

# ── Labels ─────────────────────────────────────────────────────
TENSE_LABELS: dict[str, str] = {
    "present_simple":             "Present Simple (المضارع البسيط)",
    "present_continuous":         "Present Continuous (المضارع المستمر)",
    "present_perfect":            "Present Perfect (المضارع التام)",
    "present_perfect_continuous": "Present Perfect Continuous (المضارع التام المستمر)",
    "past_simple":                "Past Simple (الماضي البسيط)",
    "past_continuous":            "Past Continuous (الماضي المستمر)",
    "past_perfect":               "Past Perfect (الماضي التام)",
    "past_perfect_continuous":    "Past Perfect Continuous (الماضي التام المستمر)",
    "future_simple":              "Future Simple (المستقبل البسيط)",
    "future_continuous":          "Future Continuous (المستقبل المستمر)",
    "future_perfect":             "Future Perfect (المستقبل التام)",
    "future_perfect_continuous":  "Future Perfect Continuous (المستقبل التام المستمر)",
}

ROLE_LABELS: dict[str, str] = {
    "affirmative":   "✅ إثبات (Affirmative)",
    "negative":      "❌ نفي (Negative)",
    "interrogative": "❓ سؤال (Interrogative)",
}


# ── Tense exam API ─────────────────────────────────────────────
def get_exam(tense: str, role: str) -> list[dict]:
    """Returns questions for a per-tense exam (original feature)."""
    return list(_exams.get(tense, {}).get(role, []))


def get_tense_label(tense: str) -> str:
    return TENSE_LABELS.get(tense, tense)


def get_role_label(role: str) -> str:
    return ROLE_LABELS.get(role, role)


# ── Full exam API ──────────────────────────────────────────────
def get_full_exam(exam_id: str) -> dict:
    """
    Returns the full exam dict: { 'title': str, 'questions': list[dict] }.
    Returns an empty dict if not found.
    """
    return _full_exams.get(exam_id, {})


def get_full_exam_title(exam_id: str) -> str:
    """Returns the title of a full exam."""
    return _full_exams.get(exam_id, {}).get("title", exam_id)


# ── Shared scoring ─────────────────────────────────────────────
def score_answer(user_answer: str, correct_answer: str) -> bool:
    """
    Case-insensitive comparison with contraction normalisation.
    Used for the traditional per-tense exams only.
    """
    def normalise(s: str) -> str:
        return (
            s.lower()
            .strip()
            .replace("don't", "do not")
            .replace("doesn't", "does not")
            .replace("didn't", "did not")
            .replace("won't", "will not")
            .replace("isn't", "is not")
            .replace("aren't", "are not")
            .replace("wasn't", "was not")
            .replace("weren't", "were not")
            .replace("hasn't", "has not")
            .replace("haven't", "have not")
            .replace("hadn't", "had not")
            .replace("couldn't", "could not")
            .replace("wouldn't", "would not")
            .replace("shouldn't", "should not")
        )
    return normalise(user_answer) == normalise(correct_answer)
