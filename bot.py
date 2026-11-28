import asyncio
import logging
from aiogram import Bot, Dispatcher, F, types
from aiogram.filters import CommandStart, CommandObject
from aiogram.utils.keyboard import InlineKeyboardBuilder

# 1. Встав сюди токен від @BotFather
BOT_TOKEN = 9017755679:AAHUAuG9M5O56z7fKugTpFfg_pdg1gj5YBE

# 2. Вкажи свої канали (бот має бути адміном у кожному з них!)
SPONSOR_CHANNELS = [
    {
        "Новини": "🔥 Канал #1
        "link": "https://t.me/+uyDPBnTLpm44ZGIy",
    },
    {

# 3. Куди переливаємо трафік після підписки (оффер, приватний канал або лінк)
TARGET_LINK = "https://t.me/+Ff6C3hkqYowwOGJi"
bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()


async def check_subscriptions(user_id: int) -> bool:
  for channel in SPONSOR_CHANNELS:
    try:
      member = await bot.get_chat_member(
          chat_id=channel["chat_id"], user_id=user_id
      )
      if member.status in ["left", "kicked"]:
        return False
    except Exception as e:
      logging.error(f"Помилка перевірки {channel['chat_id']}: {e}")
      return False
  return True


def get_sub_keyboard():
  builder = InlineKeyboardBuilder()
  for ch in SPONSOR_CHANNELS:
    builder.row(
        types.InlineKeyboardButton(
            text=f"📌 Підписатися: {ch['name']}", url=ch["link"]
        )
    )
  builder.row(
      types.InlineKeyboardButton(
          text="✅ Я підписався, дай посилання", callback_data="check_sub"
      )
  )
  return builder.as_markup()


@dp.message(CommandStart())
async def start_handler(message: types.Message, command: CommandObject):
  utm_source = command.args if command.args else "direct"
  logging.info(f"Юзер {message.from_user.id} | Мітка: {utm_source}")

  if await check_subscriptions(message.from_user.id):
    await send_target_content(message)
  else:
    await message.answer(
        "🔒 <b>Щоб отримати доступ, підпишись на канали:</b>\n\n"
        "Підпишись на канали нижче та натисни кнопку перевірки.",
        reply_markup=get_sub_keyboard(),
        parse_mode="HTML",
    )


@dp.callback_query(F.data == "check_sub")
async def process_check_sub(callback: types.CallbackQuery):
  if await check_subscriptions(callback.from_user.id):
    await callback.message.delete()
    await send_target_content(callback.message)
  else:
    await callback.answer(
        "❌ Ти підписався не на всі канали!", show_alert=True
    )


async def send_target_content(message: types.Message):
  builder = InlineKeyboardBuilder()
  builder.row(
      types.InlineKeyboardButton(text="🚀 Перейти далі", url=TARGET_LINK)
  )
  await message.answer(
      "🎉 <b>Доступ відкрито!</b>\n\nТисни кнопку нижче:",
      reply_markup=builder.as_markup(),
      parse_mode="HTML",
  )


async def main():
  logging.basicConfig(level=logging.INFO)
  await dp.start_polling(bot)


if __name__ == "__main__":
  asyncio.run(main())
