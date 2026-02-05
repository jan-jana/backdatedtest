"""
NSE Market Holidays for 2025.
Static file for maintaining market closure dates.
Add new holidays as they are announced by NSE.

Format: datetime.date(YYYY, MM, DD)
"""

import datetime

# NSE Market Holidays for 2025
MARKET_HOLIDAYS_2025 = [
    datetime.date(2025, 2, 26),   # Mahashivratri (Wed)
    datetime.date(2025, 3, 14),   # Holi (Fri)
    datetime.date(2025, 3, 31),   # Id-ul-Fitr (Mon)
    datetime.date(2025, 4, 10),   # Shri Mahavir Jayanti (Thu)
    datetime.date(2025, 4, 14),   # Dr. Baba Saheb Ambedkar Jayanti (Mon)
    datetime.date(2025, 4, 18),   # Good Friday (Fri)
    datetime.date(2025, 5, 1),    # Maharashtra Day (Thu)
    datetime.date(2025, 8, 15),   # Independence Day (Fri)
    datetime.date(2025, 8, 27),   # Ganesh Chaturthi (Wed)
    datetime.date(2025, 10, 2),   # Mahatma Gandhi Jayanti / Dussehra (Thu)
    datetime.date(2025, 10, 21),  # Diwali — Laxmi Pujan (Tue) - Closed; Muhurat Trading held
    datetime.date(2025, 10, 22),  # Diwali — Balipratipada (Wed)
    datetime.date(2025, 11, 5),   # Guru Nanak Jayanti (Wed)
    datetime.date(2025, 12, 25),  # Christmas (Thu)
]


def get_all_holidays() -> list:
    """
    Get list of all market holidays.
    
    Returns:
        list: List of datetime.date objects representing market holidays
    """
    return MARKET_HOLIDAYS_2025


def is_market_closed(date: datetime.date) -> bool:
    """
    Check if market is closed on the given date.
    
    Args:
        date (datetime.date): Date to check
        
    Returns:
        bool: True if market is closed (holiday or weekend), False otherwise
    """
    # Check if it's a weekend (Saturday=5, Sunday=6)
    if date.weekday() >= 5:
        return True
    
    # Check if it's a market holiday
    if date in MARKET_HOLIDAYS_2025:
        return True
    
    return False


def add_holiday(date: datetime.date, reason: str = None) -> None:
    """
    Add a new holiday to the list.
    Note: This adds to the runtime list only. To persist, manually add to source code.
    
    Args:
        date (datetime.date): Holiday date
        reason (str): Optional reason for the holiday
    """
    if date not in MARKET_HOLIDAYS_2025:
        MARKET_HOLIDAYS_2025.append(date)
        print(f"✓ Added holiday: {date.strftime('%Y-%m-%d')} ({reason})")
    else:
        print(f"⚠ Holiday already exists: {date.strftime('%Y-%m-%d')}")


def remove_holiday(date: datetime.date) -> None:
    """
    Remove a holiday from the list.
    
    Args:
        date (datetime.date): Holiday date to remove
    """
    if date in MARKET_HOLIDAYS_2025:
        MARKET_HOLIDAYS_2025.remove(date)
        print(f"✓ Removed holiday: {date.strftime('%Y-%m-%d')}")
    else:
        print(f"⚠ Holiday not found: {date.strftime('%Y-%m-%d')}")
