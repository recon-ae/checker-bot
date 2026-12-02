import asyncio
import logging
import os
from aiohttp import web
from aiogram import Bot, Dispatcher, types
from aiogram.filters import CommandStart
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, WebAppInfo

logging.basicConfig(level=logging.INFO)

BOT_TOKEN = os.environ.get("8749060005:AAEdrMYCLlII_d_p6I3R_pkZyoiLqNP9DSA")

ADMIN_WEBAPP_URL = "https://checker-1f78.vercel.app/admin.html"
MANAGER_WEBAPP_URL = "https://checker-1f78.vercel.app/index.html"

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()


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
        "Kerakli bo‘limni tanlang — panel to‘g‘ridan-to‘g‘ri Telegram ichida ochiladi:",
        reply_markup=role_keyboard(),
        parse_mode="HTML",
    )


async def health_handler(request: web.Request) -> web.Response:
    return web.Response(text="OK - CHECKER Bot 24/7")


async def run_web_server():
    app = web.Application()
    app.router.add_get("/", health_handler)
    app.router.add_get("/health", health_handler)
    runner = web.AppRunner(app)
    await runner.setup()
    port = int(os.environ.get("PORT", 8080))
    site = web.TCPSite(runner, "0.0.0.0", port)
    await site.start()


async def main():
    await bot.delete_webhook(drop_pending_updates=True)
    await asyncio.gather(
        run_web_server(),
        dp.start_polling(bot),
    )


if __name__ == "__main__":
    asyncio.run(main())
