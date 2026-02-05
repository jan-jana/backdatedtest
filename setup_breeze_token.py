"""
Helper script to generate the correct login URL for Breeze API session token.
Handles URL encoding of API keys with special characters.
"""

import urllib.parse
import auth_config as config


def generate_login_url() -> str:
    """
    Generate the correct login URL with proper URL encoding.
    Special characters in API key (like +, =, !) must be encoded.
    
    Returns:
        str: Full login URL with encoded API key
    """
    encoded_api_key = urllib.parse.quote_plus(config.API_KEY)
    login_url = f"https://api.icicidirect.com/apiuser/login?api_key={encoded_api_key}"
    return login_url


def print_login_instructions():
    """
    Print step-by-step instructions to obtain session token.
    """
    print("\n" + "=" * 70)
    print("ICICI BREEZE API - SESSION TOKEN SETUP")
    print("=" * 70)
    
    print("\n⚠ ERROR: Session token not available in auth_config.py")
    print("\nTo fix this, follow these steps:\n")
    
    print("Step 1: Verify API Credentials")
    print("  • Check if your API Key is registered with ICICI Direct")
    print("  • Current API Key (first 10 chars): " + config.API_KEY[:10] + "***")
    print("  • If you don't have an API Key, contact: breezeapi@icicisecurities.com\n")
    
    print("Step 2: Generate Login URL")
    login_url = generate_login_url()
    print(f"  Copy and open this URL in your browser:\n")
    print(f"  {login_url}\n")
    
    print("Step 3: Login")
    print("  • Enter your ICICI Direct account credentials")
    print("  • You should see a session token displayed\n")
    
    print("Step 4: Update Configuration")
    print("  • Copy the session token from the page")
    print("  • Open auth_config.py")
    print("  • Replace line: SESSION_TOKEN = None")
    print("  • With: SESSION_TOKEN = \"<your_session_token_here>\"")
    print("  • Save the file\n")
    
    print("Step 5: Run the program again")
    print("  • Execute: python main_logic.py\n")
    
    print("=" * 70)
    print("\nTroubleshooting:\n")
    print("• 'Public Key does not exist' → API Key not registered")
    print("  Solution: Contact ICICI Direct to register your API Key\n")
    
    print("• 'Invalid session' → Session token expired")
    print("  Solution: Get a new session token from the login URL\n")
    
    print("• 'Permission denied' → API permissions not granted")
    print("  Solution: Check account settings in ICICI Direct")
    print("=" * 70 + "\n")


if __name__ == "__main__":
    print_login_instructions()
    
    # Also save the URL to a file for easy access
    login_url = generate_login_url()
    with open("BREEZE_LOGIN_URL.txt", "w") as f:
        f.write("ICICI Breeze API Login URL\n")
        f.write("=" * 70 + "\n\n")
        f.write("Copy and paste this URL in your browser:\n\n")
        f.write(login_url + "\n\n")
        f.write("After login, you will receive a session token.\n")
        f.write("Update auth_config.py with this token.\n")
    
    print("✓ Login URL saved to: BREEZE_LOGIN_URL.txt")
