"""
Trading Strategy Backtester
Analyzes 5-minute candle data to execute the low-based trading strategy.
Tracks trades with entry/exit, P&L, and generates success statistics.
"""

import pandas as pd
import datetime
from typing import List, Dict, Optional, Tuple
import os


class TradeRecord:
    """Represents a single trade with entry/exit details."""
    
    def __init__(self, date: datetime.date, contract: str, contract_type: str, entry_time: str, entry_price: float):
        self.date = date
        self.contract = contract
        self.contract_type = contract_type  # NEAR, NEAR+1
        self.option_type = self._extract_option_type(contract)  # CE, PE
        self.entry_time = entry_time
        self.entry_price = entry_price
        self.exit_time = None
        self.exit_price = None
        self.profit_loss = None
        self.status = None  # PROFIT_HIT, TSL_HIT
        self.highest_profit = 0  # Track highest profit for trailing stop
        self.current_tsl = -15  # Current trailing stop level (starts at -15)
        
    def _extract_option_type(self, contract: str) -> str:
        """Extract CE or PE from contract symbol."""
        if 'CE' in contract:
            return 'CE'
        elif 'PE' in contract:
            return 'PE'
        return 'UNKNOWN'
    
    def close_trade(self, exit_time: str, exit_price: float, reason: str):
        """Close the trade with exit details."""
        self.exit_time = exit_time
        self.exit_price = exit_price
        self.profit_loss = exit_price - self.entry_price
        
        # Determine status based on profit/loss
        if self.profit_loss > 0:
            self.status = 'PROFIT'
        elif self.profit_loss < 0:
            self.status = 'LOSS'
        else:
            self.status = 'BREAKEVEN'
    
    def to_dict(self) -> Dict:
        """Convert trade to dictionary for DataFrame."""
        # Format points with +/- sign
        if self.profit_loss > 0:
            points_str = f"+{self.profit_loss:.2f}"
        elif self.profit_loss < 0:
            points_str = f"{self.profit_loss:.2f}"
        else:
            points_str = "0.00"
        
        return {
            'Year': self.date.year,
            'Date': self.date,
            'Contract': self.contract,
            'Type': self.option_type,
            'Contract_Type': self.contract_type,
            'Entry_Time': self.entry_time,
            'Entry_Price': self.entry_price,
            'Exit_Time': self.exit_time,
            'Exit_Price': self.exit_price,
            'Points': points_str,
            'Profit_Loss': self.profit_loss,
            'Status': self.status
        }


