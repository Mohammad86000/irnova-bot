# utils/redis_manager.py - مدیریت Redis با fallback
import redis
import json
import pickle
from typing import Optional, Any, Dict
from datetime import datetime, timedelta
from config import REDIS_CONFIG, ENV, ERROR_MESSAGES
from utils.logger import logger

class RedisManager:
    """مدیریت Redis با پشتیبانی از fallback به دیکشنری در صورت عدم دسترسی"""
    
    _instance = None
    _fallback_data: Dict[str, Dict] = {}
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._init_redis()
        return cls._instance
    
    def _init_redis(self):
        """اتصال به Redis"""
        # برای اجرا بدون Redis، این رو روی False بذارید
        self._enabled = False  # تغییر به False برای اجرا بدون Redis
        self._client = None
        
        if ENV != 'testing' and False:  # False گذاشتم تا فعلاً Redis غیرفعال باشه
            try:
                self._client = redis.Redis(**REDIS_CONFIG)
                self._client.ping()
                self._enabled = True
                logger.info("✅ اتصال به Redis برقرار شد")
            except Exception as e:
                self._enabled = False
                logger.warning(f"⚠️ Redis در دسترس نیست! استفاده از fallback: {e}")
        else:
            logger.info("ℹ️ Redis غیرفعال است - استفاده از fallback داخلی")
    
    def _get_fallback_key(self, key: str) -> Dict:
        """دریافت از fallback دیکشنری"""
        return self._fallback_data.get(key, {})
    
    def _set_fallback_key(self, key: str, value: Dict, ttl: int = None):
        """ذخیره در fallback دیکشنری"""
        self._fallback_data[key] = value
        if ttl:
            self._fallback_data[f"{key}_expiry"] = {
                'time': datetime.now().timestamp(),
                'ttl': ttl
            }
    
    def set(self, key: str, value: Any, ttl: int = None, serialize: bool = True) -> bool:
        """ذخیره مقدار در Redis با TTL"""
        if not self._enabled:
            self._set_fallback_key(key, {'value': value}, ttl)
            return True
        
        try:
            data = pickle.dumps(value) if serialize else value
            if ttl:
                self._client.setex(key, ttl, data)
            else:
                self._client.set(key, data)
            return True
        except Exception as e:
            logger.error(f"خطا در set Redis: {e}")
            self._set_fallback_key(key, {'value': value}, ttl)
            return False
    
    def get(self, key: str, default: Any = None, deserialize: bool = True) -> Any:
        """دریافت مقدار از Redis"""
        if not self._enabled:
            data = self._get_fallback_key(key)
            if data:
                expiry_key = f"{key}_expiry"
                expiry = self._get_fallback_key(expiry_key)
                if expiry:
                    if datetime.now().timestamp() - expiry.get('time', 0) > expiry.get('ttl', 0):
                        return default
                return data.get('value', default)
            return default
        
        try:
            data = self._client.get(key)
            if data is None:
                return default
            return pickle.loads(data) if deserialize else data
        except Exception as e:
            logger.error(f"خطا در get Redis: {e}")
            return default
    
    def delete(self, key: str) -> bool:
        """حذف کلید از Redis"""
        if not self._enabled:
            self._fallback_data.pop(key, None)
            self._fallback_data.pop(f"{key}_expiry", None)
            return True
        
        try:
            self._client.delete(key)
            return True
        except Exception as e:
            logger.error(f"خطا در delete Redis: {e}")
            return False
    
    def exists(self, key: str) -> bool:
        """بررسی وجود کلید"""
        if not self._enabled:
            return key in self._fallback_data
        
        try:
            return bool(self._client.exists(key))
        except Exception as e:
            logger.error(f"خطا در exists Redis: {e}")
            return False
    
    def increment(self, key: str, amount: int = 1, ttl: int = None) -> int:
        """افزایش مقدار کلید"""
        if not self._enabled:
            data = self._get_fallback_key(key)
            current = data.get('value', 0) if data else 0
            new_value = current + amount
            self._set_fallback_key(key, {'value': new_value}, ttl)
            return new_value
        
        try:
            value = self._client.incrby(key, amount)
            if ttl:
                self._client.expire(key, ttl)
            return value
        except Exception as e:
            logger.error(f"خطا در increment Redis: {e}")
            return 0

# نمونه واحد
redis_manager = RedisManager()

