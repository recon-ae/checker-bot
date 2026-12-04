import asyncio
import os
from aiohttp import web
from aiogram import Bot, Dispatcher, Router, types

router = Router()

BOT_TOKEN = os.environ.get("BOT_TOKEN", "").strip()
OWNER_ID = int(os.environ.get("OWNER_ID", "1895117608"))
PORT = int(os.environ.get("PORT", "10000"))

AUTO_REPLY_TEXT = "Assalomu alaykum! Xabaringizni oldik, tez orada javob beramiz."


def make_user_link(user: types.User) -> str:
    if user.username:
        return f"https://t.me/{user.username}"
    return f"tg://user?id={user.id}"


@router.business_message()
async def on_business_message(message: types.Message):
    if not message.from_user:
        return

    sender = message.from_user
    sender_name = " ".join(filter(None, [sender.first_name, sender.last_name])) or "Noma'lum"
    username_text = f"@{sender.username}" if sender.username else "yo'q"
    link = make_user_link(sender)
    msg_preview = message.text or message.caption or "[Media / boshqa xabar]"
    is_from_owner = sender.id == OWNER_ID

    if OWNER_ID:
        if is_from_owner:
            notify_text = (
                "📤 <b>Biznes chatda siz yozdingiz!</b>\n\n"
                f"💬 <b>Xabar:</b> {msg_preview}\n"
                f"🔗 <a href=\"{link}\">Chatga o'tish</a>"
            )
        else:
            notify_text = (
                "📩 <b>Yangi biznes xabar!</b>\n\n"
                f"👤 <b>Kimdan:</b> {sender_name} ({username_text})\n"
                f"💬 <b>Xabar:</b> {msg_preview}\n"
                f"🔗 <a href=\"{link}\">Chatga o'tib javob berish</a>"
            )
        try:
            await message.bot.send_message(
                chat_id=OWNER_ID,
                text=notify_text,
                parse_mode="HTML",
                disable_web_page_preview=True,
            )
        except Exception as e:
            print(f"OWNER_ID ({OWNER_ID}) ga xabar yuborishda xato: {e}")

    # Kim yozsa ham va avval to'xtagan/jim bo'lgan bo'lsa ham har safar javob beradi
    try:
        await message.answer(AUTO_REPLY_TEXT)
    except Exception as e:
        print(f"Mijozga javob yuborishda xato: {e}")


async def healthcheck(request: web.Request) -> web.Response:
    return web.Response(text="OK")


async def start_web_server() -> None:
    app = web.Application()
    app.router.add_get("/", healthcheck)
    app.router.add_get("/health", healthcheck)
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, host="0.0.0.0", port=PORT)
    await site.start()


async def main() -> None:
    if not BOT_TOKEN:
        raise ValueError("BOT_TOKEN topilmadi! Render Environment sozlamasiga BOT_TOKEN qo'shing.")
    await start_web_server()
    bot = Bot(token=BOT_TOKEN)
    dp = Dispatcher()
    dp.include_router(router)
    await bot.delete_webhook(drop_pending_updates=False)
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
