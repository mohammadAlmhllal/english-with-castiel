# English With Castiel - Telegram Bot 🌟

This is a comprehensive Telegram Bot designed to help Arabic-speaking users learn English. It provides structured grammar and tense lessons, an interactive AI Teacher, and a direct line for private tutoring.

## 🚀 Features

### 1. 📚 الدروس (Lessons)
A fully structured educational section that pulls dynamic data from JSON files.
- **الأزمنة (Tenses)**: Covers all 12 English tenses. Each lesson includes the Arabic explanation, keywords, the mathematical formula, and examples broken down into Affirmative `(+)`, Negative `(-)`, and Interrogative `(?)`.
- **القواعد (Grammar)**: Covers key grammar topics including:
  - *Passive vs Active*
  - *If Clauses (Zero, 1st, 2nd, 3rd)*
  - *While vs When*
  - *Articles (A, An, The)*
  - *Irregular Verbs*: A massive list of 100+ irregular verbs formatted cleanly (`V1 | V2 | V3 = Meaning`). The bot automatically splits this massive list into multiple chunks so it never exceeds Telegram's message character limits.

### 2. 🤖 AI Teacher
Powered by Groq's `llama-3.3-70b-versatile` model. 
Users can send any English sentence, and the AI Teacher ("Castiel") will:
- Correct grammatical mistakes.
- Explain the reason for the correction simply using both Arabic and English.
- Keep the conversation context (up to the last 20 messages).
- Be reset at any time using the `/reset` command.

### 3. 👨‍🏫 للتدريس الخصوصي (Private Tutoring)
A dedicated button on the main menu that instantly provides users with the creator's Telegram username (`@obito200212`) so they can reach out for 1-on-1 private tutoring.

### 4. 📝 الاختبارات (Quizzes)
An interactive testing environment where users can evaluate their English skills.
- **الشاملة (Comprehensive Exams)**: 10 full exams, each with 30 questions covering all tenses, passive voice, conditionals, and more.
- **التقليدية (Traditional Exams)**: Targeted quizzes where users pick a specific tense and sentence type (Affirmative, Negative, Interrogative) to test.
- **Smart Features**:
  - **Dynamic Hint Filtering**: The bot automatically strips tense hints from questions before showing them to the user (e.g., `(eat - present simple negative)` becomes `(eat - negative)`).
  - **Early Stop**: Users can bail out of an exam at any time using the `🛑 إيقاف الاختبار` button to get a partial score based on the questions they've answered.
  - **Solutions Menu**: After finishing or stopping an exam, users can view a beautifully formatted answer key.

---

## 📂 Project Structure

```text
📁 Telegram Bot/
│
├── 📄 bot.py              # The main entry point. Handles Telegram updates, routing, and AI logic.
├── 📄 keyboards.py        # Contains all the custom ReplyKeyboard UI layouts (Main, Tenses, Grammar, Exams).
├── 📄 lesson.py           # The engine that reads JSON files and formats them into beautiful Markdown messages.
├── 📄 exam.py             # Handles loading, scoring, and formatting of both traditional and comprehensive exams.
├── 📄 database.py         # MongoDB connection handling for storing user data.
│
├── 📁 data/               # Stores the educational content.
│   ├── 📄 tenses.json     # All 12 tenses with formulas and examples.
│   ├── 📄 grammar.json    # Grammar lessons and the massive Irregular Verbs list.
│   ├── 📄 exams.json      # Questions and answers for the traditional per-tense quizzes.
│   └── 📄 full_exams.json # Comprehensive 30-question mixed exams.
│
└── 📄 .env                # Environment variables (Tokens and API Keys).
```

---

## 🛠️ How It Works (Technical Overview)

1. **Routing (`bot.py`)**: The bot uses `python-telegram-bot` to listen for text messages. Based on the exact text of the button pressed by the user, it triggers specific handlers.
2. **Data Parsing (`lesson.py`)**: Instead of hardcoding massive strings in the main bot file, educational content is kept in JSON files. `lesson.py` fetches the requested lesson, reads the arrays/objects, and injects emojis and markdown formatting (`*Bold*`, `` `Code` ``) before returning it to the bot.
3. **Smart Chunking**: Because Telegram limits messages to 4096 characters, `lesson.py` contains a built-in chunking algorithm. If a lesson has too many examples (like the Irregular Verbs list), it automatically breaks it down into chunks of 50 and sends them as a sequence of messages.
4. **State Management**: The bot uses `context.user_data` to remember what mode the user is in. If they click `AI Teacher`, the bot switches their `mode` to `"ai_teacher"` so all subsequent messages are routed to the Groq API instead of the menu navigation.

---

## ⚙️ Setup & Running

1. **Dependencies**: Make sure you have the required libraries installed:
   ```bash
   pip install python-telegram-bot openai python-dotenv pymongo
   ```
2. **Environment Variables**: You need a `.env` file in the root directory with:
   - `TELEGRAM_BOT_TOKEN`: Your bot token from BotFather.
   - `OPENAI_API_KEY`: Your Groq API Key.
   - *(Optional)* `PROXY_URL`: If Telegram is blocked in your region.
3. **Run**:
   ```bash
   python bot.py
   ```
