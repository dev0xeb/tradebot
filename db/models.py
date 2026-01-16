"""
Database models using SQLAlchemy
"""
from sqlalchemy import create_engine, Column, Integer, String, Float, Boolean, DateTime, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from datetime import datetime

Base = declarative_base()

class User(Base):
    __tablename__ = 'users'
    
    id = Column(Integer, primary_key=True)
    telegram_id = Column(String, unique=True, nullable=False)
    username = Column(String)
    is_active = Column(Boolean, default=True)
    risk_percent = Column(Float, default=1.0)
    max_daily_loss = Column(Float, default=3.0)
    max_open_trades = Column(Integer, default=3)
    is_paused = Column(Boolean, default=False)
    update_frequency = Column(Integer, default=5)  # minutes
    created_at = Column(DateTime, default=datetime.utcnow)
    
    mt5_account = relationship("MT5Account", back_populates="user", uselist=False)
    signal_channels = relationship("SignalChannel", back_populates="user")
    trades = relationship("Trade", back_populates="user")
    notification_settings = relationship("NotificationSettings", back_populates="user", uselist=False)

class MT5Account(Base):
    __tablename__ = 'mt5_accounts'
    
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey('users.id'), unique=True)
    login = Column(String, nullable=False)
    password = Column(String, nullable=False)  # Should be encrypted in production
    server = Column(String, nullable=False)
    is_demo = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    user = relationship("User", back_populates="mt5_account")

class SignalChannel(Base):
    __tablename__ = 'signal_channels'
    
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey('users.id'))
    chat_id = Column(String, nullable=False)
    chat_title = Column(String)
    is_active = Column(Boolean, default=True)
    added_at = Column(DateTime, default=datetime.utcnow)
    
    user = relationship("User", back_populates="signal_channels")

class Trade(Base):
    __tablename__ = 'trades'
    
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey('users.id'))
    mt5_ticket = Column(String)
    symbol = Column(String, nullable=False)
    trade_type = Column(String, nullable=False)  # BUY or SELL
    lot_size = Column(Float, nullable=False)
    entry_price = Column(Float)
    stop_loss = Column(Float)
    take_profit = Column(Float)
    close_price = Column(Float)
    profit_loss = Column(Float)
    status = Column(String, default='PENDING')  # PENDING, OPEN, CLOSED, FAILED
    signal_text = Column(String)
    opened_at = Column(DateTime, default=datetime.utcnow)
    closed_at = Column(DateTime)
    
    user = relationship("User", back_populates="trades")

class NotificationSettings(Base):
    __tablename__ = 'notification_settings'
    
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey('users.id'), unique=True)
    trade_opened = Column(Boolean, default=True)
    trade_closed = Column(Boolean, default=True)
    pl_updates = Column(Boolean, default=False)
    news_alerts = Column(Boolean, default=False)
    
    user = relationship("User", back_populates="notification_settings")
