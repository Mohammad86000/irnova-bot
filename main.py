# main.py - نسخه اصلاح شده نهایی با رفع خطاها + Keep-Alive
import time
import sys
import signal
from typing import Optional, Dict, Any
from config import (
    TOKEN, ADMIN_IDS, CHANNEL_USERNAME, CHANNEL_LINK, 
    CARD_NUMBER, CARD_HOLDER, MAX_CONFIG_ITEMS, MAX_FILE_SIZE_MB,
    ENV, WEBHOOK_URL, WEBHOOK_SECRET, SENTRY_DSN, ERROR_MESSAGES
)
from bot_instance import bot
from utils import (
    logger, log_info, log_error, log_warning,
    get_shamsi_datetime, get_shamsi_datetime_full,
    handle_errors, acquire_user_lock, release_user_lock, check_membership
)
from utils.redis_manager import (
    get_user_state, set_user_state, clear_user_state,
    get_user_data, set_user_data, clear_user_data,
    get_user_order, set_user_order, clear_user_order,
    get_cached_membership, cache_membership
)
from handlers import user, admin
import database
from database.models import User, PendingConfig, Order
from database import db_session
from keyboards import cancel_keyboard, main_keyboard, config_send_keyboard
from telebot import types
import threading

# ==================== Keep-Alive ====================
from keep_alive import start_keep_alive

# راه‌اندازی Keep-Alive برای جلوگیری از خوابیدن ربات
start_keep_alive()

# ==================== تنظیمات اولیه ====================
log_info("🚀 راه‌اندازی ربات Ir_Nova...")
log_info(f"📅 زمان شروع: {get_shamsi_datetime_full()}")
log_info(f"🌍 محیط: {ENV}")

# راه‌اندازی Sentry در صورت وجود
if SENTRY_DSN:
    try:
        import sentry_sdk
        sentry_sdk.init(
            dsn=SENTRY_DSN,
            environment=ENV,
            traces_sample_rate=0.1,
        )
        log_info("✅ Sentry راه‌اندازی شد")
    except Exception as e:
        log_error(f"خطا در راه‌اندازی Sentry: {e}")

# حذف Webhook
try:
    bot.remove_webhook()
    log_info("✅ Webhook حذف شد")
except Exception as e:
    log_warning(f"⚠️ خطا در حذف webhook (نادیده گرفته شد): {e}")

# تنظیم Webhook در صورت وجود
if ENV == 'production' and WEBHOOK_URL:
    try:
        bot.set_webhook(
            url=WEBHOOK_URL,
            secret_token=WEBHOOK_SECRET,
            max_connections=100,
            drop_pending_updates=True
        )
        log_info(f"✅ Webhook تنظیم شد: {WEBHOOK_URL}")
    except Exception as e:
        log_error(f"خطا در تنظیم webhook: {e}")

# ==================== تابع تیکت (با مدیریت خطا) ====================
@handle_errors
def ticket_command(message):
    """ارسال تیکت پشتیبانی"""
    user_id = message.from_user.id
    
    # بررسی اینکه کاربر در حالت تیکت نباشد
    if get_user_state(user_id) == 'ticket':
        bot.send_message(message.chat.id, "⏳ شما در حال ارسال تیکت هستید! لطفاً پیام خود را کامل کنید.")
        return
    
    msg = """
🎫 **ارسال تیکت پشتیبانی**

لطفاً مشکل خود را به صورت کامل توضیح دهید:
────────────────────
• نام اینترنت
• سیستم عامل
• برنامه مورد استفاده
• شرح کامل مشکل
────────────────────
"""
    bot.send_message(message.chat.id, msg, reply_markup=cancel_keyboard())
    set_user_state(user_id, 'ticket')
    bot.register_next_step_handler(message, process_ticket)

