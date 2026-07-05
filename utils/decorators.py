# utils/decorators.py - نسخه اصلاح شده کامل
from functools import wraps
from telebot import types
from config import (
    ADMIN_IDS, CHANNEL_LINK, CHANNEL_USERNAME, 
    RATE_LIMIT_REQUESTS, RATE_LIMIT_PERIOD,
    ERROR_MESSAGES
)
from typing import Callable, Any, Dict
import time
from utils.logger import logger
from utils.redis_manager import (
    redis_manager, get_user_state, set_user_state,
    get_cached_membership, cache_membership, acquire_user_lock, release_user_lock
)
import database as db
from bot_instance import bot  # اضافه شد

# ==================== تابع بررسی عضویت (اضافه شد) ====================
def check_membership(bot, user_id: int) -> bool:
    """بررسی عضویت کاربر در کانال با کش"""
    # بررسی کش
    cached = get_cached_membership(user_id)
    if cached is not None:
        return cached
    
    try:
        status = bot.get_chat_member(CHANNEL_USERNAME, user_id).status
        is_member = status in ['member', 'administrator', 'creator']
        cache_membership(user_id, is_member)
        return is_member
    except Exception as e:
        logger.error(f"خطا در check_membership: {e}")
        return False

# ==================== قفل‌های کاربر با Redis ====================
def get_user_lock(user_id: int):
    """دریافت قفل مخصوص هر کاربر برای جلوگیری از race condition"""
    lock_key = f"lock:{user_id}"
    return redis_manager.get(lock_key, default=False)

# ==================== دکوریتور بررسی عضویت ====================
def require_channel_membership(bot_instance):
    """دکوریتور برای بررسی عضویت در کانال با کش"""
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(message, *args, **kwargs):
            user_id = message.from_user.id
            
            # استفاده از قفل برای جلوگیری از race condition
            if not acquire_user_lock(user_id):
                bot_instance.reply_to(message, "⏳ لطفاً کمی صبر کنید...")
                return
            
            try:
                # بررسی کش
                cached = get_cached_membership(user_id)
                if cached is not None:
                    if cached:
                        return func(message, *args, **kwargs)
                    else:
                        send_membership_required(bot_instance, message)
                        return
                
                # بررسی از تلگرام
                try:
                    status = bot_instance.get_chat_member(CHANNEL_USERNAME, user_id).status
                    is_member = status in ['member', 'administrator', 'creator']
                    
                    # کش کردن نتیجه
                    cache_membership(user_id, is_member)
                    
                    # بروزرسانی دیتابیس
                    with db.db_session() as session:
                        user = db.get_user(session, user_id)
                        if user:
                            user.is_member = is_member
                    
                    if is_member:
                        return func(message, *args, **kwargs)
                    else:
                        send_membership_required(bot_instance, message)
                        
                except Exception as e:
                    logger.error(f"⚠️ خطا در بررسی عضویت کاربر {user_id}: {e}")
                    # در صورت خطا، از دیتابیس بخوانیم
                    try:
                        with db.db_session() as session:
                            user = db.get_user(session, user_id)
                            if user and user.is_member:
                                return func(message, *args, **kwargs)
                            else:
                                send_membership_required(bot_instance, message)
                    except Exception as db_error:
                        logger.error(f"خطا در خواندن دیتابیس: {db_error}")
                        send_membership_required(bot_instance, message)
                
            finally:
                release_user_lock(user_id)
            
            return
        return wrapper
    return decorator

def send_membership_required(bot_instance, message):
    """ارسال پیام عضویت اجباری"""
    keyboard = types.InlineKeyboardMarkup()
    keyboard.add(
        types.InlineKeyboardButton("📢 عضویت در کانال", url=CHANNEL_LINK),
        types.InlineKeyboardButton("✅ عضو شدم", callback_data="check_membership")
    )
    bot_instance.send_message(
        message.chat.id,
        f"{ERROR_MESSAGES['membership']}\n\n{CHANNEL_USERNAME}",
        reply_markup=keyboard
    )

