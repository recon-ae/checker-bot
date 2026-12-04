import asyncio
import json
import os
from datetime import date, datetime, timezone
from aiohttp import web
from aiogram import Bot, Dispatcher, Router, types

router = Router()

BOT_TOKEN = os.environ.get("BOT_TOKEN", "").strip()
OWNER_ID = int(os.environ.get("OWNER_ID", "1895117608"))
PORT = int(os.environ.get("PORT", "10000"))
STATE_FILE = "business_state.json"


def load_state() -> dict:
    if not os.path.exists(STATE_FILE):
        return {}
    try:
        with open(STATE_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def save_state(data: dict) -> None:
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def make_user_link(user: types.User) -> str:
    if user.username:
        return f"https://t.me/{user.username}"
    return f"tg://user?id={user.id}"


@router.business_message()
async def on_business_message(message: types.Message):
    if not message.from_user:
        return

    user_id_str = str(message.chat.id)
    state = load_state()
    chat_state = state.get(user_id_str, {})
    today_str = date.today().isoformat()

    # 1. Xabarni yuboruvchi SIZ bo'lsangiz: bot javob bermaydi
    if message.from_user.id == message.chat.id or message.from_user.id == OWNER_ID:
        chat_state["last_owner_message_at"] = datetime.now(timezone.utc).isoformat()
        chat_state["owner_engaged_date"] = today_str
        state[user_id_str] = chat_state
        save_state(state)
        return

    # 2. Mijoz yozdi — sizga (OWNER_ID) xabar yuborish
    client = message.from_user
    client_name = " ".join(filter(None, [client.first_name, client.last_name])) or "Noma'lum"
    username_text = f"@{client.username}" if client.username else "yo'q"
    link = make_user_link(client)
    msg_preview = message.text or message.caption or "[Media / boshqa xabar]"

    if OWNER_ID:
        notify_text = (
            "📩 <b>Yangi biznes xabar!</b>\n\n"
            f"👤 <b>Kimdan:</b> {client_name} ({username_text})\n"
            f"💬 <b>Xabar:</b> {msg_preview}\n"
            f"🔗 <a href=\"{link}\">Chatga o'tib javob berish</a>"
        )
        await message.bot.send_message(
            chat_id=OWNER_ID,
            text=notify_text,
            parse_mode="HTML",
            disable_web_page_preview=True,
        )

    # 3. Bugun siz shu odamga yozgan bo'lsangiz — bot javob bermaydi
    if chat_state.get("owner_engaged_date") == today_str:
        return

    # 4. Bugun bot bu odamga allaqachon avto-javob bergan bo'lsa — yana yozmaydi
    if chat_state.get("last_auto_reply_date") == today_str:
        return

    # 5. Boshida 1 marta (va ertasi kuni yana yozsa 1 marta) avtomatik javob
    await message.answer(
        "Assalomu alaykum! Xabaringizni oldik, tez orada javob beramiz."
    )

    chat_state["last_auto_reply_date"] = today_str
    state[user_id_str] = chat_state
    save_state(state)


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
