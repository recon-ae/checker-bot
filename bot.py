import asyncio
import os
from datetime import datetime, timedelta, timezone
from aiohttp import web
from aiogram import Bot, Dispatcher, Router, types
from aiogram.filters import CommandStart
from aiogram.utils.keyboard import InlineKeyboardBuilder

router = Router()


def safe_int(value: str | None, default: int) -> int:
    if not value:
        return default
    try:
        return int(value.strip())
    except ValueError:
        return default


BOT_TOKEN = os.environ.get("BOT_TOKEN", "").strip()
OWNER_ID = safe_int(os.environ.get("OWNER_ID"), 1895117608)
PORT = safe_int(os.environ.get("PORT"), 10000)

# Toshkent vaqti (UTC+5) bo'yicha har kungi ertalabki vaqt
TASHKENT_TZ = timezone(timedelta(hours=5))
MORNING_HOUR = safe_int(os.environ.get("MORNING_HOUR"), 8)
MORNING_MINUTE = safe_int(os.environ.get("MORNING_MINUTE"), 0)

# Web App va boshqa bot/havolalar
WEB_APP_URL = os.environ.get("WEB_APP_URL", "").strip()
SECOND_BOT_URL = os.environ.get("SECOND_BOT_URL", "").strip()

AUTO_REPLY_TEXT = "Assalomu alaykum! Xabaringizni oldik, tez orada javob beramiz."

MORNING_MESSAGE_TEXT = (
    "🌅 <b>Xayrli tong!</b>\n\n"
    "Men tayyorman, sizchi tayyormisiz?\n"
    "Tayyor bo‘lsangiz, quyidagi tugmalarni bosing va o‘zingizga tegishli botga kiring."
)


def make_user_link(user: types.User) -> str:
    if user.username:
        return f"https://t.me/{user.username}"
    return f"tg://user?id={user.id}"


def build_morning_keyboard() -> types.InlineKeyboardMarkup | None:
    kb = InlineKeyboardBuilder()
    has_button = False

    if WEB_APP_URL.startswith("https://"):
        kb.button(
            text="🌐 Web App ochish",
            web_app=types.WebAppInfo(url=WEB_APP_URL),
        )
        has_button = True

    if SECOND_BOT_URL.startswith(("https://", "http://", "tg://")):
        kb.button(
            text="🤖 Botga kirish",
            url=SECOND_BOT_URL,
        )
        has_button = True

    if not has_button:
        return None

    kb.adjust(1)
    return kb.as_markup()


async def send_morning_greeting(bot: Bot) -> None:
    if not OWNER_ID:
        return
    try:
        await bot.send_message(
            chat_id=OWNER_ID,
            text=MORNING_MESSAGE_TEXT,
            parse_mode="HTML",
            reply_markup=build_morning_keyboard(),
        )
        print(f"Ertalabki xabar {OWNER_ID} ga yuborildi (UTC+5).")
    except Exception as e:
        print(f"Ertalabki xabar yuborishda xato: {e}")


async def morning_scheduler(bot: Bot) -> None:
    last_sent_date = None
    while True:
        now_tashkent = datetime.now(TASHKENT_TZ)
        today_str = now_tashkent.strftime("%Y-%m-%d")

        if (
            now_tashkent.hour == MORNING_HOUR
            and now_tashkent.minute == MORNING_MINUTE
            and last_sent_date != today_str
        ):
            await send_morning_greeting(bot)
            last_sent_date = today_str
            await asyncio.sleep(65)
        else:
            await asyncio.sleep(15)


@router.message(CommandStart())
async def on_start(message: types.Message):
    if message.from_user and message.from_user.id == OWNER_ID:
        await message.answer(
            MORNING_MESSAGE_TEXT,
            parse_mode="HTML",
            reply_markup=build_morning_keyboard(),
        )
    else:
        await message.answer("Assalomu alaykum! Bu bot faqat administrator va rahbar uchun.")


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

    if not is_from_owner:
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

    scheduler_task = asyncio.create_task(morning_scheduler(bot))
    try:
        await dp.start_polling(bot)
    finally:
        scheduler_task.cancel()


if __name__ == "__main__":
    asyncio.run(main())
