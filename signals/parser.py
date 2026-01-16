"""
Enhanced signal parsing from Telegram messages
Implements smart entry/TP selection
"""
import re
import logging
from typing import Optional, Dict, Any, List

logger = logging.getLogger(__name__)

class SignalParser:
    """Parse trading signals from text messages"""
    
    @staticmethod
    def parse(text: str) -> Optional[Dict[str, Any]]:
        """
        Parse signal from message text
        Returns dict with symbol, type, entry, sl, tp or None if invalid
        """
        if not text:
            return None
        
        text = text.upper().strip()
        
        # Extract symbol (e.g., EURUSD, XAUUSD, GBPJPY)
        symbol_match = re.search(r'([A-Z]{6,})', text)
        if not symbol_match:
            return None
        
        symbol = symbol_match.group(1)
        
        # Determine trade type
        trade_type = None
        if re.search(r'\bBUY\b', text):
            trade_type = 'BUY'
        elif re.search(r'\bSELL\b', text):
            trade_type = 'SELL'
        else:
            return None
        
        # Extract entry prices (can be multiple)
        entry_list = []
        
        # Pattern 1: Multiple entries like "4614 OR 4617"
        or_entries = re.findall(r'(\d+\.?\d*)\s+OR\s+(\d+\.?\d*)', text)
        if or_entries:
            for pair in or_entries:
                entry_list.extend([float(p) for p in pair if p])
        
        # Pattern 2: Standard entry patterns
        entry_patterns = [
            r'(?:ENTRY|PRICE|@|AT)[\s:]*(\d+\.?\d*)',
            r'(\d+\.\d+)(?=.*(?:SL|TP))'
        ]
        
        for pattern in entry_patterns:
            matches = re.finditer(pattern, text, re.IGNORECASE)
            for match in matches:
                try:
                    entry_val = float(match.group(1))
                    if entry_val not in entry_list:
                        entry_list.append(entry_val)
                except ValueError:
                    continue
        
        # Select entry: Use second entry if multiple, otherwise first
        if len(entry_list) >= 2:
            entry = entry_list[1]  # Second entry
            logger.info(f"Multiple entries found: {entry_list}, using second: {entry}")
        elif entry_list:
            entry = entry_list[0]
        else:
            entry = None
        
        # Extract Stop Loss
        sl = None
        sl_patterns = [
            r'(?:SL|STOP LOSS|STOPLOSS)[\s:]*(\d+\.?\d*)',
            r'SL[\s:]*(\d+\.\d+)'
        ]
        
        for pattern in sl_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                try:
                    sl = float(match.group(1))
                    break
                except ValueError:
                    continue
        
        # Extract Take Profit (can be multiple)
        tp_list = []
        tp_patterns = [
            r'(?:TP|TAKE ?PROFIT)[\s:]*(\d+\.?\d*)',
            r'TP[1-9]?[\s:]*(\d+\.\d+)'
        ]
        
        for pattern in tp_patterns:
            matches = re.finditer(pattern, text, re.IGNORECASE)
            for match in matches:
                try:
                    tp_val = float(match.group(1))
                    if tp_val not in tp_list:
                        tp_list.append(tp_val)
                except ValueError:
                    continue
        
        # Select TP: Use third TP if available, otherwise first
        if len(tp_list) >= 3:
            tp = tp_list[2]  # Third TP
            logger.info(f"Multiple TPs found: {tp_list}, using third: {tp}")
        elif tp_list:
            tp = tp_list[0]
        else:
            tp = None
        
        # Validate signal
        if not all([symbol, trade_type, sl]):
            logger.debug(f"Incomplete signal: symbol={symbol}, type={trade_type}, sl={sl}")
            return None
        
        signal = {
            "symbol": symbol,
            "type": trade_type,
            "entry": entry,
            "entry_list": entry_list,  # All entries for reference
            "sl": sl,
            "tp": tp,
            "tp_list": tp_list,  # All TPs for reference
            "raw_text": text
        }
        
        logger.info(f"Parsed signal: {signal}")
        return signal

# Global parser instance
parser = SignalParser()