@handle_errors
def process_ticket(message):
    """پردازش تیکت با مدیریت خطا"""
    user_id = message.from_user.id
    
    # بررسی اینکه کاربر در حالت تیکت است
    if get_user_state(user_id) != 'ticket':
        bot.send_message(message.chat.id, "❌ شما در حالت ارسال تیکت نیستید!", reply_markup=main_keyboard())
        return
    
    if message.text == "❌ لغو":
        bot.send_message(message.chat.id, "❌ عملیات لغو شد.", reply_markup=main_keyboard())
        clear_user_state(user_id)
        return
    
    try:
        from config import SUPPORT_ID
        from database import create_ticket, add_log
        from utils.helpers import sanitize_text
        
        # پاکسازی متن
        clean_text = sanitize_text(message.text)
        if not clean_text:
            bot.send_message(message.chat.id, "❌ متن وارد شده معتبر نیست!", reply_markup=main_keyboard())
            clear_user_state(user_id)
            return
        
        with db_session() as session:
            ticket = create_ticket(session, user_id, message.from_user.username or 'ندارد', clean_text)
            if ticket:
                add_log(session, user_id, 'ticket', f"تیکت جدید: {ticket.id}")
                
                # ارسال به پشتیبانی
                support_msg = f"""
🎫 **تیکت جدید از کاربر**
━━━━━━━━━━━━━━━━━━━━━━━━
🆔 کاربر: `{user_id}`
👤 یوزرنیم: @{message.from_user.username or 'ندارد'}
🆔 تیکت: #{ticket.id}
━━━━━━━━━━━━━━━━━━━━━━━━
📝 **متن تیکت:**
{clean_text}
━━━━━━━━━━━━━━━━━━━━━━━━"""
                
                try:
                    bot.send_message(SUPPORT_ID, support_msg)
                except Exception as e:
                    log_error(f"خطا در ارسال تیکت به پشتیبانی: {e}")
                    add_log(session, user_id, 'ticket_error', f"ارسال به پشتیبانی ناموفق: {e}")
                
                bot.send_message(message.chat.id, f"✅ **تیکت شما با شماره #{ticket.id} ثبت شد.**\nبه زودی پاسخ داده می‌شود.", reply_markup=main_keyboard())
            else:
                bot.send_message(message.chat.id, "❌ **خطا در ثبت تیکت!**\nلطفاً بعداً تلاش کنید.", reply_markup=main_keyboard())
        
    except Exception as e:
        log_error(f"خطا در ایجاد تیکت: {e}")
        bot.send_message(message.chat.id, "❌ **خطا در ثبت تیکت!**\nلطفاً بعداً تلاش کنید.", reply_markup=main_keyboard())
    finally:
        clear_user_state(user_id)

# ==================== هندلر مرکزی Callback (بهبود یافته) ====================
@bot.callback_query_handler(func=lambda call: True)
@handle_errors
def handle_callbacks(call):
    """هندلر مرکزی برای تمام دکمه‌های شیشه‌ای"""
    user_id = call.from_user.id
    data = call.data
    
    log_info(f"Callback از {user_id}: {data}")
    
    # استفاده از قفل برای جلوگیری از race condition
    if not acquire_user_lock(user_id):
        bot.answer_callback_query(call.id, "⏳ لطفاً کمی صبر کنید...")
        return
    
    try:
        # ===== برگشت به منوی اصلی =====
        if data == "back_to_main":
            try:
                bot.delete_message(call.message.chat.id, call.message.message_id)
            except:
                pass
            bot.send_message(call.message.chat.id, "🔙 برگشت به منوی اصلی:", reply_markup=main_keyboard())
            bot.answer_callback_query(call.id)
            return
        
        # ===== بررسی عضویت =====
        if data == "check_membership":
            if check_membership(bot, user_id):
                bot.answer_callback_query(call.id, "✅ عضویت شما تأیید شد! 🎉")
                try:
                    bot.delete_message(call.message.chat.id, call.message.message_id)
                except:
                    pass
                bot.send_message(call.message.chat.id, "✅ **به Ir_Nova خوش اومدی!**", reply_markup=main_keyboard())
            else:
                bot.answer_callback_query(call.id, "❌ شما هنوز عضو کانال نشده‌اید!", show_alert=True)
            return
        
        # ===== خرید محصول =====
        if data.startswith("buy_"):
            handle_buy_callback(call)
            return
        
        # ===== ارسال رسید =====
        if data.startswith("receipt_"):
            handle_receipt_callback(call)
            return
        
        # ===== لغو =====
        if data == "cancel":
            clear_user_order(user_id)
            clear_user_state(user_id)
            try:
                bot.delete_message(call.message.chat.id, call.message.message_id)
            except:
                pass
            bot.send_message(call.message.chat.id, "❌ عملیات لغو شد.", reply_markup=main_keyboard())
            bot.answer_callback_query(call.id)
            return
        
        # ===== پشتیبانی =====
        if data == "new_ticket":
            bot.answer_callback_query(call.id)
            try:
                bot.delete_message(call.message.chat.id, call.message.message_id)
            except:
                pass
            ticket_command(call.message)
            return
        
        if data == "contact_support":
            bot.answer_callback_query(call.id, "💬 در حال باز کردن پشتیبانی...")
            from config import SUPPORT_ID
            bot.send_message(call.message.chat.id, f"💬 **برای ارتباط با پشتیبانی، روی لینک زیر کلیک کنید:**\n\n[👤 پشتیبانی](tg://user?id={SUPPORT_ID})", parse_mode='Markdown')
            return
        
        if data == "faq":
            bot.answer_callback_query(call.id)
            faq_text = """
📖 **سوالات متداول**
━━━━━━━━━━━━━━━━━━━━━━━━

**۱. چگونه خرید کنم؟**
از منوی اصلی محصول مورد نظر را انتخاب کنید و مراحل را طی کنید.

**۲. بعد از پرداخت چه می‌شود؟**
پس از ارسال رسید، تیم پشتیبانی آن را بررسی و کانفیگ را برای شما ارسال می‌کند.

**۳. چقدر زمان می‌برد؟**
معمولاً بین ۵ تا ۳۰ دقیقه بعد از تأیید رسید.

**۴. پشتیبانی دارید؟**
بله، از طریق دکمه پشتیبانی در منوی اصلی.
━━━━━━━━━━━━━━━━━━━━━━━━
"""
            bot.send_message(call.message.chat.id, faq_text)
            return

        # ===== مدیریت ادمین =====
        if data.startswith("send_config_"):
            handle_send_config_callback(call)
            return
        
        if data.startswith("reject_"):
            handle_reject_callback(call)
            return
        
        if data == "send_all_to_user":
            handle_send_all_callback(call)
            return
        
        if data == "add_more":
            if user_id not in ADMIN_IDS:
                bot.answer_callback_query(call.id, "⛔ دسترسی ندارید!")
                return
            
            config_data = get_user_data(user_id).get('sending_config', {})
            item_count = len(config_data.get('items', []))
            
            if item_count >= MAX_CONFIG_ITEMS:
                bot.answer_callback_query(call.id, f"❌ حداکثر {MAX_CONFIG_ITEMS} آیتم مجاز است!")
                return
            
            bot.answer_callback_query(call.id, f"📤 آیتم {item_count + 1} از {MAX_CONFIG_ITEMS} را ارسال کنید")
            return
        
        if data == "view_items":
            if user_id not in ADMIN_IDS:
                bot.answer_callback_query(call.id, "⛔ دسترسی ندارید!")
                return
            
            config_data = get_user_data(user_id).get('sending_config', {})
            items = config_data.get('items', [])
            
            if not items:
                bot.answer_callback_query(call.id, "❌ هیچ آیتمی وجود ندارد!")
                return
            
            text = f"📋 **لیست آیتم‌های آماده ارسال:** ({len(items)} مورد)\n━━━━━━━━━━━━━━━━━━━━\n"
            for i, item in enumerate(items, 1):
                text += f"{i}. {item['type']} - {item.get('time', '')}\n"
            
            try:
                bot.edit_message_text(text, call.message.chat.id, call.message.message_id)
            except:
                bot.send_message(call.message.chat.id, text)
            bot.answer_callback_query(call.id)
            return
        
        if data == "cancel_send":
            if user_id not in ADMIN_IDS:
                bot.answer_callback_query(call.id, "⛔ دسترسی ندارید!")
                return
            
            # پاک کردن داده‌ها
            clear_user_data(user_id)
            clear_user_state(user_id)
            try:
                bot.delete_message(call.message.chat.id, call.message.message_id)
            except:
                pass
            bot.answer_callback_query(call.id, "❌ لغو شد")
            return
        
        # ===== دکمه‌های داشبورد ادمین =====
        if data.startswith("admin_"):
            handle_admin_callback(call)
            return
        
        # ===== دکمه‌های بدون عملیات =====
        if data == "noop":
            bot.answer_callback_query(call.id)
            return
        
        # ===== پاسخ به دکمه‌های ناشناخته =====
        log_warning(f"دکمه ناشناخته از {user_id}: {data}")
        bot.answer_callback_query(call.id, "⚠️ این دکمه فعال نیست!")
        
    finally:
        release_user_lock(user_id)

