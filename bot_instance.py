# bot_instance.py - نسخه نهایی با Redis
import telebot
from config import TOKEN, ENV
from utils.logger import logger

# ==================== نمونه واحد از ربات ====================
bot = telebot.TeleBot(TOKEN)

# تنظیمات اضافی برای محیط تولید
if ENV == 'production':
    # غیرفعال کردن ارسال خطاهای داخلی
    telebot.logger.setLevel(40)  # ERROR

logger.info("✅ نمونه ربات ایجاد شد")

__all__ = ['bot']