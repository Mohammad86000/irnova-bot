# services/products.py
from typing import Dict, List, Optional
from utils import format_price

# ==================== تعریف سرویس‌ها ====================
SERVICES = {
    # ===== سلف و تبچی =====
    "self_id": {
        "key": "self_id",
        "name": "فعالسازی با آیدی",
        "price": 120000,
        "emoji": "💳",
        "category": "سلف و تبچی",
        "description": "فعالسازی سرویس سلف با استفاده از آیدی",
        "stock": 999
    },
    "self_login": {
        "key": "self_login",
        "name": "فعالسازی با ورود",
        "price": 95000,
        "emoji": "📱",
        "category": "سلف و تبچی",
        "description": "فعالسازی سرویس سلف با ورود به اکانت",
        "stock": 999
    },
    
    # ===== گیفت استارزی =====
    "stars_15": {
        "key": "stars_15",
        "name": "15 ★",
        "price": 70000,
        "emoji": "🔥",
        "category": "گیفت استارزی",
        "description": "15 ستاره تلگرام با کیفیت بالا",
        "stock": 999
    },
    "stars_25": {
        "key": "stars_25",
        "name": "25 ★",
        "price": 97000,
        "emoji": "🔥",
        "category": "گیفت استارزی",
        "description": "25 ستاره تلگرام با کیفیت بالا",
        "stock": 999
    },
    "stars_50_gift": {
        "key": "stars_50_gift",
        "name": "50 ★",
        "price": 170000,
        "emoji": "💎",
        "category": "گیفت استارزی",
        "description": "50 ستاره تلگرام با کیفیت بالا",
        "stock": 999
    },
    "stars_100_gift": {
        "key": "stars_100_gift",
        "name": "100 ★",
        "price": 315000,
        "emoji": "🏆",
        "category": "گیفت استارزی",
        "description": "100 ستاره تلگرام با کیفیت بالا",
        "stock": 999
    },
    
    # ===== شماره مجازی =====
    "virtual_fiji": {
        "key": "virtual_fiji",
        "name": "فیجی",
        "price": 300000,
        "emoji": "🇫🇯",
        "category": "شماره مجازی",
        "description": "شماره مجازی کشور فیجی",
        "stock": 999
    },
    "virtual_usa": {
        "key": "virtual_usa",
        "name": "آمریکا",
        "price": 95000,
        "emoji": "🇺🇸",
        "category": "شماره مجازی",
        "description": "شماره مجازی کشور آمریکا",
        "stock": 999
    },
    "virtual_indonesia": {
        "key": "virtual_indonesia",
        "name": "اندونزی",
        "price": 50000,
        "emoji": "🇮🇩",
        "category": "شماره مجازی",
        "description": "شماره مجازی کشور اندونزی",
        "stock": 999
    },
    
    # ===== پرمیوم =====
    "premium_1m": {
        "key": "premium_1m",
        "name": "1 ماهه",
        "price": 850000,
        "emoji": "👑",
        "category": "پرمیوم",
        "description": "سرویس پرمیوم ۱ ماهه با کیفیت بالا",
        "stock": 999
    },
    "premium_3m": {
        "key": "premium_3m",
        "name": "3 ماهه",
        "price": 2250000,
        "emoji": "👑",
        "category": "پرمیوم",
        "description": "سرویس پرمیوم ۳ ماهه با کیفیت بالا",
        "stock": 999
    },
    "premium_6m": {
        "key": "premium_6m",
        "name": "6 ماهه",
        "price": 2900000,
        "emoji": "👑",
        "category": "پرمیوم",
        "description": "سرویس پرمیوم ۶ ماهه با کیفیت بالا",
        "stock": 999
    },
    "premium_12m": {
        "key": "premium_12m",
        "name": "12 ماهه",
        "price": 5200000,
        "emoji": "👑",
        "category": "پرمیوم",
        "description": "سرویس پرمیوم ۱۲ ماهه با کیفیت بالا",
        "stock": 999
    },
    
    # ===== کانفیگ اختصاصی =====
    "vpn_1m": {
        "key": "vpn_1m",
        "name": "1 ماه",
        "price": 75000,
        "emoji": "📡",
        "category": "کانفیگ اختصاصی",
        "description": "کانفیگ اختصاصی ۱ ماهه - بدون محدودیت حجم",
        "stock": 999
    },
    "vpn_3m": {
        "key": "vpn_3m",
        "name": "3 ماه",
        "price": 150000,
        "emoji": "📡",
        "category": "کانفیگ اختصاصی",
        "description": "کانفیگ اختصاصی ۳ ماهه - بدون محدودیت حجم",
        "stock": 999
    },
    "vpn_6m": {
        "key": "vpn_6m",
        "name": "6 ماه",
        "price": 250000,
        "emoji": "📡",
        "category": "کانفیگ اختصاصی",
        "description": "کانفیگ اختصاصی ۶ ماهه - بدون محدودیت حجم",
        "stock": 999
    },
    
    # ===== استارز =====
    "stars_50": {
        "key": "stars_50",
        "name": "50",
        "price": 180000,
        "emoji": "⭐️",
        "category": "استارز",
        "description": "۵۰ ستاره تلگرام",
        "stock": 999
    },
    "stars_75": {
        "key": "stars_75",
        "name": "75",
        "price": 240000,
        "emoji": "⭐️",
        "category": "استارز",
        "description": "۷۵ ستاره تلگرام",
        "stock": 999
    },
    "stars_100": {
        "key": "stars_100",
        "name": "100",
        "price": 320000,
        "emoji": "⭐️",
        "category": "استارز",
        "description": "۱۰۰ ستاره تلگرام",
        "stock": 999
    },
    "stars_150": {
        "key": "stars_150",
        "name": "150",
        "price": 455000,
        "emoji": "⭐️",
        "category": "استارز",
        "description": "۱۵۰ ستاره تلگرام",
        "stock": 999
    },
    "stars_250": {
        "key": "stars_250",
        "name": "250",
        "price": 770000,
        "emoji": "⭐️",
        "category": "استارز",
        "description": "۲۵۰ ستاره تلگرام",
        "stock": 999
    },
    "stars_500": {
        "key": "stars_500",
        "name": "500",
        "price": 1500000,
        "emoji": "⭐️",
        "category": "استارز",
        "description": "۵۰۰ ستاره تلگرام",
        "stock": 999
    }
}

