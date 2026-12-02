import os
import sqlite3
import random
import string
import asyncio
from datetime import datetime
from fastapi import FastAPI, Request
from fastapi.responses import RedirectResponse
from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command
import uvicorn

BOT_TOKEN = os.getenv("BOT_TOKEN")
BASE_URL = os.getenv("BASE_URL", "")

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()
app = FastAPI()


def init_db():
    conn = sqlite3.connect("tracker.db")
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS links (
            slug TEXT PRIMARY KEY,
            target_url TEXT,
            label TEXT
        )
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS clicks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            slug TEXT,
            ip_hash TEXT,
            clicked_at TEXT
        )
    """)
    conn.commit()
    conn.close()


init_db()


def generate_slug(length=6):
    return "".join(random.choices(string.ascii_letters + string.digits, k=length))


@app.get("/r/{slug}")
async def redirect_link(slug: str, request: Request):
    conn = sqlite3.connect("tracker.db")
    cursor = conn.cursor()

    cursor.execute("SELECT target_url FROM links WHERE slug = ?", (slug,))
    row = cursor.fetchone()

    if not row:
        conn.close()
        return {"error": "Посилання не знайдено"}

    target_url = row[0]
    client_ip = request.headers.get("x-forwarded-for", request.client.host if request.client else "")
    user_agent = request.headers.get("user-agent", "")
    ip_hash = str(hash(f"{client_ip}_{user_agent}_{datetime.now().strftime('%Y-%m-%d')}"))

    cursor.execute(
        "INSERT INTO clicks (slug, ip_hash, clicked_at) VALUES (?, ?, ?)",
        (slug, ip_hash, datetime.now().isoformat()),
    )
    conn.commit()
    conn.close()

    return RedirectResponse(url=target_url, status_code=302)


@dp.message(Command("start"))
async def cmd_start(message: types.Message):
    await message.answer(
        "👋 **Вітаю в Трекер-Боті!**\n\n"
        "Створити трекінгове посилання:\n"
        "`/create https://твій-оффер.com мітка`\n\n"
        "Переглянути статистику:\n"
        "`/stats`",
        parse_mode="Markdown",
    )


@dp.message(Command("create"))
async def cmd_create(message: types.Message):
    args = message.text.split(maxsplit=2)
    if len(args) < 2:
        await message.answer("❌ Формат: `/create https://site.com мітка`", parse_mode="Markdown")
        return

    target_url = args[1]
    label = args[2] if len(args) > 2 else "Без мітки"
    slug = generate_slug()

    conn = sqlite3.connect("tracker.db")
    cursor = conn.cursor()
    cursor.execute("INSERT INTO links (slug, target_url, label) VALUES (?, ?, ?)", (slug, target_url, label))
    conn.commit()
    conn.close()

    base = BASE_URL.rstrip("/")
    short_link = f"{base}/r/{slug}" if base else f"/r/{slug}"
    await message.answer(
        f"✅ **Посилання створено!**\n\n"
        f"🏷 **Мітка:** {label}\n"
        f"🔗 **Трекінг-лінк:** `{short_link}`\n"
        f"🎯 **Цільова сторінка:** {target_url}",
        parse_mode="Markdown",
    )


@dp.message(Command("stats"))
async def cmd_stats(message: types.Message):
    conn = sqlite3.connect("tracker.db")
    cursor = conn.cursor()

    cursor.execute("SELECT slug, target_url, label FROM links")
    links = cursor.fetchall()

    if not links:
        await message.answer("Поки немає створених посилань.")
        conn.close()
        return

    text = "📊 **Статистика переходів:**\n\n"
    for slug, target, label in links:
        cursor.execute("SELECT COUNT(*) FROM clicks WHERE slug = ?", (slug,))
        total_clicks = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(DISTINCT ip_hash) FROM clicks WHERE slug = ?", (slug,))
        uniq_clicks = cursor.fetchone()[0]

        text += (
            f"🔹 **{label}** (`/r/{slug}`)\n"
            f"👆 Кліків: **{total_clicks}** | 👤 Унікальних: **{uniq_clicks}**\n\n"
        )

    conn.close()
    await message.answer(text, parse_mode="Markdown")


async def main():
    config = uvicorn.Config(app=app, host="0.0.0.0", port=int(os.getenv("PORT", 8000)))
    server = uvicorn.Server(config)
    asyncio.create_task(server.serve())
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
