"""
Complete command handlers for TradeExec Userbot
"""
from telethon import events
from telethon.tl import types
import logging
import asyncio
import random
import sys
from pathlib import Path
from datetime import datetime, timedelta

sys.path.append(str(Path(__file__).parent.parent))
import config
from telegram.fsm import fsm, States
from db import storage
from mt5.account import get_connection
from mt5.executor import executor
from signals.parser import parser
from risk.engine import risk_engine

logger = logging.getLogger(__name__)

async def human_delay():
    """Add human-like delay"""
    delay = random.uniform(config.MESSAGE_DELAY_MIN, config.MESSAGE_DELAY_MAX)
    await asyncio.sleep(delay)

def register_commands(client):
    """Register all command handlers"""
    
    # START COMMAND
    @client.on(events.NewMessage(pattern=r'/start$', func=lambda e: e.is_private))
    async def start_command(event):
        user_id = event.sender_id
        if user_id != config.OWNER_ID:
            return
        
        await human_delay()
        username = (await event.get_sender()).username
        storage.get_or_create_user(str(user_id), username)
        
        msg = (
            "👋 **Welcome to TradeExec Userbot**\n\n"
            "Full userbot trading automation.\n\n"
            "**Commands:**\n"
            "• `/connect_mt5` - Connect MT5\n"
            "• `/set_risk` - Set risk %\n"
            "• `/add_channel` - Add signal source\n"
            "• `/status` - Account status\n"
            "• `/pause` / `/resume` - Control\n"
            "• `/history` - Trade history\n"
            "• `/stats` - Performance"
        )
        await event.respond(msg)
    
    # MT5 CONNECTION WIZARD
    @client.on(events.NewMessage(pattern=r'/connect_mt5$', func=lambda e: e.is_private))
    async def connect_mt5_cmd(event):
        user_id = event.sender_id
        if user_id != config.OWNER_ID:
            return
        
        await human_delay()
        fsm.set_state(user_id, States.MT5_WAITING_LOGIN, {})
        await event.respond(
            "🔗 **MT5 Connection - Step 1/3**\n\n"
            "Enter your **MT5 Account Number**:"
        )
    
    # STATUS COMMAND
    @client.on(events.NewMessage(pattern=r'/status$', func=lambda e: e.is_private))
    async def status_cmd(event):
        user_id = event.sender_id
        if user_id != config.OWNER_ID:
            return
        
        await human_delay()
        user = storage.get_user(str(user_id))
        mt5_acc = storage.get_mt5_account(str(user_id))
        
        if not user:
            await event.respond("Use `/start` first.")
            return
        
        msg = "📊 **Account Status**\n\n"
        
        if mt5_acc:
            msg += f"✅ **MT5 Connected**\n"
            msg += f"└ Login: `{mt5_acc.login}`\n"
            msg += f"└ Server: `{mt5_acc.server}`\n\n"
        else:
            msg += "❌ **MT5 Not Connected**\n\n"
        
        msg += f"🎯 **Risk:** {user.risk_percent}%\n"
        msg += f"🛑 **Max Daily Loss:** {user.max_daily_loss}%\n"
        msg += f"📉 **Max Trades:** {user.max_open_trades}\n\n"
        msg += f"{'⏸ Paused' if user.is_paused else '▶️ Active'}"
        
        await event.respond(msg)
    
    # PAUSE/RESUME
    @client.on(events.NewMessage(pattern=r'/pause$', func=lambda e: e.is_private))
    async def pause_cmd(event):
        user_id = event.sender_id
        if user_id != config.OWNER_ID:
            return
        
        await human_delay()
        storage.update_user(str(user_id), is_paused=True)
        await event.respond("⏸ **Trading Paused**")
    
    @client.on(events.NewMessage(pattern=r'/resume$', func=lambda e: e.is_private))
    async def resume_cmd(event):
        user_id = event.sender_id
        if user_id != config.OWNER_ID:
            return
        
        await human_delay()
        storage.update_user(str(user_id), is_paused=False)
        await event.respond("▶️ **Trading Resumed**")
    
    # SET RISK
    @client.on(events.NewMessage(pattern=r'/set_risk$', func=lambda e: e.is_private))
    async def set_risk_cmd(event):
        user_id = event.sender_id
        if user_id != config.OWNER_ID:
            return
        
        await human_delay()
        fsm.set_state(user_id, States.RISK_WAITING_PERCENT, {})
        await event.respond(
            "🎯 **Set Risk Per Trade**\n\n"
            f"Enter risk percentage (0.1 - {config.MAX_RISK_PERCENT}):"
        )
    
    # ADD CHANNEL
    @client.on(events.NewMessage(pattern=r'/add_channel$', func=lambda e: e.is_private))
    async def add_channel_cmd(event):
        user_id = event.sender_id
        if user_id != config.OWNER_ID:
            return
        
        await human_delay()
        await event.respond(
            "📡 **Add Signal Source**\n\n"
            "**Method 1:** Forward any message from the signal channel to me\n"
            "**Method 2:** Enter the channel ID (e.g., `-1001234567890`)\n\n"
            "Waiting for channel..."
        )
    
    # LIST CHANNELS
    @client.on(events.NewMessage(pattern=r'/channels$', func=lambda e: e.is_private))
    async def channels_cmd(event):
        user_id = event.sender_id
        if user_id != config.OWNER_ID:
            return
        
        await human_delay()
        channels = storage.get_signal_channels(str(user_id))
        
        if not channels:
            await event.respond("📭 No signal sources added\n\nUse `/add_channel` to add one")
            return
        
        msg = f"📡 **Active Signal Sources** ({len(channels)})\n\n"
        for ch in channels:
            status = "✅" if ch.is_active else "❌"
            msg += f"{status} {ch.chat_title or ch.chat_id}\n"
            msg += f"└ ID: `{ch.chat_id}`\n"
        
        await event.respond(msg)
    
    # HISTORY
    @client.on(events.NewMessage(pattern=r'/history$', func=lambda e: e.is_private))
    async def history_cmd(event):
        user_id = event.sender_id
        if user_id != config.OWNER_ID:
            return
        
        await human_delay()
        trades = storage.get_user_trades(str(user_id), limit=10)
        
        if not trades:
            await event.respond("📭 No trade history")
            return
        
        msg = "🧾 **Recent Trades**\n\n"
        for t in trades[:10]:
            emoji = "💰" if (t.profit_loss or 0) > 0 else "💸"
            msg += f"{emoji} {t.symbol} {t.trade_type}\n"
            msg += f"└ P/L: {t.profit_loss or 0:.2f}\n"
        
        await event.respond(msg)
    
    # STATS
    @client.on(events.NewMessage(pattern=r'/stats$', func=lambda e: e.is_private))
    async def stats_cmd(event):
        user_id = event.sender_id
        if user_id != config.OWNER_ID:
            return
        
        await human_delay()
        trades = storage.get_user_trades(str(user_id), status='CLOSED')
        
        if not trades:
            await event.respond("📊 No completed trades yet")
            return
        
        total = len(trades)
        wins = sum(1 for t in trades if (t.profit_loss or 0) > 0)
        total_pl = sum(t.profit_loss or 0 for t in trades)
        win_rate = (wins / total * 100) if total > 0 else 0
        
        msg = "📊 **Performance Stats**\n\n"
        msg += f"Total Trades: {total}\n"
        msg += f"Win Rate: {win_rate:.1f}%\n"
        msg += f"Total P/L: {total_pl:.2f}"
        
        await event.respond(msg)
    
    
    # FORWARDED MESSAGE HANDLER (for adding channels)
    @client.on(events.NewMessage(func=lambda e: e.is_private and e.fwd_from))
    async def forward_handler(event):
        """Handle forwarded messages to add signal channels"""
        user_id = event.sender_id
        if user_id != config.OWNER_ID:
            return
        
        # Get the channel ID from the forwarded message
        if event.fwd_from.from_id:
            if hasattr(event.fwd_from.from_id, 'channel_id'):
                chat_id = str(-100 - event.fwd_from.from_id.channel_id) if event.fwd_from.from_id.channel_id else None
            else:
                chat_id = str(event.fwd_from.from_id)
            
            if chat_id:
                # Try to get channel title
                try:
                    chat = await event.client.get_entity(int(chat_id))
                    chat_title = getattr(chat, 'title', None)
                except:
                    chat_title = None
                
                # Add to database
                storage.add_signal_channel(str(user_id), chat_id, chat_title)
                
                await event.respond(
                    f"✅ **Channel Added!**\n\n"
                    f"**Title:** {chat_title or 'Unknown'}\n"
                    f"**ID:** `{chat_id}`\n\n"
                    f"I'll now monitor this channel for signals."
                )
                logger.info(f"User {user_id} added channel {chat_id}")
    
    # TEXT MESSAGE HANDLER (FSM WIZARDS)
    @client.on(events.NewMessage(func=lambda e: e.is_private and e.text and not e.text.startswith('/')))
    async def text_handler(event):
        """Handle text input for wizards"""
        user_id = event.sender_id
        if user_id != config.OWNER_ID:
            return
        
        user_state = fsm.get_state(user_id)
        if not user_state:
            return
        
        text = event.text.strip()
        
        # MT5 WIZARD
        if user_state.state == States.MT5_WAITING_LOGIN:
            fsm.update_state(user_id, login=text)
            fsm.set_state(user_id, States.MT5_WAITING_PASSWORD, fsm.get_data(user_id))
            await event.respond("🔗 **Step 2/3**\n\nEnter **MT5 Password**:")
        
        elif user_state.state == States.MT5_WAITING_PASSWORD:
            fsm.update_state(user_id, password=text)
            fsm.set_state(user_id, States.MT5_WAITING_SERVER, fsm.get_data(user_id))
            await event.respond("🔗 **Step 3/3**\n\nEnter **Server** (e.g., Exness-MT5Trial9):")
        
        elif user_state.state == States.MT5_WAITING_SERVER:
            data = fsm.get_data(user_id)
            login, password, server = data['login'], data['password'], text
            
            fsm.clear_state(user_id)
            await event.respond("⏳ Connecting...")
            
            conn = get_connection()
            result = conn.connect(login, password, server)
            
            if result['status'] == 'success':
                storage.save_mt5_account(str(user_id), login, password, server)
                acc = result['account_info']
                msg = (
                    f"✅ **MT5 Connected!**\n\n"
                    f"**Login:** `{acc['login']}`\n"
                    f"**Server:** `{acc['server']}`\n"
                    f"**Balance:** `{acc['balance']:.2f}` {acc['currency']}\n"
                    f"**Leverage:** `1:{acc['leverage']}`\n\n"
                    f"Use `/set_risk` to configure risk."
                )
                await event.respond(msg)
            else:
                await event.respond(f"❌ **Failed**\n\n{result['message']}")
        
        # RISK WIZARD
        elif user_state.state == States.RISK_WAITING_PERCENT:
            try:
                risk = float(text)
                if 0.1 <= risk <= config.MAX_RISK_PERCENT:
                    storage.update_user(str(user_id), risk_percent=risk)
                    fsm.clear_state(user_id)
                    await event.respond(f"✅ Risk set to **{risk}%**")
                else:
                    await event.respond(f"❌ Invalid. Use 0.1-{config.MAX_RISK_PERCENT}")
            except ValueError:
                await event.respond("❌ Enter a number")
    
    logger.info("✅ Commands registered")

