import os, subprocess, sys, asyncio, time

# --- АВТО-УСТАНОВКА БИБЛИОТЕК ---
try:
    import aiogram, aiosqlite
except ImportError:
    subprocess.check_call([sys.executable, "-m", "pip", "install", "aiogram", "aiosqlite"])

from aiogram import Bot, Dispatcher, types, html
from aiogram.filters import Command
from aiogram.types import ChatPermissions, BotCommand, BotCommandScopeDefault, BotCommandScopeAllGroupChats, BotCommandScopeAllPrivateChats
from aiogram.exceptions import TelegramBadRequest

# --- НОВЫЙ ТОКЕН ---
TOKEN = "8395832887:AAElhHPnuVHPABmxQ8a3LME1bkGSPIS1S4Y"
DB_PATH = "database.db"

bot = Bot(token=TOKEN)
dp = Dispatcher()

# --- ПРАВИЛА ---
RULES = """
**Правила группы:** **ЗАПРЕЩЕНО**
1.1 - спам, 1.2 - тег админов, 1.3 - скам (бан), 1.6 - 18+, 2.4 - оск йорков.
Полный список — по команде /rules
"""

# --- ЖЕСТКАЯ ПРИНУДИТЕЛЬНАЯ УСТАНОВКА МЕНЮ ---
async def set_main_menu(bot: Bot):
    commands = [
        BotCommand(command="start", description="🔄 Restart bot"),
        BotCommand(command="commands", description="📜 Список всех команд"),
        BotCommand(command="rules", description="📖 Правила группы"),
        BotCommand(command="mute", description="🤐 Замутить (ответ)"),
        BotCommand(command="unmute", description="🔊 Размутить (ответ)"),
        BotCommand(command="ban", description="🔨 Забанить (ответ/ID)"),
        BotCommand(command="unban", description="✅ Разбанить (ID)"),
        BotCommand(command="warn", description="⚠️ Варн (ответ)"),
        BotCommand(command="unwarn", description="🛡 Сброс варнов")
    ]
    try:
        await bot.delete_my_commands(scope=BotCommandScopeDefault())
        await bot.set_my_commands(commands=commands, scope=BotCommandScopeDefault())
        await bot.set_my_commands(commands=commands, scope=BotCommandScopeAllGroupChats())
        await bot.set_my_commands(commands=commands, scope=BotCommandScopeAllPrivateChats())
        print("✅ ПАНЕЛЬ КОМАНД ОБНОВЛЕНА ПРИНУДИТЕЛЬНО!")
    except Exception as e:
        print(f"❌ Ошибка меню: {e}")

# --- БАЗА ДАННЫХ ---
async def init_db():
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("CREATE TABLE IF NOT EXISTS users (user_id TEXT PRIMARY KEY, warns INTEGER DEFAULT 0)")
        await db.commit()

async def is_admin(msg: types.Message):
    try:
        member = await bot.get_chat_member(msg.chat.id, msg.from_user.id)
        return member.status in ["administrator", "creator"]
    except: return False

async def get_target_id(msg: types.Message):
    if msg.reply_to_message:
        return msg.reply_to_message.from_user.id
    args = msg.text.split()
    if len(args) > 1:
        t = args[1].replace("@", "")
        if t.isdigit(): return int(t)
    return None

# --- КОМАНДЫ МОДЕРАЦИИ (ФИКС) ---

@dp.message(Command("start"))
async def start_cmd(msg: types.Message):
    await msg.answer("🚀 Бот запущен на новом ключе! Используй /commands")

@dp.message(Command("commands"))
async def list_commands(msg: types.Message):
    await msg.answer("🛠 **Админ:** /ban, /unban, /mute, /unmute, /warn, /unwarn\n👥 **Рофлы:** !обнять, !поцеловать, !убить, !наказать, !уебать, !миссед")

@dp.message(Command("rules"))
async def rules_cmd(msg: types.Message):
    await msg.answer(RULES, parse_mode="Markdown")

