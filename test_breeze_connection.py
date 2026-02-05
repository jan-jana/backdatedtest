"""
Test script to verify Breeze API connectivity and data availability.
Helps diagnose authentication and data retrieval issues.
"""

import datetime
from breeze_connect import BreezeConnect
import auth_config as config


def test_breeze_connection():
    """
    Test the Breeze API connection and basic functionality.
    """
    print("\n" + "=" * 70)
    print("BREEZE API CONNECTION TEST")
    print("=" * 70)
    
    if not config.SESSION_TOKEN:
        print("\n✗ SESSION TOKEN NOT CONFIGURED")
        print("  Please add SESSION_TOKEN to auth_config.py")
        return False
    
    try:
        # Step 1: Initialize
        print("\n[1/4] Initializing BreezeConnect...")
        breeze = BreezeConnect(api_key=config.API_KEY)
        print("  ✓ BreezeConnect initialized")
        
        # Step 2: Generate session
        print("\n[2/4] Generating session...")
        breeze.generate_session(
            api_secret=config.API_SECRET,
            session_token=config.SESSION_TOKEN
        )
        print("  ✓ Session generated")
        
        # Step 3: Get customer details (verify authentication)
        print("\n[3/4] Verifying authentication...")
        customer_details = breeze.get_customer_details(api_session=config.SESSION_TOKEN)
        print(f"  Response: {customer_details}")
        
        if customer_details and customer_details.get("status_code") == 200:
            print("  ✓ Authentication verified")
        else:
            print(f"  ⚠ Unexpected response: {customer_details}")
        
        # Step 4: Test historical data fetch
        print("\n[4/4] Testing historical data fetch...")
        print("  Fetching NIFTY 5-minute data...")
        
        from_date = "2025-12-23T09:15:00.000Z"
        to_date = "2025-12-23T16:00:00.000Z"
        
        print(f"    From: {from_date}")
        print(f"    To: {to_date}")
        
        # Test with options
        response = breeze.get_historical_data_v2(
            stock_code="NIFTY",
            exchange_code="NFO",
            product_type="options",
            interval="5minute",
            from_date=from_date,
            to_date=to_date,
            expiry_date="23-Dec-2025",
            right="call",
            strike_price="25850"
        )
        
        print(f"    Response type: {type(response)}")
        if isinstance(response, dict):
            print(f"    Status: {response.get('status_code')}")
            print(f"    Message: {response.get('message')}")
            data = response.get('data', [])
            print(f"    Data records: {len(data) if data else 0}")
            
            if data:
                print(f"    First record: {data[0]}")
        else:
            print(f"    Response: {response}")
        
        return True
        
    except Exception as e:
        print(f"\n✗ Error: {str(e)}")
        import traceback
        traceback.print_exc()
        return False


def test_date_formats():
    """
    Test various date format combinations to identify correct format.
    """
    print("\n" + "=" * 70)
    print("DATE FORMAT TESTING")
    print("=" * 70)
    
    test_date = datetime.date(2025, 12, 23)
    
    formats = {
        "DD-MMM-YYYY": test_date.strftime("%d-%b-%Y"),
        "DD-MMM-YYYY (upper)": test_date.strftime("%d-%b-%Y").upper(),
        "DD/MM/YYYY": test_date.strftime("%d/%m/%Y"),
        "YYYY-MM-DD": test_date.strftime("%Y-%m-%d"),
        "ISO8601": f"{test_date.strftime('%Y-%m-%d')}T00:00:00.000Z"
    }
    
    for name, formatted in formats.items():
        print(f"  {name:25} → {formatted}")


if __name__ == "__main__":
    print("\n📋 ICICI Breeze API Diagnostic Tool\n")
    
    # Check config
    print("Checking configuration...")
    print(f"  API Key: {config.API_KEY[:10]}***")
    print(f"  API Secret: {'*' * 20}")
    print(f"  Session Token: {'*' * 20 if config.SESSION_TOKEN else 'NOT SET'}")
    
    if config.SESSION_TOKEN:
        # Test connection
        test_breeze_connection()
        
        # Show date formats
        test_date_formats()
    else:
        print("\n✗ SESSION TOKEN NOT SET")
        print("  Run setup_breeze_token.py to get a session token")
    
    print("\n" + "=" * 70)
