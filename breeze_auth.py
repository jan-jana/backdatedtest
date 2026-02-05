"""
ICICI Direct Breeze API authentication and connection management.
Uses the official breeze-connect Python library for API interactions.
"""

from breeze_connect import BreezeConnect
import auth_config as config
from typing import Optional
import urllib.parse


class BreezeAPI:
    """
    Manages ICICI Direct Breeze API using the official breeze-connect library.
    Handles authentication and data retrieval.
    """
    
    def __init__(self):
        """
        Initialize the Breeze API client with configuration.
        """
        self.api_key = config.API_KEY
        self.api_secret = config.API_SECRET
        self.session_token = config.SESSION_TOKEN
        self.breeze = None
    
    
    def authenticate(self) -> bool:
        """
        Authenticate with ICICI Breeze API using official library.
        
        Step 1: Get session token from login URL
        Step 2: Initialize BreezeConnect with API key
        Step 3: Generate session using session token and API secret
        
        Returns:
            bool: True if authentication successful, False otherwise
        """
        try:
            print(f"  Step 1: Initialize BreezeConnect client...")
            self.breeze = BreezeConnect(api_key=self.api_key)
            print(f"  ✓ BreezeConnect initialized")
            
            print(f"  Step 2: Generating session...")
            
            # Use the provided session token (user must obtain it manually)
            if not self.session_token:
                print(f"  ⚠ Session token not provided in config.")
                print(f"  To obtain session token:")
                print(f"    1. Visit: https://api.icicidirect.com/apiuser/login?api_key={urllib.parse.quote_plus(self.api_key)}")
                print(f"    2. Login with your ICICI Direct credentials")
                print(f"    3. Copy the session token and add to auth_config.py")
                return False
            
            # Generate session with the token
            self.breeze.generate_session(
                api_secret=self.api_secret,
                session_token=self.session_token
            )
            
            print(f"  ✓ Session generated successfully")
            
            # Verify authentication by fetching customer details
            try:
                customer_details = self.breeze.get_customer_details(api_session=self.session_token)
                print(f"  ✓ Authentication verified")
                return True
            except Exception as e:
                print(f"  ✗ Session verification failed: {str(e)}")
                return False
                
        except Exception as e:
            print(f"✗ Authentication error: {str(e)}")
            import traceback
            traceback.print_exc()
            return False
    
    
    def get_historical_data_v2(self, stock_code: str, exchange_code: str, 
                              product_type: str, interval: str = "5minute",
                              from_date: str = None, to_date: str = None,
                              expiry_date: str = None, right: str = None, 
                              strike_price: str = None) -> Optional[list]:
        """
        Fetch historical candle data using BreezeConnect v2 API.
        Supports equity, futures, and options.
        
        Args:
            stock_code (str): Stock/instrument code (e.g., 'NIFTY', 'RELIND')
            exchange_code (str): Exchange code ('NSE', 'NFO', 'BSE', 'BFO')
            product_type (str): Product type ('cash', 'futures', 'options')
            interval (str): Candle interval ('1second', '1minute', '5minute', '30minute', '1day')
            from_date (str): Start date in ISO8601 format (e.g., '2025-02-03T09:20:00.000Z')
            to_date (str): End date in ISO8601 format (e.g., '2025-02-03T09:21:00.000Z')
            expiry_date (str): Expiry date (required for options/futures) in DD-MMM-YYYY format
            right (str): Option right ('call' or 'put', required for options)
            strike_price (str): Strike price (required for options)
            
        Returns:
            Optional[list]: List of candle data, or None if failed
        """
        if not self.breeze:
            print("✗ Breeze client not initialized. Please authenticate first.")
            return None
        
        try:
            # Build parameters
            params = {
                "stock_code": stock_code,
                "exchange_code": exchange_code,
                "product_type": product_type,
                "interval": interval,
                "from_date": from_date,
                "to_date": to_date
            }
            
            # Add optional parameters for options/futures
            if expiry_date:
                params["expiry_date"] = expiry_date
            if right:
                params["right"] = right
            if strike_price:
                params["strike_price"] = strike_price
            
            # Make API call
            response = self.breeze.get_historical_data_v2(**params)
            
            # Process response
            if response:
                if isinstance(response, dict):
                    # Check for success response
                    status = response.get('Status')
                    success_data = response.get('Success')  # Data is in 'Success' key!
                    error = response.get('Error')
                    data = response.get('data')
                    
                    # If successful and has data in 'Success' key
                    if success_data and isinstance(success_data, list):
                        return success_data
                    
                    # If successful but no data in 'Success' key, try 'data' key
                    if data and isinstance(data, list):
                        return data
                    
                    # If successful but no data
                    if status == 200 and not (success_data or data):
                        return None
                    
                    # If error
                    if error and status != 200:
                        return None
                    
                    # Unknown format
                    return None
                else:
                    return None
            else:
                return None
                
        except Exception as e:
            print(f"    ✗ Exception: {str(e)}")
            import traceback
            traceback.print_exc()
            return None
    
    
    def is_authenticated(self) -> bool:
        """
        Check if the API client is authenticated.
        
        Returns:
            bool: True if authenticated, False otherwise
        """
        return self.breeze is not None
    
    
    def close(self):
        """
        Close the session and clean up resources.
        """
        # BreezeConnect doesn't require explicit session closing
        self.breeze = None


def initialize_breeze_client() -> Optional[BreezeAPI]:
    """
    Initialize and authenticate Breeze API client.
    This is the main entry point for setting up API connections.
    
    Returns:
        Optional[BreezeAPI]: Authenticated BreezeAPI client, or None if authentication fails
    """
    print("Initializing ICICI Breeze API...")
    client = BreezeAPI()
    
    if client.authenticate():
        return client
    else:
        return None
