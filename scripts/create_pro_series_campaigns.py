#!/usr/bin/env python3
"""Create Pro-Series SSDNA and SSC campaigns directly."""

import os
from google.ads.googleads.client import GoogleAdsClient

# Load the client
credentials_path = os.getenv("GOOGLE_ADS_CREDENTIALS", "/Users/brian/Desktop/GoogleAdsMCP/google-ads.yaml")
client = GoogleAdsClient.load_from_storage(path=credentials_path)

customer_id = "1297582970"

# Campaign 1: Pro-Series SSDNA
print("Creating Pro-Series SSDNA campaign...")
campaign_budget_service = client.get_service("CampaignBudgetService")
budget_operation = client.get_type("CampaignBudgetOperation")
budget = budget_operation.create
budget.name = "Pro-Series SSDNA Budget"
budget.amount_micros = 47000000  # $47/day
budget.delivery_method = client.enums.BudgetDeliveryMethodEnum.STANDARD

budget_response = campaign_budget_service.mutate_campaign_budgets(
    customer_id=customer_id, operations=[budget_operation]
)
budget_resource_name = budget_response.results[0].resource_name
print(f"  Created budget: {budget_resource_name}")

# Create campaign
campaign_service = client.get_service("CampaignService")
campaign_operation = client.get_type("CampaignOperation")
campaign = campaign_operation.create
campaign.name = "Pro-Series SSDNA - Cab Enclosures"
campaign.campaign_budget = budget_resource_name
campaign.advertising_channel_type = client.enums.AdvertisingChannelTypeEnum.SEARCH
campaign.status = client.enums.CampaignStatusEnum.PAUSED
campaign.contains_eu_political_advertising = client.enums.EuPoliticalAdvertisingStatusEnum.DOES_NOT_CONTAIN_EU_POLITICAL_ADVERTISING
campaign.maximize_conversions.target_cpa_micros = 0

campaign_response = campaign_service.mutate_campaigns(
    customer_id=customer_id, operations=[campaign_operation]
)
print(f"  Created campaign: {campaign_response.results[0].resource_name}")

# Campaign 2: Pro-Series SSC
print("\nCreating Pro-Series SSC campaign...")
budget_operation2 = client.get_type("CampaignBudgetOperation")
budget2 = budget_operation2.create
budget2.name = "Pro-Series SSC Budget"
budget2.amount_micros = 86000000  # $86/day
budget2.delivery_method = client.enums.BudgetDeliveryMethodEnum.STANDARD

budget_response2 = campaign_budget_service.mutate_campaign_budgets(
    customer_id=customer_id, operations=[budget_operation2]
)
budget_resource_name2 = budget_response2.results[0].resource_name
print(f"  Created budget: {budget_resource_name2}")

# Create campaign
campaign_operation2 = client.get_type("CampaignOperation")
campaign2 = campaign_operation2.create
campaign2.name = "Pro-Series SSC - Cab Enclosures"
campaign2.campaign_budget = budget_resource_name2
campaign2.advertising_channel_type = client.enums.AdvertisingChannelTypeEnum.SEARCH
campaign2.status = client.enums.CampaignStatusEnum.PAUSED
campaign2.contains_eu_political_advertising = client.enums.EuPoliticalAdvertisingStatusEnum.DOES_NOT_CONTAIN_EU_POLITICAL_ADVERTISING
campaign2.maximize_conversions.target_cpa_micros = 0

campaign_response2 = campaign_service.mutate_campaigns(
    customer_id=customer_id, operations=[campaign_operation2]
)
print(f"  Created campaign: {campaign_response2.results[0].resource_name}")

print("\n✅ Both campaigns created successfully in PAUSED status!")

