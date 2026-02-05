"""
Data processing and Excel file management.
Handles reading from input Excel and writing candle data to output Excel files.
"""

import pandas as pd
import os
import datetime
from typing import List, Dict, Optional


def read_9_20_candles(file_path: str = "9_20_candles.xlsx") -> Optional[pd.DataFrame]:
    """
    Read the 9:20 AM candles from Excel file.
    Expected columns: date, time, open, high, close, volume
    
    Args:
        file_path (str): Path to the Excel file containing 9:20 candles
        
    Returns:
        Optional[pd.DataFrame]: DataFrame with candle data, or None if file not found
    """
    try:
        df = pd.read_excel(file_path)
        
        # Convert date column to datetime
        df['date'] = pd.to_datetime(df['date'])
        
        print(f"✓ Loaded {len(df)} records from {file_path}")
        print(f"  Date range: {df['date'].min()} to {df['date'].max()}")
        
        return df
        
    except FileNotFoundError:
        print(f"✗ File not found: {file_path}")
        return None
    except Exception as e:
        print(f"✗ Error reading Excel file: {str(e)}")
        return None


def filter_dates_from(df: pd.DataFrame, start_date: datetime.date) -> pd.DataFrame:
    """
    Filter candle data to include only dates from the specified start date onwards.
    
    Args:
        df (pd.DataFrame): Input DataFrame with date column
        start_date (datetime.date): Start date for filtering
        
    Returns:
        pd.DataFrame: Filtered DataFrame
    """
    start_datetime = pd.Timestamp(start_date)
    filtered_df = df[df['date'] >= start_datetime].copy()
    
    print(f"✓ Filtered {len(filtered_df)} records from {start_date}")
    
    return filtered_df.reset_index(drop=True)


def get_920_close_price(df: pd.DataFrame, date: datetime.date) -> Optional[float]:
    """
    Get the 9:20 AM close price for a specific date.
    
    Args:
        df (pd.DataFrame): DataFrame with 9:20 candle data
        date (datetime.date): Date to fetch price for
        
    Returns:
        Optional[float]: Close price for the 9:20 AM candle, or None if not found
    """
    target_date = pd.Timestamp(date)
    
    # Filter for the specific date
    date_data = df[df['date'] == target_date]
    
    if len(date_data) > 0:
        close_price = date_data.iloc[0]['close']
        return close_price
    
    return None


def ensure_output_directory(directory: str = "candle_data") -> str:
    """
    Ensure the output directory exists, create if it doesn't.
    
    Args:
        directory (str): Directory path to create
        
    Returns:
        str: Absolute path to the directory
    """
    abs_path = os.path.abspath(directory)
    
    if not os.path.exists(abs_path):
        os.makedirs(abs_path)
        print(f"✓ Created directory: {abs_path}")
    
    return abs_path


def save_candles_to_excel_monthly(all_data: List[Dict], output_file: str) -> bool:
    """
    Save 5-minute candle data to a single Excel file with monthly sheets.
    Each month gets its own sheet with all contracts combined.
    
    Args:
        all_data (List[Dict]): List of all candle records across all dates and contracts
        output_file (str): Output Excel file path
        
    Returns:
        bool: True if successfully saved, False otherwise
    """
    try:
        if not all_data:
            print(f"✗ No data to save")
            return False
        
        # Convert to DataFrame
        df = pd.DataFrame(all_data)
        
        # Parse date and create month key
        df['date'] = pd.to_datetime(df['date'])
        df['month_key'] = df['date'].dt.strftime('%b%Y')  # e.g., 'Oct2025'
        
        # Format date and time for display
        df['date'] = df['date'].dt.strftime('%Y-%m-%d')
        
        # Determine mode based on file existence
        if os.path.exists(output_file):
            mode = 'a'
            if_sheet_exists = 'replace'
        else:
            mode = 'w'
            if_sheet_exists = None

        # Create Excel writer
        kwargs = {'engine': 'openpyxl', 'mode': mode}
        if mode == 'a':
            kwargs['if_sheet_exists'] = if_sheet_exists
            
        with pd.ExcelWriter(output_file, **kwargs) as writer:
            
            # Group data by month and write to separate sheets
            for month_key, month_data in df.groupby('month_key'):
                # Drop the month_key column before writing
                month_df = month_data.drop('month_key', axis=1)
                
                # Reorder columns for better readability
                cols = month_df.columns.tolist()
                if 'date' in cols:
                    cols.remove('date')
                    cols = ['date'] + cols
                month_df = month_df[cols]
                
                # Write to sheet with month name
                month_df.to_excel(writer, sheet_name=month_key, index=False)
                print(f"  ✓ Sheet '{month_key}' saved with {len(month_df)} records")
        
        print(f"✓ Data written to: {output_file}")
        return True
        
    except Exception as e:
        print(f"✗ Error saving Excel file: {str(e)}")
        return False


