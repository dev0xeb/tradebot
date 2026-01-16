"""
Telethon client initialization and session management
"""
from telethon import TelegramClient, events
from telethon.sessions import StringSession
import asyncio
import logging
from pathlib import Path
import sys

# Add parent directory to path for imports
sys.path.append(str(Path(__file__).parent.parent))
import config

# Configure logging
logging.basicConfig(
    level=getattr(logging, config.LOG_LEVEL),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class TradeExecClient:
    """Wrapper for Telethon client with userbot configuration"""
    
    def __init__(self):
        self.client = TelegramClient(
            str(config.SESSION_PATH),
            config.API_ID,
            config.API_HASH,
            device_model="Tradebot Desktop",
            system_version="Windows 11",
            app_version="1.0.0"
        )
        self.owner_id = config.OWNER_ID
        
    async def start(self):
        """Start the client and authenticate"""
        await self.client.start()
        
        # Get and save owner ID if not set
        if not self.owner_id:
            me = await self.client.get_me()
            self.owner_id = me.id
            logger.info(f"Owner ID: {self.owner_id}")
            logger.warning(f"⚠️ IMPORTANT: Add 'OWNER_ID = {self.owner_id}' to config.py")
        
        logger.info("TradeExec Userbot started successfully")
        logger.info(f"Logged in as: {(await self.client.get_me()).first_name}")
        
    async def is_owner(self, user_id: int) -> bool:
        """Check if user is the owner"""
        return user_id == self.owner_id
    
    async def stop(self):
        """Gracefully stop the client"""
        logger.info("Shutting down TradeExec Userbot...")
        await self.client.disconnect()

# Global client instance
client_instance = None

def get_client() -> TradeExecClient:
    """Get or create the global client instance"""
    global client_instance
    if client_instance is None:
        client_instance = TradeExecClient()
    return client_instance