# ==================== توابع کمکی Callback ====================

def handle_buy_callback(call):
    """پردازش خرید محصول"""
    user_id = call.from_user.id
    data = call.data
    key = data.replace("buy_", "")
    
    from services import get_service
    service = get_service(key)
    
    if not service:
        bot.answer_callback_query(call.id, "❌ سرویس مورد نظر یافت نشد!")
        return
    
    # بررسی موجودی
    if service.get('stock', 0) <= 0:
        bot.answer_callback_query(call.id, "❌ این سرویس به اتمام رسیده است!", show_alert=True)
        return
    
    # بررسی اینکه کاربر سفارش فعال نداشته باشد
    if get_user_order(user_id):
        bot.answer_callback_query(call.id, "⚠️ شما یک سفارش فعال دارید!\nابتدا آن را تکمیل یا لغو کنید.", show_alert=True)
        return
    
    try:
        from database import get_user_discounts, create_order
        from utils.helpers import generate_order_id, format_price
        from config import CARD_NUMBER, CARD_HOLDER
        from keyboards import order_keyboard
        
        with db_session() as session:
            discounts = get_user_discounts(session, user_id)
            discount_percent = discounts[0].discount_percent if discounts else 0
            price = service['price']
            final_price = int(price * (100 - discount_percent) / 100) if discount_percent > 0 else price
            
            order_id = generate_order_id()
            order_data = {
                'order_id': order_id,
                'user_id': user_id,
                'username': call.from_user.username or 'ندارد',
                'full_name': f"{call.from_user.first_name or ''} {call.from_user.last_name or ''}",
                'service_key': key,
                'service_name': service['name'],
                'service_category': service.get('category', ''),
                'price': price,
                'discount': discount_percent,
                'final_price': final_price,
                'card_number': CARD_NUMBER,
                'card_holder': CARD_HOLDER
            }
            order = create_order(session, order_data)
            if not order:
                bot.answer_callback_query(call.id, "❌ خطا در ایجاد سفارش!")
                return
            
            # ذخیره در Redis
            set_user_order(user_id, order_id)
            set_user_state(user_id, 'order')
            
            shamsi_now = get_shamsi_datetime()
            text = f"""
✅ **فاکتور خرید شما ساخته شد!**
━━━━━━━━━━━━━━━━━━━━━━━━
🔹 **شماره فاکتور:**    `{order_id}`
🔹 **محصول:**           {service['emoji']} {service['name']}
🔹 **دسته:**            {service.get('category', '')}
🔹 **مبلغ اصلی:**       {format_price(price)} تومان
🔹 **تخفیف:**           {discount_percent}%
🔹 **مبلغ نهایی:**      {format_price(final_price)} تومان
━━━━━━━━━━━━━━━━━━━━━━━━
💳 **شماره کارت:**      `{CARD_NUMBER}`
👤 **صاحب کارت:**       {CARD_HOLDER}
━━━━━━━━━━━━━━━━━━━━━━━━
📌 لطفاً رسید پرداخت را ارسال کنید
🕰 {shamsi_now}
"""
            
            # حذف پیام قبلی و ارسال پیام جدید
            try:
                bot.delete_message(call.message.chat.id, call.message.message_id)
            except:
                pass
            bot.send_message(call.message.chat.id, text, reply_markup=order_keyboard(order_id))
            bot.answer_callback_query(call.id)
            
    except Exception as e:
        log_error(f"خطا در خرید محصول: {e}")
        bot.answer_callback_query(call.id, "❌ خطا در ایجاد سفارش!")

