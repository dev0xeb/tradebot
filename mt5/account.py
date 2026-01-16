"""
MT5 Account connection and management
"""
import MetaTrader5 as mt5
import logging
from typing import Optional, Dict, Any

logger = logging.getLogger(__name__)

class MT5Connection:
    """Manages MT5 terminal connection"""
    
    def __init__(self):
        self.connected = False
        self.current_login = None
    
    def connect(self, login: str, password: str, server: str) -> Dict[str, Any]:
        """
        Connect to MT5 account
        Returns dict with status and account info or error
        """
        try:
            # Initialize MT5
            if not mt5.initialize():
                error = mt5.last_error()
                logger.error(f"MT5 initialize failed: {error}")
                return {"status": "error", "message": f"MT5 initialization failed: {error}"}
            
            # Attempt login
            authorized = mt5.login(int(login), password=password, server=server)
            
            if not authorized:
                error = mt5.last_error()
                mt5.shutdown()
                logger.error(f"MT5 login failed: {error}")
                return {"status": "error", "message": f"Login failed: {error}"}
            
            # Get account info
            account_info = mt5.account_info()
            
            if account_info is None:
                mt5.shutdown()
                return {"status": "error", "message": "Failed to get account info"}
            
            # Check if demo
            is_demo = account_info.trade_mode == mt5.ACCOUNT_TRADE_MODE_DEMO
            
            if not is_demo:
                mt5.shutdown()
                return {
                    "status": "error",
                    "message": "❌ Only DEMO accounts are allowed for safety"
                }
            
            self.connected = True
            self.current_login = login
            
            logger.info(f"Connected to MT5: {login} on {server}")
            
            return {
                "status": "success",
                "account_info": {
                    "login": account_info.login,
                    "server": account_info.server,
                    "balance": account_info.balance,
                    "equity": account_info.equity,
                    "margin": account_info.margin,
                    "margin_free": account_info.margin_free,
                    "currency": account_info.currency,
                    "leverage": account_info.leverage,
                    "is_demo": is_demo
                }
            }
            
        except Exception as e:
            logger.error(f"MT5 connection error: {e}", exc_info=True)
            if mt5.initialize():
                mt5.shutdown()
            return {"status": "error", "message": str(e)}
    
    def disconnect(self):
        """Disconnect from MT5"""
        if self.connected:
            mt5.shutdown()
            self.connected = False
            self.current_login = None
            logger.info("Disconnected from MT5")
    
    def get_account_info(self) -> Optional[Dict[str, Any]]:
        """Get current account information"""
        if not self.connected:
            return None
        
        account_info = mt5.account_info()
        if account_info is None:
            return None
        
        return {
            "login": account_info.login,
            "balance": account_info.balance,
            "equity": account_info.equity,
            "margin": account_info.margin,
            "margin_free": account_info.margin_free,
            "profit": account_info.profit,
            "currency": account_info.currency,
            "leverage": account_info.leverage
        }
    
    def check_connection(self) -> bool:
        """Verify MT5 connection is still active"""
        if not self.connected:
            return False
        
        account_info = mt5.account_info()
        return account_info is not None

# Global connection instance
_connection = MT5Connection()

def get_connection() -> MT5Connection:
    """Get the global MT5 connection instance"""
    return _connection
