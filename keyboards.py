from telegram import ReplyKeyboardMarkup, InlineKeyboardMarkup, InlineKeyboardButton

# ── Shared constants ───────────────────────────────────────────
BACK_BUTTON      = "⬅️ رجوع"
STOP_EXAM_BUTTON = "🛑 إيقاف الاختبار"

# ── Active-exam keyboard (shown while answering questions) ─────
exam_stop_keyboard = ReplyKeyboardMarkup(
    [[STOP_EXAM_BUTTON]],
    resize_keyboard=True,
)

# ── Onboarding screen ──────────────────────────────────────────
start_keyboard = ReplyKeyboardMarkup(
    [["🚀 بدء البوت - Start Bot"]],
    resize_keyboard=True,
    one_time_keyboard=True,
)

# ── Main navigation ───────────────────────────────────────────
main_keyboard = ReplyKeyboardMarkup(
    [
        ["📚 الدروس"],
        ["🤖 AI Teacher"],
        ["📝 الاختبارات"],
        ["👨‍🏫 للتدريس الخصوصي"],
    ],
    resize_keyboard=True,
)

# ── Lessons sub-menu ──────────────────────────────────────────
lessons_keyboard = ReplyKeyboardMarkup(
    [
        ["📚 الأزمنة"],
        ["📚 القواعد"],
        [BACK_BUTTON],
    ],
    resize_keyboard=True,
)

# ── Tenses (lesson) ───────────────────────────────────────────
tenses_keyboard = ReplyKeyboardMarkup(
    [
        ["Present Simple", "Present Continuous"],
        ["Present Perfect", "Present Perfect Continuous"],
        ["Past Simple", "Past Continuous"],
        ["Past Perfect", "Past Perfect Continuous"],
        ["Future Simple", "Future Continuous"],
        ["Future Perfect", "Future Perfect Continuous"],
        [BACK_BUTTON],
    ],
    resize_keyboard=True,
)

# ── Grammar sub-menu ──────────────────────────────────────────
grammar_keyboard = ReplyKeyboardMarkup(
    [
        ["Passive vs Active", "If Clauses"],
        ["While vs When", "Articles (A, An, The)"],
        ["Irregular Verbs"],
        [BACK_BUTTON],
    ],
    resize_keyboard=True,
)

# ── Exams type menu ───────────────────────────────────────────
exams_menu_keyboard = ReplyKeyboardMarkup(
    [
        ["🏆 الاختبارات الشاملة"],
        ["📋 الاختبارات التقليدية"],
        [BACK_BUTTON],
    ],
    resize_keyboard=True,
)

# ── Full exam picker (Exam 1-10) ──────────────────────────────
full_exams_keyboard = ReplyKeyboardMarkup(
    [
        ["📄 الاختبار 1", "📄 الاختبار 2"],
        ["📄 الاختبار 3", "📄 الاختبار 4"],
        ["📄 الاختبار 5", "📄 الاختبار 6"],
        ["📄 الاختبار 7", "📄 الاختبار 8"],
        ["📄 الاختبار 9", "📄 الاختبار 10"],
        [BACK_BUTTON],
    ],
    resize_keyboard=True,
)

# Maps button label → exam_id
FULL_EXAM_MAP: dict[str, str] = {
    f"📄 الاختبار {i}": f"exam_{i}" for i in range(1, 11)
}

# ── Traditional exam: tense picker ───────────────────────────
exam_tenses_keyboard = ReplyKeyboardMarkup(
    [
        ["🟢 Present Simple", "🟢 Present Continuous"],
        ["🟢 Present Perfect", "🟢 Present Perfect Continuous"],
        ["🟡 Past Simple", "🟡 Past Continuous"],
        ["🟡 Past Perfect", "🟡 Past Perfect Continuous"],
        ["🔵 Future Simple", "🔵 Future Continuous"],
        ["🔵 Future Perfect", "🔵 Future Perfect Continuous"],
        [BACK_BUTTON],
    ],
    resize_keyboard=True,
)

EXAM_TENSE_MAP: dict[str, str] = {
    "🟢 Present Simple":             "present_simple",
    "🟢 Present Continuous":         "present_continuous",
    "🟢 Present Perfect":            "present_perfect",
    "🟢 Present Perfect Continuous": "present_perfect_continuous",
    "🟡 Past Simple":                "past_simple",
    "🟡 Past Continuous":            "past_continuous",
    "🟡 Past Perfect":               "past_perfect",
    "🟡 Past Perfect Continuous":    "past_perfect_continuous",
    "🔵 Future Simple":              "future_simple",
    "🔵 Future Continuous":          "future_continuous",
    "🔵 Future Perfect":             "future_perfect",
    "🔵 Future Perfect Continuous":  "future_perfect_continuous",
}

# ── Traditional exam: role picker ────────────────────────────
exam_role_keyboard = ReplyKeyboardMarkup(
    [
        ["✅ إثبات", "❌ نفي", "❓ سؤال"],
        [BACK_BUTTON],
    ],
    resize_keyboard=True,
)

EXAM_ROLE_MAP: dict[str, str] = {
    "✅ إثبات": "affirmative",
    "❌ نفي":   "negative",
    "❓ سؤال":  "interrogative",
}

# ── Inline: Show Solutions (traditional exam) ────────────────
def solutions_inline_keyboard(tense: str, role: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([[
        InlineKeyboardButton("📋 عرض الحلول", callback_data=f"solutions:{tense}:{role}")
    ]])

# ── Inline: Show Solutions (full exam) ───────────────────────
def full_solutions_inline_keyboard(exam_id: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([[
        InlineKeyboardButton("📋 عرض الحلول", callback_data=f"full_solutions:{exam_id}")
    ]])