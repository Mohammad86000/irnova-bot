# utils/helpers.py - نسخه کامل با توابع جدید
import random
import re
import secrets
from datetime import datetime
from typing import Optional, Dict, Any, Union
import jdatetime
from cryptography.fernet import Fernet
from config import cipher

# ==================== ثابت‌ها ====================
MONTHS = ["فروردین", "اردیبهشت", "خرداد", "تیر", "مرداد", "شهریور", 
          "مهر", "آبان", "آذر", "دی", "بهمن", "اسفند"]

DAYS = ["شنبه", "یکشنبه", "دوشنبه", "سه‌شنبه", "چهارشنبه", "پنجشنبه", "جمعه"]

# ==================== تاریخ و زمان ====================
def get_full_datetime() -> str:
    """دریافت تاریخ و زمان میلادی"""
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

def get_shamsi_date() -> str:
    """دریافت تاریخ شمسی"""
    now = jdatetime.datetime.now()
    return f"{now.day} {MONTHS[now.month-1]} {now.year}"

def get_shamsi_datetime() -> str:
    """دریافت تاریخ و زمان شمسی"""
    now = jdatetime.datetime.now()
    return f"{now.day} {MONTHS[now.month-1]} {now.year} - {now.hour:02d}:{now.minute:02d}"

def get_shamsi_datetime_full() -> str:
    """دریافت تاریخ و زمان کامل شمسی با روز هفته"""
    now = jdatetime.datetime.now()
    day_of_week = DAYS[now.weekday()]
    return f"{day_of_week} {now.day} {MONTHS[now.month-1]} {now.year} - {now.hour:02d}:{now.minute:02d}"

def get_emoji_time() -> str:
    """دریافت سلام بر اساس ساعت روز"""
    hour = datetime.now().hour
    if 5 <= hour < 12:
        return "🌅 صبح بخیر"
    elif 12 <= hour < 17:
        return "☀️ ظهر بخیر"
    elif 17 <= hour < 22:
        return "🌆 عصر بخیر"
    else:
        return "🌙 شب بخیر"

# ==================== فرمت‌کننده‌ها ====================
def format_price(price: Union[int, float]) -> str:
    """فرمت کردن قیمت با جداکننده هزار"""
    return f"{int(price):,}"

def format_phone(phone: str) -> str:
    """فرمت کردن شماره موبایل"""
    phone = re.sub(r'[^0-9]', '', phone)
    if len(phone) == 11:
        return f"{phone[:4]} {phone[4:7]} {phone[7:]}"
    return phone

def generate_order_id() -> str:
    """تولید شناسه سفارش با هش"""
    timestamp = datetime.now().strftime('%y%m%d%H%M')
    random_part = secrets.token_hex(3).upper()
    return f"NO{timestamp}{random_part}"

def generate_discount_code(user_id: int) -> str:
    """تولید کد تخفیف با رمزنگاری"""
    raw = f"{user_id}{secrets.token_hex(4)}"
    return cipher.encrypt(raw.encode()).decode()[:12]

def generate_tracking_code() -> str:
    """تولید کد پیگیری"""
    chars = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"
    return ''.join(secrets.choice(chars) for _ in range(8))

def generate_secure_token(length: int = 16) -> str:
    """تولید توکن امن"""
    return secrets.token_urlsafe(length)

# ==================== اعتبارسنجی ====================
def validate_phone(phone: str) -> bool:
    """اعتبارسنجی شماره موبایل ایران"""
    phone = re.sub(r'[^0-9]', '', phone)
    pattern = r'^09[0-9]{9}$'
    return bool(re.match(pattern, phone))

def validate_amount(amount: str) -> bool:
    """اعتبارسنجی مبلغ"""
    try:
        return int(amount) > 0
    except:
        return False

def validate_discount_code(code: str) -> bool:
    """اعتبارسنجی کد تخفیف"""
    try:
        decoded = cipher.decrypt(code.encode()).decode()
        return bool(re.match(r'^\d+[a-f0-9]+$', decoded))
    except:
        return False

def validate_email(email: str) -> bool:
    """اعتبارسنجی ایمیل"""
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return bool(re.match(pattern, email))

def validate_order_id(order_id: str) -> bool:
    """اعتبارسنجی شناسه سفارش"""
    pattern = r'^NO[0-9a-fA-F]{16}$'
    return bool(re.match(pattern, order_id))

def sanitize_text(text: str, max_length: int = 4000) -> str:
    """پاکسازی متن ورودی"""
    if not text:
        return ""
    # حذف کاراکترهای خطرناک
    forbidden = ['<script', 'javascript:', 'onclick', 'onerror', 'alert(']
    for item in forbidden:
        text = text.replace(item, '')
    # محدودیت طول
    if len(text) > max_length:
        text = text[:max_length]
    return text.strip()

# ==================== تبدیل‌کننده‌ها ====================
def to_rial(toman: int) -> int:
    """تبدیل تومان به ریال"""
    return toman * 10

def to_toman(rial: int) -> int:
    """تبدیل ریال به تومان"""
    return rial // 10

def safe_int(value: Any, default: int = 0) -> int:
    """تبدیل امن به int"""
    try:
        return int(value)
    except (ValueError, TypeError):
        return default

def safe_float(value: Any, default: float = 0.0) -> float:
    """تبدیل امن به float"""
    try:
        return float(value)
    except (ValueError, TypeError):
        return default

def safe_json_parse(value: str, default: Any = None) -> Any:
    """تبدیل امن JSON"""
    import json
    try:
        return json.loads(value)
    except:
        return default

# ==================== متفرقه ====================
def truncate_text(text: str, max_length: int = 100, suffix: str = "...") -> str:
    """برش متن به طول مشخص"""
    if not text:
        return ""
    if len(text) <= max_length:
        return text
    return text[:max_length] + suffix

def extract_numbers(text: str) -> str:
    """استخراج اعداد از متن"""
    return ''.join(re.findall(r'\d+', text))

def get_file_extension(filename: str) -> str:
    """دریافت پسوند فایل"""
    return filename.split('.')[-1].lower() if '.' in filename else ''

def is_image_file(filename: str) -> bool:
    """بررسی اینکه فایل تصویر است"""
    extensions = ['jpg', 'jpeg', 'png', 'gif', 'webp', 'bmp']
    return get_file_extension(filename) in extensions

def is_document_file(filename: str) -> bool:
    """بررسی اینکه فایل سند است"""
    extensions = ['pdf', 'doc', 'docx', 'txt', 'rtf', 'odt']
    return get_file_extension(filename) in extensions

def is_video_file(filename: str) -> bool:
    """بررسی اینکه فایل ویدیو است"""
    extensions = ['mp4', 'avi', 'mkv', 'mov', 'webm']
    return get_file_extension(filename) in extensions

__all__ = [
    'get_full_datetime', 'get_shamsi_date', 'get_shamsi_datetime',
    'get_shamsi_datetime_full', 'get_emoji_time',
    'format_price', 'format_phone', 'generate_order_id',
    'generate_discount_code', 'generate_tracking_code',
    'generate_secure_token', 'validate_phone', 'validate_amount',
    'validate_discount_code', 'validate_email', 'validate_order_id',
    'sanitize_text', 'to_rial', 'to_toman', 'safe_int', 'safe_float',
    'safe_json_parse', 'truncate_text', 'extract_numbers',
    'get_file_extension', 'is_image_file', 'is_document_file', 'is_video_file'
]