# database/__init__.py
from .models import Base, User, Order, Ticket, Log, Discount, Referral, PendingConfig, init_database, get_session
from .crud import *
from contextlib import contextmanager

# ایجاد دیتابیس در اولین بار
_engine = init_database()

# ==================== Context Manager برای مدیریت سشن ====================
@contextmanager
def db_session():
    """مدیریت خودکار سشن دیتابیس"""
    session = get_session()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()

# صادر کردن تمام توابع
__all__ = [
    'Base', 'User', 'Order', 'Ticket', 'Log', 'Discount', 'Referral', 'PendingConfig',
    'init_database', 'get_session', 'db_session',
    'create_or_update_user', 'get_user', 'get_all_users', 'get_active_users', 'update_user_activity',
    'create_order', 'get_order', 'get_user_orders', 'get_pending_orders', 'get_orders_by_status', 'update_order_status',
    'create_ticket', 'get_user_tickets', 'update_ticket_status',
    'add_log',
    'create_discount', 'get_user_discounts', 'use_discount',
    'create_referral', 'complete_referral', 'get_order_statistics'
]