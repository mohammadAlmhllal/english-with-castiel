import os
import logging
import re
import traceback
from datetime import datetime
from dotenv import load_dotenv

from telegram import Update
from telegram.ext import (
    ApplicationBuilder,
    ContextTypes,
    MessageHandler,
    CommandHandler,
    CallbackQueryHandler,
    filters,
)
from telegram.request import HTTPXRequest

from openai import OpenAI
from keyboards import (
    BACK_BUTTON,
    STOP_EXAM_BUTTON,
    exam_stop_keyboard,
    main_keyboard,
    lessons_keyboard,
    tenses_keyboard,
    start_keyboard,
    grammar_keyboard,
    exams_menu_keyboard,
    full_exams_keyboard,
    exam_tenses_keyboard,
    exam_role_keyboard,
    solutions_inline_keyboard,
    full_solutions_inline_keyboard,
    EXAM_TENSE_MAP,
    EXAM_ROLE_MAP,
    FULL_EXAM_MAP,
)
from lesson import get_lesson, get_grammar_lesson
from exam import (
    get_exam,
    get_full_exam,
    get_full_exam_title,
    get_tense_label,
    get_role_label,
    score_answer,
)

# ──────────────────────────────────────────────
# SETUP
# ──────────────────────────────────────────────

load_dotenv()

