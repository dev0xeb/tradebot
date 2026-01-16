"""
TradeExec Userbot - Main Entry Point
Complete integration of all components
"""
import asyncio
import logging
import signal
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent))

import config
from telegram.client import get_client
from telegram import commands, listeners
from db import storage
from notifier import init_notifier

# Configure logging
logging.basicConfig(
    level=getattr(logging, config.LOG_LEVEL),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler(config.BASE_DIR / 'tradeexec.log')
    ]
)
logger = logging.getLogger(__name__)

async def main():
    """Main application entry point"""
    logger.info("=" * 50)
    logger.info("TradeExec Userbot Starting...")
    logger.info("=" * 50)
    
    # Initialize database
    logger.info("Initializing database...")
    storage.init_db()
    
    # Get Telethon client
    client = get_client()
    
    # Initialize notifier
    logger.info("Initializing notifier...")
    init_notifier(client.client)
    
    # Register handlers
    logger.info("Registering command handlers...")
    commands.register_commands(client.client)
    
    logger.info("Registering signal listeners...")
    listeners.register_listeners(client.client)
    
    # Start client
    logger.info("Starting Telethon client...")
    await client.start()
    
    logger.info("=" * 50)
    logger.info("✅ TradeExec Userbot is LIVE!")
    logger.info("=" * 50)
    logger.info("Send /start to yourself in Telegram")
    logger.info("Press Ctrl+C to stop")
    
    # Keep running
    await client.client.run_until_disconnected()

def signal_handler(sig, frame):
    """Handle shutdown signals"""
    logger.info("\nShutdown signal received...")
    sys.exit(0)

if __name__ == '__main__':
    # Register signal handlers
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Shutting down gracefully...")
    except Exception as e:
        logger.error(f"Fatal error: {e}", exc_info=True)
        sys.exit(1)