def handle_receipt_callback(call):
    """پردازش ارسال رسید"""
    user_id = call.from_user.id
    data = call.data
    order_id = data.replace("receipt_", "")
    
    set_user_order(user_id, order_id)
    set_user_state(user_id, 'receipt')
    
    # حذف پیام قبلی و ارسال پیام جدید
    try:
        bot.delete_message(call.message.chat.id, call.message.message_id)
    except:
        pass
    
    bot.send_message(
        call.message.chat.id,
        "📸 **لطفاً تصویر رسید پرداخت را ارسال کنید:**",
        reply_markup=cancel_keyboard()
    )
    bot.answer_callback_query(call.id)

def handle_send_config_callback(call):
    """پردازش ارسال کانفیگ توسط ادمین"""
    user_id = call.from_user.id
    data = call.data
    
    if user_id not in ADMIN_IDS:
        bot.answer_callback_query(call.id, "⛔ دسترسی ندارید!")
        return
    
    order_id = data.replace("send_config_", "")
    
    # اعتبارسنجی سفارش
    try:
        from database import get_order
        
        with db_session() as session:
            order = get_order(session, order_id)
            if not order:
                bot.answer_callback_query(call.id, "❌ سفارش یافت نشد!")
                return
            if order.status != 'paid':
                bot.answer_callback_query(call.id, f"❌ وضعیت سفارش {order.status} است!\nفقط سفارشات پرداخت شده قابل تأیید هستند.")
                return
    except Exception as e:
        log_error(f"خطا در اعتبارسنجی سفارش: {e}")
        bot.answer_callback_query(call.id, "❌ خطا در اعتبارسنجی!")
        return
    
    # ذخیره داده‌ها در Redis
    set_user_data(user_id, {
        'sending_config': {
            'order_id': order_id,
            'items': []
        }
    })
    set_user_state(user_id, 'config')
    
    # حذف پیام قبلی و ارسال پیام جدید
    try:
        bot.delete_message(call.message.chat.id, call.message.message_id)
    except:
        pass
    
    bot.send_message(
        call.message.chat.id,
        "📤 **ارسال کانفیگ به کاربر**\n\n"
        f"لطفاً آیتم‌های مورد نظر را ارسال کنید (حداکثر {MAX_CONFIG_ITEMS} آیتم):\n"
        "• می‌توانید متن، عکس، فایل، ویدیو یا گیف بفرستید\n"
        "• بعد از اتمام، دکمه ارسال را بزنید",
        reply_markup=config_send_keyboard(0, MAX_CONFIG_ITEMS)
    )
    bot.answer_callback_query(call.id, "✅ لطفاً آیتم‌ها را ارسال کنید")

