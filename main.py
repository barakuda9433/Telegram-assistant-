

import os
import asyncio
import math

from aiohttp import web
from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters,
)

from database import init_db, add_transaction


# =====================================
# 1. НАСТРОЙКИ
# =====================================

TELEGRAM_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
ALLOWED_USER_ID = os.getenv("ALLOWED_USER_ID")


# =====================================
# 2. ПРОВЕРКА ДОСТУПА
# =====================================

async def authorized(update: Update) -> bool:
    user = update.effective_user

    if not user:
        return False

    if not ALLOWED_USER_ID:
        await update.effective_message.reply_text(
            "Настройка доступа ещё не завершена."
        )
        return False

    if str(user.id) != ALLOWED_USER_ID:
        await update.effective_message.reply_text(
            "Доступ закрыт."
        )
        return False

    return True


# =====================================
# 3. КОМАНДА START
# =====================================

async def start(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):
    if not await authorized(update):
        return

    await update.message.reply_text(
        "Привет! Я Burmalboss.\n"
        "Твой личный AI-ассистент.\n\n"
        "Пока я умею записывать доходы и расходы.\n\n"
        "Примеры:\n"
        "расход 500 продукты\n"
        "доход 30000 зарплата"
    )


# =====================================
# 4. ЗАПИСЬ ФИНАНСОВЫХ ОПЕРАЦИЙ
# =====================================

async def process_transaction(
    update: Update,
    text: str
):
    parts = text.strip().split(maxsplit=2)

    if len(parts) < 3:
        await update.message.reply_text(
            "Формат команды:\n"
            "расход 500 продукты\n"
            "доход 30000 зарплата"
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

    if not math.isfinite(amount) or amount <= 0:
        await update.message.reply_text(
            "Сумма должна быть положительным числом."
        )
        return

    description = parts[2]

    try:
        add_transaction(
            update.effective_user.id,
            category,
            amount,
            description
        )

        await update.message.reply_text(
            f"Записал: {category} {amount:g} ₽ — {description}"
        )

    except Exception:
        await update.message.reply_text(
            "Не удалось сохранить операцию. Попробуй позже."
        )
        raise


# =====================================
# 5. ОБРАБОТКА СООБЩЕНИЙ
# =====================================

async def chat(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):
    if not await authorized(update):
        return

    text = update.message.text.strip()

    if not text:
        return

    first_word = text.split(maxsplit=1)[0].lower()

    if first_word in ("расход", "доход"):
        await process_transaction(update, text)
        return

    await update.message.reply_text(
        "Пока я умею записывать доходы и расходы.\n\n"
        "Примеры:\n"
        "расход 500 продукты\n"
        "доход 30000 зарплата"
    )


# =====================================
# 6. ПРОВЕРКА РАБОТЫ СЕРВЕРА
# =====================================

async def health(request):
    return web.Response(text="Burmalboss is alive!")


# =====================================
# 7. ЗАПУСК ПРОГРАММЫ
# =====================================

async def main():

    if not TELEGRAM_TOKEN:
        raise RuntimeError(
            "Missing TELEGRAM_BOT_TOKEN"
        )

    if not ALLOWED_USER_ID:
        raise RuntimeError(
            "Missing ALLOWED_USER_ID"
        )

    # Создаём таблицу базы данных
    init_db()

    # Создаём Telegram-приложение
    app = Application.builder().token(
        TELEGRAM_TOKEN
    ).build()

    # Подключаем команды
    app.add_handler(
        CommandHandler("start", start)
    )

    # Подключаем обработку текстовых сообщений
    app.add_handler(
        MessageHandler(
            filters.TEXT & ~filters.COMMAND,
            chat
        )
    )

    # Запускаем Telegram
    await app.initialize()
    await app.start()
    await app.updater.start_polling()

    # Запускаем веб-сервер для Render
    web_app = web.Application()
    web_app.router.add_get("/", health)

    runner = web.AppRunner(web_app)
    await runner.setup()

    port = int(os.getenv("PORT", "10000"))

    site = web.TCPSite(
        runner,
        "0.0.0.0",
        port
    )

    await site.start()

    print("Burmalboss started successfully!")

    # Не даём программе завершиться
    await asyncio.Event().wait()


if __name__ == "__main__":
    asyncio.run(main())
