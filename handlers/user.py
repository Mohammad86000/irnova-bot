# handlers/user.py - نسخه اصلاح شده نهایی
import telebot
from telebot import types
from config import ADMIN_IDS, CHANNEL_USERNAME, CHANNEL_LINK
from bot_instance import bot
from utils.redis_manager import get_user_order, get_user_data, set_user_data, clear_user_data
from database import get_session, create_or_update_user, get_user, update_user_activity, add_log, get_user_discounts, get_user_orders, get_user_tickets
from keyboards import main_keyboard, admin_keyboard, membership_keyboard, support_keyboard, back_to_main_keyboard, order_keyboard
from services import SERVICES, get_service, get_services_by_category, get_categories, get_category_emoji, format_service_message
from utils import format_price, generate_order_id, get_shamsi_datetime, get_emoji_time, logger, log_action, require_channel_membership, rate_limit, check_membership, log_info, log_error
from datetime import datetime
import random
from database import Order

# ==================== شروع ربات (اصلاح شده) ====================
@bot.message_handler(commands=['start'])
@log_action("start")
def start_command(message):
    user_id = message.from_user.id
    username = message.from_user.username or "کاربر"
    
    # ثبت کاربر در دیتابیس
    session = None
    try:
        session = get_session()
        user_data_local = {
            'user_id': user_id,
            'username': username,
            'first_name': message.from_user.first_name or '',
            'last_name': message.from_user.last_name or ''
        }
        create_or_update_user(session, user_data_local)
        session.commit()
        
        # بررسی معرفی (اصلاح شده با اعتبارسنجی)
        if len(message.text.split()) > 1:
            try:
                referred_by = int(message.text.split()[1])
                # اعتبارسنجی: کاربر معرف باید وجود داشته باشد و خودش نباشد
                if referred_by != user_id:
                    user = get_user(session, user_id)
                    referrer = get_user(session, referred_by)
                    
                    if user and referrer and not user.referred_by:
                        user.referred_by = referred_by
                        # ثبت معرفی
                        from database import create_referral
                        create_referral(session, referred_by, user_id)
                        session.commit()
                        log_info(f"معرفی جدید: {referred_by} -> {user_id}")
            except ValueError:
                log_error(f"خطا در پردازش معرفی: {message.text}")
            except Exception as e:
                log_error(f"خطا در ثبت معرفی: {e}")
        
    except Exception as e:
        log_error(f"خطا در ثبت کاربر: {e}")
    finally:
        if session:
            session.close()
    
    welcome = f"""
╔══════════════════════════╗
║  ✨ **𝐏𝐢𝐱𝐞𝐥 𝐒𝐭𝐨𝐫𝐞** ✨   ║
╚══════════════════════════╝

━━━━━━━━━━━━━━━━━━━━━━━━
📊 **آمار لحظه‌ای:**
   👥 **کاربران:** {random.randint(80, 120)} نفر
   🕰 **زمان:** {datetime.now().strftime('%H:%M')}
   📆 **تاریخ:** {get_shamsi_datetime()}
━━━━━━━━━━━━━━━━━━━━━━━━

{get_emoji_time()} **{username} عزیز!** 🥰
💚 به خانواده **Ir_Nova** خوش اومدی

🔥 **فیلترشکن پرسرعت، بدون محدودیت** 💪
📢 **کانال ما:** {CHANNEL_USERNAME}
━━━━━━━━━━━━━━━━━━━━━━━━
"""
    
    if not check_membership(bot, user_id):
        bot.reply_to(message, welcome + "\n\n🔴 **برای استفاده از ربات، ابتدا در کانال ما عضو شوید:**", reply_markup=membership_keyboard())
    else:
        bot.reply_to(message, welcome + "\n\n👇 **منوی اصلی:**", reply_markup=main_keyboard())

# ==================== منوی اصلی ====================
@bot.message_handler(commands=['menu'])
@bot.message_handler(func=lambda m: m.text == "🔙 برگشت به منوی اصلی" or m.text == "🏠 منوی اصلی")
@log_action("menu")
def menu_command(message):
    user_id = message.from_user.id
    if message.from_user.id in ADMIN_IDS:
        bot.reply_to(message, "👇 **منوی مدیریت:**", reply_markup=admin_keyboard())
    else:
        bot.reply_to(message, "👇 **منوی اصلی:**", reply_markup=main_keyboard())

