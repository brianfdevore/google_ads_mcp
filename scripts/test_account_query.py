#!/usr/bin/env python
"""Script to test querying a specific Google Ads account."""

import os
import sys

from google.ads.googleads.client import GoogleAdsClient
from google.ads.googleads.errors import GoogleAdsException

def query_account_info(customer_id: str):
    """Query basic information from a Google Ads account.
    
    Args:
        customer_id: The customer ID (without dashes)
    """
    
    # Get credentials path from environment or use default
    credentials_path = os.environ.get(
        "GOOGLE_ADS_CREDENTIALS", 
        os.path.expanduser("~/Desktop/GoogleAdsMCP/google-ads.yaml")
    )
    
    print(f"Loading credentials from: {credentials_path}")
    print(f"Querying account: {customer_id}\n")
    
    try:
        # Load the Google Ads client
        client = GoogleAdsClient.load_from_storage(credentials_path)
        
        # Get the GoogleAdsService
        ga_service = client.get_service("GoogleAdsService")
        
        # Query 1: Get account information
        print("=" * 60)
        print("ACCOUNT INFORMATION")
        print("=" * 60)
        
        account_query = """
            SELECT
                customer.id,
                customer.descriptive_name,
                customer.currency_code,
                customer.time_zone,
                customer.status
            FROM customer
            LIMIT 1
        """
        
        response = ga_service.search(customer_id=customer_id, query=account_query)
        
        for row in response:
            print(f"Customer ID: {row.customer.id}")
            print(f"Account Name: {row.customer.descriptive_name}")
            print(f"Currency: {row.customer.currency_code}")
            print(f"Time Zone: {row.customer.time_zone}")
            print(f"Status: {row.customer.status.name}")
        
        # Query 2: Get campaigns
        print("\n" + "=" * 60)
        print("CAMPAIGNS")
        print("=" * 60)
        
        campaign_query = """
            SELECT
                campaign.id,
                campaign.name,
                campaign.status,
                campaign.advertising_channel_type
            FROM campaign
            ORDER BY campaign.name
        """
        
        response = ga_service.search(customer_id=customer_id, query=campaign_query)
        
        campaigns = list(response)
        print(f"Found {len(campaigns)} campaign(s):\n")
        
        for row in campaigns:
            print(f"  Campaign ID: {row.campaign.id}")
            print(f"  Name: {row.campaign.name}")
            print(f"  Status: {row.campaign.status.name}")
            print(f"  Type: {row.campaign.advertising_channel_type.name}")
            print()
        
        # Query 3: Get campaign metrics (last 30 days)
        print("=" * 60)
        print("CAMPAIGN METRICS (Last 30 Days)")
        print("=" * 60)
        
        metrics_query = """
            SELECT
                campaign.id,
                campaign.name,
                metrics.impressions,
                metrics.clicks,
                metrics.cost_micros,
                metrics.conversions
            FROM campaign
            WHERE segments.date DURING LAST_30_DAYS
            ORDER BY campaign.name
        """
        
        response = ga_service.search(customer_id=customer_id, query=metrics_query)
        
        # Aggregate metrics by campaign
        campaign_metrics = {}
        for row in response:
            campaign_id = row.campaign.id
            if campaign_id not in campaign_metrics:
                campaign_metrics[campaign_id] = {
                    'name': row.campaign.name,
                    'impressions': 0,
                    'clicks': 0,
                    'cost': 0,
                    'conversions': 0
                }
            
            campaign_metrics[campaign_id]['impressions'] += row.metrics.impressions
            campaign_metrics[campaign_id]['clicks'] += row.metrics.clicks
            campaign_metrics[campaign_id]['cost'] += row.metrics.cost_micros
            campaign_metrics[campaign_id]['conversions'] += row.metrics.conversions
        
        if campaign_metrics:
            for campaign_id, metrics in campaign_metrics.items():
                cost_dollars = metrics['cost'] / 1_000_000
                ctr = (metrics['clicks'] / metrics['impressions'] * 100) if metrics['impressions'] > 0 else 0
                
                print(f"\n  Campaign: {metrics['name']}")
                print(f"  Impressions: {metrics['impressions']:,}")
                print(f"  Clicks: {metrics['clicks']:,}")
                print(f"  Cost: ${cost_dollars:,.2f}")
                print(f"  CTR: {ctr:.2f}%")
                print(f"  Conversions: {metrics['conversions']:.2f}")
        else:
            print("\nNo metrics data available for the last 30 days.")
        
        print("\n" + "=" * 60)
        print("✅ Successfully queried account data!")
        print("=" * 60)
        
        return True
        
    except GoogleAdsException as ex:
        print(f"\n❌ Google Ads API Error:")
        print(f"Request ID: {ex.request_id}")
        for error in ex.failure.errors:
            print(f"  Error: {error.message}")
            if error.location:
                for field in error.location.field_path_elements:
                    print(f"    Field: {field.field_name}")
        return False
    except Exception as e:
        print(f"\n❌ Error: {e}")
        return False

if __name__ == "__main__":
    # Remove dashes from customer ID
    customer_id = "7782061295"
    success = query_account_info(customer_id)
    sys.exit(0 if success else 1)