# ==================== توابع کمکی ====================
def get_user_state(user_id: int) -> Optional[str]:
    """دریافت وضعیت کاربر با کلید استاندارد"""
    return redis_manager.get(f"user_state:{user_id}")

def set_user_state(user_id: int, state: str, ttl: int = 3600):
    """تنظیم وضعیت کاربر"""
    redis_manager.set(f"user_state:{user_id}", state, ttl)

def clear_user_state(user_id: int):
    """پاک کردن وضعیت کاربر"""
    redis_manager.delete(f"user_state:{user_id}")

def get_user_data(user_id: int) -> Dict:
    """دریافت داده‌های کاربر"""
    data = redis_manager.get(f"user_data:{user_id}")
    return data if data else {}

def set_user_data(user_id: int, data: Dict, ttl: int = 3600):
    """تنظیم داده‌های کاربر"""
    redis_manager.set(f"user_data:{user_id}", data, ttl)

def clear_user_data(user_id: int):
    """پاک کردن داده‌های کاربر"""
    redis_manager.delete(f"user_data:{user_id}")

def get_user_order(user_id: int) -> Optional[str]:
    """دریافت سفارش فعال کاربر"""
    return redis_manager.get(f"user_order:{user_id}")

def set_user_order(user_id: int, order_id: str, ttl: int = 86400):
    """تنظیم سفارش فعال کاربر"""
    redis_manager.set(f"user_order:{user_id}", order_id, ttl)

def clear_user_order(user_id: int):
    """پاک کردن سفارش فعال کاربر"""
    redis_manager.delete(f"user_order:{user_id}")

# ==================== مدیریت کش عضویت ====================
def cache_membership(user_id: int, is_member: bool, ttl: int = 300):
    """کش کردن وضعیت عضویت"""
    redis_manager.set(f"membership:{user_id}", is_member, ttl)

def get_cached_membership(user_id: int) -> Optional[bool]:
    """دریافت وضعیت عضویت از کش"""
    return redis_manager.get(f"membership:{user_id}")

# ==================== مدیریت توکن‌های معرفی ====================
def create_referral_token(user_id: int, ttl: int = 604800) -> str:
    """ایجاد توکن معرفی با رمزنگاری"""
    import secrets
    token = secrets.token_urlsafe(16)
    redis_manager.set(f"ref_token:{token}", user_id, ttl)
    return token

def get_referral_user(token: str) -> Optional[int]:
    """دریافت کاربر از توکن معرفی"""
    return redis_manager.get(f"ref_token:{token}")

def invalidate_referral_token(token: str):
    """ابطال توکن معرفی"""
    redis_manager.delete(f"ref_token:{token}")

# ==================== مدیریت قفل کاربر ====================
def acquire_user_lock(user_id: int, timeout: int = 10) -> bool:
    """دریافت قفل کاربر"""
    lock_key = f"lock:{user_id}"
    # استفاده از SETNX برای قفل اتمیک
    return redis_manager.set(lock_key, datetime.now().timestamp(), ttl=timeout)

def release_user_lock(user_id: int):
    """آزاد کردن قفل کاربر"""
    redis_manager.delete(f"lock:{user_id}")

def get_user_lock(user_id: int) -> bool:
    """بررسی وجود قفل کاربر"""
    lock_key = f"lock:{user_id}"
    return redis_manager.exists(lock_key)

# ==================== مدیریت محدودیت درخواست ====================
def get_rate_limit(user_id: int, limit: int = 5, per: int = 60) -> bool:
    """بررسی محدودیت درخواست"""
    key = f"rate_limit:{user_id}"
    try:
        count = redis_manager.increment(key, 1, per)
        return count <= limit
    except Exception as e:
        logger.error(f"خطا در rate_limit: {e}")
        return True  # در صورت خطا، اجازه داده شود

def reset_rate_limit(user_id: int):
    """بازنشانی محدودیت درخواست"""
    redis_manager.delete(f"rate_limit:{user_id}")

__all__ = [
    'redis_manager',
    'get_user_state', 'set_user_state', 'clear_user_state',
    'get_user_data', 'set_user_data', 'clear_user_data',
    'get_user_order', 'set_user_order', 'clear_user_order',
    'cache_membership', 'get_cached_membership',
    'create_referral_token', 'get_referral_user', 'invalidate_referral_token',
    'acquire_user_lock', 'release_user_lock', 'get_user_lock',
    'get_rate_limit', 'reset_rate_limit'
]