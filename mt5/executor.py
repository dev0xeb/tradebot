"""
MT5 Trade executor
"""
import MetaTrader5 as mt5
import logging
from typing import Optional, Dict, Any
from datetime import datetime

logger = logging.getLogger(__name__)

class TradeExecutor:
    """Execute trades on MT5"""
    
    @staticmethod
    def execute_trade(
        symbol: str,
        trade_type: str,
        lot_size: float,
        entry: Optional[float] = None,
        sl: Optional[float] = None,
        tp: Optional[float] = None,
        comment: str = "TradeExec"
    ) -> Dict[str, Any]:
        """
        Execute a trade on MT5 - automatically uses pending orders if price not at entry
        
        Args:
            symbol: Trading symbol
            trade_type: BUY or SELL
            lot_size: Lot size
            entry: Entry price (use current market if None)
            sl: Stop loss price
            tp: Take profit price
            comment: Trade comment
        
        Returns:
            Dict with status and trade info or error
        """
        try:
            # Validate inputs
            if trade_type not in ["BUY", "SELL"]:
                return {"status": "error", "message": "Invalid trade type"}
            
            # Get symbol info
            symbol_info = mt5.symbol_info(symbol)
            if symbol_info is None:
                return {"status": "error", "message": f"Symbol {symbol} not found"}
            
            # Enable symbol
            if not symbol_info.visible:
                if not mt5.symbol_select(symbol, True):
                    return {"status": "error", "message": f"Failed to select {symbol}"}
            
            # Get current price
            tick = mt5.symbol_info_tick(symbol)
            current_ask = tick.ask
            current_bid = tick.bid
            
            # Determine order type based on entry price vs current price
            if entry is None:
                # No entry specified, use market order
                if trade_type == "BUY":
                    order_type = mt5.ORDER_TYPE_BUY
                    price = current_ask
                else:  # SELL
                    order_type = mt5.ORDER_TYPE_SELL
                    price = current_bid
                logger.info(f"Market order: {symbol} {trade_type} @ {price}")
            else:
                # Entry specified - decide between market, limit, or stop
                if trade_type == "BUY":
                    if entry < current_ask:
                        # BUY LIMIT - price below current
                        order_type = mt5.ORDER_TYPE_BUY_LIMIT
                        price = entry
                        logger.info(f"BUY LIMIT: {symbol} @ {entry} (current: {current_ask})")
                    elif entry > current_ask:
                        # BUY STOP - price above current
                        order_type = mt5.ORDER_TYPE_BUY_STOP
                        price = entry
                        logger.info(f"BUY STOP: {symbol} @ {entry} (current: {current_ask})")
                    else:
                        # At current price, use market
                        order_type = mt5.ORDER_TYPE_BUY
                        price = current_ask
                        logger.info(f"BUY Market: {symbol} @ {current_ask}")
                else:  # SELL
                    if entry > current_bid:
                        # SELL LIMIT - price above current
                        order_type = mt5.ORDER_TYPE_SELL_LIMIT
                        price = entry
                        logger.info(f"SELL LIMIT: {symbol} @ {entry} (current: {current_bid})")
                    elif entry < current_bid:
                        # SELL STOP - price below current
                        order_type = mt5.ORDER_TYPE_SELL_STOP
                        price = entry
                        logger.info(f"SELL STOP: {symbol} @ {entry} (current: {current_bid})")
                    else:
                        # At current price, use market
                        order_type = mt5.ORDER_TYPE_SELL
                        price = current_bid
                        logger.info(f"SELL Market: {symbol} @ {current_bid}")
            
            # Prepare request
            action = mt5.TRADE_ACTION_DEAL if order_type in [mt5.ORDER_TYPE_BUY, mt5.ORDER_TYPE_SELL] else mt5.TRADE_ACTION_PENDING
            
            request = {
                "action": action,
                "symbol": symbol,
                "volume": lot_size,
                "type": order_type,
                "price": price,
                "deviation": 20,
                "magic": 234000,
                "comment": comment,
                "type_time": mt5.ORDER_TIME_GTC,
                "type_filling": mt5.ORDER_FILLING_RETURN if action == mt5.TRADE_ACTION_PENDING else mt5.ORDER_FILLING_IOC,
            }
            
            # Add SL/TP if provided
            if sl is not None:
                request["sl"] = sl
            if tp is not None:
                request["tp"] = tp
            
            # Send order
            result = mt5.order_send(request)
            
            if result is None:
                return {"status": "error", "message": "Order send failed: No result"}
            
            if result.retcode != mt5.TRADE_RETCODE_DONE:
                error_msg = f"Order failed: {result.retcode} - {result.comment}"
                logger.error(error_msg)
                return {"status": "error", "message": error_msg}
            
            order_type_name = "MARKET" if action == mt5.TRADE_ACTION_DEAL else "PENDING"
            logger.info(f"{order_type_name} order placed: {symbol} {trade_type} {lot_size} lots @ {price}")
            
            return {
                "status": "success",
                "ticket": result.order,
                "symbol": symbol,
                "type": trade_type,
                "volume": result.volume if hasattr(result, 'volume') else lot_size,
                "price": price,
                "sl": sl,
                "tp": tp,
                "comment": result.comment,
                "order_type": order_type_name
            }
            
        except Exception as e:
            logger.error(f"Trade execution error: {e}", exc_info=True)
            return {"status": "error", "message": str(e)}
    
    @staticmethod
    def get_open_positions() -> list:
        """Get all open positions"""
        try:
            positions = mt5.positions_get()
            if positions is None:
                return []
            
            return [
                {
                    "ticket": pos.ticket,
                    "symbol": pos.symbol,
                    "type": "BUY" if pos.type == mt5.ORDER_TYPE_BUY else "SELL",
                    "volume": pos.volume,
                    "price_open": pos.price_open,
                    "price_current": pos.price_current,
                    "sl": pos.sl,
                    "tp": pos.tp,
                    "profit": pos.profit,
                    "time": datetime.fromtimestamp(pos.time)
                }
                for pos in positions
            ]
        except Exception as e:
            logger.error(f"Get positions error: {e}", exc_info=True)
            return []
    
    @staticmethod
    def close_position(ticket: int) -> Dict[str, Any]:
        """Close an open position"""
        try:
            # Get position
            position = mt5.positions_get(ticket=ticket)
            if not position:
                return {"status": "error", "message": "Position not found"}
            
            position = position[0]
            
            # Prepare close request
            order_type = mt5.ORDER_TYPE_SELL if position.type == mt5.ORDER_TYPE_BUY else mt5.ORDER_TYPE_BUY
            price = mt5.symbol_info_tick(position.symbol).bid if position.type == mt5.ORDER_TYPE_BUY else mt5.symbol_info_tick(position.symbol).ask
            
            request = {
                "action": mt5.TRADE_ACTION_DEAL,
                "symbol": position.symbol,
                "volume": position.volume,
                "type": order_type,
                "position": ticket,
                "price": price,
                "deviation": 20,
                "magic": 234000,
                "comment": "TradeExec close",
                "type_time": mt5.ORDER_TIME_GTC,
                "type_filling": mt5.ORDER_FILLING_IOC,
            }
            
            result = mt5.order_send(request)
            
            if result is None or result.retcode != mt5.TRADE_RETCODE_DONE:
                return {"status": "error", "message": f"Close failed: {result.comment if result else 'No result'}"}
            
            logger.info(f"Position closed: {ticket}")
            return {"status": "success", "message": "Position closed"}
            
        except Exception as e:
            logger.error(f"Close position error: {e}", exc_info=True)
            return {"status": "error", "message": str(e)}

# Global executor
executor = TradeExecutor()
