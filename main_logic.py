"""
Main logic and orchestration for options trading data collection.
Coordinates all components to fetch and process options data.
"""

import datetime
import sys
import time
from typing import List, Dict, Optional, Tuple
import utils
import breeze_auth
import data_handler
import auth_config as config


class OptionsDataCollector:
    """
    Main orchestrator for collecting options data for all dates and contracts.
    Handles the complete workflow from reading input to saving output.
    """
    
    def __init__(self, start_date: datetime.date = None, end_date: datetime.date = None):
        """
        Initialize the Options Data Collector.
        
        Args:
            start_date (datetime.date): Start date for data collection (default: Jan 1, 2024)
            end_date (datetime.date): End date for data collection (default: Sep 30, 2025)
        """
        self.start_date = start_date or datetime.date(2025, 1, 1)
        self.end_date = end_date or datetime.date(2026, 1, 31)
        self.breeze_client = None
        self.candles_df = None
        self.output_dir = None
        self.results = {}
        self.all_candle_data = []  # Accumulate all candles across all dates
        self.current_month_data = []  # Buffer for current month data
        self.contract_info = {}  # Store contract metadata (NEAR, NEAR+1)
        self.last_month = None  # Track month changes for throttling
    
    
    def setup(self) -> bool:
        """
        Initialize all components: Breeze API client, load Excel data, create output directory.
        
        Returns:
            bool: True if setup successful, False otherwise
        """
        print("=" * 60)
        print("SETUP: Initializing Options Data Collector")
        print("=" * 60)
        
        # Initialize Breeze API client
        print("\n[1/3] Initializing Breeze API...")
        self.breeze_client = breeze_auth.initialize_breeze_client()
        if not self.breeze_client:
            print("✗ Failed to initialize Breeze API")
            return False
        
        # Load 9:20 candles Excel file
        print("\n[2/3] Loading 9:20 candles Excel...")
        self.candles_df = data_handler.read_9_20_candles(config.INPUT_EXCEL)
        if self.candles_df is None:
            print("✗ Failed to load candles Excel file")
            return False
        
        # Filter dates from start_date onwards
        self.candles_df = data_handler.filter_dates_from(self.candles_df, self.start_date)
        if len(self.candles_df) == 0:
            print(f"✗ No data available from {self.start_date}")
            return False
        
        # Create output directory
        print("\n[3/3] Creating output directory...")
        self.output_dir = data_handler.ensure_output_directory(config.OUTPUT_DIRECTORY)
        
        print("\n✓ Setup completed successfully!")
        return True
    
    
    def process_date(self, date: datetime.date) -> Optional[Dict]:
        """
        Process a single trading date:
        1. Find next weekly expiry
        2. Get 9:20 close price
        3. Identify PE and CE contracts
        4. Fetch candle data for all contracts
        5. Save to Excel
        
        Args:
            date (datetime.date): Date to process
            
        Returns:
            Optional[Dict]: Processing results, or None if failed
        """
        print(f"\n{'─' * 60}")
        print(f"Processing: {date.strftime('%Y-%m-%d (%A)')}")
        print(f"{'─' * 60}")
        
        # Validate trading date (skip weekends)
        if not utils.validate_trading_date(date):
            print(f"⊘ Skipped (Weekend)")
            return None
        
        # Step 1: Find next weekly expiry
        expiry_date = utils.get_next_weekly_expiry(date)
        expiry_str = utils.format_expiry_date(expiry_date)
        print(f"[1/5] Expiry identified: {expiry_date.strftime('%Y-%m-%d (%A)')} ({expiry_str})")
        
        # Step 2: Get 9:20 AM close price
        nifty_price = data_handler.get_920_close_price(self.candles_df, date)
        if nifty_price is None:
            print(f"[2/5] ✗ No 9:20 price available for this date")
            return None
        print(f"[2/5] NIFTY 9:20 Close: {nifty_price:.2f}")
        
        # Step 3: Identify PE and CE contracts
        pe_strikes = utils.get_itm_pe_strikes(nifty_price, num_strikes=2)
        ce_strikes = utils.get_itm_ce_strikes(nifty_price, num_strikes=2)
        
        pe_contracts = [utils.create_contract_symbol(strike, "PE", expiry_date) 
                       for strike in pe_strikes]
        ce_contracts = [utils.create_contract_symbol(strike, "CE", expiry_date) 
                       for strike in ce_strikes]
        
        all_contracts = pe_contracts + ce_contracts
        
        print(f"[3/5] Contracts identified:")
        print(f"      PE Strikes: {pe_strikes} → {pe_contracts}")
        print(f"      CE Strikes: {ce_strikes} → {ce_contracts}")
        
        # Step 4: Fetch candle data for all contracts
        print(f"[4/5] Fetching 1-minute candle data...")
        
        # Convert date to ISO8601 format for Breeze API
        # Format: YYYY-MM-DDTHH:MM:SS.000Z (with milliseconds)
        date_str = date.strftime('%Y-%m-%d')
        from_date = f"{date_str}T09:15:00.000Z"
        to_date = f"{date_str}T15:30:00.000Z"
        
        # Convert expiry date to ISO8601 format (YYYY-MM-DDTHH:MM:SS.000Z)
        # Use 07:00:00 IST for expiry
        expiry_iso = f"{expiry_date.strftime('%Y-%m-%d')}T07:00:00.000Z"
        
        print(f"      Date range: {from_date} to {to_date}")
        print(f"      Expiry date: {expiry_iso}")
        
        all_candle_data = []
        successful_contracts = []
        
        # Process PE contracts
        for idx, strike in enumerate(pe_strikes):
            candle_data = self.breeze_client.get_historical_data_v2(
                stock_code="NIFTY",
                exchange_code="NFO",
                product_type="options",
                interval="1minute",
                from_date=from_date,
                to_date=to_date,
                expiry_date=expiry_iso,
                right="put",
                strike_price=str(strike)
            )
            
            if candle_data:
                contract_name = utils.create_contract_symbol(strike, "PE", expiry_date)
                contract_type = "NEAR" if idx == 0 else "NEAR+1"
                
                for candle in candle_data:
                    all_candle_data.append({
                        'date': date,
                        'time': candle.get('datetime'),
                        'symbol': contract_name,
                        'type': 'PE',
                        'strike': strike,
                        'contract_type': contract_type,
                        'nifty_9_20_price': nifty_price,
                        'open': candle.get('open'),
                        'high': candle.get('high'),
                        'low': candle.get('low'),
                        'close': candle.get('close'),
                        'volume': candle.get('volume')
                    })
                successful_contracts.append(contract_name)
        
        # Process CE contracts (reversed order because closest to price should be NEAR)
        for idx, strike in enumerate(reversed(ce_strikes)):
            candle_data = self.breeze_client.get_historical_data_v2(
                stock_code="NIFTY",
                exchange_code="NFO",
                product_type="options",
                interval="1minute",
                from_date=from_date,
                to_date=to_date,
                expiry_date=expiry_iso,
                right="call",
                strike_price=str(strike)
            )
            
            if candle_data:
                contract_name = utils.create_contract_symbol(strike, "CE", expiry_date)
                contract_type = "NEAR" if idx == 0 else "NEAR+1"
                
                for candle in candle_data:
                    all_candle_data.append({
                        'date': date,
                        'time': candle.get('datetime'),
                        'symbol': contract_name,
                        'type': 'CE',
                        'strike': strike,
                        'contract_type': contract_type,
                        'nifty_9_20_price': nifty_price,
                        'open': candle.get('open'),
                        'high': candle.get('high'),
                        'low': candle.get('low'),
                        'close': candle.get('close'),
                        'volume': candle.get('volume')
                    })
                successful_contracts.append(contract_name)
        
        if not all_candle_data:
            print(f"      ✗ No candle data retrieved")
            return None
        
        print(f"      ✓ Retrieved data for {len(successful_contracts)}/{len(all_contracts)} contracts")
        print(f"      ✓ Total records: {len(all_candle_data)}")
        
        # Accumulate data instead of saving immediately
        self.all_candle_data.extend(all_candle_data)
        self.current_month_data.extend(all_candle_data)
        
        result = {
            'date': date,
            'expiry': expiry_str,
            'nifty_price': nifty_price,
            'pe_contracts': pe_contracts,
            'ce_contracts': ce_contracts,
            'status': 'SUCCESS',
            'record_count': len(all_candle_data)
        }
        print(f"✓ Processing completed for {date.strftime('%Y-%m-%d')}")
        return result
    
    
    def run(self) -> bool:
        """
        Main execution loop: process all dates from start_date onwards.
        Accumulates all data and saves to single Excel file with monthly sheets at the end.
        
        Returns:
            bool: True if execution completed, False if errors occurred
        """
        if not self.setup():
            print("\n✗ Setup failed. Aborting.")
            return False
        
        print("\n" + "=" * 60)
        print("EXECUTION: Starting data collection")
        print("=" * 60)
        
        # Get unique dates from candles data
        unique_dates = sorted(self.candles_df['date'].dt.date.unique())
        
        # Filter dates within start_date and end_date range
        unique_dates = [d for d in unique_dates if self.start_date <= d <= self.end_date]
        total_dates = len(unique_dates)
        
        # Process all dates (Oct, Nov, Dec 2025 and Jan 2026)
        print(f"\nProcessing {total_dates} dates...")
        
        success_count = 0
        for idx, date in enumerate(unique_dates, 1):
            # Check for month change to throttle
            current_month = (date.year, date.month)
            if self.last_month is not None and current_month != self.last_month:
                # Save accumulated data for the previous month
                if self.current_month_data:
                    print(f"\n💾 Month completed. Appending data to Excel...")
                    output_file = data_handler.get_output_filename(output_dir=self.output_dir)
                    data_handler.save_candles_to_excel_monthly(self.current_month_data, output_file)
                    self.current_month_data = []  # Clear buffer
                
                print(f"\n⏳ Month changed. Pausing for 30 seconds...")
                time.sleep(30)
            self.last_month = current_month
            
            try:
                result = self.process_date(date)
                if result:
                    self.results[str(date)] = result
                    success_count += 1
            except Exception as e:
                print(f"✗ Error processing {date}: {str(e)}")
                continue
        
        # Save any remaining data (final month)
        if self.current_month_data:
            print(f"\n💾 Saving remaining data...")
            output_file = data_handler.get_output_filename(output_dir=self.output_dir)
            data_handler.save_candles_to_excel_monthly(self.current_month_data, output_file)
        
        # Print summary
        print("\n" + "=" * 60)
        print("SUMMARY")
        print("=" * 60)
        print(f"Total dates processed: {total_dates}")
        print(f"Successful: {success_count}")
        print(f"Failed: {total_dates - success_count}")
        print(f"Success rate: {(success_count/total_dates*100):.1f}%" if total_dates > 0 else "N/A")
        print(f"Total records saved: {len(self.all_candle_data)}")
        
        # Save summary report
        if self.results:
            summary_df = data_handler.create_summary_report(self.results)
            summary_file = f"{self.output_dir}/SUMMARY_REPORT.xlsx"
            summary_df.to_excel(summary_file, index=False)
            print(f"\n✓ Summary report saved: {summary_file}")
        
        # Cleanup
        if self.breeze_client:
            self.breeze_client.close()
        
        return True


def main():
    """
    Main entry point for the options data collection system.
    """
    try:
        # Initialize collector: Jan 1, 2023 to Dec 31, 2024
        collector = OptionsDataCollector(
            start_date=datetime.date(2024, 1, 1),
            end_date=datetime.date(2024, 12, 31)
        )
        
        # Run the complete workflow
        success = collector.run()
        
        if success:
            print("\n✓ Data collection completed successfully!")
            return 0
        else:
            print("\n✗ Data collection failed!")
            return 1
            
    except KeyboardInterrupt:
        print("\n\n⊘ Execution interrupted by user")
        return 130
    except Exception as e:
        print(f"\n✗ Unexpected error: {str(e)}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
