"""
🤖 Telegram бот с ИИ (GigaChat) - Готов к деплою на Bothost
Работает в России без VPN!
"""

import os
import logging
import asyncio
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.types import Message, ReplyKeyboardMarkup, KeyboardButton
from gigachat import GigaChat
from gigachat.models import Chat, Messages, MessagesRole

# Настройка логирования
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Получаем токены из переменных окружения
BOT_TOKEN = os.getenv("BOT_TOKEN")
GIGACHAT_CREDENTIALS = os.getenv("GIGACHAT_CREDENTIALS")

if not BOT_TOKEN:
    raise ValueError("❌ Не найден BOT_TOKEN! Установите переменную окружения.")
if not GIGACHAT_CREDENTIALS:
    raise ValueError("❌ Не найден GIGACHAT_CREDENTIALS! Установите переменную окружения.")

# Инициализация бота и диспетчера
bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

# Системный промт для ИИ
SYSTEM_PROMPT = """Ты - дружелюбный ИИ-ассистент в Telegram. 
Отвечай на русском языке, будь вежливым и полезным.
Давай развернутые, но понятные ответы."""

# Инициализация GigaChat
giga = GigaChat(
    credentials=GIGACHAT_CREDENTIALS,
    verify_ssl_certs=True,  # На сервере оставляем True
    model="GigaChat-2-Lite"  # Бесплатная модель
)

# Хранилище истории чатов (в памяти)
user_chats = {}


def get_main_keyboard():
    """Главная клавиатура"""
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="🆕 Новый чат")],
            [KeyboardButton(text="ℹ️ Помощь")],
        ],
        resize_keyboard=True
    )


@dp.message(Command("start"))
async def cmd_start(message: Message):
    """Обработка команды /start"""
    user_id = message.from_user.id
    user_chats[user_id] = []
    
    welcome_text = """👋 Привет! Я ИИ-бот на базе GigaChat (Сбер)!

🧠 Я могу:
• Отвечать на вопросы
• Помогать с учебой и работой
• Писать тексты и код
• Объяснять сложные темы

✨ Просто напиши мне сообщение!

🔄 Для сброса диалога нажми "🆕 Новый чат"""
    
    await message.answer(welcome_text, reply_markup=get_main_keyboard())


@dp.message(Command("help"))
async def cmd_help(message: Message):
    """Обработка команды /help"""
    help_text = """📖 <b>Как пользоваться ботом:</b>

1️⃣ Просто отправь сообщение с вопросом
2️⃣ Я отвечу с помощью ИИ GigaChat
3️⃣ Бот помнит контекст разговора
4️⃣ Для сброса нажми "🆕 Новый чат"

💡 <b>Советы:</b>
• Задавай конкретные вопросы
• Можно просить объяснить по-другому
• Работает без VPN в России!

⚡️ <b>Команды:</b>
/start - Перезапустить бота
/help - Показать помощь

❓ Вопросы? Пиши @support"""
    
    await message.answer(help_text, reply_markup=get_main_keyboard())


@dp.message(F.text == "🆕 Новый чат")
async def new_chat(message: Message):
    """Сброс истории чата"""
    user_id = message.from_user.id
    user_chats[user_id] = []
    await message.answer("✅ История чата очищена! Начинаем новый разговор.", reply_markup=get_main_keyboard())


@dp.message(F.text == "ℹ️ Помощь")
async def help_button(message: Message):
    """Кнопка помощи"""
    await cmd_help(message)


@dp.message(F.text)
async def handle_message(message: Message):
    """Обработка всех текстовых сообщений"""
    user_id = message.from_user.id
    user_text = message.text
    
    # Отправляем статус "печатает"
    await bot.send_chat_action(user_id, "typing")
    
    # Инициализируем историю если нужно
    if user_id not in user_chats:
        user_chats[user_id] = []
    
    try:
        # Формируем сообщения для GigaChat
        messages = [Messages(role=MessagesRole.SYSTEM, content=SYSTEM_PROMPT)]
        
        # Добавляем историю (последние 10 сообщений для экономии токенов)
        for msg in user_chats[user_id][-10:]:
            messages.append(msg)
        
        # Добавляем текущее сообщение пользователя
        messages.append(Messages(role=MessagesRole.USER, content=user_text))
        
        # Отправляем запрос к GigaChat
        response = giga.chat(Chat(messages=messages))
        
        # Получаем ответ
        ai_response = response.choices[0].message.content
        
        # Сохраняем в историю
        user_chats[user_id].append(Messages(role=MessagesRole.USER, content=user_text))
        user_chats[user_id].append(Messages(role=MessagesRole.ASSISTANT, content=ai_response))
        
        # Отправляем ответ пользователю
        await message.answer(ai_response, reply_markup=get_main_keyboard())
        
    except Exception as e:
        logger.error(f"Ошибка при обработке сообщения: {e}")
        await message.answer(
            "❌ Произошла ошибка при обработке запроса.\n"
            "Попробуйте позже или начните новый чат (/start)",
            reply_markup=get_main_keyboard()
        )


async def main():
    """Запуск бота"""
    logger.info("🚀 Бот запущен!")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