def handle_reject_callback(call):
    """پردازش رد پرداخت توسط ادمین"""
    user_id = call.from_user.id
    data = call.data
    
    if user_id not in ADMIN_IDS:
        bot.answer_callback_query(call.id, "⛔ دسترسی ندارید!")
        return
    
    order_id = data.replace("reject_", "")
    
    try:
        from database import get_order, update_order_status
        from utils.helpers import format_price, get_shamsi_datetime
        
        with db_session() as session:
            order = get_order(session, order_id)
            if order:
                if order.status not in ['paid', 'pending']:
                    bot.answer_callback_query(call.id, f"❌ سفارش در وضعیت {order.status} قابل رد نیست!")
                    return
                
                update_order_status(session, order_id, 'rejected')
                
                # ارسال پیام به کاربر
                try:
                    bot.send_message(
                        order.user_id,
                        f"""
❌ **پرداخت شما رد شد!**
━━━━━━━━━━━━━━━━━━━━
🔹 فاکتور:    `{order_id}`
🔹 محصول:     {order.service_name}
🔹 مبلغ:      {format_price(int(order.final_price))} تومان
━━━━━━━━━━━━━━━━━━━━
🕰 {get_shamsi_datetime()}

لطفاً با پشتیبانی تماس بگیرید.
"""
                    )
                except Exception as e:
                    log_error(f"خطا در ارسال پیام رد به کاربر: {e}")
            
            try:
                bot.delete_message(call.message.chat.id, call.message.message_id)
            except:
                pass
            
            bot.send_message(
                call.message.chat.id,
                f"❌ **پرداخت رد شد**\n\nفاکتور: {order_id}"
            )
            bot.answer_callback_query(call.id, "❌ پرداخت رد شد")
            
    except Exception as e:
        log_error(f"خطا در رد پرداخت: {e}")
        bot.answer_callback_query(call.id, "❌ خطا در رد پرداخت!")

def handle_send_all_callback(call):
    """پردازش ارسال تمام آیتم‌ها به کاربر"""
    user_id = call.from_user.id
    
    if user_id not in ADMIN_IDS:
        bot.answer_callback_query(call.id, "⛔ دسترسی ندارید!")
        return
    
    user_data = get_user_data(user_id)
    config_data = user_data.get('sending_config', {})
    order_id = config_data.get('order_id')
    items = config_data.get('items', [])
    
    if not order_id or not items:
        bot.answer_callback_query(call.id, "❌ چیزی برای ارسال نیست!")
        return
    
    try:
        from database import get_order, update_order_status, add_log, complete_referral
        from utils.helpers import format_price, get_shamsi_datetime
        from config import SUPPORT_ID
        from database.models import User
        
        with db_session() as session:
            order = get_order(session, order_id, lock=True)
            if not order:
                bot.answer_callback_query(call.id, "❌ سفارش یافت نشد!")
                return
            
            customer_id = order.user_id
            
            # بروزرسانی وضعیت سفارش
            update_order_status(session, order_id, 'delivered')
            
            # بروزرسانی آمار کاربر
            user = session.query(User).filter_by(user_id=customer_id).with_for_update().first()
            if user:
                user.total_orders += 1
                user.total_spent += order.final_price
            
            # تکمیل معرفی
            complete_referral(session, customer_id, order_id)
            
            # ارسال پیام به کاربر
            user_text = f"""
✅ **پرداخت شما تأیید شد!**
━━━━━━━━━━━━━━━━━━━━━━━━
🔹 **فاکتور:**    `{order_id}`
🔹 **محصول:**     {order.service_name}
🔹 **مبلغ:**      {format_price(int(order.final_price))} تومان
━━━━━━━━━━━━━━━━━━━━━━━━
🕰 {get_shamsi_datetime()}

🎁 **کانفیگ اختصاصی شما:**
"""
            
            try:
                bot.send_message(customer_id, user_text)
            except Exception as e:
                log_error(f"خطا در ارسال پیام اولیه به کاربر {customer_id}: {e}")
            
            # ارسال آیتم‌ها
            success_count = 0
            for item in items:
                try:
                    if item['type'] == 'text':
                        bot.send_message(customer_id, item['text'])
                        success_count += 1
                    elif item['type'] == 'photo':
                        bot.send_photo(customer_id, item['file_id'], caption=item.get('caption', '✅ کانفیگ شما'))
                        success_count += 1
                    elif item['type'] == 'document':
                        bot.send_document(customer_id, item['file_id'], caption=item.get('caption', '✅ فایل کانفیگ'))
                        success_count += 1
                    elif item['type'] == 'video':
                        bot.send_video(customer_id, item['file_id'], caption=item.get('caption', '✅ ویدیو'))
                        success_count += 1
                    elif item['type'] == 'animation':
                        bot.send_animation(customer_id, item['file_id'], caption=item.get('caption', '✅ گیف'))
                        success_count += 1
                except Exception as e:
                    log_error(f"خطا در ارسال {item['type']} به کاربر {customer_id}: {e}")
            
            try:
                bot.send_message(customer_id, "✅ **تمام آیتم‌ها با موفقیت ارسال شد.**\nاز خرید شما متشکریم 🙏")
            except:
                pass
            
            # گزارش به ادمین
            report = f"""
✅ **ارسال با موفقیت انجام شد!**
━━━━━━━━━━━━━━━━━━━━━━━━
📦 تعداد آیتم‌ها: {len(items)}
✅ موفق: {success_count}
━━━━━━━━━━━━━━━━━━━━━━━━
👤 **کاربر:**    `{customer_id}`
📦 **فاکتور:**   `{order_id}`
💰 **مبلغ:**     {format_price(int(order.final_price))} تومان
🕰 **زمان:**     {get_shamsi_datetime()}
"""
            
            try:
                bot.delete_message(call.message.chat.id, call.message.message_id)
            except:
                pass
            bot.send_message(call.message.chat.id, report)
            
            # پاک کردن داده‌ها
            clear_user_data(user_id)
            clear_user_state(user_id)
            bot.answer_callback_query(call.id, "✅ ارسال شد!")
            
    except Exception as e:
        log_error(f"خطا در ارسال کانفیگ: {e}")
        bot.answer_callback_query(call.id, "❌ خطا در ارسال!")

