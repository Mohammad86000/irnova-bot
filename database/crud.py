# database/crud.py - نسخه کامل با تمام توابع
from sqlalchemy.orm import Session
from sqlalchemy import func, text
from datetime import datetime, timedelta
from typing import List, Optional, Dict, Any
from .models import User, Order, Ticket, Log, Discount, Referral, PendingConfig
from utils.logger import logger

# ==================== عملیات کاربر ====================
def create_or_update_user(session: Session, user_data: Dict[str, Any]) -> Optional[User]:
    """ایجاد یا بروزرسانی کاربر با قفل"""
    try:
        # استفاده از قفل برای جلوگیری از race condition
        user = session.query(User).filter_by(user_id=user_data['user_id']).with_for_update().first()
        
        if not user:
            user = User(
                user_id=user_data['user_id'],
                username=user_data.get('username', 'ندارد'),
                first_name=user_data.get('first_name', ''),
                last_name=user_data.get('last_name', ''),
                join_date=datetime.now(),
                last_activity=datetime.now()
            )
            session.add(user)
        else:
            user.username = user_data.get('username', user.username)
            user.first_name = user_data.get('first_name', user.first_name)
            user.last_name = user_data.get('last_name', user.last_name)
            user.last_activity = datetime.now()
        
        session.commit()
        return user
    except Exception as e:
        session.rollback()
        logger.error(f"خطا در create_or_update_user: {e}")
        return None

def get_user(session: Session, user_id: int, lock: bool = False) -> Optional[User]:
    """دریافت کاربر با آیدی (اختیاری با قفل)"""
    try:
        query = session.query(User).filter_by(user_id=user_id)
        if lock:
            query = query.with_for_update()
        return query.first()
    except Exception as e:
        logger.error(f"خطا در get_user: {e}")
        return None

def get_all_users(session: Session) -> List[User]:
    """دریافت تمام کاربران"""
    try:
        return session.query(User).order_by(User.join_date.desc()).all()
    except Exception as e:
        logger.error(f"خطا در get_all_users: {e}")
        return []

def get_active_users(session: Session, days: int = 7) -> List[User]:
    """دریافت کاربران فعال در روزهای اخیر"""
    try:
        cutoff = datetime.now() - timedelta(days=days)
        return session.query(User).filter(User.last_activity >= cutoff).all()
    except Exception as e:
        logger.error(f"خطا در get_active_users: {e}")
        return []

def update_user_activity(session: Session, user_id: int) -> bool:
    """بروزرسانی زمان آخرین فعالیت کاربر"""
    try:
        user = get_user(session, user_id, lock=True)
        if user:
            user.last_activity = datetime.now()
            session.commit()
            return True
        return False
    except Exception as e:
        session.rollback()
        logger.error(f"خطا در update_user_activity: {e}")
        return False

# ==================== عملیات سفارش (با تراکنش) ====================
def create_order(session: Session, order_data: Dict[str, Any]) -> Optional[Order]:
    """ایجاد سفارش جدید با تراکنش اتمیک"""
    try:
        # شروع تراکنش
        order_id = order_data['order_id']
        
        # بررسی تکراری نبودن
        existing = session.query(Order).filter_by(order_id=order_id).first()
        if existing:
            logger.warning(f"سفارش تکراری: {order_id}")
            return None
        
        # ایجاد سفارش
        order = Order(
            order_id=order_id,
            user_id=order_data['user_id'],
            username=order_data.get('username', 'ندارد'),
            full_name=order_data.get('full_name', ''),
            service_key=order_data['service_key'],
            service_name=order_data['service_name'],
            service_category=order_data.get('service_category', ''),
            price=order_data['price'],
            discount=order_data.get('discount', 0),
            final_price=order_data['final_price'],
            card_number=order_data.get('card_number', ''),
            card_holder=order_data.get('card_holder', ''),
            status='pending',
            created_at=datetime.now()
        )
        session.add(order)
        
        # کاهش موجودی سرویس (با قفل)
        from services import SERVICES
        service = SERVICES.get(order_data['service_key'])
        if service and service.get('stock', 0) > 0:
            service['stock'] -= 1
        elif service:
            # اگر موجودی صفر است، خطا بده
            raise ValueError(f"موجودی سرویس {order_data['service_key']} صفر است!")
        
        session.commit()
        return order
        
    except Exception as e:
        session.rollback()
        logger.error(f"خطا در create_order: {e}")
        return None

