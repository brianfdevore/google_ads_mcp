#!/usr/bin/env python3
"""Delete orphaned campaign budgets from failed campaign creation attempts."""

import os
from google.ads.googleads.client import GoogleAdsClient

# Load the client
credentials_path = os.getenv("GOOGLE_ADS_CREDENTIALS", "/Users/brian/Desktop/GoogleAdsMCP/google-ads.yaml")
client = GoogleAdsClient.load_from_storage(path=credentials_path)

customer_id = "1297582970"

# Budget IDs to remove (orphaned budgets from failed campaign creation attempts)
budget_ids_to_remove = [
    "15319958370",  # Pro-Series SSDNA - Cab Enclosures Budget
    "15324775834",  # Pro-Series SSDNA 2026 Budget
    "15320021487",  # Pro-Series SSDNA Enclosures 2026 Budget
    "15324774463",  # Pro-Series SSDNA Enclosures Budget
    "15320028123",  # SSDNA Pro-Series Search Budget
]

campaign_budget_service = client.get_service("CampaignBudgetService")

operations = []
for budget_id in budget_ids_to_remove:
    operation = client.get_type("CampaignBudgetOperation")
    resource_name = campaign_budget_service.campaign_budget_path(customer_id, budget_id)
    operation.remove = resource_name
    operations.append(operation)

try:
    response = campaign_budget_service.mutate_campaign_budgets(
        customer_id=customer_id, operations=operations
    )
    print(f"Successfully removed {len(response.results)} orphaned budgets!")
    for result in response.results:
        print(f"   Removed: {result.resource_name}")
except Exception as e:
    print(f"Error: {e}")

