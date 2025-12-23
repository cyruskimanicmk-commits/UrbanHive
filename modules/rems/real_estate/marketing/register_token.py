# Initial Token Registration Script

# This script demonstrates how to register the initial Meta access token
# Run this after completing Meta Business Setup

import os
import requests
from datetime import datetime, timedelta

# Configuration - Update these values
API_BASE_URL = "http://localhost:8000/api/v1"  # Update for your environment
JWT_TOKEN = "YOUR_JWT_TOKEN_HERE"  # Get from authentication endpoint
VAULT_TOKEN = "YOUR_ACTUAL_META_ACCESS_TOKEN"  # From Meta Business Manager

# Headers for API requests
headers = {
    "Authorization": f"Bearer {JWT_TOKEN}",
    "Content-Type": "application/json"
}

def register_meta_token():
    """Register Meta access token in the system."""

    # Calculate token expiry (60 days from now)
    expires_at = datetime.now() + timedelta(days=60)

    token_data = {
        "vault_key_id": "meta_system_token_001",
        "token_type": "SYSTEM_USER",
        "business_portfolio_id": "YOUR_BUSINESS_PORTFOLIO_ID",  # From Meta Business Manager
        "expires_at": expires_at.isoformat(),
        "scopes": [
            "ads_management",
            "pages_read_engagement",
            "instagram_basic",
            "instagram_content_publish",
            "business_management",
            "pages_show_list",
            "instagram_manage_insights",
            "ads_read"
        ],
        "is_active": True,
        "metadata": {
            "created_by": "system_setup",
            "business_manager_url": "https://business.facebook.com/YOUR_BUSINESS_ID",
            "token_version": "1.0"
        }
    }

    response = requests.post(
        f"{API_BASE_URL}/marketing/tokens/",
        json=token_data,
        headers=headers
    )

    if response.status_code == 201:
        print("✅ Meta token registered successfully")
        return response.json()
    else:
        print(f"❌ Failed to register token: {response.status_code}")
        print(response.text)
        return None

def validate_token_registration():
    """Validate that the token registration was successful."""

    response = requests.get(
        f"{API_BASE_URL}/marketing/tokens/validate_token/",
        params={"vault_key_id": "meta_system_token_001"},
        headers=headers
    )

    if response.status_code == 200:
        data = response.json()
        if data["is_valid"]:
            print("✅ Token validation successful")
            print(f"Token expires: {data['expires_at']}")
            return True
        else:
            print("❌ Token validation failed - token may be invalid")
            return False
    else:
        print(f"❌ Token validation request failed: {response.status_code}")
        print(response.text)
        return False

def setup_vault_token():
    """Instructions for storing token in vault (manual step)."""

    print("\n📋 VAULT SETUP REQUIRED:")
    print("=" * 50)
    print("Store the Meta access token in your vault system:")
    print(f"Vault Key: meta_system_token_001")
    print(f"Token Value: {VAULT_TOKEN}")
    print()
    print("For HashiCorp Vault:")
    print(f"vault kv put secret/marketing/meta/meta_system_token_001 token='{VAULT_TOKEN}'")
    print()
    print("For AWS Secrets Manager:")
    print("Create secret: urbanhive/marketing/meta/meta_system_token_001")
    print(f"Value: {{'token': '{VAULT_TOKEN}'}}")
    print()
    print("For Azure Key Vault:")
    print(f"az keyvault secret set --vault-name urbanhive-meta-kv --name meta_system_token_001 --value '{VAULT_TOKEN}'")

if __name__ == "__main__":
    print("🚀 Meta Token Registration Script")
    print("=" * 40)

    # Step 1: Register token in database
    token_result = register_meta_token()
    if not token_result:
        exit(1)

    # Step 2: Validate registration
    if validate_token_registration():
        print("\n✅ Token registration completed successfully!")

        # Step 3: Show vault setup instructions
        setup_vault_token()

        print("\n🎉 Next Steps:")
        print("1. Store token in vault using instructions above")
        print("2. Run asset registration script")
        print("3. Test the marketing connector")
    else:
        print("\n❌ Token registration failed!")
        exit(1)
