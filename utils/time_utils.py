from datetime import datetime, time
import pytz


IST = pytz.timezone('Asia/Kolkata')


def is_within_trading_window(start_time: time, end_time: time) -> bool:
    """Check if current time is within trading window"""
    now = datetime.now(IST).time()
    return start_time <= now <= end_time


def get_current_ist_time() -> datetime:
    """Get current time in IST"""
    return datetime.now(IST)


def is_market_open() -> bool:
    """Check if market is open (9:15 AM to 3:30 PM IST)"""
    now = datetime.now(IST).time()
    market_start = time(9, 15)
    market_end = time(15, 30)
    
    # Check if it's a weekday (Monday=0, Sunday=6)
    if datetime.now(IST).weekday() >= 5:
        return False
    
    return market_start <= now <= market_end


def timeframe_to_seconds(timeframe: str) -> int:
    """Convert timeframe string to seconds"""
    mapping = {
        '5s': 5,
        '15s': 15,
        '30s': 30,
        '1m': 60,
        '2m': 120,
        '4m': 240,
        '5m': 300
    }
    return mapping.get(timeframe, 60)


def get_next_expiry() -> str:
    """Get next weekly expiry (Thursday)"""
    now = get_current_ist_time()
    days_ahead = (3 - now.weekday()) % 7  # Thursday = 3
    
    if days_ahead == 0 and now.time() > time(15, 30):
        days_ahead = 7
    
    expiry = now + pytz.timezone('Asia/Kolkata').localize(
        datetime.now()
    ).timedelta(days=days_ahead)
    
    return expiry.strftime('%Y-%m-%d')