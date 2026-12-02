import asyncio
import logging
import os
from aiohttp import web
from aiogram import Bot, Dispatcher, types
from aiogram.filters import CommandStart
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, WebAppInfo

logging.basicConfig(level=logging.INFO)

# ✅ Token environment variable'dan o'qiladi (Render > Environment da qo'shiladi)
BOT_TOKEN = os.environ.get("BOT_TOKEN")
if not BOT_TOKEN:
    raise ValueError("BOT_TOKEN environment variable o'rnatilmagan!")

# ✅ Render'dagi service URL (Render > Settings da ko'rinadi, masalan: checker-bot-e8x6.onrender.com)
RENDER_URL = os.environ.get("RENDER_URL", "")  # https:// bilan, oxirida / yo'q

ADMIN_WEBAPP_URL = "https://checker-1f78.vercel.app/admin.html"
MANAGER_WEBAPP_URL = "https://checker-1f78.vercel.app/index.html"

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

WEBHOOK_PATH = "/webhook"


def role_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="🛠 Administratorman",
                    web_app=WebAppInfo(url=ADMIN_WEBAPP_URL),
                )
            ],
            [
                InlineKeyboardButton(
                    text="👔 Rahbarman",
                    web_app=WebAppInfo(url=MANAGER_WEBAPP_URL),
                )
            ],
        ]
    )


@dp.message(CommandStart())
async def cmd_start(message: types.Message):
    await message.answer(
        "<b>CHECKER</b> tizimiga xush kelibsiz!\n\n"
        "Kerakli bo'limni tanlang — panel to'g'ridan-to'g'ri Telegram ichida ochiladi:",
        reply_markup=role_keyboard(),
        parse_mode="HTML",
    )


# ✅ Webhook handler — Telegram'dan kelgan update'larni qabul qiladi
async def webhook_handler(request: web.Request) -> web.Response:
    try:
        data = await request.json()
        update = types.Update(**data)
        await dp.feed_update(bot, update)
    except Exception as e:
        logging.error(f"Webhook xatosi: {e}")
    return web.Response(text="OK")


# ✅ Health check — UptimeRobot uchun
async def health_handler(request: web.Request) -> web.Response:
    return web.Response(text="OK - CHECKER Bot ishlayapti ✅")


async def on_startup(app: web.Application):
    if RENDER_URL:
        webhook_url = f"{RENDER_URL}{WEBHOOK_PATH}"
        await bot.set_webhook(webhook_url)
        logging.info(f"Webhook o'rnatildi: {webhook_url}")
    else:
        logging.warning("RENDER_URL yo'q — webhook o'rnatilmadi!")


async def on_shutdown(app: web.Application):
    await bot.delete_webhook()
    await bot.session.close()
    logging.info("Bot to'xtatildi, webhook o'chirildi.")


async def main():
    app = web.Application()

    # Routes
    app.router.add_get("/", health_handler)
    app.router.add_get("/health", health_handler)
    app.router.add_post(WEBHOOK_PATH, webhook_handler)

    # Startup / Shutdown
    app.on_startup.append(on_startup)
    app.on_shutdown.append(on_shutdown)

    port = int(os.environ.get("PORT", 8080))
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "0.0.0.0", port)
    await site.start()

    logging.info(f"Server port {port} da ishga tushdi")

    # Server abadiy ishlaydi
    await asyncio.Event().wait()


if __name__ == "__main__":
    asyncio.run(main())