def handle_admin_callback(call):
    """پردازش دکمه‌های مدیریتی"""
    user_id = call.from_user.id
    data = call.data
    
    if user_id not in ADMIN_IDS:
        bot.answer_callback_query(call.id, "⛔ دسترسی ندارید!")
        return
    
    action = data.replace("admin_", "")
    
    try:
        from database import get_pending_orders, get_all_users, Order, get_orders_by_status
        from utils.helpers import format_price
        from datetime import datetime, timedelta
        
        if action == "orders":
            with db_session() as session:
                pending = get_pending_orders(session)
                
                if not pending:
                    bot.answer_callback_query(call.id, "✅ هیچ سفارش در انتظاری وجود ندارد!")
                    return
                
                msg = f"📦 **سفارشات در انتظار تأیید:** ({len(pending)} مورد)\n━━━━━━━━━━━━━━━━━━━━━━━━\n"
                for order in pending[:10]:
                    msg += f"🆔 {order.order_id} - {order.service_name}\n💰 {format_price(int(order.final_price))} تومان\n👤 @{order.username or 'ندارد'}\n\n"
                
                if len(pending) > 10:
                    msg += f"... و {len(pending) - 10} مورد دیگر"
                
                bot.send_message(call.message.chat.id, msg)
                bot.answer_callback_query(call.id)
                
        elif action == "users":
            with db_session() as session:
                users = get_all_users(session)
                
                today = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
                active = session.query(User).filter(User.last_activity >= today).count()
                
                msg = f"""
👥 **آمار کاربران**
━━━━━━━━━━━━━━━━━━━━━━━━
👤 **تعداد کل:**    {len(users)}
🟢 **فعال امروز:**  {active}
━━━━━━━━━━━━━━━━━━━━━━━━
"""
                for user in users[-10:]:
                    msg += f"🆔 `{user.user_id}` - @{user.username or 'ندارد'} - {user.total_orders} خرید\n"
                
                if len(users) > 10:
                    msg += f"\n... و {len(users) - 10} کاربر دیگر"
                
                bot.send_message(call.message.chat.id, msg)
                bot.answer_callback_query(call.id)
                
        elif action == "finance":
            with db_session() as session:
                # فروش کل
                total_sales = session.query(Order).filter(Order.status.in_(['approved', 'delivered'])).all()
                total_amount = sum(o.final_price for o in total_sales)
                
                # فروش امروز
                today_start = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
                today_sales = session.query(Order).filter(
                    Order.created_at >= today_start,
                    Order.status.in_(['approved', 'delivered'])
                ).all()
                today_amount = sum(o.final_price for o in today_sales)
                
                # فروش این ماه
                month_start = datetime.now().replace(day=1, hour=0, minute=0, second=0, microsecond=0)
                month_sales = session.query(Order).filter(
                    Order.created_at >= month_start,
                    Order.status.in_(['approved', 'delivered'])
                ).all()
                month_amount = sum(o.final_price for o in month_sales)
                
                msg = f"""
💰 **گزارش مالی**
━━━━━━━━━━━━━━━━━━━━━━━━
📊 **فروش کل:**      {format_price(int(total_amount))} تومان
📊 **فروش امروز:**   {format_price(int(today_amount))} تومان
📊 **فروش این ماه:** {format_price(int(month_amount))} تومان
━━━━━━━━━━━━━━━━━━━━━━━━
"""
                bot.send_message(call.message.chat.id, msg)
                bot.answer_callback_query(call.id)
                
        else:
            bot.answer_callback_query(call.id, "⚠️ این بخش در حال توسعه است!")
            
    except Exception as e:
        log_error(f"خطا در بخش ادمین {action}: {e}")
        bot.answer_callback_query(call.id, "❌ خطا!")