# ==================== نمایش دسته‌بندی‌ها ====================
@bot.message_handler(func=lambda m: m.text in ["💝 سلف و تبچی", "🔥 گیفت استارزی", "📱 شماره مجازی", "👑 پرمیوم", "🔐 کانفیگ اختصاصی", "✨ استارز"])
@require_channel_membership(bot)
@rate_limit(limit=3, per=30)
@log_action("category")
def show_category(message):
    category_map = {
        "💝 سلف و تبچی": "سلف و تبچی",
        "🔥 گیفت استارزی": "گیفت استارزی",
        "📱 شماره مجازی": "شماره مجازی",
        "👑 پرمیوم": "پرمیوم",
        "🔐 کانفیگ اختصاصی": "کانفیگ اختصاصی",
        "✨ استارز": "استارز"
    }
    
    category_name = category_map.get(message.text)
    if not category_name:
        return
    
    services = get_services_by_category(category_name)
    if not services:
        bot.reply_to(message, "❌ سرویسی در این دسته موجود نیست!")
        return
    
    emoji = get_category_emoji(category_name)
    
    # ساخت کیبورد محصولات
    keyboard = types.InlineKeyboardMarkup(row_width=1)
    for service in services:
        keyboard.add(
            types.InlineKeyboardButton(
                f"{service['emoji']} {service['name']} - {format_price(service['price'])} تومان",
                callback_data=f"buy_{service['key']}"
            )
        )
    keyboard.add(types.InlineKeyboardButton("🔙 برگشت به منوی اصلی", callback_data="back_to_main"))
    
    msg = f"""
{emoji} **{category_name}**
━━━━━━━━━━━━━━━━━━━━━━━━
📦 **تعداد سرویس‌ها:** {len(services)} مورد
💰 **قیمت‌ها:** از {format_price(min(s['price'] for s in services))} تا {format_price(max(s['price'] for s in services))} تومان
━━━━━━━━━━━━━━━━━━━━━━━━
لطفاً سرویس مورد نظر را انتخاب کنید:
"""
    
    bot.send_message(message.chat.id, msg, reply_markup=keyboard)

# ==================== پشتیبانی ====================
@bot.message_handler(func=lambda m: m.text == "🆘 پشتیبانی")
@log_action("support")
def support_command(message):
    msg = f"""
🆘 **پشتیبانی Ir_Nova**
━━━━━━━━━━━━━━━━━━━━━━━━
📌 **نکات مهم:**
1️⃣ مشکل خود را فارسی توضیح دهید
2️⃣ نام اینترنت و سیستم عامل را بگویید
3️⃣ صبور باشید 🙏
━━━━━━━━━━━━━━━━━━━━━━━━
📢 **کانال ما:** {CHANNEL_USERNAME}
💬 **پشتیبانی:** @Sabznet_Supports

یا می‌توانید از طریق دکمه زیر تیکت ارسال کنید.
"""
    bot.reply_to(message, msg, reply_markup=support_keyboard())

# ==================== آمار کاربر ====================
@bot.message_handler(func=lambda m: m.text == "📊 آمار من")
@require_channel_membership(bot)
@log_action("stats")
def stats_command(message):
    user_id = message.from_user.id
    session = None
    
    try:
        session = get_session()
        user = get_user(session, user_id)
        orders = get_user_orders(session, user_id)
        tickets = get_user_tickets(session, user_id)
        discounts = get_user_discounts(session, user_id)
        
        total_orders = len(orders)
        pending_orders = len([o for o in orders if o.status == 'pending'])
        total_spent = sum(o.final_price for o in orders if o.status in ['approved', 'delivered'])
        open_tickets = len([t for t in tickets if t.status == 'open'])
        
        msg = f"""
📊 **آمار کاربری شما در Ir_Nova**
━━━━━━━━━━━━━━━━━━━━━━━━
👤 **اطلاعات کاربر:**
   • آیدی           `{user_id}`
   • نام            {message.from_user.first_name or ''} {message.from_user.last_name or ''}
   • یوزرنیم        @{message.from_user.username or 'ندارد'}
   • تاریخ عضویت    {user.join_date.strftime('%Y-%m-%d') if user else 'نامشخص'}

📦 **آمار خرید:**
   • تعداد سفارشات        {total_orders}
   • در انتظار تأیید      {pending_orders}
   • مجموع خرید          {format_price(int(total_spent))} تومان

🎁 **تخفیف‌ها:**
   • تعداد کدهای فعال     {len(discounts)}

🎫 **تیکت‌ها:**
   • تیکت‌های باز         {open_tickets}
━━━━━━━━━━━━━━━━━━━━━━━━
⭐️ از همراهی شما متشکریم
"""
        bot.reply_to(message, msg)
        
    except Exception as e:
        log_error(f"خطا در آمار کاربر {user_id}: {e}")
        bot.reply_to(message, "❌ **خطا در دریافت آمار!**")
    finally:
        if session:
            session.close()