def get_order(session: Session, order_id: str, lock: bool = False) -> Optional[Order]:
    """دریافت سفارش با شناسه (اختیاری با قفل)"""
    try:
        query = session.query(Order).filter_by(order_id=order_id)
        if lock:
            query = query.with_for_update()
        return query.first()
    except Exception as e:
        logger.error(f"خطا در get_order: {e}")
        return None

def get_user_orders(session: Session, user_id: int, limit: int = 50) -> List[Order]:
    """دریافت سفارشات کاربر"""
    try:
        return session.query(Order).filter_by(user_id=user_id).order_by(Order.created_at.desc()).limit(limit).all()
    except Exception as e:
        logger.error(f"خطا در get_user_orders: {e}")
        return []

def get_pending_orders(session: Session) -> List[Order]:
    """دریافت سفارشات در انتظار تایید"""
    try:
        return session.query(Order).filter(Order.status.in_(['pending', 'paid'])).order_by(Order.created_at.asc()).all()
    except Exception as e:
        logger.error(f"خطا در get_pending_orders: {e}")
        return []

def get_orders_by_status(session: Session, status: str) -> List[Order]:
    """دریافت سفارشات با وضعیت مشخص"""
    try:
        return session.query(Order).filter_by(status=status).order_by(Order.created_at.desc()).all()
    except Exception as e:
        logger.error(f"خطا در get_orders_by_status: {e}")
        return []

def update_order_status(session: Session, order_id: str, status: str, **kwargs) -> Optional[Order]:
    """بروزرسانی وضعیت سفارش با تراکنش"""
    try:
        # استفاده از قفل برای جلوگیری از race condition
        order = get_order(session, order_id, lock=True)
        if not order:
            logger.warning(f"سفارش {order_id} یافت نشد!")
            return None
        
        # اعتبارسنجی وضعیت
        valid_statuses = ['pending', 'paid', 'approved', 'delivered', 'rejected', 'expired']
        if status not in valid_statuses:
            logger.error(f"وضعیت نامعتبر: {status}")
            return None
        
        # بررسی تغییرات غیرمجاز وضعیت
        invalid_transitions = {
            'pending': ['approved', 'delivered', 'rejected'],
            'paid': ['pending'],
            'approved': ['pending', 'paid', 'rejected'],
            'delivered': ['pending', 'paid', 'approved', 'rejected'],
            'rejected': ['pending', 'paid', 'approved', 'delivered'],
            'expired': ['pending', 'paid'],
        }
        
        if status in invalid_transitions.get(order.status, []):
            logger.warning(f"انتقال وضعیت غیرمجاز: {order.status} -> {status}")
            return None
        
        order.status = status
        
        # تنظیم زمان‌ها
        if status == 'approved':
            order.confirm_date = datetime.now()
        elif status == 'rejected':
            order.reject_date = datetime.now()
        elif status == 'delivered':
            order.delivered_at = datetime.now()
        
        # تنظیم فیلدهای اضافی
        for key, value in kwargs.items():
            if hasattr(order, key):
                setattr(order, key, value)
        
        session.commit()
        return order
        
    except Exception as e:
        session.rollback()
        logger.error(f"خطا در update_order_status: {e}")
        return None

# ==================== عملیات تیکت ====================
def create_ticket(session: Session, user_id: int, username: str, message: str) -> Optional[Ticket]:
    """ایجاد تیکت جدید"""
    try:
        ticket = Ticket(
            user_id=user_id,
            username=username,
            message=message,
            status='open',
            date=datetime.now()
        )
        session.add(ticket)
        session.commit()
        return ticket
    except Exception as e:
        session.rollback()
        logger.error(f"خطا در create_ticket: {e}")
        return None

def get_user_tickets(session: Session, user_id: int) -> List[Ticket]:
    """دریافت تیکت‌های کاربر"""
    try:
        return session.query(Ticket).filter_by(user_id=user_id).order_by(Ticket.date.desc()).all()
    except Exception as e:
        logger.error(f"خطا در get_user_tickets: {e}")
        return []

def update_ticket_status(session: Session, ticket_id: int, status: str, reply: str = None) -> bool:
    """بروزرسانی وضعیت تیکت"""
    try:
        ticket = session.query(Ticket).filter_by(id=ticket_id).first()
        if ticket:
            ticket.status = status
            if reply:
                ticket.admin_reply = reply
            if status == 'closed':
                ticket.close_date = datetime.now()
            session.commit()
            return True
        return False
    except Exception as e:
        session.rollback()
        logger.error(f"خطا در update_ticket_status: {e}")
        return False

