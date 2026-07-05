# database/models.py
from sqlalchemy import create_engine, Column, Integer, String, Float, DateTime, Boolean, ForeignKey, Text, BigInteger, Index
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship, sessionmaker
from datetime import datetime
import os
from config import DB_PATH

Base = declarative_base()

# ==================== مدل کاربر ====================
class User(Base):
    __tablename__ = 'users'
    
    id = Column(Integer, primary_key=True)
    user_id = Column(BigInteger, unique=True, nullable=False, index=True)
    username = Column(String(100))
    first_name = Column(String(100))
    last_name = Column(String(100))
    phone = Column(String(20))
    join_date = Column(DateTime, default=datetime.now)
    last_activity = Column(DateTime, default=datetime.now)
    is_member = Column(Boolean, default=False)
    total_orders = Column(Integer, default=0)
    total_spent = Column(Float, default=0)
    referred_by = Column(BigInteger, ForeignKey('users.user_id'), nullable=True)
    is_banned = Column(Boolean, default=False)
    is_admin = Column(Boolean, default=False)
    balance = Column(Float, default=0)
    notes = Column(Text)
    
    # روابط
    referrals = relationship("Referral", foreign_keys="Referral.referrer_id", back_populates="referrer")
    referred_users = relationship("Referral", foreign_keys="Referral.referred_id", back_populates="referred")
    orders = relationship("Order", back_populates="user")
    tickets = relationship("Ticket", back_populates="user")
    
    __table_args__ = (
        Index('idx_user_username', 'username'),
        Index('idx_user_join_date', 'join_date'),
    )

# ==================== مدل سفارش ====================
class Order(Base):
    __tablename__ = 'orders'
    
    id = Column(Integer, primary_key=True)
    order_id = Column(String(20), unique=True, nullable=False, index=True)
    user_id = Column(BigInteger, ForeignKey('users.user_id'), nullable=False)
    username = Column(String(100))
    full_name = Column(String(200))
    service_key = Column(String(50))
    service_name = Column(String(100))
    service_category = Column(String(50))
    price = Column(Float)
    discount = Column(Float, default=0)
    final_price = Column(Float)
    status = Column(String(20), default='pending')  # pending, paid, approved, delivered, rejected, expired
    payment_method = Column(String(20), default='card')
    card_number = Column(String(30))
    card_holder = Column(String(100))
    payment_proof = Column(String(200))
    tracking_code = Column(String(50))
    admin_note = Column(Text)
    created_at = Column(DateTime, default=datetime.now)
    confirm_date = Column(DateTime)
    reject_date = Column(DateTime)
    delivered_at = Column(DateTime)
    
    user = relationship("User", back_populates="orders")
    
    __table_args__ = (
        Index('idx_order_user_id', 'user_id'),
        Index('idx_order_status', 'status'),
        Index('idx_order_created', 'created_at'),
    )

# ==================== مدل تیکت ====================
class Ticket(Base):
    __tablename__ = 'tickets'
    
    id = Column(Integer, primary_key=True)
    ticket_id = Column(Integer, unique=True, autoincrement=True)
    user_id = Column(BigInteger, ForeignKey('users.user_id'), nullable=False)
    username = Column(String(100))
    message = Column(Text)
    status = Column(String(20), default='open')  # open, answered, closed
    date = Column(DateTime, default=datetime.now)
    admin_reply = Column(Text)
    close_date = Column(DateTime)
    
    user = relationship("User", back_populates="tickets")
    
    __table_args__ = (
        Index('idx_ticket_user', 'user_id'),
        Index('idx_ticket_status', 'status'),
    )

# ==================== مدل لاگ ====================
class Log(Base):
    __tablename__ = 'logs'
    
    id = Column(Integer, primary_key=True)
    user_id = Column(BigInteger, index=True)
    action = Column(String(100))
    details = Column(Text)
    date = Column(DateTime, default=datetime.now, index=True)

# ==================== مدل تخفیف ====================
class Discount(Base):
    __tablename__ = 'discounts'
    
    code = Column(String(50), primary_key=True)
    user_id = Column(BigInteger, ForeignKey('users.user_id'), index=True)
    discount_percent = Column(Integer)
    used_count = Column(Integer, default=0)
    max_uses = Column(Integer, default=1)
    expiry_date = Column(DateTime, index=True)
    created_date = Column(DateTime, default=datetime.now)
    is_active = Column(Boolean, default=True)

# ==================== مدل معرفی ====================
class Referral(Base):
    __tablename__ = 'referrals'
    
    id = Column(Integer, primary_key=True)
    referrer_id = Column(BigInteger, ForeignKey('users.user_id'), nullable=False, index=True)
    referred_id = Column(BigInteger, ForeignKey('users.user_id'), nullable=False, index=True)
    date = Column(DateTime, default=datetime.now)
    status = Column(String(20), default='pending')  # pending, completed
    order_id = Column(String(20))
    
    referrer = relationship("User", foreign_keys=[referrer_id], back_populates="referrals")
    referred = relationship("User", foreign_keys=[referred_id], back_populates="referred_users")
    
    __table_args__ = (
        Index('idx_referral_referrer', 'referrer_id', 'status'),
        Index('idx_referral_referred', 'referred_id', 'status'),
    )

# ==================== مدل سفارشات در انتظار کانفیگ ====================
class PendingConfig(Base):
    __tablename__ = 'pending_configs'
    
    id = Column(Integer, primary_key=True)
    order_id = Column(String(20), ForeignKey('orders.order_id'), index=True)
    user_id = Column(BigInteger, index=True)
    status = Column(String(20), default='waiting')  # waiting, sent
    items_count = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.now)

# ==================== راه‌اندازی اتصال دیتابیس ====================
def init_database():
    """ایجاد و راه‌اندازی دیتابیس"""
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    engine = create_engine(f'sqlite:///{DB_PATH}', echo=False)
    Base.metadata.create_all(engine)
    return engine

def get_session():
    """دریافت یک session جدید"""
    engine = create_engine(f'sqlite:///{DB_PATH}')
    Session = sessionmaker(bind=engine)
    return Session()