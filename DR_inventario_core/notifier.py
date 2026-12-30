import logging
import telebot
from config import get_config

def send_notification(telegram_token: str, telegram_chat_id, message: str):
    try:
        if telegram_token is not None:
            bot = telebot.TeleBot(telegram_token) #Definimos el bot
            bot.send_message(telegram_chat_id, message)
    except Exception as e:
        logging.error(f"❌ Error al enviar mensaje a Telegram: {e}", exc_info=True)