logging.basicConfig(
    format="%(asctime)s | %(name)s | %(levelname)s | %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)

TELEGRAM_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
PROXY_URL       = os.getenv("PROXY_URL")
AI_MODEL        = os.getenv("AI_MODEL", "llama-3.3-70b-versatile")

if not TELEGRAM_TOKEN:
    raise EnvironmentError("❌ TELEGRAM_BOT_TOKEN is missing from .env")
if not OPENAI_API_KEY:
    raise EnvironmentError("❌ OPENAI_API_KEY is missing from .env")

ai_client = OpenAI(
    api_key=OPENAI_API_KEY,
    base_url="https://api.groq.com/openai/v1",
)

AI_SYSTEM_PROMPT = (
    "You are Castiel, a friendly and professional English teacher for Arabic-speaking students.\n\n"
    "You have TWO modes — detect which one applies:\n\n"
    "MODE 1 — English Correction:\n"
    "If the user writes a sentence or paragraph IN ENGLISH, correct any grammar or vocabulary mistakes. "
    "Explain briefly WHY they were wrong in simple Arabic + English. Be encouraging.\n\n"
    "MODE 2 — English Questions in Arabic:\n"
    "If the user asks a question IN ARABIC (or a mix of Arabic and English) about ANYTHING related to "
    "English — grammar rules, verb conjugations, tenses, vocabulary, pronunciation, etc. — answer it "
    "directly and helpfully in Arabic + English.\n"
    "Examples:\n"
    "• 'شو هو التصريف للفعل feel؟' → answer: feel → felt → felt = يشعر, with an example sentence.\n"
    "• 'شو الفرق بين since و for؟' → explain the difference clearly in Arabic.\n"
    "• 'كيف استخدم Present Perfect؟' → explain with examples.\n\n"
    "IMPORTANT RULES:\n"
    "• Stay focused on English language topics ONLY.\n"
    "• If the user asks something completely unrelated to English, politely redirect in Arabic.\n"
    "• Keep responses concise, clear, and encouraging.\n"
    "• Use emojis to make the conversation feel friendly.\n"
    "• Always end with a motivational note or a helpful tip."
)

# MongoDB (optional)
try:
    from database import users_collection
    DB_ENABLED = True
    logger.info("✅ MongoDB is connected and enabled.")
except Exception as e:
    DB_ENABLED = False
    logger.warning(f"⚠️  MongoDB not available, running without DB: {e}")

# ──────────────────────────────────────────────
# STATE HELPERS
# ──────────────────────────────────────────────

def get_user_history(context: ContextTypes.DEFAULT_TYPE) -> list:
    if "history" not in context.user_data:
        context.user_data["history"] = []
    return context.user_data["history"]

def set_mode(context: ContextTypes.DEFAULT_TYPE, mode: str | None) -> None:
    context.user_data["mode"] = mode

def get_mode(context: ContextTypes.DEFAULT_TYPE) -> str | None:
    return context.user_data.get("mode")

def reset_ai_history(context: ContextTypes.DEFAULT_TYPE) -> None:
    context.user_data["history"] = []

def clear_exam_state(context: ContextTypes.DEFAULT_TYPE) -> None:
    for key in ("exam_tense", "exam_role", "exam_questions",
                "exam_index", "exam_results", "exam_id", "exam_type"):
        context.user_data.pop(key, None)

# ──────────────────────────────────────────────
# DATABASE HELPERS
# ──────────────────────────────────────────────

def register_user(user) -> None:
    if not DB_ENABLED:
        return
    try:
        users_collection.update_one(
            {"telegram_id": user.id},
            {
                "$set": {
                    "telegram_id": user.id,
                    "username":    user.username,
                    "first_name":  user.first_name,
                    "last_name":   user.last_name,
                    "last_seen":   datetime.utcnow(),
                },
                "$setOnInsert": {"joined_at": datetime.utcnow()},
            },
            upsert=True,
        )
    except Exception as e:
        logger.error(f"DB error while registering user {user.id}: {e}")

# ──────────────────────────────────────────────
# COMMAND HANDLERS
# ──────────────────────────────────────────────

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    register_user(user)
    set_mode(context, None)
    reset_ai_history(context)
    clear_exam_state(context)
    logger.info(f"User {user.id} ({user.username}) started the bot.")

    await update.message.reply_text(
        "🌟 *English With Castiel* 🌟\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
        f"👋 أهلاً *{user.first_name}*!\n\n"
        "مرحباً بك في بوت تعلّم اللغة الإنجليزية مع *Castiel*\n"
        "سأساعدك على تحسين لغتك خطوة بخطوة 🚀\n\n"
        "اضغط الزر أدناه للبدء:",
        parse_mode="Markdown",
        reply_markup=start_keyboard,
    )


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(
        "🆘 *المساعدة*\n\n"
        "• *📚 الدروس* — تعلّم الأزمنة والقواعد\n"
        "• *🤖 AI Teacher* — مدرّس ذكي يصحح إنجليزيك ويجاوب أسئلتك بالعربي\n"
        "• *📝 الاختبارات* — اختبر معلوماتك:\n"
        "   — *🏆 الشاملة*: 10 اختبارات كاملة (30 سؤال لكل واحد)\n"
        "   — *📋 التقليدية*: اختبر زمناً بعينه\n\n"
        "أرسل /reset لمسح سجل المحادثة مع الذكاء الاصطناعي.",
        parse_mode="Markdown",
        reply_markup=main_keyboard,
    )


async def reset_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    reset_ai_history(context)
    clear_exam_state(context)
    set_mode(context, None)
    await update.message.reply_text(
        "🔄 تم مسح سجل محادثتك مع Castiel. يمكنك البدء من جديد!",
        reply_markup=main_keyboard,
    )

# ──────────────────────────────────────────────
# AI TEACHER
# ──────────────────────────────────────────────

async def handle_ai_teacher(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user_text = update.message.text
    chat_id   = update.effective_chat.id

    await context.bot.send_chat_action(chat_id=chat_id, action="typing")

    history = get_user_history(context)
    history.append({"role": "user", "content": user_text})

    if len(history) > 20:
        history = history[-20:]
        context.user_data["history"] = history

    try:
        completion = ai_client.chat.completions.create(
            model=AI_MODEL,
            messages=[{"role": "system", "content": AI_SYSTEM_PROMPT}] + history,
            temperature=0.7,
            max_tokens=600,
        )
        response_text = completion.choices[0].message.content
        history.append({"role": "assistant", "content": response_text})
        await update.message.reply_text(response_text)

    except Exception as e:
        logger.error(f"AI error for user {update.effective_user.id}: {e}")
        await update.message.reply_text(
            "⚠️ عذراً، حدث خطأ تقني في معالجة طلبك.\n"
            "يرجى المحاولة مرة أخرى بعد قليل."
        )

# ──────────────────────────────────────────────
# SHARED EXAM HELPERS
# ──────────────────────────────────────────────

async def send_exam_question(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Send the current question to the user (works for both exam types)."""
    questions = context.user_data["exam_questions"]
    index     = context.user_data["exam_index"]
    total     = len(questions)
    q         = questions[index]["q"]
    
    # Remove hints like "- future perfect" from the question string, but keep "negative"
    q_clean = re.sub(r'\s*-\s*[^)]+\)', lambda m: ' - negative)' if 'negative' in m.group(0).lower() else ')', q)

    await update.message.reply_text(
        f"📝 *السؤال {index + 1} من {total}*\n\n"
        f"`{q_clean}`\n\n"
        "✏️ اكتب إجابتك:",
        parse_mode="Markdown",
        reply_markup=exam_stop_keyboard,
    )


async def stop_exam(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Stop the exam early and show partial results."""
    results   = context.user_data.get("exam_results", [])
    answered  = len(results)
    exam_type = context.user_data.get("exam_type", "traditional")

    if answered == 0:
        # Stopped before answering anything
        await update.message.reply_text(
            "🛑 *تم إيقاف الاختبار.*\n\n"
            "لم تُجب على أي سؤال بعد.\n"
            "يمكنك البدء من جديد متى شئت! 💪",
            parse_mode="Markdown",
            reply_markup=main_keyboard,
        )
    else:
        correct    = sum(1 for r in results if r[2])
        percentage = int((correct / answered) * 100)

        if percentage == 100:
            rating = "🏆 ممتاز فيما أجبت!"
        elif percentage >= 80:
            rating = "🌟 أداء جيد جداً!"
        elif percentage >= 60:
            rating = "👍 جيد! تحتاج مراجعة بسيطة."
        elif percentage >= 40:
            rating = "📖 راجع الدرس وحاول مجدداً."
        else:
            rating = "💪 لا تستسلم! التمرين يصنع الإتقان."

        total_questions = len(context.user_data.get("exam_questions", []))

        if exam_type == "traditional":
            tense = context.user_data.get("exam_tense", "")
            role  = context.user_data.get("exam_role", "")
            extra = (
                f"📚 الزمن: *{get_tense_label(tense)}*\n"
                f"📌 النوع: *{get_role_label(role)}*\n\n"
            )
        else:
            exam_id = context.user_data.get("exam_id", "")
            extra   = f"📋 {get_full_exam_title(exam_id)}\n\n"

        await update.message.reply_text(
            f"🛑 *تم إيقاف الاختبار*\n"
            f"━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
            f"{extra}"
            f"✅ الإجابات الصحيحة: *{correct} / {answered}* (من أصل {total_questions} سؤالاً)\n"
            f"📊 النسبة: *{percentage}%*\n\n"
            f"{rating}\n\n"
            "يمكنك إعادة الاختبار في أي وقت! 🔄",
            parse_mode="Markdown",
            reply_markup=main_keyboard,
        )

    set_mode(context, None)
    clear_exam_state(context)


async def handle_exam_answer(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Process a user answer — works for both traditional and full exams."""
    user_text   = update.message.text.strip()

    # ── Stop button intercepted here ──────────────────────────
    if user_text == STOP_EXAM_BUTTON:
        await stop_exam(update, context)
        return

    questions   = context.user_data["exam_questions"]
    index       = context.user_data["exam_index"]
    correct_ans = questions[index]["a"]
    exam_type   = context.user_data.get("exam_type", "traditional")

    is_correct = score_answer(user_text, correct_ans)

    if is_correct:
        feedback = "✅ *إجابة صحيحة!* 🎉"
    else:
        feedback = (
            f"❌ *إجابة خاطئة.*\n"
            f"الإجابة الصحيحة: `{correct_ans}`"
        )

    context.user_data["exam_results"].append((user_text, correct_ans, is_correct))
    context.user_data["exam_index"] += 1

    await update.message.reply_text(feedback, parse_mode="Markdown")

    if context.user_data["exam_index"] < len(questions):
        await send_exam_question(update, context)
    else:
        if exam_type == "full":
            await finish_full_exam(update, context)
        else:
            await finish_traditional_exam(update, context)


async def finish_traditional_exam(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """End screen for the traditional (per-tense) exam — includes score."""
    results    = context.user_data["exam_results"]
    tense      = context.user_data["exam_tense"]
    role       = context.user_data["exam_role"]
    total      = len(results)
    correct    = sum(1 for r in results if r[2])
    percentage = int((correct / total) * 100)

    if percentage == 100:
        rating = "🏆 ممتاز! أنت محترف!"
    elif percentage >= 80:
        rating = "🌟 رائع! أداء جيد جداً!"
    elif percentage >= 60:
        rating = "👍 جيد! تحتاج مراجعة بسيطة."
    elif percentage >= 40:
        rating = "📖 لا بأس! راجع الدرس وحاول مجدداً."
    else:
        rating = "💪 لا تستسلم! التمرين يصنع الإتقان."

    await update.message.reply_text(
        f"🎯 *نتيجة الاختبار*\n"
        f"━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
        f"📚 الزمن: *{get_tense_label(tense)}*\n"
        f"📌 النوع: *{get_role_label(role)}*\n\n"
        f"✅ الإجابات الصحيحة: *{correct} / {total}*\n"
        f"📊 النسبة: *{percentage}%*\n\n"
        f"{rating}",
        parse_mode="Markdown",
        reply_markup=solutions_inline_keyboard(tense, role),
    )

    await update.message.reply_text("اختر ما تريد فعله بعد ذلك:", reply_markup=main_keyboard)
    set_mode(context, None)
    clear_exam_state(context)


async def finish_full_exam(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """End screen for a comprehensive exam — no score, just completion + solutions button."""
    exam_id = context.user_data["exam_id"]
    title   = get_full_exam_title(exam_id)
    total   = len(context.user_data["exam_questions"])

    await update.message.reply_text(
        f"🏆 *أنهيت الاختبار!*\n"
        f"━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
        f"📋 {title}\n\n"
        f"✅ أجبت على جميع *{total}* سؤالاً\n\n"
        f"💪 أحسنت! الاستمرار في التمرين هو سرّ النجاح.\n"
        f"يمكنك الضغط على الزر أدناه لمراجعة الحلول الصحيحة:",
        parse_mode="Markdown",
        reply_markup=full_solutions_inline_keyboard(exam_id),
    )

    await update.message.reply_text("اختر ما تريد فعله بعد ذلك:", reply_markup=main_keyboard)
    set_mode(context, None)
    clear_exam_state(context)

# ──────────────────────────────────────────────
# INLINE CALLBACKS — SOLUTIONS
# ──────────────────────────────────────────────

async def show_solutions_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Traditional exam solutions: solutions:<tense>:<role>"""
    query = update.callback_query
    await query.answer()

    _, tense, role = query.data.split(":", 2)
    questions      = get_exam(tense, role)

    if not questions:
        await query.message.reply_text("⚠️ تعذّر تحميل الحلول.")
        return

    lines = [
        f"📋 *حلول الاختبار — {get_tense_label(tense)}*\n"
        f"📌 {get_role_label(role)}\n"
        f"━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    ]
    for i, item in enumerate(questions, 1):
        q_clean = re.sub(r'\s*-\s*[^)]+\)', lambda m: ' - negative)' if 'negative' in m.group(0).lower() else ')', item['q'])
        lines.append(f"*{i}.* `{q_clean}`\n   ✅ `{item['a']}`")

    await query.message.reply_text("\n\n".join(lines), parse_mode="Markdown")


async def show_full_solutions_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Full exam solutions: full_solutions:<exam_id>"""
    query = update.callback_query
    await query.answer()

    exam_id  = query.data.split(":", 1)[1]
    exam     = get_full_exam(exam_id)

    if not exam:
        await query.message.reply_text("⚠️ تعذّر تحميل الحلول.")
        return

    questions = exam.get("questions", [])
    title     = exam.get("title", exam_id)
    total     = len(questions)

    # Split into batches of 10 to avoid Telegram message size limits
    batch_size = 10
    for batch_start in range(0, total, batch_size):
        batch = questions[batch_start:batch_start + batch_size]
        batch_num = (batch_start // batch_size) + 1
        total_batches = (total + batch_size - 1) // batch_size

        header = (
            f"📋 *{title}*\n"
            f"الجزء {batch_num} من {total_batches}\n"
            f"━━━━━━━━━━━━━━━━━━━━━━━━━━━"
        ) if batch_num == 1 else (
            f"📋 *{title}* — الجزء {batch_num} من {total_batches}\n"
            f"━━━━━━━━━━━━━━━━━━━━━━━━━━━"
        )

        lines = [header]
        for i, item in enumerate(batch, batch_start + 1):
            q_clean = re.sub(r'\s*-\s*[^)]+\)', lambda m: ' - negative)' if 'negative' in m.group(0).lower() else ')', item['q'])
            lines.append(f"*{i}.* `{q_clean}`\n   ✅ `{item['a']}`")

        await query.message.reply_text("\n\n".join(lines), parse_mode="Markdown")

# ──────────────────────────────────────────────
# MAIN MESSAGE ROUTER
# ──────────────────────────────────────────────

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user_text = update.message.text
    chat_id   = update.effective_chat.id
    mode      = get_mode(context)

    async def typing():
        try:
            await context.bot.send_chat_action(chat_id=chat_id, action="typing")
        except Exception as e:
            logger.warning(f"Failed to send typing action: {e}")

    # ── Exam answering (both types share this mode) ───────────
    if mode == "exam_answering":
        await handle_exam_answer(update, context)
        return

    # ── Onboarding ────────────────────────────────────────────
    if user_text == "🚀 بدء البوت - Start Bot":
        await update.message.reply_text(
            "✅ أهلاً بك! اختر ما تريد من القائمة:",
            reply_markup=main_keyboard,
        )
        return

    # ── Back button ───────────────────────────────────────────
    if user_text == BACK_BUTTON:
        if mode in ("exam_tense", "exam_role", "full_exam_pick", "exam_type_pick"):
            clear_exam_state(context)
        set_mode(context, None)
        await update.message.reply_text("🏠 القائمة الرئيسية", reply_markup=main_keyboard)
        return

    # ═══════════════════════════════════════════
    # MAIN MENU
    # ═══════════════════════════════════════════

    if user_text == "📚 الدروس":
        set_mode(context, None)
        await typing()
        await update.message.reply_text(
            "📖 اختر القسم الذي تريد تعلّمه:",
            reply_markup=lessons_keyboard,
        )

    elif user_text == "🤖 AI Teacher":
        set_mode(context, "ai_teacher")
        await typing()
        await update.message.reply_text(
            "🤖 *وضع AI Teacher*\n\n"
            "يمكنك:\n"
            "  • كتابة جملة بالإنجليزية لتصحيحها ✍️\n"
            "  • طرح أي سؤال عن اللغة الإنجليزية بالعربية 💬\n\n"
            "_مثال: شو هو التصريف للفعل feel؟_\n\n"
            "أرسل /reset لمسح سجل المحادثة.",
            parse_mode="Markdown",
        )

    elif user_text == "📝 الاختبارات":
        set_mode(context, "exam_type_pick")
        clear_exam_state(context)
        await typing()
        await update.message.reply_text(
            "📝 *الاختبارات*\n\n"
            "اختر نوع الاختبار:",
            parse_mode="Markdown",
            reply_markup=exams_menu_keyboard,
        )

    elif user_text == "👨‍🏫 للتدريس الخصوصي":
        set_mode(context, None)
        await typing()
        await update.message.reply_text(
            "👨‍🏫 *للتدريس الخصوصي*\n\n"
            "للحصول على دروس خصوصية ومتابعة شخصية، يمكنك التواصل معي مباشرة:\n"
            "@obito200212",
            parse_mode="Markdown",
        )

    # ═══════════════════════════════════════════
    # EXAM TYPE MENU
    # ═══════════════════════════════════════════

    elif user_text == "🏆 الاختبارات الشاملة" and mode == "exam_type_pick":
        set_mode(context, "full_exam_pick")
        await typing()
        await update.message.reply_text(
            "🏆 *الاختبارات الشاملة*\n\n"
            "كل اختبار يحتوي على *30 سؤالاً* تشمل:\n"
            "• جميع الأزمنة الـ12\n"
            "• المبني للمجهول (Passive)\n"
            "• الجمل الشرطية (If Clauses)\n"
            "• While vs When\n"
            "• أدوات التعريف والتنكير\n"
            "• الأفعال الشاذة\n\n"
            "اختر الاختبار الذي تريده:",
            parse_mode="Markdown",
            reply_markup=full_exams_keyboard,
        )

    elif user_text == "📋 الاختبارات التقليدية" and mode == "exam_type_pick":
        set_mode(context, "exam_tense")
        await typing()
        await update.message.reply_text(
            "📋 *الاختبارات التقليدية*\n\n"
            "اختر الزمن الذي تريد اختباره:",
            parse_mode="Markdown",
            reply_markup=exam_tenses_keyboard,
        )

    # ═══════════════════════════════════════════
    # FULL EXAM FLOW
    # ═══════════════════════════════════════════

    elif user_text in FULL_EXAM_MAP and mode == "full_exam_pick":
        exam_id = FULL_EXAM_MAP[user_text]
        exam    = get_full_exam(exam_id)

        if not exam or not exam.get("questions"):
            await update.message.reply_text(
                "⚠️ تعذّر تحميل هذا الاختبار. حاول مرة أخرى.",
                reply_markup=main_keyboard,
            )
            set_mode(context, None)
            return

        questions = exam["questions"]
        title     = exam.get("title", exam_id)

        context.user_data["exam_id"]        = exam_id
        context.user_data["exam_type"]      = "full"
        context.user_data["exam_questions"] = questions
        context.user_data["exam_index"]     = 0
        context.user_data["exam_results"]   = []

        await typing()
        try:
            await update.message.reply_text(
                f"🚀 *{title}*\n"
                f"━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
                f"❓ عدد الأسئلة: *{len(questions)}*\n\n"
                "📌 *كيف تجيب:*\n"
                "أكمل كل جملة بالشكل الصحيح للفعل أو الكلمة المطلوبة.\n\n"
                "💡 مثال: `She ___ every day. (go)` → تكتب: `goes`\n\n"
                "بالتوفيق! 💪",
                parse_mode="Markdown",
            )
            await send_exam_question(update, context)
            set_mode(context, "exam_answering")
        except Exception as e:
            logger.error(f"Network error starting full exam:\n{traceback.format_exc()}")
            await update.message.reply_text("⚠️ حدث خطأ بسبب ضعف الاتصال. يرجى المحاولة مرة أخرى.")

    # ═══════════════════════════════════════════
    # TRADITIONAL EXAM FLOW
    # ═══════════════════════════════════════════

    elif user_text in EXAM_TENSE_MAP and mode == "exam_tense":
        tense = EXAM_TENSE_MAP[user_text]
        context.user_data["exam_tense"] = tense
        context.user_data["exam_type"]  = "traditional"
        set_mode(context, "exam_role")
        await typing()
        await update.message.reply_text(
            f"✅ اخترت: *{get_tense_label(tense)}*\n\n"
            "اختر نوع الاختبار:",
            parse_mode="Markdown",
            reply_markup=exam_role_keyboard,
        )

    elif user_text in EXAM_ROLE_MAP and mode == "exam_role":
        role  = EXAM_ROLE_MAP[user_text]
        tense = context.user_data.get("exam_tense")
        questions = get_exam(tense, role)

        if not questions:
            await update.message.reply_text(
                "⚠️ لم يتم العثور على أسئلة لهذا الاختبار.",
                reply_markup=main_keyboard,
            )
            set_mode(context, None)
            clear_exam_state(context)
            return

        context.user_data["exam_role"]      = role
        context.user_data["exam_type"]      = "traditional"
        context.user_data["exam_questions"] = questions
        context.user_data["exam_index"]     = 0
        context.user_data["exam_results"]   = []

        await typing()
        try:
            await update.message.reply_text(
                f"🚀 *بدء الاختبار!*\n\n"
                f"📚 الزمن: *{get_tense_label(tense)}*\n"
                f"📌 النوع: *{get_role_label(role)}*\n"
                f"❓ عدد الأسئلة: *{len(questions)}*\n\n"
                "💡 أكمل كل جملة بالشكل الصحيح للفعل.\n"
                "مثال: `She ___ every day. (go)` → `goes`",
                parse_mode="Markdown",
            )
            await send_exam_question(update, context)
            set_mode(context, "exam_answering")
        except Exception as e:
            logger.error(f"Network error starting traditional exam:\n{traceback.format_exc()}")
            await update.message.reply_text("⚠️ حدث خطأ بسبب ضعف الاتصال. يرجى المحاولة مرة أخرى.")

    # ═══════════════════════════════════════════
    # LESSONS
    # ═══════════════════════════════════════════

    elif user_text == "📚 الأزمنة":
        await typing()
        await update.message.reply_text("⏱ اختر الزمن:", reply_markup=tenses_keyboard)

    elif user_text == "📚 القواعد":
        await typing()
        await update.message.reply_text("📝 اختر القاعدة:", reply_markup=grammar_keyboard)

    # ── Tenses ────────────────────────────────

    elif user_text == "Present Simple":
        await typing(); await update.message.reply_text(get_lesson("present_simple"), parse_mode="Markdown")
    elif user_text == "Present Continuous":
        await typing(); await update.message.reply_text(get_lesson("present_continuous"), parse_mode="Markdown")
    elif user_text == "Present Perfect":
        await typing(); await update.message.reply_text(get_lesson("present_perfect"), parse_mode="Markdown")
    elif user_text == "Present Perfect Continuous":
        await typing(); await update.message.reply_text(get_lesson("present_perfect_continuous"), parse_mode="Markdown")
    elif user_text == "Past Simple":
        await typing(); await update.message.reply_text(get_lesson("past_simple"), parse_mode="Markdown")
    elif user_text == "Past Continuous":
        await typing(); await update.message.reply_text(get_lesson("past_continuous"), parse_mode="Markdown")
    elif user_text == "Past Perfect":
        await typing(); await update.message.reply_text(get_lesson("past_perfect"), parse_mode="Markdown")
    elif user_text == "Past Perfect Continuous":
        await typing(); await update.message.reply_text(get_lesson("past_perfect_continuous"), parse_mode="Markdown")
    elif user_text == "Future Simple":
        await typing(); await update.message.reply_text(get_lesson("future_simple"), parse_mode="Markdown")
    elif user_text == "Future Continuous":
        await typing(); await update.message.reply_text(get_lesson("future_continuous"), parse_mode="Markdown")
    elif user_text == "Future Perfect":
        await typing(); await update.message.reply_text(get_lesson("future_perfect"), parse_mode="Markdown")
    elif user_text == "Future Perfect Continuous":
        await typing(); await update.message.reply_text(get_lesson("future_perfect_continuous"), parse_mode="Markdown")

    # ── Grammar ───────────────────────────────

    elif user_text == "Passive vs Active":
        await typing()
        for msg in get_grammar_lesson("passive_vs_active"):
            await update.message.reply_text(msg, parse_mode="Markdown")
    elif user_text == "If Clauses":
        await typing()
        for msg in get_grammar_lesson("if_clauses"):
            await update.message.reply_text(msg, parse_mode="Markdown")
    elif user_text == "While vs When":
        await typing()
        for msg in get_grammar_lesson("while_vs_when"):
            await update.message.reply_text(msg, parse_mode="Markdown")
    elif user_text == "Articles (A, An, The)":
        await typing()
        for msg in get_grammar_lesson("articles"):
            await update.message.reply_text(msg, parse_mode="Markdown")
    elif user_text == "Irregular Verbs":
        await typing()
        for msg in get_grammar_lesson("irregular_verbs"):
            await update.message.reply_text(msg, parse_mode="Markdown")

    # ── AI Teacher mode ───────────────────────

    elif mode == "ai_teacher":
        await handle_ai_teacher(update, context)

    # ── Fallback ──────────────────────────────

    else:
        await update.message.reply_text(
            "🤔 لم أفهم طلبك. اختر أحد الأزرار من القائمة، "
            "أو انتقل إلى *AI Teacher* لكتابة سؤالك بحرية.",
            parse_mode="Markdown",
            reply_markup=main_keyboard,
        )

# ──────────────────────────────────────────────
# MAIN
# ──────────────────────────────────────────────

def main() -> None:
    request = HTTPXRequest(
        proxy=PROXY_URL,
        connect_timeout=15.0,
        read_timeout=15.0,
        write_timeout=15.0,
    )

    app = (
        ApplicationBuilder()
        .token(TELEGRAM_TOKEN)
        .request(request)
        .build()
    )

    if PROXY_URL:
        logger.info(f"🔒 Using proxy: {PROXY_URL}")

    # Commands
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help",  help_command))
    app.add_handler(CommandHandler("reset", reset_command))

    # Inline callbacks
    app.add_handler(CallbackQueryHandler(show_solutions_callback,      pattern=r"^solutions:"))
    app.add_handler(CallbackQueryHandler(show_full_solutions_callback, pattern=r"^full_solutions:"))

    # Text messages
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

    logger.info("Bot is running and ready to serve users...")

    app.run_polling(
        drop_pending_updates=True,
        poll_interval=0,
        timeout=3,
    )


if __name__ == "__main__":
    main()