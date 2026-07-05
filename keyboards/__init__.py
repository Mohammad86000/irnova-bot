# keyboards/__init__.py
from .reply import main_keyboard, admin_keyboard, cancel_keyboard
from .inline import (
    membership_keyboard,
    back_to_main_keyboard,
    product_keyboard,
    order_keyboard,
    admin_order_keyboard,
    support_keyboard,
    config_send_keyboard,
    admin_dashboard_keyboard,
    confirm_keyboard
)

__all__ = [
    'main_keyboard', 'admin_keyboard', 'cancel_keyboard',
    'membership_keyboard', 'back_to_main_keyboard', 'product_keyboard',
    'order_keyboard', 'admin_order_keyboard', 'support_keyboard',
    'config_send_keyboard', 'admin_dashboard_keyboard', 'confirm_keyboard'
]