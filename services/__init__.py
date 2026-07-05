# services/__init__.py
from .products import (
    SERVICES,
    CATEGORIES,
    get_service,
    get_services_by_category,
    get_categories,
    get_category_emoji,
    format_service_message
)

__all__ = [
    'SERVICES',
    'CATEGORIES',
    'get_service',
    'get_services_by_category',
    'get_categories',
    'get_category_emoji',
    'format_service_message'
]