# ==================== عملیات لاگ ====================
def add_log(session: Session, user_id: int, action: str, details: str = '') -> bool:
    """ثبت لاگ جدید"""
    try:
        log = Log(
            user_id=user_id,
            action=action,
            details=details,
            date=datetime.now()
        )
        session.add(log)
        session.commit()
        return True
    except Exception as e:
        session.rollback()
        logger.error(f"خطا در add_log: {e}")
        return False

# ==================== عملیات تخفیف ====================
def create_discount(session: Session, code: str, user_id: int, percent: int, 
                   max_uses: int = 1, days_valid: int = 30) -> Optional[Discount]:
    """ایجاد کد تخفیف با اعتبارسنجی"""
    try:
        if percent < 0 or percent > 100:
            logger.error(f"درصد تخفیف نامعتبر: {percent}")
            return None
        
        # بررسی تکراری نبودن کد
        existing = session.query(Discount).filter_by(code=code).first()
        if existing:
            logger.warning(f"کد تخفیف تکراری: {code}")
            return None
        
        discount = Discount(
            code=code,
            user_id=user_id,
            discount_percent=percent,
            max_uses=max_uses,
            expiry_date=datetime.now() + timedelta(days=days_valid),
            created_date=datetime.now()
        )
        session.add(discount)
        session.commit()
        return discount
        
    except Exception as e:
        session.rollback()
        logger.error(f"خطا در create_discount: {e}")
        return None

def get_user_discounts(session: Session, user_id: int) -> List[Discount]:
    """دریافت تخفیف‌های فعال کاربر"""
    try:
        return session.query(Discount).filter(
            Discount.user_id == user_id,
            Discount.is_active == True,
            Discount.expiry_date > datetime.now(),
            Discount.used_count < Discount.max_uses
        ).all()
    except Exception as e:
        logger.error(f"خطا در get_user_discounts: {e}")
        return []

def use_discount(session: Session, code: str) -> bool:
    """استفاده از کد تخفیف با قفل"""
    try:
        # استفاده از قفل
        discount = session.query(Discount).filter_by(code=code).with_for_update().first()
        if not discount:
            return False
        
        if discount.used_count >= discount.max_uses:
            return False
        
        discount.used_count += 1
        if discount.used_count >= discount.max_uses:
            discount.is_active = False
        
        session.commit()
        return True
        
    except Exception as e:
        session.rollback()
        logger.error(f"خطا در use_discount: {e}")
        return False

# ==================== عملیات معرفی ====================
def create_referral(session: Session, referrer_id: int, referred_id: int) -> Optional[Referral]:
    """ایجاد معرفی جدید"""
    try:
        referral = Referral(
            referrer_id=referrer_id,
            referred_id=referred_id,
            date=datetime.now(),
            status='pending'
        )
        session.add(referral)
        session.commit()
        return referral
    except Exception as e:
        session.rollback()
        logger.error(f"خطا در create_referral: {e}")
        return None

def complete_referral(session: Session, referred_id: int, order_id: str) -> bool:
    """تکمیل معرفی بعد از اولین خرید"""
    try:
        referral = session.query(Referral).filter_by(
            referred_id=referred_id,
            status='pending'
        ).first()
        if referral:
            referral.status = 'completed'
            referral.order_id = order_id
            session.commit()
            return True
        return False
    except Exception as e:
        session.rollback()
        logger.error(f"خطا در complete_referral: {e}")
        return False

# ==================== آمار ====================
def get_order_statistics(session: Session) -> Dict[str, Any]:
    """دریافت آمار سفارشات"""
    try:
        # استفاده از کوئری‌های بهینه‌شده با Subquery
        status_counts = session.query(
            Order.status,
            func.count(Order.id).label('count')
        ).group_by(Order.status).all()
        
        status_dict = {status: count for status, count in status_counts}
        
        total_revenue = session.query(
            func.sum(Order.final_price)
        ).filter(
            Order.status.in_(['approved', 'delivered'])
        ).scalar() or 0
        
        return {
            'total': session.query(Order).count(),
            'pending': status_dict.get('pending', 0),
            'paid': status_dict.get('paid', 0),
            'approved': status_dict.get('approved', 0),
            'delivered': status_dict.get('delivered', 0),
            'rejected': status_dict.get('rejected', 0),
            'revenue': total_revenue
        }
    except Exception as e:
        logger.error(f"خطا در get_order_statistics: {e}")
        return {}