"""
Notification system for sending DMs via Telethon
"""
import logging
from typing import Optional
import asyncio

logger = logging.getLogger(__name__)

class Notifier:
    """Send notifications via Telegram DM"""
    
    def __init__(self, client):
        self.client = client
    
    async def send_trade_notification(
        self,
        user_id: int,
        trade_info: dict,
        status: str = "opened"
    ):
        """
        Send trade notification to user
        
        Args:
            user_id: Telegram user ID
            trade_info: Dict with trade details
            status: 'opened', 'closed', or 'failed'
        """
        try:
            if status == "opened":
                message = self._format_trade_opened(trade_info)
            elif status == "closed":
                message = self._format_trade_closed(trade_info)
            elif status == "failed":
                message = self._format_trade_failed(trade_info)
            else:
                message = f"Trade update: {trade_info}"
            
            await self.client.send_message(user_id, message)
            logger.info(f"Notification sent to {user_id}")
            
        except Exception as e:
            logger.error(f"Failed to send notification: {e}", exc_info=True)
    
    def _format_trade_opened(self, trade: dict) -> str:
        """Format trade opened notification"""
        msg = "✅ **Trade Executed**\n\n"
        msg += f"**{trade.get('symbol')}** {trade.get('type')}\n"
        msg += f"└ Lot: `{trade.get('volume', 'N/A')}`\n"
        msg += f"└ Entry: `{trade.get('price', 'N/A')}`\n"
        
        if trade.get('sl'):
            msg += f"└ SL: `{trade['sl']}`\n"
        if trade.get('tp'):
            msg += f"└ TP: `{trade['tp']}`\n"
        
        msg += f"└ Ticket: `{trade.get('ticket', 'N/A')}`"
        return msg
    
    def _format_trade_closed(self, trade: dict) -> str:
        """Format trade closed notification"""
        profit = trade.get('profit', 0)
        emoji = "💰" if profit > 0 else "💸"
        
        msg = f"{emoji} **Trade Closed**\n\n"
        msg += f"**{trade.get('symbol')}** {trade.get('type')}\n"
        msg += f"└ Profit/Loss: `{profit:.2f}`\n"
        msg += f"└ Ticket: `{trade.get('ticket', 'N/A')}`"
        return msg
    
    def _format_trade_failed(self, info: dict) -> str:
        """Format trade failure notification"""
        msg = "❌ **Trade Failed**\n\n"
        msg += f"**{info.get('symbol')}** {info.get('type')}\n"
        msg += f"└ Reason: {info.get('error', 'Unknown error')}"
        return msg
    
    async def send_error(self, user_id: int, error_message: str):
        """Send error notification"""
        try:
            msg = f"⚠️ **Error**\n\n{error_message}"
            await self.client.send_message(user_id, msg)
        except Exception as e:
            logger.error(f"Failed to send error notification: {e}")
    
    async def send_info(self, user_id: int, message: str):
        """Send informational message"""
        try:
            await self.client.send_message(user_id, message)
        except Exception as e:
            logger.error(f"Failed to send info message: {e}")

# Will be initialized with client in main.py
notifier: Optional[Notifier] = None

def init_notifier(client):
    """Initialize the global notifier instance"""
    global notifier
    notifier = Notifier(client)
    return notifier
