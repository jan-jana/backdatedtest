"""
Configuration file for ICICI Direct Breeze API credentials.
Store your API keys and endpoints here.
"""

# ICICI Direct Breeze API Credentials
API_KEY = "60829^j9Qb6+725757199u37pYyA02Z7"
API_SECRET = "xL5660u7&!1505G5f3m7j57H59M91017"
SESSION_TOKEN = "54581087"  # Will be set after authentication

# API Endpoints
BASE_URL = "https://api.icicidirect.com"
AUTH_ENDPOINT = "/breezeapi/secured/authentication/"
HISTORICAL_DATA_ENDPOINT = "/breezeapi/secured/HistoricalDataV2/"

# Request timeout (in seconds)
REQUEST_TIMEOUT = 30

# Excel file configuration
INPUT_EXCEL = "9_20_candles.xlsx"  # Input file with 9:20 candles
OUTPUT_DIRECTORY = "candle_data"  # Directory to store output Excel files