# ==================== دسته‌بندی‌ها ====================
CATEGORIES = {
    "سلف و تبچی": {
        "emoji": "💝",
        "keys": ["self_id", "self_login"]
    },
    "گیفت استارزی": {
        "emoji": "🔥",
        "keys": ["stars_15", "stars_25", "stars_50_gift", "stars_100_gift"]
    },
    "شماره مجازی": {
        "emoji": "📱",
        "keys": ["virtual_fiji", "virtual_usa", "virtual_indonesia"]
    },
    "پرمیوم": {
        "emoji": "👑",
        "keys": ["premium_1m", "premium_3m", "premium_6m", "premium_12m"]
    },
    "کانفیگ اختصاصی": {
        "emoji": "🔐",
        "keys": ["vpn_1m", "vpn_3m", "vpn_6m"]
    },
    "استارز": {
        "emoji": "✨",
        "keys": ["stars_50", "stars_75", "stars_100", "stars_150", "stars_250", "stars_500"]
    }
}

# ==================== توابع کمکی ====================
def get_service(key: str) -> Optional[Dict]:
    """دریافت اطلاعات یک سرویس با کلید"""
    return SERVICES.get(key)

def get_services_by_category(category: str) -> List[Dict]:
    """دریافت لیست سرویس‌های یک دسته"""
    services = []
    for key, service in SERVICES.items():
        if service.get('category') == category:
            services.append(service)
    return services

def get_categories() -> List[str]:
    """دریافت لیست دسته‌بندی‌ها"""
    return list(CATEGORIES.keys())

def get_category_emoji(category: str) -> str:
    """دریافت ایموجی دسته‌بندی"""
    return CATEGORIES.get(category, {}).get('emoji', '📦')

def format_service_message(service: Dict) -> str:
    """فرمت کردن پیام نمایش سرویس"""
    return f"""
{service.get('emoji', '🛒')} **{service['name']}**
━━━━━━━━━━━━━━━━━━━━━━━━
💰 **قیمت:** {format_price(service['price'])} تومان
📂 **دسته:** {service.get('category', 'متفرقه')}
📝 **توضیحات:** {service.get('description', '')}
📦 **موجودی:** {service.get('stock', 0)} عدد
━━━━━━━━━━━━━━━━━━━━━━━━
"""