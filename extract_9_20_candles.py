import pandas as pd
from datetime import datetime

# Read the CSV file
df = pd.read_csv('NIFTY 50_5minute.csv')

# Convert date column to datetime
df['date'] = pd.to_datetime(df['date'])

# Extract time from datetime
df['time'] = df['date'].dt.strftime('%H:%M:%S')

# Filter only 9:20 AM candles
candles_920 = df[df['time'] == '09:20:00'].copy()

# Extract only required columns
result = candles_920[['date', 'time', 'open', 'high', 'close', 'volume']].reset_index(drop=True)

# Format the date column to show only date
result['date'] = result['date'].dt.strftime('%Y-%m-%d')

# Save to Excel file
result.to_excel('9_20_candles.xlsx', index=False)

print(f"Extracted {len(result)} 9:20 AM candles")
print("\nFirst 10 candles:")
print(result.head(10))
print("\nLast 10 candles:")
print(result.tail(10))
print("\n✓ Results saved to '9_20_candles.xlsx'")
