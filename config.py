# config.py - نسخه نهایی با تنظیمات امنیتی کامل
import os
from dotenv import load_dotenv
from pathlib import Path
from cryptography.fernet import Fernet

# بارگذاری متغیرهای محیطی
load_dotenv()

# ==================== تنظیمات اصلی ====================
ENV = os.getenv('ENV', 'development')

TOKEN = os.getenv('BOT_TOKEN')
if not TOKEN:
    raise ValueError("BOT_TOKEN در فایل .env تنظیم نشده است!")

SUPPORT_ID = int(os.getenv('SUPPORT_ID', 0))
if SUPPORT_ID == 0:
    raise ValueError("SUPPORT_ID در فایل .env تنظیم نشده است!")

CHANNEL_USERNAME = os.getenv('CHANNEL_USERNAME')
if not CHANNEL_USERNAME:
    raise ValueError("CHANNEL_USERNAME در فایل .env تنظیم نشده است!")

CHANNEL_LINK = os.getenv('CHANNEL_LINK')
if not CHANNEL_LINK:
    raise ValueError("CHANNEL_LINK در فایل .env تنظیم نشده است!")

CARD_NUMBER = os.getenv('CARD_NUMBER', '')
CARD_HOLDER = os.getenv('CARD_HOLDER', '')

# ==================== تنظیمات امنیتی ====================
SECRET_KEY = os.getenv('SECRET_KEY')
if not SECRET_KEY and ENV == 'production':
    raise ValueError("SECRET_KEY در محیط production الزامی است!")

# کلید رمزنگاری برای توکن‌ها
ENCRYPTION_KEY = os.getenv('ENCRYPTION_KEY')
if not ENCRYPTION_KEY and ENV == 'production':
    # تولید کلید موقت در صورت نبودن (فقط برای توسعه)
    ENCRYPTION_KEY = Fernet.generate_key().decode()
    print(f"⚠️ کلید رمزنگاری جدید تولید شد: {ENCRYPTION_KEY}")

cipher = Fernet(ENCRYPTION_KEY.encode())

# ==================== تنظیمات دیتابیس ====================
BASE_DIR = Path(__file__).parent
DB_PATH = os.getenv('DB_PATH', '/tmp/ir_nova.db')
DB_ECHO = os.getenv('DB_ECHO', 'False').lower() == 'true'

# تنظیمات Connection Pool
DB_POOL_SIZE = int(os.getenv('DB_POOL_SIZE', 10))
DB_MAX_OVERFLOW = int(os.getenv('DB_MAX_OVERFLOW', 20))

# ==================== تنظیمات Redis ====================
REDIS_CONFIG = {
    'host': os.getenv('REDIS_HOST', 'localhost'),
    'port': int(os.getenv('REDIS_PORT', 6379)),
    'db': int(os.getenv('REDIS_DB', 0)),
    'password': os.getenv('REDIS_PASSWORD', None),
    'decode_responses': True,
    'socket_timeout': 5,
    'socket_connect_timeout': 5,
}

# ==================== تنظیمات ربات ====================
ADMIN_IDS = [SUPPORT_ID]
ITEMS_PER_PAGE = 5
MAX_ORDER_AGE_HOURS = 24
MAX_CONFIG_ITEMS = 10
MAX_FILE_SIZE_MB = 20

# تنظیمات کش
CACHE_TTL = 300  # 5 دقیقه
REDIS_CACHE_TTL = 300

# محدودیت درخواست
RATE_LIMIT_REQUESTS = 5
RATE_LIMIT_PERIOD = 60

# ==================== تنظیمات Sentry ====================
SENTRY_DSN = os.getenv('SENTRY_DSN', '')

# ==================== تنظیمات Webhook ====================
WEBHOOK_URL = os.getenv('WEBHOOK_URL', '')
WEBHOOK_SECRET = os.getenv('WEBHOOK_SECRET', '')

# ==================== پیام‌های سیستمی ====================
ERROR_MESSAGES = {
    'general': "❌ خطای سیستمی رخ داد! لطفاً بعداً تلاش کنید.",
    'db': "❌ خطا در ارتباط با دیتابیس!",
    'redis': "❌ خطا در ارتباط با سرور!",
    'auth': "⛔ شما دسترسی به این بخش ندارید!",
    'membership': "🔴 برای استفاده از این بخش، ابتدا در کانال ما عضو شوید.",
    'rate_limit': "⏳ لطفاً کمی صبر کنید! برای جلوگیری از اسپم، بین هر درخواست حداقل {} ثانیه صبر کنید.",
    'invalid_input': "❌ ورودی نامعتبر! لطفاً دوباره تلاش کنید.",
}

__all__ = [
    'ENV', 'TOKEN', 'SUPPORT_ID', 'CHANNEL_USERNAME', 'CHANNEL_LINK',
    'CARD_NUMBER', 'CARD_HOLDER', 'ADMIN_IDS', 'DB_PATH', 'DB_ECHO',
    'DB_POOL_SIZE', 'DB_MAX_OVERFLOW', 'REDIS_CONFIG', 'CACHE_TTL',
    'RATE_LIMIT_REQUESTS', 'RATE_LIMIT_PERIOD', 'MAX_CONFIG_ITEMS',
    'MAX_FILE_SIZE_MB', 'SECRET_KEY', 'cipher', 'ERROR_MESSAGES',
    'WEBHOOK_URL', 'WEBHOOK_SECRET', 'SENTRY_DSN', 'ENCRYPTION_KEY'
]