# ==================== دکوریتور بررسی ادمین ====================
def admin_only(func: Callable) -> Callable:
    """دکوریتور برای محدودیت دسترسی ادمین"""
    @wraps(func)
    def wrapper(message, *args, **kwargs):
        if message.from_user.id not in ADMIN_IDS:
            # استفاده از bot نمونه سراسری
            bot.reply_to(message, ERROR_MESSAGES['auth'])
            return
        return func(message, *args, **kwargs)
    return wrapper

# ==================== دکوریتور محدودیت درخواست (با Redis) ====================
def rate_limit(limit: int = RATE_LIMIT_REQUESTS, per: int = RATE_LIMIT_PERIOD):
    """محدودیت تعداد درخواست در ثانیه با Redis"""
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(message, *args, **kwargs):
            user_id = message.from_user.id
            key = f"rate_limit:{user_id}"
            
            try:
                # دریافت تعداد درخواست‌ها
                count = redis_manager.increment(key, 1, per)
                
                if count > limit:
                    # استفاده از bot نمونه سراسری
                    wait_time = per // limit
                    bot.reply_to(
                        message, 
                        ERROR_MESSAGES['rate_limit'].format(wait_time)
                    )
                    return
                
                return func(message, *args, **kwargs)
                
            except Exception as e:
                logger.error(f"خطا در rate_limit: {e}")
                # در صورت خطا، اجازه اجرا داده می‌شود
                return func(message, *args, **kwargs)
        return wrapper
    return decorator

# ==================== دکوریتور ثبت لاگ ====================
def log_action(action: str):
    """دکوریتور برای ثبت لاگ فعالیت‌ها"""
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(message, *args, **kwargs):
            user_id = message.from_user.id
            try:
                with db.db_session() as session:
                    db.add_log(session, user_id, action, f"دستور: {message.text}")
            except Exception as e:
                logger.error(f"خطا در ثبت لاگ [{action}]: {e}")
            
            return func(message, *args, **kwargs)
        return wrapper
    return decorator

# ==================== دکوریتور مدیریت خطا (بهبود یافته) ====================
def handle_errors(func: Callable) -> Callable:
    """دکوریتور برای مدیریت یکپارچه خطاها با بازیابی وضعیت"""
    @wraps(func)
    def wrapper(message, *args, **kwargs):
        user_id = message.from_user.id
        
        try:
            return func(message, *args, **kwargs)
            
        except Exception as e:
            logger.error(f"خطا در {func.__name__}: {e}", exc_info=True)
            
            # بازیابی وضعیت کاربر
            try:
                from utils.redis_manager import clear_user_state, clear_user_order
                clear_user_state(user_id)
                clear_user_order(user_id)
            except Exception as cleanup_error:
                logger.error(f"خطا در پاکسازی وضعیت: {cleanup_error}")
            
            # ارسال پیام خطا
            try:
                # استفاده از bot نمونه سراسری
                bot.reply_to(
                    message, 
                    ERROR_MESSAGES['general']
                )
            except:
                pass
            
            # ارسال به Sentry در صورت وجود
            try:
                from config import SENTRY_DSN
                if SENTRY_DSN:
                    import sentry_sdk
                    sentry_sdk.capture_exception(e)
            except:
                pass
            
            return
    return wrapper

# ==================== دکوریتور با سشن ====================
def with_db_session(func: Callable) -> Callable:
    """دکوریتور برای مدیریت خودکار سشن دیتابیس"""
    @wraps(func)
    def wrapper(*args, **kwargs):
        with db.db_session() as session:
            return func(*args, session=session, **kwargs)
    return wrapper

# ==================== دکوریتور اعتبارسنجی ورودی ====================
def validate_input(validator_func: Callable, error_message: str = ERROR_MESSAGES['invalid_input']):
    """دکوریتور برای اعتبارسنجی ورودی کاربر"""
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(message, *args, **kwargs):
            if not validator_func(message.text):
                # استفاده از bot نمونه سراسری
                bot.reply_to(message, error_message)
                return
            return func(message, *args, **kwargs)
        return wrapper
    return decorator

__all__ = [
    'check_membership',
    'get_user_lock', 'acquire_user_lock', 'release_user_lock',
    'require_channel_membership', 'admin_only', 'rate_limit',
    'log_action', 'handle_errors', 'with_db_session', 'validate_input'
]