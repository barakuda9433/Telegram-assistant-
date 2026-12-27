from database import init_db, add_transaction
import os
import asyncio
from aiohttp import web
from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters,
)
from openai import AsyncOpenAI

TELEGRAM_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
OPENAI_KEY = os.getenv("OPENAI_API_KEY")
ALLOWED_USER_ID = os.getenv("ALLOWED_USER_ID")

client = AsyncOpenAI(api_key=OPENAI_KEY) if OPENAI_KEY else None

SYSTEM_PROMPT = """
Ты Burmalboss — личный AI-ассистент и правая рука владельца.
Общайся по-дружески, прямо и естественно.
Помогай вести финансы, расходы, доходы, долги, задачи,
планы и обязательства.
Будь внимательным, требовательным и честным.
Не выдумывай факты и суммы.
Не выполняй важные действия без подтверждения владельца.
Отвечай на русском языке.
"""

async def authorized(update: Update) -> bool:
    user = update.effective_user
    if not user:
        return False

    if not ALLOWED_USER_ID:
        await update.message.reply_text(
            "Бот ещё настраивается. Твой Telegram ID: "
            f"{user.id}"
        )
        return False

    if str(user.id) != ALLOWED_USER_ID:
        await update.message.reply_text("Доступ закрыт.")
        return False

    return True


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Привет! Я Burmalboss.\n"
        "Твой личный AI-ассистент. Скоро начнём работу.\n"
        f"Твой Telegram ID: {update.effective_user.id}"
    )


async def process_transaction(update: Update, text: str):
    parts = text.strip().split(maxsplit=2)

    if len(parts) < 3:
        await update.message.reply_text(
            "Формат: расход 500 продукты\n"
            "Или: доход 30000 зарплата"
        )
        return

    category = parts[0].lower()

    if category not in ("расход", "доход"):
        return

    try:
        amount = float(parts[1].replace(",", "."))
    except ValueError:
        await update.message.reply_text(
            "Не понял сумму. Пример: расход 500 продукты"
        )
        return

    if amount <= 0:
        await update.message.reply_text("Сумма должна быть больше нуля.")
        return

    description = parts[2]

    add_transaction(
        update.effective_user.id,
        category,
        amount,
        description
    )

    await update.message.reply_text(
        f"Записал: {category} {amount:g} ₽ — {description}"
    )

async def chat(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await authorized(update):
        return

    if not client:
        await update.message.reply_text("ИИ пока не подключён.")
        return

    await update.message.chat.send_action("typing")

    try:
        response = await client.responses.create(
            model="gpt-4.1-mini",
            instructions=SYSTEM_PROMPT,
            input=update.message.text,
        )
        await update.message.reply_text(response.output_text)

    except Exception:
        await update.message.reply_text(
            "Не получилось получить ответ. Попробуй ещё раз."
        )


async def health(request):
    return web.Response(text="Burmalboss is alive!")


async def main():
    if not TELEGRAM_TOKEN:
        raise RuntimeError("Missing TELEGRAM_BOT_TOKEN")
    
    init_db()
    
    app = Application.builder().token(TELEGRAM_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("id", start))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, chat))

    await app.initialize()
    await app.start()
    await app.updater.start_polling()

    web_app = web.Application()
    web_app.router.add_get("/", health)
    runner = web.AppRunner(web_app)
    await runner.setup()

    port = int(os.getenv("PORT", "10000"))
    site = web.TCPSite(runner, "0.0.0.0", port)
    await site.start()

    print("Burmalboss started!")

    await asyncio.Event().wait()


if __name__ == "__main__":
    asyncio.run(main())
