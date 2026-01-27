#!/usr/bin/env python3
"""Apply campaign optimizations: location targeting, device bids, network settings, ad extensions."""

from ads_mcp.tools.api import get_ads_client
from google.protobuf.field_mask_pb2 import FieldMask

# Configuration
CUSTOMER_ID = "1297582970"
CAMPAIGN_IDS = ["23498903165", "23493862053"]  # Pro-Series SSDNA, Pro-Series SSC

# Location targeting
LOCATION_IDS = ["2840"]  # USA
EXCLUDED_LOCATION_IDS = ["21133", "21134"]  # Alaska, Hawaii

# Device bid adjustments (based on Door/Window campaign analysis)
DEVICE_ADJUSTMENTS = {
    "mobile": 1.0,    # 0% (baseline)
    "desktop": 1.2,   # +20% (better performance)
    "tablet": 0.0,    # -100% (disable - no conversions)
}

# Network settings
SEARCH_NETWORK = True
PARTNER_SEARCH_NETWORK = False  # Disable search partners

def apply_location_targeting():
    """Apply location targeting to campaigns."""
    print("\n" + "="*80)
    print("APPLYING LOCATION TARGETING")
    print("="*80)
    
    ads_client = get_ads_client()
    campaign_criterion_service = ads_client.get_service("CampaignCriterionService")
    
    operations = []
    
    # Add positive location targets
    for campaign_id in CAMPAIGN_IDS:
        for location_id in LOCATION_IDS:
            operation = ads_client.get_type("CampaignCriterionOperation")
            criterion = operation.create
            criterion.campaign = ads_client.get_service("CampaignService").campaign_path(
                CUSTOMER_ID, campaign_id
            )
            criterion.location.geo_target_constant = ads_client.get_service(
                "GeoTargetConstantService"
            ).geo_target_constant_path(location_id)
            criterion.negative = False
            operations.append(operation)
    
    # Add negative location exclusions
    for campaign_id in CAMPAIGN_IDS:
        for location_id in EXCLUDED_LOCATION_IDS:
            operation = ads_client.get_type("CampaignCriterionOperation")
            criterion = operation.create
            criterion.campaign = ads_client.get_service("CampaignService").campaign_path(
                CUSTOMER_ID, campaign_id
            )
            criterion.location.geo_target_constant = ads_client.get_service(
                "GeoTargetConstantService"
            ).geo_target_constant_path(location_id)
            criterion.negative = True
            operations.append(operation)
    
    response = campaign_criterion_service.mutate_campaign_criteria(
        customer_id=CUSTOMER_ID, operations=operations
    )
    
    print(f"✅ Added {len(response.results)} location criteria")
    print(f"   - Positive targets: {len(CAMPAIGN_IDS) * len(LOCATION_IDS)} (USA)")
    print(f"   - Negative exclusions: {len(CAMPAIGN_IDS) * len(EXCLUDED_LOCATION_IDS)} (AK, HI)")


def apply_device_bid_adjustments():
    """Apply device bid adjustments to campaigns."""
    print("\n" + "="*80)
    print("APPLYING DEVICE BID ADJUSTMENTS")
    print("="*80)
    
    ads_client = get_ads_client()
    campaign_criterion_service = ads_client.get_service("CampaignCriterionService")
    
    operations = []
    
    # Map device names to Google Ads device types
    device_map = {
        "mobile": "MOBILE",
        "desktop": "DESKTOP",
        "tablet": "TABLET",
    }
    
    for campaign_id in CAMPAIGN_IDS:
        for device_name, adjustment in DEVICE_ADJUSTMENTS.items():
            device_type = device_map.get(device_name)
            if not device_type:
                continue
            
            operation = ads_client.get_type("CampaignCriterionOperation")
            criterion = operation.update
            
            # Build resource name - device criteria use negative IDs
            # Mobile = -30000, Desktop = -30001, Tablet = -30002
            device_id_map = {"MOBILE": "30000", "DESKTOP": "30001", "TABLET": "30002"}
            criterion_id = device_id_map[device_type]
            
            criterion.resource_name = ads_client.get_service("CampaignCriterionService").campaign_criterion_path(
                CUSTOMER_ID, campaign_id, criterion_id
            )
            
            criterion.bid_modifier = adjustment
            
            operation.update_mask.CopyFrom(FieldMask(paths=["bid_modifier"]))
            operations.append(operation)
    
    response = campaign_criterion_service.mutate_campaign_criteria(
        customer_id=CUSTOMER_ID, operations=operations
    )
    
    print(f"✅ Updated {len(response.results)} device bid adjustments")
    for device, adj in DEVICE_ADJUSTMENTS.items():
        pct = (adj - 1.0) * 100
        if adj == 0.0:
            print(f"   - {device.capitalize()}: -100% (disabled)")
        else:
            print(f"   - {device.capitalize()}: {pct:+.0f}%")


def apply_network_settings():
    """Apply network settings to campaigns."""
    print("\n" + "="*80)
    print("APPLYING NETWORK SETTINGS")
    print("="*80)
    
    ads_client = get_ads_client()
    campaign_service = ads_client.get_service("CampaignService")
    
    operations = []
    
    for campaign_id in CAMPAIGN_IDS:
        operation = ads_client.get_type("CampaignOperation")
        campaign = operation.update
        campaign.resource_name = campaign_service.campaign_path(CUSTOMER_ID, campaign_id)
        
        campaign.network_settings.target_google_search = SEARCH_NETWORK
        campaign.network_settings.target_search_network = PARTNER_SEARCH_NETWORK
        
        operation.update_mask.CopyFrom(
            FieldMask(paths=["network_settings.target_google_search", "network_settings.target_search_network"])
        )
        operations.append(operation)
    
    response = campaign_service.mutate_campaigns(
        customer_id=CUSTOMER_ID, operations=operations
    )
    
    print(f"✅ Updated {len(response.results)} campaigns")
    print(f"   - Google Search: {'Enabled' if SEARCH_NETWORK else 'Disabled'}")
    print(f"   - Search Partners: {'Enabled' if PARTNER_SEARCH_NETWORK else 'Disabled'}")


if __name__ == "__main__":
    print("\n" + "="*80)
    print("CAMPAIGN OPTIMIZATION SCRIPT")
    print("="*80)
    print(f"Customer ID: {CUSTOMER_ID}")
    print(f"Campaigns: {len(CAMPAIGN_IDS)}")
    print("="*80)
    
    try:
        apply_location_targeting()
        apply_device_bid_adjustments()
        apply_network_settings()
        
        print("\n" + "="*80)
        print("✅ ALL OPTIMIZATIONS APPLIED SUCCESSFULLY!")
        print("="*80)
        
    except Exception as e:
        print(f"\n❌ ERROR: {e}")
        raise

