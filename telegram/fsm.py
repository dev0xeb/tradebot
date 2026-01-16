"""
Finite State Machine for multi-step wizards
"""
from typing import Dict, Any, Optional
from datetime import datetime, timedelta
import logging

logger = logging.getLogger(__name__)

class UserState:
    """Represents a user's current state in a wizard"""
    
    def __init__(self, state: str, data: Dict[str, Any] = None):
        self.state = state
        self.data = data or {}
        self.created_at = datetime.now()
        self.last_updated = datetime.now()
    
    def update(self, **kwargs):
        """Update state data"""
        self.data.update(kwargs)
        self.last_updated = datetime.now()
    
    def is_expired(self, timeout_minutes: int = 10) -> bool:
        """Check if state has expired"""
        return datetime.now() - self.last_updated > timedelta(minutes=timeout_minutes)

class FSM:
    """Finite State Machine for managing user conversation states"""
    
    def __init__(self):
        self.states: Dict[int, UserState] = {}
    
    def set_state(self, user_id: int, state: str, data: Dict[str, Any] = None):
        """Set user state"""
        self.states[user_id] = UserState(state, data)
        logger.debug(f"User {user_id} state set to: {state}")
    
    def get_state(self, user_id: int) -> Optional[UserState]:
        """Get user state"""
        user_state = self.states.get(user_id)
        
        # Clean up expired states
        if user_state and user_state.is_expired():
            logger.debug(f"User {user_id} state expired, clearing")
            self.clear_state(user_id)
            return None
        
        return user_state
    
    def update_state(self, user_id: int, **data):
        """Update user state data"""
        if user_id in self.states:
            self.states[user_id].update(**data)
    
    def clear_state(self, user_id: int):
        """Clear user state"""
        if user_id in self.states:
            del self.states[user_id]
            logger.debug(f"User {user_id} state cleared")
    
    def get_data(self, user_id: int, key: str = None) -> Any:
        """Get state data"""
        user_state = self.get_state(user_id)
        if not user_state:
            return None
        
        if key:
            return user_state.data.get(key)
        return user_state.data

# Global FSM instance
fsm = FSM()

# State constants
class States:
    """FSM State constants"""
    # MT5 Connection wizard
    MT5_WAITING_LOGIN = 'MT5_WAITING_LOGIN'
    MT5_WAITING_PASSWORD = 'MT5_WAITING_PASSWORD'
    MT5_WAITING_SERVER = 'MT5_WAITING_SERVER'
    
    # Risk configuration
    RISK_WAITING_PERCENT = 'RISK_WAITING_PERCENT'
    RISK_WAITING_DAILY_LOSS = 'RISK_WAITING_DAILY_LOSS'
    RISK_WAITING_MAX_TRADES = 'RISK_WAITING_MAX_TRADES'
    
    # Channel management
    CHANNEL_WAITING_ID = 'CHANNEL_WAITING_ID'