# ==================== دریافت رسید از کاربر ====================
@bot.message_handler(content_types=['photo'])
@handle_errors
def handle_receipt(message):
    """دریافت تصویر رسید از کاربر با مدیریت خطا"""
    user_id = message.from_user.id
    
    # بررسی اینکه کاربر در حالت ارسال رسید است
    if get_user_state(user_id) != 'receipt':
        bot.send_message(message.chat.id, "❌ لطفاً ابتدا یک سرویس انتخاب کنید و فاکتور دریافت کنید.")
        return
    
    order_id = get_user_order(user_id)
    if not order_id:
        bot.send_message(message.chat.id, "❌ لطفاً ابتدا یک سرویس انتخاب کنید و فاکتور دریافت کنید.")
        clear_user_state(user_id)
        return
    
    try:
        from database import get_order, update_order_status, add_log
        from config import SUPPORT_ID
        from keyboards import admin_order_keyboard
        from utils.helpers import format_price, get_shamsi_datetime
        
        with db_session() as session:
            order = get_order(session, order_id, lock=True)
            if not order:
                bot.send_message(message.chat.id, "❌ سفارش یافت نشد!")
                clear_user_state(user_id)
                clear_user_order(user_id)
                return
            
            if order.status != 'pending':
                bot.send_message(message.chat.id, f"❌ وضعیت سفارش شما {order.status} است!\nامکان ارسال رسید وجود ندارد.")
                clear_user_state(user_id)
                clear_user_order(user_id)
                return
            
            photo_id = message.photo[-1].file_id
            
            # بروزرسانی وضعیت
            update_order_status(session, order_id, 'paid', payment_proof=photo_id)
            add_log(session, user_id, 'receipt_sent', f"رسید سفارش {order_id} ارسال شد")
            
            # پاک کردن از Redis
            clear_user_order(user_id)
            clear_user_state(user_id)
            
            # ارسال به پشتیبانی
            caption = f"""
📸 **رسید جدید دریافت شد**
━━━━━━━━━━━━━━━━━━━━━━━━
💳 **فاکتور:**    `{order_id}`
🛒 **محصول:**     {order.service_name}
💰 **قیمت:**      {format_price(int(order.price))} تومان
🎁 **تخفیف:**     {order.discount}%
💵 **نهایی:**     {format_price(int(order.final_price))} تومان
━━━━━━━━━━━━━━━━━━━━━━━━
👤 **خریدار:**    @{message.from_user.username or 'ندارد'}
📝 **نام:**       {message.from_user.first_name or ''} {message.from_user.last_name or ''}
🆔 **آیدی:**      `{user_id}`
🕰 **زمان:**      {get_shamsi_datetime()}
"""
            
            try:
                bot.send_photo(SUPPORT_ID, photo_id, caption=caption, reply_markup=admin_order_keyboard(order_id))
                bot.send_message(message.chat.id, "✅ **رسید دریافت شد!**\n\nپس از تأیید پشتیبانی، کانفیگ برای شما ارسال خواهد شد.\nاز صبوری شما متشکریم 🙏")
            except Exception as e:
                log_error(f"خطا در ارسال رسید به پشتیبانی: {e}")
                bot.send_message(message.chat.id, "⚠️ **خطا در ارتباط با پشتیبانی!**\n\nلطفاً بعداً تلاش کنید.")
            
    except Exception as e:
        log_error(f"خطا در دریافت رسید: {e}")
        bot.send_message(message.chat.id, "❌ **خطا در پردازش رسید!**")
        clear_user_state(user_id)
        clear_user_order(user_id)

