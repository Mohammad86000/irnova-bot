# handlers/admin.py
import telebot
from telebot import types
from config import TOKEN, ADMIN_IDS
from bot_instance import bot
from database import get_session, get_all_users, get_pending_orders, get_order, update_order_status, add_log, Order
from keyboards import admin_keyboard, admin_dashboard_keyboard, admin_order_keyboard, config_send_keyboard, back_to_main_keyboard
from utils import format_price, get_shamsi_datetime, logger, admin_only
from datetime import datetime

# ==================== دکمه برگشت به کاربری ====================
@bot.message_handler(func=lambda m: m.text == "🔙 برگشت به کاربری")
def back_to_user(message):
    if message.from_user.id in ADMIN_IDS:
        from keyboards import main_keyboard
        bot.reply_to(message, "🔙 برگشت به منوی کاربری:", reply_markup=main_keyboard())

# ==================== داشبورد ادمین ====================
@bot.message_handler(func=lambda m: m.text == "📊 داشبورد")
@admin_only
def admin_dashboard(message):
    session = get_session()
    users = get_all_users(session)
    pending_orders = get_pending_orders(session)
    
    # اصلاح شده با filter
    today = datetime.now().date()
    today_orders = session.query(Order).filter(Order.created_at >= today).all()
    
    session.close()
    
    msg = f"""
📊 **داشبورد مدیریت**
━━━━━━━━━━━━━━━━━━━━━━━━
👥 **کاربران کل:**      {len(users)}
📦 **سفارشات در انتظار:** {len(pending_orders)}
📦 **سفارشات امروز:**    {len(today_orders)}
💰 **درآمد امروز:**     {format_price(int(sum(o.final_price for o in today_orders if o.status in ['approved', 'delivered'])))} تومان
━━━━━━━━━━━━━━━━━━━━━━━━
"""
    bot.reply_to(message, msg, reply_markup=admin_dashboard_keyboard())

# ==================== مدیریت سفارشات ====================
@bot.message_handler(func=lambda m: m.text == "📦 سفارشات")
@admin_only
def admin_orders(message):
    session = get_session()
    pending = get_pending_orders(session)
    session.close()
    
    if not pending:
        bot.reply_to(message, "✅ **هیچ سفارش در انتظاری وجود ندارد!**")
        return
    
    msg = f"📦 **سفارشات در انتظار تأیید:** ({len(pending)} مورد)\n━━━━━━━━━━━━━━━━━━━━━━━━\n"
    for order in pending[:10]:  # فقط 10 تای اول
        msg += f"🆔 {order.order_id} - {order.service_name}\n💰 {format_price(int(order.final_price))} تومان\n👤 @{order.username or 'ندارد'}\n\n"
    
    if len(pending) > 10:
        msg += f"... و {len(pending) - 10} مورد دیگر"
    
    bot.reply_to(message, msg)

# ==================== مدیریت کاربران ====================
@bot.message_handler(func=lambda m: m.text == "👥 کاربران")
@admin_only
def admin_users(message):
    session = get_session()
    users = get_all_users(session)
    session.close()
    
    msg = f"""
👥 **لیست کاربران**
━━━━━━━━━━━━━━━━━━━━━━━━
👤 **تعداد کل کاربران:** {len(users)}
━━━━━━━━━━━━━━━━━━━━━━━━
"""
    # نمایش 10 کاربر آخر
    for user in users[-10:]:
        msg += f"🆔 `{user.user_id}` - @{user.username or 'ندارد'} - {user.total_orders} خرید\n"
    
    if len(users) > 10:
        msg += f"\n... و {len(users) - 10} کاربر دیگر"
    
    bot.reply_to(message, msg)

# ==================== گزارش مالی ====================
@bot.message_handler(func=lambda m: m.text == "💰 گزارش مالی")
@admin_only
def admin_finance(message):
    session = get_session()
    
    # کل فروش
    total_sales = session.query(Order).filter(Order.status.in_(['approved', 'delivered'])).all()
    total_amount = sum(o.final_price for o in total_sales)
    
    # فروش امروز
    today = datetime.now().date()
    today_sales = session.query(Order).filter(
        Order.created_at >= today,
        Order.status.in_(['approved', 'delivered'])
    ).all()
    today_amount = sum(o.final_price for o in today_sales)
    
    # تعداد سفارشات
    total_orders = session.query(Order).count()
    pending_orders = session.query(Order).filter_by(status='paid').count()
    
    session.close()
    
    msg = f"""
💰 **گزارش مالی**
━━━━━━━━━━━━━━━━━━━━━━━━
📊 **فروش کل:**        {format_price(int(total_amount))} تومان
📊 **فروش امروز:**     {format_price(int(today_amount))} تومان
━━━━━━━━━━━━━━━━━━━━━━━━
📦 **تعداد کل سفارشات:** {total_orders}
⏳ **در انتظار تأیید:**  {pending_orders}
━━━━━━━━━━━━━━━━━━━━━━━━
"""
    bot.reply_to(message, msg)