# ==================== تخفیف‌ها ====================
@bot.message_handler(func=lambda m: m.text == "🎁 تخفیف‌ها")
@require_channel_membership(bot)
@log_action("discounts")
def discounts_command(message):
    user_id = message.from_user.id
    session = None
    
    try:
        session = get_session()
        discounts = get_user_discounts(session, user_id)
        
        if discounts:
            msg = "🎁 **کدهای تخفیف فعال شما:**\n━━━━━━━━━━━━━━\n"
            for d in discounts:
                msg += f"🔹 کد: `{d.code}`\n   💰 {d.discount_percent}% تخفیف\n   📅 اعتبار تا {d.expiry_date.strftime('%Y-%m-%d')}\n\n"
        else:
            msg = "🎁 **کد تخفیفی ندارید!**\n\nبرای دریافت کد تخفیف، دوستان خود را دعوت کنید.\nاز منوی اصلی گزینه 'دعوت از دوستان' را انتخاب کنید."
        
        bot.reply_to(message, msg)
        
    except Exception as e:
        log_error(f"خطا در نمایش تخفیف‌ها: {e}")
        bot.reply_to(message, "❌ **خطا در دریافت تخفیف‌ها!**")
    finally:
        if session:
            session.close()

# ==================== دعوت از دوستان ====================
@bot.message_handler(func=lambda m: m.text == "👥 دعوت از دوستان")
@require_channel_membership(bot)
@log_action("referral")
def referral_command(message):
    user_id = message.from_user.id
    bot_name = bot.get_me().username
    link = f"https://t.me/{bot_name}?start={user_id}"
    
    session = None
    try:
        session = get_session()
        user = get_user(session, user_id)
        # تعداد معرفی‌ها از دیتابیس
        from database import Referral
        referrals_count = session.query(Referral).filter_by(referrer_id=user_id).count()
        completed = session.query(Referral).filter_by(referrer_id=user_id, status='completed').count()
        
        msg = f"""
👥 **سیستم دعوت از دوستان Ir_Nova**
━━━━━━━━━━━━━━━━━━━━━━━━
🎁 با دعوت هر دوست، **۵٪** تخفیف بگیرید!
💰 پاداش نقدی: ۱۰,۰۰۰ تومان برای هر خرید

🔗 **لینک دعوت اختصاصی شما:**
`{link}`

📊 **آمار دعوت‌های شما:**
   • کلیک‌ها       {referrals_count}
   • خرید موفق    {completed}
   • تخفیف فعلی   ۵٪
━━━━━━━━━━━━━━━━━━━━━━━━
✨ لینک رو برای دوستانت بفرست و تخفیف بگیر!
"""
        bot.reply_to(message, msg)
        
    except Exception as e:
        log_error(f"خطا در نمایش معرفی: {e}")
        bot.reply_to(message, "❌ **خطا در دریافت اطلاعات!**")
    finally:
        if session:
            session.close()

# ==================== راهنما ====================
@bot.message_handler(commands=['help'])
@log_action("help")
def help_command(message):
    msg = f"""
📞 **راهنمای استفاده از ربات Ir_Nova**
━━━━━━━━━━━━━━━━━━━━━━━━
**دستورات قابل استفاده:**

/start       🚀 شروع ربات
/menu        🏠 منوی اصلی
/services    📋 لیست سرویس‌ها
/discount    🎁 کد تخفیف
/referral    👥 دعوت از دوستان
/stats       📊 آمار من
/ticket      🎫 ارسال تیکت
/help        📞 راهنمایی
/channel     📢 کانال ما
━━━━━━━━━━━━━━━━━━━━━━━━
**راهنمای سرویس‌ها:**

💝 سلف و تبچی       سرویس‌های ویژه
🔥 گیفت استارزی     خرید استارز تلگرام
📱 شماره مجازی      خرید شماره مجازی
👑 پرمیوم           سرویس‌های ویژه
🔐 کانفیگ اختصاصی    فیلترشکن شخصی
✨ استارز           خرید استارز
━━━━━━━━━━━━━━━━━━━━━━━━
📢 **کانال ما:** {CHANNEL_USERNAME}
🆘 **پشتیبانی:** @Sabznet_Supports
"""
    bot.reply_to(message, msg)

# ==================== سرویس‌ها ====================
@bot.message_handler(commands=['services'])
@log_action("services")
def services_command(message):
    categories = get_categories()
    msg = "📋 **لیست سرویس‌های Ir_Nova**\n━━━━━━━━━━━━━━━━━━━━━━━━\n"
    
    for cat in categories:
        services = get_services_by_category(cat)
        emoji = get_category_emoji(cat)
        msg += f"\n{emoji} **{cat}**\n"
        for s in services:
            msg += f"   • {s['name']}       {format_price(s['price'])} تومان\n"
    
    msg += "\n━━━━━━━━━━━━━━━━━━━━━━━━\nبرای خرید از منوی اصلی استفاده کنید."
    
    bot.reply_to(message, msg)