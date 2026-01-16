"""
Signal listener for monitoring channels
"""
from telethon import events
import logging
import asyncio
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent.parent))
from signals.parser import parser
from db import storage
from mt5.account import get_connection
from mt5.executor import executor
from risk.engine import risk_engine
from notifier import notifier

logger = logging.getLogger(__name__)

def register_listeners(client):
    """Register signal monitoring listeners"""
    
    @client.on(events.NewMessage())
    async def signal_listener(event: events.NewMessage.Event):
        """Listen for signals in monitored channels"""
        # Only process messages from channels/groups, not private chats
        if event.is_private:
            return
        
        chat_id = str(event.chat_id)
        text = event.text
        
        if not text:
            return
        
        # Find users monitoring this channel
        # For now, we'll implement a simplified version
        # In production, you'd query all users with this channel in their signal sources
        
        # Parse signal
        signal = parser.parse(text)
        if not signal:
            return
        
        logger.info(f"Signal detected in {chat_id}: {signal['symbol']} {signal['type']}")
        
        # TODO: Process signal for each user monitoring this channel
        # This will be completed when we have the full user-channel mapping
    
    logger.info("Signal listeners registered")