# ==================== دریافت آیتم‌های کانفیگ از ادمین (اصلاح شده) ====================
@bot.message_handler(func=lambda m: m.from_user.id in ADMIN_IDS and get_user_data(m.from_user.id).get('sending_config') is not None)
@handle_errors
def receive_config_items(message):
    """دریافت آیتم‌های کانفیگ از ادمین با اعتبارسنجی"""
    user_id = message.from_user.id
    user_data = get_user_data(user_id)
    config_data = user_data.get('sending_config', {})
    items = config_data.get('items', [])
    
    # بررسی اینکه کاربر در حالت ارسال کانفیگ است
    if get_user_state(user_id) != 'config':
        bot.send_message(message.chat.id, "❌ شما در حالت ارسال کانفیگ نیستید!")
        return
    
    # بررسی تعداد آیتم‌ها
    if len(items) >= MAX_CONFIG_ITEMS:
        bot.send_message(message.chat.id, f"❌ حداکثر {MAX_CONFIG_ITEMS} آیتم مجاز است!\nلطفاً دکمه ارسال را بزنید.")
        return
    
    # اعتبارسنجی نوع فایل
    from utils.helpers import sanitize_text
    allowed_types = ['text', 'photo', 'document', 'video', 'animation']
    if message.content_type not in allowed_types:
        bot.send_message(message.chat.id, "❌ این نوع فایل پشتیبانی نمی‌شود! فقط متن، عکس، فایل، ویدیو و گیف.")
        return
    
    # اعتبارسنجی حجم فایل
    max_size = MAX_FILE_SIZE_MB * 1024 * 1024
    if message.content_type in ['document', 'video', 'animation']:
        file_obj = getattr(message, message.content_type)
        if hasattr(file_obj, 'file_size') and file_obj.file_size > max_size:
            bot.send_message(
                message.chat.id, 
                f"❌ حجم فایل بیشتر از {MAX_FILE_SIZE_MB} مگابایت است!\n"
                f"حجم: {file_obj.file_size // (1024*1024)} مگابایت"
            )
            return
    
    item = {
        'type': message.content_type,
        'time': get_shamsi_datetime()
    }
    
    if message.content_type == 'photo':
        item['file_id'] = message.photo[-1].file_id
        item['caption'] = sanitize_text(message.caption or "✅ کانفیگ شما")
        reply_text = "📸 عکس"
    elif message.content_type == 'text':
        clean_text = sanitize_text(message.text)
        if len(clean_text) > 4000:
            bot.send_message(message.chat.id, "❌ متن خیلی طولانی است! حداکثر ۴۰۰۰ کاراکتر.")
            return
        item['text'] = clean_text
        reply_text = "📝 متن"
    elif message.content_type == 'document':
        item['file_id'] = message.document.file_id
        item['caption'] = sanitize_text(message.caption or "✅ فایل کانفیگ")
        item['file_name'] = message.document.file_name
        reply_text = "📎 فایل"
    elif message.content_type == 'video':
        item['file_id'] = message.video.file_id
        item['caption'] = sanitize_text(message.caption or "✅ ویدیو")
        reply_text = "🎥 ویدیو"
    elif message.content_type == 'animation':
        item['file_id'] = message.animation.file_id
        item['caption'] = sanitize_text(message.caption or "✅ گیف")
        reply_text = "🎞️ گیف"
    
    config_data['items'].append(item)
    
    # بروزرسانی داده‌ها در Redis
    set_user_data(user_id, {'sending_config': config_data})
    
    # بروزرسانی دیتابیس
    try:
        with db_session() as session:
            pending = session.query(PendingConfig).filter_by(order_id=config_data['order_id']).first()
            if pending:
                pending.items_count = len(config_data['items'])
    except Exception as e:
        log_error(f"خطا در بروزرسانی PendingConfig: {e}")
    
    # نمایش پیام تأیید
    remaining = MAX_CONFIG_ITEMS - len(config_data['items'])
    bot.send_message(
        message.chat.id,
        f"✅ **{reply_text} اضافه شد!**\n\n"
        f"📦 تعداد آیتم‌ها: {len(config_data['items'])}\n"
        f"📭 باقی‌مانده: {remaining} آیتم",
        reply_markup=config_send_keyboard(len(config_data['items']), MAX_CONFIG_ITEMS)
    )

# ==================== اجرای ربات ====================
def signal_handler(sig, frame):
    """مدیریت سیگنال‌های خروج"""
    log_info("🛑 دریافت سیگنال خروج...")
    sys.exit(0)

signal.signal(signal.SIGINT, signal_handler)
signal.signal(signal.SIGTERM, signal_handler)

if __name__ == "__main__":
    print("="*60)
    print("🤖 **ربات Ir_Nova با موفقیت روشن شد!**")
    print("="*60)
    print(f"🌍 **محیط:** {ENV}")
    print(f"👤 **پشتیبانی:** {ADMIN_IDS[0] if ADMIN_IDS else 'تنظیم نشده'}")
    print(f"📢 **کانال:** {CHANNEL_USERNAME}")
    print(f"💳 **کارت:** {CARD_NUMBER} - {CARD_HOLDER}")
    print(f"⏰ **زمان:** {get_shamsi_datetime_full()}")
    print(f"📦 **حداکثر آیتم کانفیگ:** {MAX_CONFIG_ITEMS}")
    print(f"📁 **حداکثر حجم فایل:** {MAX_FILE_SIZE_MB} مگابایت")
    print("="*60)
    
    if ENV == 'production' and WEBHOOK_URL:
        # در حالت production با Webhook
        try:
            print("✅ ربات در حالت Webhook اجرا می‌شود")
            print(f"📡 Webhook URL: {WEBHOOK_URL}")
            
            # جلوگیری از خروج
            while True:
                time.sleep(60)
                
        except KeyboardInterrupt:
            print("\n🛑 ربات متوقف شد.")
            sys.exit(0)
    else:
        # در حالت development با polling
        retry_count = 0
        max_retries = 10
        
        while True:
            try:
                print("🔄 شروع polling...")
                bot.infinity_polling(timeout=120, long_polling_timeout=120, skip_pending=True)
            except KeyboardInterrupt:
                print("\n🛑 ربات متوقف شد.")
                sys.exit(0)
            except Exception as e:
                retry_count += 1
                log_error(f"خطا در ربات (تلاش {retry_count}): {e}")
                print(f"❌ **خطا:** {e}")
                
                if retry_count >= max_retries:
                    print(f"❌ بیش از {max_retries} خطای متوالی! خروج...")
                    sys.exit(1)
                
                wait_time = min(5 + retry_count * 2, 60)
                print(f"🔄 **تلاش مجدد در {wait_time} ثانیه...**")
                time.sleep(wait_time)