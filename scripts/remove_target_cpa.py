#!/usr/bin/env python3
"""Remove Target CPA from Maximize Conversions bidding strategy."""

import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from google.ads.googleads.client import GoogleAdsClient
from google.ads.googleads.errors import GoogleAdsException
from google.protobuf import field_mask_pb2

def remove_target_cpa(customer_id: str, campaign_id: str):
    """Remove Target CPA constraint from Maximize Conversions strategy.

    Args:
        customer_id: The customer ID (digits only)
        campaign_id: The campaign ID (digits only)
    """
    # Initialize client with config from Desktop
    config_path = Path.home() / "Desktop" / "GoogleAdsMCP" / "google-ads.yaml"
    client = GoogleAdsClient.load_from_storage(str(config_path))
    
    campaign_service = client.get_service("CampaignService")
    
    # Create campaign operation
    campaign_operation = client.get_type("CampaignOperation")
    campaign = campaign_operation.update
    
    # Set the campaign resource name
    campaign.resource_name = campaign_service.campaign_path(customer_id, campaign_id)
    
    # Remove the target CPA by setting it to 0 (which means "no target")
    campaign.maximize_conversions.target_cpa_micros = 0

    # Set the update mask
    field_mask = field_mask_pb2.FieldMask(paths=["maximize_conversions.target_cpa_micros"])
    campaign_operation.update_mask.CopyFrom(field_mask)
    
    try:
        # Execute the update
        response = campaign_service.mutate_campaigns(
            customer_id=customer_id,
            operations=[campaign_operation]
        )
        
        print(f"✅ Successfully removed Target CPA from campaign!")
        print(f"   Campaign: {response.results[0].resource_name}")
        print(f"   Bidding Strategy: Maximize Conversions (no target)")
        print(f"\n🎯 The campaign should now bid more aggressively to spend the budget.")
        
        return True
        
    except GoogleAdsException as ex:
        print(f"❌ Error removing Target CPA:")
        for error in ex.failure.errors:
            print(f"   {error.message}")
        return False


if __name__ == "__main__":
    # Customer ID and Campaign ID
    CUSTOMER_ID = "7782061295"
    CAMPAIGN_ID = "23395006972"
    
    print(f"🔧 Removing Target CPA from campaign...")
    print(f"   Customer ID: {CUSTOMER_ID}")
    print(f"   Campaign ID: {CAMPAIGN_ID}")
    print()
    
    success = remove_target_cpa(CUSTOMER_ID, CAMPAIGN_ID)
    
    if success:
        print("\n✅ Done! Check Google Ads UI to confirm the change.")
        sys.exit(0)
    else:
        print("\n❌ Failed to remove Target CPA.")
        sys.exit(1)

