#!/usr/bin/env python3
"""Create ad groups for Pro-Series SSDNA and SSC campaigns."""

import yaml
from pathlib import Path

# Load keyword recommendations
keyword_file = Path("ads_mcp/context/businesses/skidsteercabs/intelligence/phase-1-search-behavior/keyword-recommendations.yaml")
with open(keyword_file) as f:
    data = yaml.safe_load(f)

# Campaign IDs from the created campaigns
SSDNA_CAMPAIGN_ID = "23498903165"
SSC_CAMPAIGN_ID = "23493862053"
CUSTOMER_ID = "1297582970"

# Extract ad groups for each product line
ssdna_ad_groups = data["product_lines"]["pro_series_ssdna"]["ad_groups"]
ssc_ad_groups = data["product_lines"]["pro_series_ssc"]["ad_groups"]

print(f"Creating {len(ssdna_ad_groups)} ad groups for Pro-Series SSDNA campaign...")
print(f"Creating {len(ssc_ad_groups)} ad groups for Pro-Series SSC campaign...")
print(f"Total: {len(ssdna_ad_groups) + len(ssc_ad_groups)} ad groups\n")

# Display the ad groups that will be created
print("=" * 80)
print("PRO-SERIES SSDNA AD GROUPS (21):")
print("=" * 80)
for i, ag in enumerate(ssdna_ad_groups, 1):
    print(f"{i:2d}. {ag['ad_group_name']}")
    print(f"    Product: {ag['product']['title']}")
    print(f"    Keywords: {len(ag['keywords'])}")
    print()

print("=" * 80)
print("PRO-SERIES SSC AD GROUPS (7):")
print("=" * 80)
for i, ag in enumerate(ssc_ad_groups, 1):
    print(f"{i:2d}. {ag['ad_group_name']}")
    print(f"    Product: {ag['product']['title']}")
    print(f"    Keywords: {len(ag['keywords'])}")
    print()

print("=" * 80)
print(f"TOTAL: {len(ssdna_ad_groups) + len(ssc_ad_groups)} ad groups to create")
print("=" * 80)