@dp.message(Command("mute"))
async def mute_cmd(msg: types.Message):
    if not await is_admin(msg): return
    uid = await get_target_id(msg)
    if not uid: return
    try:
        await bot.restrict_chat_member(msg.chat.id, uid, permissions=ChatPermissions(can_send_messages=False), until_date=int(time.time()) + 900)
        await msg.answer(f"🤐 Пользователь {uid} замучен на 15 мин.")
    except Exception as e: await msg.answer(f"Ошибка: {e}")

@dp.message(Command("unmute"))
async def unmute_cmd(msg: types.Message):
    if not await is_admin(msg): return
    uid = await get_target_id(msg)
    if not uid: return
    try:
        await bot.restrict_chat_member(msg.chat.id, uid, permissions=ChatPermissions(can_send_messages=True, can_send_media_messages=True, can_send_other_messages=True, can_add_web_page_previews=True))
        await msg.answer(f"🔊 Мут снят для {uid}.")
    except Exception as e: await msg.answer(f"Ошибка: {e}")

@dp.message(Command("ban"))
async def ban_cmd(msg: types.Message):
    if not await is_admin(msg): return
    uid = await get_target_id(msg)
    if uid:
        try: await bot.ban_chat_member(msg.chat.id, uid)
        except Exception as e: await msg.answer(f"Ошибка: {e}")

@dp.message(Command("unban"))
async def unban_cmd(msg: types.Message):
    if not await is_admin(msg): return
    uid = await get_target_id(msg)
    if uid:
        try: 
            await bot.unban_chat_member(msg.chat.id, uid, only_if_banned=True)
            await msg.answer(f"✅ Пользователь {uid} разбанен.")
        except Exception as e: await msg.answer(f"Ошибка: {e}")

@dp.message(Command("warn"))
async def warn_cmd(msg: types.Message):
    if not await is_admin(msg): return
    uid = await get_target_id(msg)
    if not uid: return
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute("SELECT warns FROM users WHERE user_id = ?", (str(uid),)) as c:
            row = await c.fetchone()
            count = (row[0] if row else 0) + 1
        await db.execute("INSERT OR REPLACE INTO users (user_id, warns) VALUES (?, ?)", (str(uid), count))
        await db.commit()
    if count >= 3:
        try: await bot.ban_chat_member(msg.chat.id, uid)
        except: pass
        await msg.answer(f"🔨 3/3 варна. Бан пользователя {uid}.")
    else: await msg.answer(f"⚠️ Варн {count}/3 для {uid}.")

@dp.message(Command("unwarn"))
async def unwarn_cmd(msg: types.Message):
    if not await is_admin(msg): return
    uid = await get_target_id(msg)
    if uid:
        async with aiosqlite.connect(DB_PATH) as db:
            await db.execute("INSERT OR REPLACE INTO users (user_id, warns) VALUES (?, 0)", (str(uid),))
            await db.commit()
        await msg.answer(f"🛡 Варны сброшены для {uid}.")

# --- РОФЛ-КОМАНДЫ ---
@dp.message(lambda m: m.text and m.text.startswith('!'))
async def fun_handler(msg: types.Message):
    cmd = msg.text.lower().split()[0]
    if cmd == "!миссед":
        await msg.answer("миссед лох а йорк кароль")
        return
    if not msg.reply_to_message: return
    u1, u2 = html.bold(msg.from_user.first_name), html.bold(msg.reply_to_message.from_user.first_name)
    actions = {
        "!обнять": f"🤗 {u1} обнял {u2}", "!поцеловать": f"💋 {u1} поцеловал {u2}",
        "!убить": f"🔪 {u1} убил {u2}", "!наказать": f"👊 {u1} наказал {u2}",
        "!уебать": f"💥 {u1} уебал {u2}"
    }
    if cmd in actions: await msg.answer(actions[cmd], parse_mode="HTML")

# --- СТАРТ ---
async def main():
    await init_db()
    await set_main_menu(bot)
    print("🚀 БОТ ЗАПУЩЕН НА НОВОМ КЛЮЧЕ!")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())