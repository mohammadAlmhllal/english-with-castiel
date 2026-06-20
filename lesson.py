import json
import os

_DATA_PATH = os.path.join(os.path.dirname(__file__), "data", "tenses.json")
_GRAMMAR_PATH = os.path.join(os.path.dirname(__file__), "data", "grammar.json")

with open(_DATA_PATH, "r", encoding="utf-8") as f:
    _tenses: dict = json.load(f)

_grammar: dict = {}
if os.path.exists(_GRAMMAR_PATH):
    with open(_GRAMMAR_PATH, "r", encoding="utf-8") as f:
        _grammar = json.load(f)

def get_lesson(key: str) -> str:
    """
    Returns a fully formatted lesson string for the given tense key.
    Handles both the legacy string formula and the new object formula
    with affirmative / negative / interrogative fields.
    Falls back to a friendly message if the key is not found.
    """
    lesson = _tenses.get(key)

    if not lesson:
        return (
            f"⚠️ لم يتم العثور على درس '{key}' بعد.\n"
            "سيتم إضافته قريباً إن شاء الله! 🔜"
        )

    # ── Title ────────────────────────────────────────────────
    title = lesson.get("title", key)

    # ── Description / Arabic explanation ─────────────────────
    # Supports both old key ("arabic_explanation") and new key ("description")
    description = lesson.get("description") or lesson.get("arabic_explanation", "")

    # ── Formula ───────────────────────────────────────────────
    formula = lesson.get("formula", "")
    if isinstance(formula, dict):
        aff  = formula.get("affirmative", "")
        neg  = formula.get("negative", "")
        intr = formula.get("interrogative", "")
        formula_text = (
            f"  ✅ إثبات:\n  `{aff}`\n"
            f"  ❌ نفي:\n  `{neg}`\n"
            f"  ❓ سؤال:\n  `{intr}`"
        )
    else:
        formula_text = f"`{formula}`"

    # ── Notes ─────────────────────────────────────────────────
    notes = lesson.get("notes", "")
    notes_section = f"\n\n📝 *ملاحظة:*\n{notes}" if notes else ""

    # ── Keywords ──────────────────────────────────────────────
    keywords = lesson.get("keywords", [])
    keywords_section = (
        "\n\n🔑 *كلمات دالة:*\n" + "  •  ".join(f"`{k}`" for k in keywords)
        if keywords else ""
    )

    # ── Examples ─────────────────────────────────────────────
    examples = lesson.get("examples", [])
    examples_text = "\n".join(f"  • {ex}" for ex in examples)

    return (
        f"📚 *{title}*\n"
        f"━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
        f"🇸🇾 *الشرح:*\n{description}\n\n"
        f"📌 *الصيغة:*\n{formula_text}"
        f"{notes_section}"
        f"{keywords_section}\n\n"
        f"✅ *أمثلة:*\n{examples_text}"
    )

def get_grammar_lesson(key: str) -> list[str]:
    """
    Returns a fully formatted grammar lesson as a list of strings for the given key.
    This helps in splitting long messages (like large tables) over multiple Telegram messages.
    """
    lesson = _grammar.get(key)

    if not lesson:
        return [(
            f"⚠️ لم يتم العثور على درس '{key}' بعد.\n"
            "سيتم إضافته قريباً إن شاء الله! 🔜"
        )]

    title = lesson.get("title", key)
    description = lesson.get("description", "")
    
    formula = lesson.get("formula", "")
    formula_text = f"`{formula}`" if formula else ""
    
    notes = lesson.get("notes", "")
    notes_section = f"\n\n📝 *ملاحظة:*\n{notes}" if notes else ""
    
    examples = lesson.get("examples", [])
    
    # Split examples into chunks of 50 to prevent huge messages
    example_chunks = []
    chunk_size = 50
    for i in range(0, len(examples), chunk_size):
        example_chunks.append(examples[i:i + chunk_size])

    base_msg = (
        f"📚 *{title}*\n"
        f"━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
        f"🇸🇾 *الشرح:*\n{description}\n\n"
        f"📌 *القاعدة/الصيغة:*\n{formula_text}"
        f"{notes_section}"
    )
    
    messages = [base_msg]

    if example_chunks:
        for i, chunk in enumerate(example_chunks):
            chunk_text = "\n".join(f"  • {ex}" for ex in chunk)
            section_title = "\n\n✅ *أمثلة / توضيح (تتمة):*\n" if i > 0 else "\n\n✅ *أمثلة / توضيح:*\n"
            messages.append(f"{section_title}{chunk_text}")

    tables = lesson.get("table", [])
    if isinstance(tables, str):
        if tables:
            messages.append(f"📊 *الجدول:*\n```text\n{tables}\n```")
    else:
        for i, t in enumerate(tables):
            table_title = "📊 *الجدول (تتمة):*" if i > 0 else "📊 *الجدول:*"
            messages.append(f"{table_title}\n```text\n{t}\n```")

    return messages

# Backward-compatible alias
def get_present_simple() -> str:
    return get_lesson("present_simple")