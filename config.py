"""
Configuration for TradeExec Userbot
"""
import os
from pathlib import Path

# Project root
BASE_DIR = Path(__file__).parent

# Telegram API credentials (from .env or my.telegram.org)
API_ID = int(os.getenv('TELEGRAM_API_ID', '32616384'))
API_HASH = os.getenv('TELEGRAM_API_HASH', 'eeec3e8a71395540708be844da2a8588')

# Session file
SESSION_NAME = 'tradeexec_session'
SESSION_PATH = BASE_DIR / f'{SESSION_NAME}.session'

# Security: Whitelist of user IDs allowed to control the bot
OWNER_ID = None  # Set this to your Telegram user ID after first run

# Database
DATABASE_URL = f'sqlite:///{BASE_DIR}/tradeexec.db'

# MT5 Settings
MT5_DEMO_ONLY = True  # Force demo accounts only
MT5_MAX_RETRIES = 3

# Risk Management Defaults
DEFAULT_RISK_PERCENT = 1.0
MAX_RISK_PERCENT = 5.0
DEFAULT_MAX_DAILY_LOSS = 3.0
DEFAULT_MAX_CONCURRENT_TRADES = 3

# Anti-ban settings
COMMAND_COOLDOWN = 2  # seconds between command responses
MESSAGE_DELAY_MIN = 2  # minimum delay before sending messages
MESSAGE_DELAY_MAX = 5  # maximum delay before sending messages

# Logging
LOG_LEVEL = 'INFO'


OWNER_ID = 7241113860
