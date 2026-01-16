"""
Risk calculation engine for lot sizing
"""
import logging
from typing import Optional
import MetaTrader5 as mt5

logger = logging.getLogger(__name__)

class RiskEngine:
    """Calculate lot sizes based on risk percentage"""
    
    @staticmethod
    def calculate_lot_size(
        symbol: str,
        balance: float,
        risk_percent: float,
        sl_distance_pips: float,
        trade_type: str = "BUY"
    ) -> Optional[float]:
        """
        Calculate lot size based on risk percentage
        
        Args:
            symbol: Trading symbol (e.g., EURUSD)
            balance: Account balance
            risk_percent: Risk percentage (e.g., 1.0 for 1%)
            sl_distance_pips: Stop loss distance in pips
            trade_type: BUY or SELL
        
        Returns:
            Calculated lot size or None if error
        """
        try:
            # Get symbol info
            symbol_info = mt5.symbol_info(symbol)
            if symbol_info is None:
                logger.error(f"Symbol {symbol} not found")
                return None
            
            # Calculate risk amount in account currency
            risk_amount = balance * (risk_percent / 100.0)
            
            # Get pip value
            point = symbol_info.point
            digits = symbol_info.digits
            
            # Convert pips to price units
            pip_multiplier = 10 if digits == 5 or digits == 3 else 1
            sl_distance = sl_distance_pips * point * pip_multiplier
            
            # Get contract size
            contract_size = symbol_info.trade_contract_size
            
            # Calculate lot size
            # For forex pairs like EURUSD:
            # Lot size = Risk Amount / (SL Distance in price * Contract Size)
            if sl_distance > 0:
                lot_size = risk_amount / (sl_distance * contract_size)
            else:
                logger.error("Stop loss distance is zero")
                return None
            
            # Round to valid lot size
            lot_step = symbol_info.volume_step
            lot_size = round(lot_size / lot_step) * lot_step
            
            # Ensure within limits
            lot_size = max(symbol_info.volume_min, min(lot_size, symbol_info.volume_max))
            
            logger.info(f"Calculated lot size: {lot_size} for {symbol} (Risk: {risk_percent}%, SL: {sl_distance_pips} pips)")
            return lot_size
            
        except Exception as e:
            logger.error(f"Risk calculation error: {e}", exc_info=True)
            return None
    
    @staticmethod
    def calculate_sl_distance(entry: float, sl: float, trade_type: str, symbol: str) -> Optional[float]:
        """
        Calculate stop loss distance in pips
        
        Args:
            entry: Entry price
            sl: Stop loss price
            trade_type: BUY or SELL
            symbol: Trading symbol
        
        Returns:
            SL distance in pips
        """
        try:
            symbol_info = mt5.symbol_info(symbol)
            if symbol_info is None:
                return None
            
            point = symbol_info.point
            digits = symbol_info.digits
            pip_multiplier = 10 if digits == 5 or digits == 3 else 1
            
            # Calculate price distance
            if trade_type == "BUY":
                price_distance = entry - sl
            else:  # SELL
                price_distance = sl - entry
            
            # Convert to pips
            sl_pips = abs(price_distance) / (point * pip_multiplier)
            
            return sl_pips
            
        except Exception as e:
            logger.error(f"SL distance calculation error: {e}", exc_info=True)
            return None

# Global risk engine
risk_engine = RiskEngine()
