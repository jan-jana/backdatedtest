"""
3 Candle Trading Strategy Backtester
Analyzes 5-minute candle data to execute a pattern-based trading strategy.
Logic: Enter if 3 continuous candles are Red or Green.
Risk: SL 15 points, Trail by 10 points.
"""

import pandas as pd
import datetime
from typing import List, Dict, Optional, Tuple
import os


class TradeRecord:
    """Represents a single trade with entry/exit details."""
    
    def __init__(self, date: datetime.date, contract: str, contract_type: str, entry_time: str, entry_price: float, pattern: str):
        self.date = date
        self.contract = contract
        self.contract_type = contract_type  # NEAR, NEAR+1
        self.option_type = self._extract_option_type(contract)  # CE, PE
        self.entry_time = entry_time
        self.entry_price = entry_price
        self.pattern = pattern  # '3GREEN' or '3RED'
        self.exit_time = None
        self.exit_price = None
        self.profit_loss = None
        self.status = None  # PROFIT, LOSS, BREAKEVEN
        self.highest_profit = 0  # Track highest profit for trailing stop
        self.current_tsl = -15  # Initial Stop Loss at 15 points
        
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
            'Pattern': self.pattern,
            'Entry_Time': self.entry_time,
            'Entry_Price': self.entry_price,
            'Exit_Time': self.exit_time,
            'Exit_Price': self.exit_price,
            'Points': points_str,
            'Profit_Loss': self.profit_loss,
            'Status': self.status
        }


class ThreeCandleBacktester:
    """Main backtester for the 3-candle pattern strategy."""
    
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
        self.sheet_name = sheet_name
        self.data = None
        self.trades = []
        self.summary_stats = {}
        self.output_dir = "backtest_results_3candle"
        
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
            
            # Handle time column
            if 'time' in self.data.columns:
                self.data['time'] = pd.to_datetime(self.data['time'])
            elif 'datetime' in self.data.columns:
                self.data['time'] = pd.to_datetime(self.data['datetime'])
            else:
                self.data['time'] = self.data['date']
            
            # Extract year from date
            self.data['year'] = self.data['date'].dt.year
            
            print(f"✓ Loaded {len(self.data)} records")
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
        print("BACKTESTING: 3 Continuous Candle Strategy")
        print("=" * 70)
        
        try:
            unique_dates = sorted(self.data['date'].dt.date.unique())
            contract_types = self.data['contract_type'].unique()
            option_types = ['CE', 'PE']
            
            processed = 0
            total_combinations = len(unique_dates) * len(contract_types) * len(option_types)
            
            for date in unique_dates:
                for contract_type in contract_types:
                    for option_type in option_types:
                        processed += 1
                        
                        mask = (self.data['date'] == pd.Timestamp(date)) & \
                               (self.data['contract_type'] == contract_type) & \
                               (self.data['type'] == option_type)
                        
                        contracts = self.data[mask]['symbol'].unique()
                        
                        for contract in contracts:
                            candles = self.get_daily_candles(date, contract)
                            if candles is not None and len(candles) > 0:
                                self._execute_strategy(date, contract, contract_type, option_type, candles)
                        
                        if processed % 50 == 0:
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
        Execute 3-candle strategy for a specific contract.
        
        Strategy:
        1. Check last 3 candles.
        2. If 3 Green (Close > Open) OR 3 Red (Close < Open) -> Enter.
        3. Entry at Close of 3rd candle.
        4. Stop Loss: 15 points.
        5. Trail: By 10 points (High - 10).
        """
        current_trade = None
        valid_candles = candles.dropna(subset=['time', 'low', 'close', 'high', 'open'])
        
        if len(valid_candles) < 3:
            return
        
        # Rolling window of 3 candles
        window = []
        
        for idx, row in valid_candles.iterrows():
            candle_time = row['time'].strftime('%H:%M:%S')
            candle_close = row['close']
            
            # 1. Manage Active Trade
            if current_trade is not None:
                profit_loss = candle_close - current_trade.entry_price
                
                # Update highest profit
                if profit_loss > current_trade.highest_profit:
                    current_trade.highest_profit = profit_loss
                
                # Update Trailing Stop Loss
                # Logic: Initial SL is -15. Trail is High - 10.
                # We take the higher of the two (tighter stop).
                # Note: High - 10 is usually > -15 immediately, so effective SL is often 10 points.
                trail_level = current_trade.highest_profit - 10
                current_trade.current_tsl = max(-15, trail_level)
                
                # Check Exit
                if profit_loss <= current_trade.current_tsl:
                    exit_price = current_trade.entry_price + current_trade.current_tsl
                    current_trade.close_trade(candle_time, exit_price, 'TSL_HIT')
                    self.trades.append(current_trade)
                    current_trade = None
                    window = [] # Reset window after trade
                    continue
            
            # 2. Check Entry Conditions (if no trade active)
            window.append(row)
            if len(window) > 3:
                window.pop(0)
            
            if current_trade is None and len(window) == 3:
                c1, c2, c3 = window
                
                # Check for 3 Green
                is_3_green = all(c['close'] > c['open'] for c in [c1, c2, c3])
                
                # Check for 3 Red
                is_3_red = all(c['close'] < c['open'] for c in [c1, c2, c3])
                
                if is_3_green or is_3_red:
                    pattern = '3GREEN' if is_3_green else '3RED'
                    entry_price = c3['close']
                    
                    current_trade = TradeRecord(date, contract, contract_type, candle_time, entry_price, pattern)
                    # Trade entered at close of this candle, will be managed starting next candle
    
    
    def calculate_statistics(self):
        """Calculate success rate statistics."""
        # Reuse logic from original but adapted for new output format if needed
        # For now, standard stats are fine
        if not self.trades:
            return False
            
        summary_data = []
        years = sorted(set(t.date.year for t in self.trades))
        
        for year in years:
            year_trades = [t for t in self.trades if t.date.year == year]
            total = len(year_trades)
            profitable = sum(1 for t in year_trades if t.status == 'PROFIT')
            total_points = sum(t.profit_loss for t in year_trades)
            
            summary_data.append({
                'Year': year,
                'Total_Trades': total,
                'Win_Rate': f"{(profitable/total*100):.2f}%" if total else "0%",
                'Total_Points': f"{total_points:.2f}"
            })
        
        self.summary_stats = pd.DataFrame(summary_data)
        return True

    def save_results(self) -> bool:
        """Save results to Excel."""
        output_file = os.path.join(self.output_dir, "3CANDLE_RESULTS.xlsx")
        trade_dicts = [t.to_dict() for t in self.trades]
        pd.DataFrame(trade_dicts).to_excel(output_file, index=False)
        print(f"✓ Results saved to: {output_file}")
        return True

    def run(self) -> bool:
        if not self.load_data(): return False
        if not self.backtest_strategy(): return False
        self.calculate_statistics()
        return self.save_results()


if __name__ == "__main__":
    # Default to loading consolidated file
    # Adjust sheet_name if specific month needed, e.g., sheet_name="Apr2025"
    backtester = ThreeCandleBacktester()
    backtester.run()