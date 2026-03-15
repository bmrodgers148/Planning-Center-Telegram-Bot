import sys
import os
import logging

import telegram
from telegram.ext import Application, CallbackQueryHandler, CommandHandler, ContextTypes

logger = logging.getLogger(__name__)
logger.setLevel(logging.DEBUG)
handler = logging.StreamHandler(sys.stdout)
handler.setFormatter(logging.Formatter('%(asctime)s - %(levelname)s - %(message)s'))
logger.addHandler(handler)

TELEGRAM_BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN")
ENDPOINT = f'https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/'

bot = telegram.Bot(TELEGRAM_BOT_TOKEN)
application = Application.builder().token(TELEGRAM_BOT_TOKEN).build()

async def send_message(chat_id, message, reply_markup=None):
    body = {
        'chat_id': chat_id,
        'text': message,
        'parse_mode': 'MarkdownV2',
        'reply_markup': reply_markup,
    }
    async with bot:
        response = await bot.send_message(**body)
    logger.info(f'response: {response}')


def generate_inline_keyboard_markup(options):
    keyboard = []
    for name, callback_data in options:
        print(f"Data Length: {len(callback_data.encode('utf-8'))}")
        keyboard.append([telegram.InlineKeyboardButton(name, callback_data=callback_data)])
    print(keyboard)
    return telegram.InlineKeyboardMarkup(keyboard)


def convert_raw_entites(entities):
    print(entities)
    converted_entities = []
    for e in entities:
        converted_entities.append(telegram.MessageEntity(e['type'], e['offset'], e['length']))
    return converted_entities


async def update_message(chat_id, message_id, text, entities, reply_markup):
    body = {
        'chat_id': chat_id,
        'message_id': message_id,
        'text': text,
        'entities': entities,
        'reply_markup': reply_markup,
    }
    async with bot:
        response = await bot.edit_message_text(**body)
    logger.info(f'response: {response}')
