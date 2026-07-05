# utils/logger.py - نسخه نهایی با پشتیبانی از چرخش لاگ
import logging
import os
from logging.handlers import RotatingFileHandler
from datetime import datetime
from config import DB_PATH

# تنظیمات لاگینگ
LOG_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'logs')
LOG_FILE = os.path.join(LOG_DIR, 'bot.log')
ERROR_LOG_FILE = os.path.join(LOG_DIR, 'error.log')
MAX_LOG_SIZE = 10 * 1024 * 1024  # 10 مگابایت
BACKUP_COUNT = 5

def setup_logger():
    """راه‌اندازی سیستم لاگینگ با چرخش فایل"""
    # اطمینان از وجود پوشه logs
    os.makedirs(LOG_DIR, exist_ok=True)
    
    # تنظیم logger اصلی
    logger = logging.getLogger('IrNovaBot')
    logger.setLevel(logging.DEBUG)
    
    # جلوگیری از اضافه شدن هندلرهای تکراری
    if logger.handlers:
        return logger
    
    # فرمت لاگ
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    
    # لاگ در فایل اصلی با چرخش
    file_handler = RotatingFileHandler(
        LOG_FILE, 
        maxBytes=MAX_LOG_SIZE, 
        backupCount=BACKUP_COUNT,
        encoding='utf-8'
    )
    file_handler.setLevel(logging.INFO)
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)
    
    # لاگ خطاها در فایل جداگانه با چرخش
    error_handler = RotatingFileHandler(
        ERROR_LOG_FILE, 
        maxBytes=MAX_LOG_SIZE, 
        backupCount=BACKUP_COUNT,
        encoding='utf-8'
    )
    error_handler.setLevel(logging.ERROR)
    error_handler.setFormatter(formatter)
    logger.addHandler(error_handler)
    
    # لاگ در کنسول
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)
    
    return logger

# ایجاد logger
logger = setup_logger()

def log_info(message: str):
    """ثبت لاگ اطلاعات"""
    logger.info(message)

def log_error(message: str):
    """ثبت لاگ خطا"""
    logger.error(message)

def log_warning(message: str):
    """ثبت لاگ هشدار"""
    logger.warning(message)

def log_debug(message: str):
    """ثبت لاگ دیباگ"""
    logger.debug(message)

def log_critical(message: str):
    """ثبت لاگ بحرانی"""
    logger.critical(message)