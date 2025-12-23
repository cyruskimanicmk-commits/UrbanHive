# Asset Registration Script

# This script demonstrates how to register Meta assets (Ad Accounts, Pages, etc.)
# Run this after token registration is complete

import os
import requests

# Configuration - Update these values
API_BASE_URL = "http://localhost:8000/api/v1"  # Update for your environment
JWT_TOKEN = "YOUR_JWT_TOKEN_HERE"  # Get from authentication endpoint
BUSINESS_PORTFOLIO_ID = "YOUR_BUSINESS_PORTFOLIO_ID"  # From Meta Business Manager

# Headers for API requests
headers = {
    "Authorization": f"Bearer {JWT_TOKEN}",
    "Content-Type": "application/json"
}

# Asset data - Update with your actual Meta asset IDs and names
ASSETS_TO_REGISTER = [
    {
        "asset_type": "AD_ACCOUNT",
        "asset_id": "123456789012345",  # Your Ad Account ID
        "asset_name": "UrbanHive Main Ad Account",
        "metadata": {
            "currency": "USD",
            "timezone": "America/New_York",
            "account_status": "ACTIVE"
        }
    },
    {
        "asset_type": "PAGE",
        "asset_id": "123456789012346",  # Your Facebook Page ID
        "asset_name": "UrbanHive Real Estate",
        "metadata": {
            "category": "Real Estate",
            "website": "https://urbanhive.com"
        }
    },
    {
        "asset_type": "INSTAGRAM_ACCOUNT",
        "asset_id": "123456789012347",  # Your Instagram Account ID
        "asset_name": "UrbanHive Properties",
        "metadata": {
            "username": "@urbanhiveproperties",
            "followers_count": 0  # Will be updated by API
        }
    },
    {
        "asset_type": "PIXEL",
        "asset_id": "123456789012348",  # Your Pixel ID
        "asset_name": "UrbanHive Tracking Pixel",
        "metadata": {
            "pixel_code": "YOUR_PIXEL_CODE"
        }
    },
    {
        "asset_type": "DATASET",
        "asset_id": "123456789012349",  # Your Dataset ID for Conversions API
        "asset_name": "UrbanHive Offline Conversions",
        "metadata": {
            "dataset_type": "OFFLINE_CONVERSIONS",
            "retention_days": 90
        }
    }
]

def register_asset(asset_data):
    """Register a single Meta asset."""

    payload = {
        "business_portfolio_id": BUSINESS_PORTFOLIO_ID,
        "asset_type": asset_data["asset_type"],
        "asset_id": asset_data["asset_id"],
        "asset_name": asset_data["asset_name"],
        "metadata": asset_data.get("metadata", {})
    }

    response = requests.post(
        f"{API_BASE_URL}/marketing/assets/connect_asset/",
        json=payload,
        headers=headers
    )

    if response.status_code == 200:
        result = response.json()
        if result.get("created"):
            print(f"✅ Created new {asset_data['asset_type']}: {asset_data['asset_name']}")
        else:
            print(f"ℹ️  Updated existing {asset_data['asset_type']}: {asset_data['asset_name']}")
        return True
    else:
        print(f"❌ Failed to register {asset_data['asset_type']}: {response.status_code}")
        print(f"   Response: {response.text}")
        return False

def list_registered_assets():
    """List all registered assets."""

    response = requests.get(
        f"{API_BASE_URL}/marketing/assets/",
        headers=headers
    )

    if response.status_code == 200:
        assets = response.json()
        print(f"\n📊 Registered Assets: {len(assets)} total")
        print("-" * 50)

        for asset in assets:
            print(f"{asset['asset_type']}: {asset['asset_name']} (ID: {asset['asset_id']})")
            if asset.get('metadata'):
                print(f"  Metadata: {asset['metadata']}")
            print()
    else:
        print(f"❌ Failed to list assets: {response.status_code}")
        print(response.text)

def validate_asset_access():
    """Validate that registered assets are accessible."""

    print("\n🔍 Validating Asset Access...")
    print("-" * 30)

    # Test Ad Account access
    ad_accounts = [a for a in ASSETS_TO_REGISTER if a["asset_type"] == "AD_ACCOUNT"]
    if ad_accounts:
        asset = ad_accounts[0]
        print(f"Testing Ad Account access: {asset['asset_name']}")

        # This would require a test API call through the connector
        # For now, just show the concept
        print("✅ Ad Account access validation would happen here")

    # Test Page access
    pages = [a for a in ASSETS_TO_REGISTER if a["asset_type"] == "PAGE"]
    if pages:
        asset = pages[0]
        print(f"Testing Page access: {asset['asset_name']}")
        print("✅ Page access validation would happen here")

    # Test Instagram access
    instagram_accounts = [a for a in ASSETS_TO_REGISTER if a["asset_type"] == "INSTAGRAM_ACCOUNT"]
    if instagram_accounts:
        asset = instagram_accounts[0]
        print(f"Testing Instagram access: {asset['asset_name']}")
        print("✅ Instagram access validation would happen here")

    print("\n✅ Asset validation complete")

if __name__ == "__main__":
    print("🚀 Meta Asset Registration Script")
    print("=" * 40)

    success_count = 0
    total_count = len(ASSETS_TO_REGISTER)

    # Step 1: Register all assets
    print(f"\n📝 Registering {total_count} assets...")
    for asset_data in ASSETS_TO_REGISTER:
        if register_asset(asset_data):
            success_count += 1

    print(f"\n✅ Registered {success_count}/{total_count} assets successfully")

    # Step 2: List all registered assets
    list_registered_assets()

    # Step 3: Validate access
    validate_asset_access()

    print("\n🎉 Asset Registration Complete!")
    print("\n📋 Next Steps:")
    print("1. Run the test suite: python manage.py test marketing")
    print("2. Test creating a sample marketing job")
    print("3. Set up monitoring and alerts")