def save_candles_to_excel(candle_data: List[Dict], output_file: str, 
                         date: datetime.date, contracts: List[str]) -> bool:
    """
    Save 5-minute candle data to Excel file.
    Each contract gets its own sheet in the Excel workbook.
    (Deprecated: Use save_candles_to_excel_monthly instead)
    
    Args:
        candle_data (List[Dict]): List of candle records with contract data
        output_file (str): Output Excel file path
        date (datetime.date): Trading date (for reference)
        contracts (List[str]): List of contracts included in the data
        
    Returns:
        bool: True if successfully saved, False otherwise
    """
    try:
        # Create Excel writer
        with pd.ExcelWriter(output_file, engine='openpyxl') as writer:
            
            # Group data by contract
            for contract in contracts:
                contract_data = [row for row in candle_data if row['symbol'] == contract]
                
                if contract_data:
                    df = pd.DataFrame(contract_data)
                    
                    # Format date and time columns
                    if 'date' in df.columns:
                        df['date'] = pd.to_datetime(df['date']).dt.strftime('%Y-%m-%d')
                    if 'time' in df.columns:
                        df['time'] = df['time'].astype(str)
                    
                    # Use contract name as sheet name (max 31 chars)
                    sheet_name = contract[-15:] if len(contract) > 15 else contract
                    
                    df.to_excel(writer, sheet_name=sheet_name, index=False)
                    print(f"  ✓ Sheet '{sheet_name}' with {len(df)} records")
        
        print(f"✓ Saved candle data to: {output_file}")
        return True
        
    except Exception as e:
        print(f"✗ Error saving Excel file: {str(e)}")
        return False


def get_output_filename(date: datetime.date = None, output_dir: str = "candle_data") -> str:
    """
    Generate output filename for candle data.
    Format: NIFTY_OPTIONS_CONSOLIDATED.xlsx (single file for all data)
    
    Args:
        date (datetime.date): Not used (for backward compatibility)
        output_dir (str): Output directory path
        
    Returns:
        str: Full path to output file
    """
    filename = "NIFTY_OPTIONS_CONSOLIDATED.xlsx"
    return os.path.join(output_dir, filename)


def create_summary_report(results: Dict) -> pd.DataFrame:
    """
    Create a summary report of processed dates and contracts.
    
    Args:
        results (Dict): Dictionary with processing results
        
    Returns:
        pd.DataFrame: Summary DataFrame
    """
    summary_data = []
    
    for date, data in results.items():
        summary_data.append({
            'Date': date,
            'Expiry': data.get('expiry'),
            'NIFTY_9_20_Price': data.get('nifty_price'),
            'PE_Contracts': data.get('pe_contracts'),
            'CE_Contracts': data.get('ce_contracts'),
            'Status': data.get('status'),
            'Records_Saved': data.get('record_count', 0)
        })
    
    return pd.DataFrame(summary_data)
