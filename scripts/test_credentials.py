#!/usr/bin/env python
"""Simple script to test Google Ads API credentials."""

import os
import sys

from google.ads.googleads.client import GoogleAdsClient

def test_credentials():
    """Test Google Ads API credentials by listing accessible accounts."""
    
    # Get credentials path from environment or use default
    credentials_path = os.environ.get(
        "GOOGLE_ADS_CREDENTIALS", 
        os.path.expanduser("~/Desktop/GoogleAdsMCP/google-ads.yaml")
    )
    
    print(f"Loading credentials from: {credentials_path}")
    
    try:
        # Load the Google Ads client
        client = GoogleAdsClient.load_from_storage(credentials_path)
        print("✅ Successfully loaded Google Ads client!")
        
        # Get the customer service
        customer_service = client.get_service("CustomerService")
        
        # List accessible customers
        accessible_customers = customer_service.list_accessible_customers()
        resource_names = accessible_customers.resource_names
        
        print(f"\n✅ Successfully connected to Google Ads API!")
        print(f"Found {len(resource_names)} accessible customer(s):")
        
        for resource_name in resource_names:
            customer_id = resource_name.split("/")[-1]
            print(f"  - Customer ID: {customer_id}")
        
        return True
        
    except FileNotFoundError:
        print(f"❌ Error: Credentials file not found at {credentials_path}")
        return False
    except Exception as e:
        print(f"❌ Error connecting to Google Ads API: {e}")
        return False

if __name__ == "__main__":
    success = test_credentials()
    sys.exit(0 if success else 1)

