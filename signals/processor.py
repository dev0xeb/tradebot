"""
Complete signal processing pipeline
"""
import logging
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent.parent))
from signals.parser import parser
from risk.engine import risk_engine
from mt5.executor import executor
from mt5.account import get_connection
from db import storage
from notifier import notifier

logger = logging.getLogger(__name__)

async def process_signal(signal_text: str, user_id: int, chat_id: str):
    """
    Complete signal processing pipeline:
    1. Parse signal
    2. Check if user is paused
    3. Get MT5 account
    4. Calculate risk & lot size
    5. Execute trade
    6. Notify user
    """
    try:
        # Parse signal
        signal = parser.parse(signal_text)
        if not signal:
            logger.debug(f"Could not parse signal from chat {chat_id}")
            return
        
        logger.info(f"Processing signal for user {user_id}: {signal['symbol']} {signal['type']}")
        
        # Get user settings
        user = storage.get_user(str(user_id))
        if not user:
            logger.error(f"User {user_id} not found")
            return
        
        # Check if paused
        if user.is_paused:
            logger.info(f"Trading paused for user {user_id}, skipping signal")
            return
        
        # Get MT5 account
        mt5_acc = storage.get_mt5_account(str(user_id))
        if not mt5_acc:
            logger.error(f"No MT5 account for user {user_id}")
            if notifier:
                await notifier.send_error(user_id, "MT5 account not connected. Use `/connect_mt5`")
            return
        
        # Connect to MT5
        conn = get_connection()
        if not conn.connected or conn.current_login != mt5_acc.login:
            result = conn.connect(mt5_acc.login, mt5_acc.password, mt5_acc.server)
            if result['status'] != 'success':
                logger.error(f"MT5 connection failed for user {user_id}")
                if notifier:
                    await notifier.send_error(user_id, "MT5 connection failed")
                return
        
        # Get account info
        acc_info = conn.get_account_info()
        if not acc_info:
            logger.error("Failed to get account info")
            return
        
        balance = acc_info['balance']
        
        # Calculate SL distance
        entry = signal.get('entry') or 0  # Will use market price if None
        sl = signal['sl']
        sl_distance = risk_engine.calculate_sl_distance(
            entry if entry else sl,  # Use SL as reference if no entry
            sl,
            signal['type'],
            signal['symbol']
        )
        
        if not sl_distance:
            logger.error("Failed to calculate SL distance")
            return
        
        # Calculate lot size
        lot_size = risk_engine.calculate_lot_size(
            signal['symbol'],
            balance,
            user.risk_percent,
            sl_distance,
            signal['type']
        )
        
        if not lot_size:
            logger.error("Failed to calculate lot size")
            return
        
        logger.info(f"Executing: {signal['symbol']} {signal['type']} {lot_size} lots")
        
        # Execute trade
        result = executor.execute_trade(
            symbol=signal['symbol'],
            trade_type=signal['type'],
            lot_size=lot_size,
            entry=signal.get('entry'),
            sl=signal['sl'],
            tp=signal.get('tp'),
            comment=f"TradeExec Signal"
        )
        
        if result['status'] == 'success':
            # Save trade to database
            storage.create_trade(
                str(user_id),
                mt5_ticket=str(result['ticket']),
                symbol=result['symbol'],
                trade_type=result['type'],
                lot_size=result['volume'],
                entry_price=result['price'],
                stop_loss=result.get('sl'),
                take_profit=result.get('tp'),
                status='OPEN',
                signal_text=signal_text
            )
            
            # Notify user
            if notifier:
                await notifier.send_trade_notification(user_id, result, status='opened')
            
            logger.info(f"✅ Trade executed successfully: Ticket {result['ticket']}")
        else:
            logger.error(f"Trade execution failed: {result['message']}")
            if notifier:
                await notifier.send_trade_notification(
                    user_id,
                    {'symbol': signal['symbol'], 'type': signal['type'], 'error': result['message']},
                    status='failed'
                )
    
    except Exception as e:
        logger.error(f"Signal processing error: {e}", exc_info=True)
        if notifier:
            await notifier.send_error(user_id, f"Signal processing error: {str(e)}")
