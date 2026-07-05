# keyboards/reply.py
from telebot import types

def main_keyboard():
    """کیبورد اصلی ربات"""
    keyboard = types.ReplyKeyboardMarkup(row_width=3, resize_keyboard=True)
    buttons = [
        types.KeyboardButton("💝 سلف و تبچی"),
        types.KeyboardButton("🔥 گیفت استارزی"),
        types.KeyboardButton("📱 شماره مجازی"),
        types.KeyboardButton("👑 پرمیوم"),
        types.KeyboardButton("🔐 کانفیگ اختصاصی"),
        types.KeyboardButton("✨ استارز"),
        types.KeyboardButton("🆘 پشتیبانی"),
        types.KeyboardButton("📊 آمار من"),
        types.KeyboardButton("🎁 تخفیف‌ها")
    ]
    keyboard.add(buttons[0], buttons[1], buttons[2])
    keyboard.add(buttons[3], buttons[4], buttons[5])
    keyboard.add(buttons[6], buttons[7], buttons[8])
    return keyboard

def admin_keyboard():
    """کیبورد مدیریتی برای ادمین"""
    keyboard = types.ReplyKeyboardMarkup(row_width=2, resize_keyboard=True)
    buttons = [
        types.KeyboardButton("📊 داشبورد"),
        types.KeyboardButton("📦 سفارشات"),
        types.KeyboardButton("👥 کاربران"),
        types.KeyboardButton("💰 گزارش مالی"),
        types.KeyboardButton("📢 ارسال همگانی"),
        types.KeyboardButton("⚙️ تنظیمات"),
        types.KeyboardButton("🔙 برگشت به کاربری")
    ]
    keyboard.add(buttons[0], buttons[1])
    keyboard.add(buttons[2], buttons[3])
    keyboard.add(buttons[4], buttons[5])
    keyboard.add(buttons[6])
    return keyboard

def cancel_keyboard():
    """کیبورد لغو عملیات"""
    keyboard = types.ReplyKeyboardMarkup(row_width=1, resize_keyboard=True)
    keyboard.add(types.KeyboardButton("❌ لغو"))
    return keyboard