class TradingStrategyBacktester:
    """Main backtester for the low-based trading strategy."""
    
    def __init__(self, input_files: List[str] = None, sheet_name: str = None):
        """
        Initialize the backtester.
        
        Args:
            input_files (List[str]): List of consolidated options data Excel files
            sheet_name (str): Specific sheet name to load (e.g., 'Apr2025')
        """
        self.input_files = input_files or [
            "candle_data/NIFTY_OPTIONS_CONSOLIDATED_2025.xlsx"
        ]
        self.sheet_name = sheet_name  # If specified, load only this sheet
        self.data = None
        self.trades = []
        self.summary_stats = {}
        self.output_dir = "backtest_results"
        
        # Ensure output directory exists
        if not os.path.exists(self.output_dir):
            os.makedirs(self.output_dir)
    
    
    def load_data(self) -> bool:
        """Load data from all consolidated Excel files or specific sheet."""
        try:
            print("Loading consolidated options data from Excel files...")
            
            dfs = []
            
            for input_file in self.input_files:
                if not os.path.exists(input_file):
                    print(f"  ⊘ File not found: {input_file}")
                    continue
                
                print(f"  Loading: {input_file}")
                
                # If specific sheet name provided, load only that sheet
                if self.sheet_name:
                    try:
                        df = pd.read_excel(input_file, sheet_name=self.sheet_name)
                        dfs.append(df)
                        print(f"    ✓ Loaded sheet '{self.sheet_name}'")
                    except Exception as e:
                        print(f"    ✗ Error loading sheet '{self.sheet_name}': {str(e)}")
                        continue
                else:
                    # Read all sheets
                    xls = pd.ExcelFile(input_file)
                    
                    for sheet in xls.sheet_names:
                        df = pd.read_excel(input_file, sheet_name=sheet)
                        print(f"  Loaded sheet: {sheet}")
                        dfs.append(df)
            
            if not dfs:
                print("✗ No data files found")
                return False
            
            self.data = pd.concat(dfs, ignore_index=True)
            
            # Convert date column to datetime
            self.data['date'] = pd.to_datetime(self.data['date'])
            
            # Handle time column - might be 'time', 'datetime', or neither
            if 'time' in self.data.columns:
                self.data['time'] = pd.to_datetime(self.data['time'])
            elif 'datetime' in self.data.columns:
                self.data['time'] = pd.to_datetime(self.data['datetime'])
            else:
                print(f"  ⚠ Warning: No 'time' or 'datetime' column found. Using 'date' as fallback.")
                self.data['time'] = self.data['date']
            
            # Extract year from date
            self.data['year'] = self.data['date'].dt.year
            
            print(f"✓ Loaded {len(self.data)} records")
            print(f"  Date range: {self.data['date'].min()} to {self.data['date'].max()}")
            print(f"  Years covered: {sorted(self.data['year'].unique())}")
            
            return True
            
        except Exception as e:
            print(f"✗ Error loading data: {str(e)}")
            return False
    
    
    def get_daily_candles(self, date: datetime.date, contract: str) -> Optional[pd.DataFrame]:
        """Get all 5-minute candles for a specific date and contract."""
        mask = (self.data['date'] == pd.Timestamp(date)) & (self.data['symbol'] == contract)
        candles = self.data[mask].sort_values('time').reset_index(drop=True)
        
        return candles if len(candles) > 0 else None
    
    
    def backtest_strategy(self) -> bool:
        """Execute the backtesting strategy."""
        print("\n" + "=" * 70)
        print("BACKTESTING: Low-based Trading Strategy")
        print("=" * 70)
        
        try:
            # Get unique dates and contracts
            unique_dates = sorted(self.data['date'].dt.date.unique())
            
            # Group by contract type for analysis
            contract_types = self.data['contract_type'].unique()
            option_types = ['CE', 'PE']
            
            total_combinations = len(unique_dates) * len(contract_types) * len(option_types)
            processed = 0
            
            print(f"\nData Summary:")
            print(f"  Total unique dates: {len(unique_dates)}")
            print(f"  Contract types: {list(contract_types)}")
            print(f"  Option types: {option_types}")
            print(f"  Total combinations to process: {total_combinations}")
            print(f"  Total records in data: {len(self.data)}")
            print(f"  Available columns: {list(self.data.columns)}")
            
            for date in unique_dates:
                for contract_type in contract_types:
                    for option_type in option_types:
                        processed += 1
                        
                        # Filter for this combination
                        mask = (self.data['date'] == pd.Timestamp(date)) & \
                               (self.data['contract_type'] == contract_type) & \
                               (self.data['type'] == option_type)
                        
                        contracts = self.data[mask]['symbol'].unique()
                        
                        for contract in contracts:
                            # Get daily candles
                            candles = self.get_daily_candles(date, contract)
                            
                            if candles is not None and len(candles) > 0:
                                # Run strategy for this contract
                                self._execute_strategy(date, contract, contract_type, option_type, candles)
                        
                        # Progress indicator
                        if processed % 20 == 0:
                            print(f"  Progress: {processed}/{total_combinations} combinations processed")
            
            print(f"\n✓ Backtesting completed")
            print(f"  Total trades executed: {len(self.trades)}")
            
            return True
            
        except Exception as e:
            print(f"✗ Error during backtesting: {str(e)}")
            import traceback
            traceback.print_exc()
            return False
    
    
    def _execute_strategy(self, date: datetime.date, contract: str, contract_type: str, 
                         option_type: str, candles: pd.DataFrame):
        """
        Execute strategy for a specific contract throughout the day.
        
        Strategy:
        1. Track lowest low in sequence
        2. When new low < previous low, place order at low * 1.3
        3. If any candle's high >= order price, enter trade
        4. Exit on +10 profit or -10 stop loss
        """
        running_low = None
        order_price = None
        current_trade = None
        
        # Debug: Check candle data
        valid_candles = candles.dropna(subset=['time', 'low', 'close', 'high', 'open'])
        
        if len(valid_candles) == 0:
            return
        
        # Debug output for first contract of each day
        if contract == valid_candles['symbol'].iloc[0] if len(valid_candles) > 0 else False:
            print(f"\n  DEBUG {date} {contract}:")
            print(f"    Total candles: {len(valid_candles)}")
            print(f"    Price range: {valid_candles['low'].min():.2f} - {valid_candles['high'].max():.2f}")
        
        for idx, row in valid_candles.iterrows():
            candle_low = row['low']
            candle_high = row['high']
            candle_close = row['close']
            candle_open = row['open']
            candle_time = row['time'].strftime('%H:%M:%S')
            
            # Initialize running_low with first candle
            if running_low is None:
                running_low = candle_low
                order_price = candle_low * 1.8
                continue
            
            # Only update running_low if current low is LOWER (never overwrite upward)
            if candle_low < running_low:
                running_low = candle_low
                order_price = running_low * 1.8
                current_trade = None  # Reset any pending trade
            
            # Check if we have a pending order and current candle hits it
            if order_price is not None and current_trade is None:
                if candle_high >= order_price:
                    # Entry triggered
                    current_trade = TradeRecord(date, contract, contract_type, candle_time, order_price)
                    order_price = None  # Clear order
            
            # Check for exit conditions if we have an open trade
            if current_trade is not None:
                profit_loss = candle_close - current_trade.entry_price
                
                # Update highest profit reached
                if profit_loss > current_trade.highest_profit:
                    current_trade.highest_profit = profit_loss
                    
                    # Update trailing stop loss: moves up by the profit increase
                    # Initial TSL is -15, trails by 15 points from high
                    current_trade.current_tsl = -10 + profit_loss
                
                # Check trailing stop loss (only exit condition)
                if profit_loss <= current_trade.current_tsl:
                    exit_price = current_trade.entry_price + current_trade.current_tsl
                    current_trade.close_trade(candle_time, exit_price, 'TSL_HIT')
                    self.trades.append(current_trade)
                    current_trade = None
                    # Don't reset running_low - keep tracking from absolute lowest
                    order_price = None
                    # Don't reset running_low - keep tracking from absolute lowest
                    order_price = None
    
    
    def calculate_statistics(self):
        """Calculate success rate statistics for each contract type and year."""
        print("\n" + "=" * 70)
        print("CALCULATING STATISTICS")
        print("=" * 70)
        
        if not self.trades:
            print("✗ No trades executed - cannot calculate statistics")
            return False
        
        # Group trades by year, contract_type and option_type
        summary_data = []
        
        years = sorted(set(t.date.year for t in self.trades))
        contract_types = ['NEAR', 'NEAR+1']
        option_types = ['CE', 'PE']
        
        for year in years:
            print(f"\nYear {year}:")
            
            for contract_type in contract_types:
                for option_type in option_types:
                    mask = [t.date.year == year and t.contract_type == contract_type and t.option_type == option_type 
                           for t in self.trades]
                    type_trades = [t for t, m in zip(self.trades, mask) if m]
                    
                    if type_trades:
                        total = len(type_trades)
                        profitable = sum(1 for t in type_trades if t.status == 'PROFIT')
                        losses = sum(1 for t in type_trades if t.status == 'LOSS')
                        
                        # Calculate total points and average
                        total_points = sum(t.profit_loss for t in type_trades)
                        avg_points = total_points / total if total > 0 else 0
                        
                        success_pct = (profitable / total * 100) if total > 0 else 0
                        loss_pct = (losses / total * 100) if total > 0 else 0
                        
                        summary_data.append({
                            'Year': year,
                            'Contract_Type': contract_type,
                            'Option_Type': option_type,
                            'Total_Trades': total,
                            'Profitable_Trades': profitable,
                            'Loss_Trades': losses,
                            'Success_Rate_%': round(success_pct, 2),
                            'Loss_Rate_%': round(loss_pct, 2),
                            'Total_Points': round(total_points, 2),
                            'Avg_Points_Per_Trade': round(avg_points, 2)
                        })
                        
                        points_sign = "+" if total_points > 0 else ""
                        print(f"  {contract_type} {option_type}: {total} trades | Success: {success_pct:.2f}% | Total Points: {points_sign}{total_points:.2f} | Avg: {points_sign}{avg_points:.2f}")
        
        self.summary_stats = pd.DataFrame(summary_data)
        return True
    
    
    def save_results(self) -> bool:
        """Save trade details and summary statistics to Excel."""
        try:
            print("\n" + "=" * 70)
            print("SAVING RESULTS")
            print("=" * 70)
            
            output_file = os.path.join(self.output_dir, "BACKTEST_RESULTS.xlsx")
            
            # Convert trades to DataFrame
            trade_dicts = [t.to_dict() for t in self.trades]
            trades_df = pd.DataFrame(trade_dicts)
            
            # Write to Excel with multiple sheets
            with pd.ExcelWriter(output_file, engine='openpyxl') as writer:
                # Sheet 1: All trade details
                trades_df.to_excel(writer, sheet_name='Trade_Details', index=False)
                print(f"  ✓ Sheet 'Trade_Details' with {len(trades_df)} trades")
                
                # Sheet 2: Summary statistics
                self.summary_stats.to_excel(writer, sheet_name='Summary_Statistics', index=False)
                print(f"  ✓ Sheet 'Summary_Statistics' with {len(self.summary_stats)} rows")
            
            print(f"\n✓ Results saved to: {output_file}")
            return True
            
        except Exception as e:
            print(f"✗ Error saving results: {str(e)}")
            return False
    
    
    def run(self) -> bool:
        """Execute the complete backtesting workflow."""
        print("=" * 70)
        print("TRADING STRATEGY BACKTESTER")
        print("=" * 70)
        
        # Load data
        if not self.load_data():
            return False
        
        # Execute strategy
        if not self.backtest_strategy():
            return False
        
        # Calculate statistics
        if not self.calculate_statistics():
            return False
        
        # Save results
        if not self.save_results():
            return False
        
        print("\n" + "=" * 70)
        print("✓ BACKTESTING COMPLETED SUCCESSFULLY")
        print("=" * 70)
        return True


def main():
    """Main entry point."""
    try:
        # Load all sheets from NIFTY_OPTIONS_CONSOLIDATED.xlsx
        backtester = TradingStrategyBacktester(sheet_name=None)
        success = backtester.run()
        return 0 if success else 1
        
    except Exception as e:
        print(f"✗ Unexpected error: {str(e)}")
        return 1


if __name__ == "__main__":
    import sys
    sys.exit(main())
