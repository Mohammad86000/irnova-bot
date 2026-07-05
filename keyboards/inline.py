# keyboards/inline.py
from telebot import types
from config import CHANNEL_LINK, CHANNEL_USERNAME
from utils import format_price
from typing import List, Dict, Optional

def membership_keyboard() -> types.InlineKeyboardMarkup:
    """کیبورد بررسی عضویت"""
    keyboard = types.InlineKeyboardMarkup()
    keyboard.add(
        types.InlineKeyboardButton("📢 عضویت در کانال", url=CHANNEL_LINK),
        types.InlineKeyboardButton("✅ عضو شدم", callback_data="check_membership")
    )
    return keyboard

def back_to_main_keyboard() -> types.InlineKeyboardMarkup:
    """کیبورد برگشت به منوی اصلی"""
    keyboard = types.InlineKeyboardMarkup()
    keyboard.add(types.InlineKeyboardButton("🔙 برگشت به منوی اصلی", callback_data="back_to_main"))
    return keyboard

def product_keyboard(products: List[Dict], category: str = None, page: int = 1, total_pages: int = 1) -> types.InlineKeyboardMarkup:
    """کیبورد نمایش محصولات با صفحه‌بندی"""
    keyboard = types.InlineKeyboardMarkup(row_width=1)
    
    for product in products:
        keyboard.add(
            types.InlineKeyboardButton(
                f"{product.get('emoji', '🛒')} {product['name']} - {format_price(product['price'])} تومان",
                callback_data=f"buy_{product['key']}"
            )
        )
    
    if total_pages > 1:
        nav_buttons = []
        if page > 1:
            nav_buttons.append(types.InlineKeyboardButton("⬅️", callback_data=f"page_{category}_{page-1}"))
        nav_buttons.append(types.InlineKeyboardButton(f"{page}/{total_pages}", callback_data="noop"))
        if page < total_pages:
            nav_buttons.append(types.InlineKeyboardButton("➡️", callback_data=f"page_{category}_{page+1}"))
        keyboard.row(*nav_buttons)
    
    keyboard.add(types.InlineKeyboardButton("🔙 برگشت به منوی اصلی", callback_data="back_to_main"))
    return keyboard

def order_keyboard(order_id: str) -> types.InlineKeyboardMarkup:
    """کیبورد عملیات روی سفارش"""
    keyboard = types.InlineKeyboardMarkup(row_width=2)
    keyboard.add(
        types.InlineKeyboardButton("📎 ارسال رسید", callback_data=f"receipt_{order_id}"),
        types.InlineKeyboardButton("❌ لغو", callback_data="cancel")
    )
    return keyboard

def admin_order_keyboard(order_id: str) -> types.InlineKeyboardMarkup:
    """کیبورد مدیریت سفارش برای ادمین"""
    keyboard = types.InlineKeyboardMarkup(row_width=2)
    keyboard.add(
        types.InlineKeyboardButton("✅ تأیید و ارسال", callback_data=f"send_config_{order_id}"),
        types.InlineKeyboardButton("❌ رد کردن", callback_data=f"reject_{order_id}")
    )
    keyboard.add(
        types.InlineKeyboardButton("📝 یادداشت", callback_data=f"note_{order_id}")
    )
    return keyboard

def support_keyboard() -> types.InlineKeyboardMarkup:
    """کیبورد پشتیبانی"""
    keyboard = types.InlineKeyboardMarkup(row_width=1)
    keyboard.add(
        types.InlineKeyboardButton("💬 پیام به پشتیبانی", callback_data="contact_support"),
        types.InlineKeyboardButton("🎫 ارسال تیکت", callback_data="new_ticket"),
        types.InlineKeyboardButton("📖 سوالات متداول", callback_data="faq"),
        types.InlineKeyboardButton("🔙 برگشت به منوی اصلی", callback_data="back_to_main")
    )
    return keyboard

def config_send_keyboard(item_count: int = 0, max_items: int = 10) -> types.InlineKeyboardMarkup:
    """کیبورد ارسال کانفیگ برای ادمین"""
    keyboard = types.InlineKeyboardMarkup(row_width=2)
    
    if item_count > 0:
        keyboard.add(
            types.InlineKeyboardButton("✅ اتمام و ارسال", callback_data="send_all_to_user")
        )
    
    if item_count < max_items:
        keyboard.add(
            types.InlineKeyboardButton("➕ اضافه کردن", callback_data="add_more")
        )
    
    keyboard.add(
        types.InlineKeyboardButton("❌ لغو", callback_data="cancel_send"),
        types.InlineKeyboardButton(f"👀 مشاهده ({item_count})", callback_data="view_items")
    )
    return keyboard

def admin_dashboard_keyboard() -> types.InlineKeyboardMarkup:
    """کیبورد داشبورد ادمین"""
    keyboard = types.InlineKeyboardMarkup(row_width=2)
    keyboard.add(
        types.InlineKeyboardButton("📦 سفارشات", callback_data="admin_orders"),
        types.InlineKeyboardButton("👥 کاربران", callback_data="admin_users")
    )
    keyboard.add(
        types.InlineKeyboardButton("💰 گزارش مالی", callback_data="admin_finance"),
        types.InlineKeyboardButton("🎁 تخفیف‌ها", callback_data="admin_discounts")
    )
    keyboard.add(
        types.InlineKeyboardButton("📢 ارسال همگانی", callback_data="admin_broadcast"),
        types.InlineKeyboardButton("⚙️ تنظیمات", callback_data="admin_settings")
    )
    keyboard.add(
        types.InlineKeyboardButton("🔙 برگشت به منوی اصلی", callback_data="back_to_main")
    )
    return keyboard

def confirm_keyboard(callback_data: str) -> types.InlineKeyboardMarkup:
    """کیبورد تأیید عملیات"""
    keyboard = types.InlineKeyboardMarkup(row_width=2)
    keyboard.add(
        types.InlineKeyboardButton("✅ بله", callback_data=callback_data),
        types.InlineKeyboardButton("❌ نه", callback_data="cancel")
    )
    return keyboard