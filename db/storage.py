"""
Database storage layer with CRUD operations
"""
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, scoped_session
from contextlib import contextmanager
from .models import Base, User, MT5Account, SignalChannel, Trade, NotificationSettings
import config

# Create engine and session factory
engine = create_engine(config.DATABASE_URL, echo=False)
session_factory = sessionmaker(bind=engine, expire_on_commit=False)
Session = scoped_session(session_factory)

def init_db():
    """Initialize database and create tables"""
    Base.metadata.create_all(engine)

@contextmanager
def get_session():
    """Context manager for database sessions"""
    session = Session()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()

# User operations
def get_or_create_user(telegram_id: str, username: str = None):
    """Get existing user or create new one"""
    with get_session() as session:
        user = session.query(User).filter_by(telegram_id=telegram_id).first()
        if not user:
            user = User(telegram_id=telegram_id, username=username)
            session.add(user)
            session.commit()
            session.refresh(user)
        return user

def update_user(telegram_id: str, **kwargs):
    """Update user fields"""
    with get_session() as session:
        user = session.query(User).filter_by(telegram_id=telegram_id).first()
        if user:
            for key, value in kwargs.items():
                setattr(user, key, value)
            session.commit()
            session.refresh(user)
        return user

def get_user(telegram_id: str):
    """Get user by telegram ID"""
    with get_session() as session:
        user = session.query(User).filter_by(telegram_id=telegram_id).first()
        if user:
            # Access all attributes to load them
            _ = (user.id, user.telegram_id, user.username, user.is_active,
                 user.risk_percent, user.max_daily_loss, user.max_open_trades,
                 user.is_paused, user.update_frequency, user.created_at)
            session.expunge(user)
        return user

# MT5 Account operations
def save_mt5_account(telegram_id: str, login: str, password: str, server: str):
    """Save or update MT5 account credentials"""
    with get_session() as session:
        user = session.query(User).filter_by(telegram_id=telegram_id).first()
        if not user:
            return None
        
        mt5_account = session.query(MT5Account).filter_by(user_id=user.id).first()
        if mt5_account:
            mt5_account.login = login
            mt5_account.password = password
            mt5_account.server = server
        else:
            mt5_account = MT5Account(
                user_id=user.id,
                login=login,
                password=password,
                server=server,
                is_demo=True
            )
            session.add(mt5_account)
        session.commit()
        session.refresh(mt5_account)
        session.expunge(mt5_account)  # Detach from session
        return mt5_account

def get_mt5_account(telegram_id: str):
    """Get MT5 account for user"""
    with get_session() as session:
        user = session.query(User).filter_by(telegram_id=telegram_id).first()
        if user:
            mt5_acc = session.query(MT5Account).filter_by(user_id=user.id).first()
            if mt5_acc:
                # Access all attributes to load them before expunging
                _ = (mt5_acc.id, mt5_acc.user_id, mt5_acc.login, 
                     mt5_acc.password, mt5_acc.server, mt5_acc.is_demo, 
                     mt5_acc.created_at)
                session.expunge(mt5_acc)  # Now safe to detach
            return mt5_acc
        return None

# Signal Channel operations
def add_signal_channel(telegram_id: str, chat_id: str, chat_title: str = None):
    """Add a signal channel for user"""
    with get_session() as session:
        user = session.query(User).filter_by(telegram_id=telegram_id).first()
        if not user:
            return None
        
        # Check if already exists
        existing = session.query(SignalChannel).filter_by(
            user_id=user.id, chat_id=chat_id
        ).first()
        
        if existing:
            existing.is_active = True
            session.commit()
            return existing
        
        channel = SignalChannel(
            user_id=user.id,
            chat_id=chat_id,
            chat_title=chat_title
        )
        session.add(channel)
        session.commit()
        return channel

def get_signal_channels(telegram_id: str):
    """Get all active signal channels for user"""
    with get_session() as session:
        user = session.query(User).filter_by(telegram_id=telegram_id).first()
        if user:
            channels = session.query(SignalChannel).filter_by(
                user_id=user.id, is_active=True
            ).all()
            for ch in channels:
                # Access all attributes to load them
                _ = (ch.id, ch.user_id, ch.chat_id, ch.chat_title, 
                     ch.is_active, ch.added_at)
                session.expunge(ch)
            return channels
        return []

# Trade operations
def create_trade(telegram_id: str, **trade_data):
    """Create a new trade record"""
    with get_session() as session:
        user = session.query(User).filter_by(telegram_id=telegram_id).first()
        if not user:
            return None
        
        trade = Trade(user_id=user.id, **trade_data)
        session.add(trade)
        session.commit()
        session.refresh(trade)
        return trade

def update_trade(trade_id: int, **kwargs):
    """Update trade fields"""
    with get_session() as session:
        trade = session.query(Trade).filter_by(id=trade_id).first()
        if trade:
            for key, value in kwargs.items():
                setattr(trade, key, value)
            session.commit()
        return trade

def get_user_trades(telegram_id: str, status: str = None, limit: int = None):
    """Get trades for user, optionally filtered by status"""
    with get_session() as session:
        user = session.query(User).filter_by(telegram_id=telegram_id).first()
        if not user:
            return []
        
        query = session.query(Trade).filter_by(user_id=user.id)
        if status:
            query = query.filter_by(status=status)
        query = query.order_by(Trade.opened_at.desc())
        if limit:
            query = query.limit(limit)
        trades = query.all()
        for trade in trades:
            session.expunge(trade)  # Detach each trade
        return trades
