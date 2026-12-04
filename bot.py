import json
import os
from datetime import date, datetime, timezone
from aiogram import Router, types

router = Router()

# O'zingizning Telegram ID raqamingizni Render Environment'ga OWNER_ID qilib qo'shing
OWNER_ID = int(os.environ.get("OWNER_ID", "1895117608"))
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

    # 1. Agar xabarni yuboruvchi SIZ bo'lsangiz (siz mijozga yozyapsiz):
    # Bot javob bermaydi va "siz suhbatga qo'shildingiz" deb belgilab qo'yadi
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

    # 3. Agar bugun siz allaqachon shu odamga yozgan bo'lsangiz, bot javob bermaydi
    if chat_state.get("owner_engaged_date") == today_str:
        return

    # 4. Bugun bot bu odamga allaqachon javob bergan bo'lsa, yana yozmaydi
    # (Ertasi kuni today_str o'zgarganda yana 1 marta javob beradi)
    if chat_state.get("last_auto_reply_date") == today_str:
        return

    # 5. Boshida 1 marta (va ertasi kuni yana yozsa 1 marta) avtomatik javob
    await message.answer(
        "Assalomu alaykum! Xabaringizni oldik, tez orada javob beramiz."
    )

    chat_state["last_auto_reply_date"] = today_str
    state[user_id_str] = chat_state
    save_state(state)
