"""
Utility functions for the options trading system.
Includes strike calculation, date handling, and data processing.
"""

import datetime
import math
from typing import Tuple, List
import market_holidays


def adjust_expiry_for_holidays(expiry_date: datetime.date) -> datetime.date:
    """
    Adjust expiry date if it falls on a market holiday.
    If expiry date is a holiday, move it to the previous trading day.
    
    Args:
        expiry_date (datetime.date): Original expiry date
        
    Returns:
        datetime.date: Adjusted expiry date (previous trading day if holiday, else same date)
    """
    adjusted_date = expiry_date
    
    # Keep moving back if it's a holiday or weekend
    while market_holidays.is_market_closed(adjusted_date):
        adjusted_date -= datetime.timedelta(days=1)
    
    return adjusted_date


def get_next_weekly_expiry(target_date: datetime.date) -> datetime.date:
    """
    Identify the next weekly expiry date from the target date.
    NSE weekly expiries changed in 2025:
    - Jan 1 to Aug 31, 2025: Thursdays (standard)
    - Sep 1, 2025 onwards: Tuesdays (new rule)
    
    If the calculated expiry falls on a market holiday, it's moved to the previous trading day.
    
    Args:
        target_date (datetime.date): The reference date to find the next expiry from
        
    Returns:
        datetime.date: The next expiry date (adjusted for holidays if necessary)
    """
    # Define expiry change date and rules
    EXPIRY_CHANGE_DATE = datetime.date(2025, 9, 1)
    
    if target_date < EXPIRY_CHANGE_DATE:
        # Jan 1 - Aug 31, 2025: Thursday = weekday 3
        EXPIRY_DAY = 3
    else:
        # Sep 1, 2025 onwards: Tuesday = weekday 1
        EXPIRY_DAY = 1
    
    # Calculate days ahead to next expiry day
    days_ahead = (EXPIRY_DAY - target_date.weekday()) % 7
    
    # If it's already the expiry day, get the next one
    if days_ahead == 0:
        days_ahead = 7
    
    next_expiry = target_date + datetime.timedelta(days=days_ahead)
    
    # Adjust for holidays if necessary
    next_expiry = adjust_expiry_for_holidays(next_expiry)
    
    return next_expiry


def format_expiry_date(expiry_date: datetime.date) -> str:
    """
    Format expiry date for NSE options contract naming.
    Format: DDMMMYY (e.g., 06FEB25)
    
    Args:
        expiry_date (datetime.date): The expiry date to format
        
    Returns:
        str: Formatted expiry string (e.g., '06FEB25')
    """
    return expiry_date.strftime("%d%b%y").upper()


def round_to_strike(price: float, strike_multiple: int = 50) -> int:
    """
    Round price to the nearest strike multiple.
    Default strike multiple for NIFTY is 50.
    
    Args:
        price (float): The price to round
        strike_multiple (int): Strike multiple (default: 50)
        
    Returns:
        int: Rounded strike price
    """
    return int(math.ceil(price / strike_multiple) * strike_multiple)


def get_itm_pe_strikes(nifty_price: float, num_strikes: int = 2) -> List[int]:
    """
    Get In-The-Money (ITM) PE strike prices.
    PE strikes are above the current price (higher strikes are ITM for PE).
    
    Example: If NIFTY is 24510, get 24550PE and 24600PE
    
    Args:
        nifty_price (float): Current NIFTY price at 9:20 AM
        num_strikes (int): Number of ITM strikes to return (default: 2)
        
    Returns:
        List[int]: List of PE strike prices in ascending order
    """
    base_strike = round_to_strike(nifty_price, 50)
    
    # For PE, ITM means strikes ABOVE the price
    pe_strikes = []
    for i in range(0, num_strikes):
        pe_strikes.append(base_strike + (i * 50))
    
    return sorted(pe_strikes)


def get_itm_ce_strikes(nifty_price: float, num_strikes: int = 2) -> List[int]:
    """
    Get In-The-Money (ITM) CE strike prices.
    CE strikes are below the current price (lower strikes are ITM for CE).
    
    Example: If NIFTY is 24510, get 24500CE and 24450CE
    
    Args:
        nifty_price (float): Current NIFTY price at 9:20 AM
        num_strikes (int): Number of ITM strikes to return (default: 2)
        
    Returns:
        List[int]: List of CE strike prices in descending order
    """
    base_strike = round_to_strike(nifty_price, 50)
    
    # For CE, ITM means strikes BELOW the price
    ce_strikes = []
    for i in range(1, num_strikes + 1):
        ce_strikes.append(base_strike - (i * 50))
    
    return sorted(ce_strikes, reverse=True)


def create_contract_symbol(strike: int, option_type: str, expiry_date: datetime.date) -> str:
    """
    Create NSE options contract symbol in the correct format.
    Format: NSE:NIFTY<EXPIRY><STRIKE><TYPE>
    Example: NSE:NIFTY06FEB2524500CE
    
    Args:
        strike (int): Strike price
        option_type (str): 'CE' or 'PE'
        expiry_date (datetime.date): Expiry date
        
    Returns:
        str: Contract symbol for Breeze API
    """
    expiry_str = format_expiry_date(expiry_date)
    return f"NSE:NIFTY{expiry_str}{strike}{option_type}"


def get_date_range_for_candles(date: datetime.date) -> Tuple[str, str]:
    """
    Get date range for fetching intraday candles.
    Returns start and end dates in YYYY-MM-DD format.
    
    Args:
        date (datetime.date): The trading date
        
    Returns:
        Tuple[str, str]: (start_date, end_date) in YYYY-MM-DD format
    """
    date_str = date.strftime("%Y-%m-%d")
    return (date_str, date_str)


def validate_trading_date(date: datetime.date) -> bool:
    """
    Validate if the date is a trading day (Monday-Friday, not a market holiday).
    Currently only checks for weekends.
    
    Args:
        date (datetime.date): Date to validate
        
    Returns:
        bool: True if valid trading date, False otherwise
    """
    # Monday = 0, Sunday = 6
    # Trading happens Monday to Friday
    return date.weekday() < 5  # 0-4 are Monday-Friday
