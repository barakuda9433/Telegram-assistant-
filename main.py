
async def chat(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await authorized(update):
        return

    text = update.message.text.strip()
    first_word = text.split(maxsplit=1)[0].lower()

    if first_word in ("расход", "доход"):
        await process_transaction(update, text)
        return

    await update.message.reply_text(
        "Я пока умею записывать доходы и расходы.\n\n"
        "Примеры:\n"
        "расход 500 продукты\n"
        "доход 30000 зарплата"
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
