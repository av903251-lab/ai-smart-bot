import asyncio
import logging
import aiohttp
import os
from datetime import datetime, timezone, timedelta
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

HF_TOKEN = os.getenv("HF_TOKEN", "")
TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN", "")
MODEL_NAME = "sberbank-ai/ru3Large_based_on_2"
HF_API_URL = f"https://api-inference.huggingface.co/models/{MODEL_NAME}"
CRYPTO_API_URL = "https://api.coingecko.com/api/v3/simple/price?ids=bitcoin,ethereum,dogecoin,solana&vs_currencies=usd"

bot = Bot(token=TELEGRAM_TOKEN)
dp = Dispatcher()

def get_main_menu():
    buttons = [
        [InlineKeyboardButton(text="🤖 Спросить ИИ", callback_data="ai_chat")],
        [InlineKeyboardButton(text="💰 Курс Криптовалют", callback_data="crypto_price")],
        [InlineKeyboardButton(text="ℹ️ О разработчике", callback_data="about_dev")]
    ]
    return InlineKeyboardMarkup(inline_keyboard=buttons)

async def get_crypto_prices():
    headers = {"User-Agent": "Mozilla/5.0"}
    try:
        async with aiohttp.ClientSession(headers=headers) as session:
            async with session.get(CRYPTO_API_URL, timeout=10) as resp:
                resp.raise_for_status()
                data = await resp.json()
                btc = data['bitcoin']['usd']
                eth = data['ethereum']['usd']
                sol = data.get('solana', {}).get('usd', 'N/A')
                doge = data.get('dogecoin', {}).get('usd', 'N/A')
                now = datetime.now(timezone(timedelta(hours=3))).strftime("%H:%M:%S")
                return (f"📊 **Курсы на {now} (МСК):**\n\n"
                        f"BTC: ${btc:,}\nETH: ${eth:,}\nSOL: ${sol:,}\nDOGE: ${doge:,}\n\n"
                        f"🔄 Нажмите кнопку снова, чтобы обновить.")
    except:
        return "⏱ Ошибка получения курсов. Попробуйте позже."

async def query_ai(text):
    headers = {"Authorization": f"Bearer {HF_TOKEN}"}
    prompt = f"Ты — умный и остроумный помощник. Тебя зовут AlexBot.\nПользователь: {text}\nПомощник:"
    payload = {
        "inputs": prompt,
        "parameters": {"max_new_tokens": 200, "temperature": 0.9, "do_sample": True, "top_p": 0.95, "repetition_penalty": 1.2},
        "options": {"use_cache": False, "wait_for_model": False}
    }
    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(HF_API_URL, headers=headers, json=payload, timeout=30) as resp:
                if resp.status == 503:
                    return "Модель загружается, подождите 15 секунд и попробуйте снова."
                resp.raise_for_status()
                result = await resp.json()
                generated = result[0]['generated_text']
                if prompt in generated:
                    answer = generated[generated.index(prompt) + len(prompt):].strip()
                else:
                    answer = generated.strip()
                for marker in ["Пользователь:", "Вопрос:", "Помощник:"]:
                                        if marker in answer:
                                            answer = answer.split(marker)[0].strip()
                return answer if answer else "Я задумался, но не нашёл ответа..."
    except:
        return "⏱ Ошибка ИИ. Попробуйте позже."

@dp.message(Command("start"))
async def cmd_start(message: types.Message):
    await message.answer(
        f"Здравствуйте, {message.from_user.first_name}! Я ваш многофункциональный ассистент.\nВыберите действие ниже:",
        reply_markup=get_main_menu()
    )

@dp.callback_query(F.data == "crypto_price")
async def crypto_handler(callback: types.CallbackQuery):
    await callback.message.edit_text("🔄 Загружаю курсы...", reply_markup=None)
    price_text = await get_crypto_prices()
    await callback.message.answer(price_text, reply_markup=get_main_menu())
    await callback.answer()

@dp.callback_query(F.data == "about_dev")
async def dev_handler(callback: types.CallbackQuery):
    await callback.message.answer("👨‍💻 Разработчик: Александр (@Sashok454)\n📍 Город: Пермь\n🚀 Специализация: Python, AI & JS")
    await callback.answer()

@dp.callback_query(F.data == "ai_chat")
async def ai_info_handler(callback: types.CallbackQuery):
    await callback.message.answer("🤖 Режим ИИ активен! Просто напишите ваш вопрос в чат.")
    await callback.answer()

@dp.message()
async def handle_text(message: types.Message):
    await bot.send_chat_action(message.chat.id, action="typing")
    response = await query_ai(message.text)
    await message.reply(response)

async def main():
    print("🚀 Бот Alex успешно запущен!")
    await dp.start_polling(bot)

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    try:
        asyncio.run(main())
    except RuntimeError:
        loop = asyncio.get_event_loop()
        loop.create_task(main())
        loop.run_forever()