#!/usr/bin/env python3
"""Script to create a backup of a Google Ads account."""

import argparse
import json
import os
import sys
from datetime import datetime, timezone

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from ads_mcp.tools.api import get_ads_client
from ads_mcp.utils import ROOT_DIR
from google.ads.googleads.errors import GoogleAdsException


# Queries to export all critical account data
BACKUP_QUERIES = {
    "campaigns": """
        SELECT
            campaign.id,
            campaign.name,
            campaign.status,
            campaign.advertising_channel_type,
            campaign.bidding_strategy_type,
            campaign.target_cpa.target_cpa_micros,
            campaign.target_roas.target_roas,
            campaign.campaign_budget,
            campaign.start_date,
            campaign.end_date,
            campaign.network_settings.target_google_search,
            campaign.network_settings.target_search_network,
            campaign.network_settings.target_content_network,
            campaign.network_settings.target_partner_search_network
        FROM campaign
        WHERE campaign.status != 'REMOVED'
    """,
    "ad_groups": """
        SELECT
            ad_group.id,
            ad_group.name,
            ad_group.status,
            ad_group.campaign,
            ad_group.type,
            ad_group.cpc_bid_micros,
            ad_group.target_cpa_micros
        FROM ad_group
        WHERE ad_group.status != 'REMOVED'
    """,
    "keywords": """
        SELECT
            ad_group_criterion.criterion_id,
            ad_group_criterion.keyword.text,
            ad_group_criterion.keyword.match_type,
            ad_group_criterion.status,
            ad_group_criterion.ad_group,
            ad_group_criterion.cpc_bid_micros,
            ad_group_criterion.final_urls,
            ad_group_criterion.final_mobile_urls
        FROM ad_group_criterion
        WHERE ad_group_criterion.type = 'KEYWORD'
          AND ad_group_criterion.status != 'REMOVED'
    """,
    "negative_keywords_campaign": """
        SELECT
            campaign_criterion.criterion_id,
            campaign_criterion.keyword.text,
            campaign_criterion.keyword.match_type,
            campaign_criterion.campaign,
            campaign_criterion.negative
        FROM campaign_criterion
        WHERE campaign_criterion.type = 'KEYWORD'
          AND campaign_criterion.negative = true
    """,
    "negative_keywords_ad_group": """
        SELECT
            ad_group_criterion.criterion_id,
            ad_group_criterion.keyword.text,
            ad_group_criterion.keyword.match_type,
            ad_group_criterion.ad_group,
            ad_group_criterion.negative
        FROM ad_group_criterion
        WHERE ad_group_criterion.type = 'KEYWORD'
          AND ad_group_criterion.negative = true
    """,
    "shared_sets": """
        SELECT
            shared_set.id,
            shared_set.name,
            shared_set.type,
            shared_set.status
        FROM shared_set
        WHERE shared_set.status != 'REMOVED'
    """,
    "shared_criteria": """
        SELECT
            shared_criterion.shared_set,
            shared_criterion.keyword.text,
            shared_criterion.keyword.match_type,
            shared_criterion.type
        FROM shared_criterion
    """,
    "ads": """
        SELECT
            ad_group_ad.ad.id,
            ad_group_ad.ad.type,
            ad_group_ad.ad.responsive_search_ad.headlines,
            ad_group_ad.ad.responsive_search_ad.descriptions,
            ad_group_ad.ad.final_urls,
            ad_group_ad.ad.final_mobile_urls,
            ad_group_ad.status,
            ad_group_ad.ad_group
        FROM ad_group_ad
        WHERE ad_group_ad.status != 'REMOVED'
    """,
    "campaign_budgets": """
        SELECT
            campaign_budget.id,
            campaign_budget.name,
            campaign_budget.amount_micros,
            campaign_budget.delivery_method,
            campaign_budget.explicitly_shared,
            campaign_budget.status
        FROM campaign_budget
        WHERE campaign_budget.status != 'REMOVED'
    """,
    "assets_sitelinks": """
        SELECT
            campaign_asset.campaign,
            campaign_asset.asset,
            campaign_asset.field_type,
            campaign_asset.status,
            asset.sitelink_asset.link_text,
            asset.sitelink_asset.description1,
            asset.sitelink_asset.description2,
            asset.final_urls
        FROM campaign_asset
        WHERE campaign_asset.field_type = 'SITELINK'
          AND campaign_asset.status != 'REMOVED'
    """,
    "assets_callouts": """
        SELECT
            campaign_asset.campaign,
            campaign_asset.asset,
            campaign_asset.field_type,
            campaign_asset.status,
            asset.callout_asset.callout_text,
            asset.callout_asset.start_date,
            asset.callout_asset.end_date
        FROM campaign_asset
        WHERE campaign_asset.field_type = 'CALLOUT'
          AND campaign_asset.status != 'REMOVED'
    """,
    "assets_structured_snippets": """
        SELECT
            campaign_asset.campaign,
            campaign_asset.asset,
            campaign_asset.field_type,
            campaign_asset.status,
            asset.structured_snippet_asset.header,
            asset.structured_snippet_asset.values
        FROM campaign_asset
        WHERE campaign_asset.field_type = 'STRUCTURED_SNIPPET'
          AND campaign_asset.status != 'REMOVED'
    """,
    "assets_call": """
        SELECT
            campaign_asset.campaign,
            campaign_asset.asset,
            campaign_asset.field_type,
            campaign_asset.status,
            asset.call_asset.phone_number,
            asset.call_asset.country_code,
            asset.call_asset.call_conversion_reporting_state
        FROM campaign_asset
        WHERE campaign_asset.field_type = 'CALL'
          AND campaign_asset.status != 'REMOVED'
    """,
    "assets_price": """
        SELECT
            campaign_asset.campaign,
            campaign_asset.asset,
            campaign_asset.field_type,
            campaign_asset.status,
            asset.price_asset.type,
            asset.price_asset.price_qualifier,
            asset.price_asset.language_code
        FROM campaign_asset
        WHERE campaign_asset.field_type = 'PRICE'
          AND campaign_asset.status != 'REMOVED'
    """,
}


def create_backup(customer_id, backup_name=None, login_customer_id=None):
    """Creates a complete backup of a Google Ads account."""
    if not backup_name:
        backup_name = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    
    # Create backup directory
    backup_dir = os.path.join(ROOT_DIR, "backups", customer_id, backup_name)
    os.makedirs(backup_dir, exist_ok=True)
    
    print(f"Creating backup: {backup_name}")
    print(f"Location: {backup_dir}")
    print()
    
    backup_data = {
        "metadata": {
            "customer_id": customer_id,
            "backup_name": backup_name,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "version": "1.0",
        },
        "data": {},
    }
    
    # Execute all backup queries
    ads_client = get_ads_client()
    if login_customer_id:
        ads_client.login_customer_id = login_customer_id

    ads_service = ads_client.get_service("GoogleAdsService")

    total_records = 0
    for entity_type, query in BACKUP_QUERIES.items():
        try:
            print(f"Backing up {entity_type}...", end=" ")

            # Execute query
            query_res = ads_service.search_stream(query=query, customer_id=customer_id)
            results = []

            for batch in query_res:
                for row in batch.results:
                    row_data = {}
                    for field in batch.field_mask.paths:
                        from google.ads.googleads.util import get_nested_attr
                        import proto

                        value = get_nested_attr(row, field)

                        # Convert value to JSON-serializable format
                        if isinstance(value, proto.Message):
                            row_data[field] = proto.Message.to_dict(value)
                        elif isinstance(value, proto.Enum):
                            row_data[field] = value.name
                        elif hasattr(value, '__iter__') and not isinstance(value, (str, bytes)):
                            # Handle repeated fields (lists) - check if iterable but not string/bytes
                            try:
                                row_data[field] = [
                                    proto.Message.to_dict(item) if isinstance(item, proto.Message)
                                    else item.name if isinstance(item, proto.Enum)
                                    else item
                                    for item in value
                                ]
                            except:
                                # If conversion fails, just use the value as-is
                                row_data[field] = value
                        else:
                            row_data[field] = value
                    results.append(row_data)

            backup_data["data"][entity_type] = results
            total_records += len(results)
            print(f"✓ {len(results)} records")

            # Save individual entity file
            entity_file = os.path.join(backup_dir, f"{entity_type}.json")
            with open(entity_file, "w", encoding="utf-8") as f:
                json.dump(results, f, indent=2)

        except GoogleAdsException as e:
            error_msg = "\n".join(str(err) for err in e.failure.errors)
            print(f"✗ Error: {error_msg}")
            backup_data["data"][entity_type] = {
                "error": error_msg,
                "records": []
            }
        except Exception as e:
            print(f"✗ Error: {e}")
            backup_data["data"][entity_type] = {
                "error": str(e),
                "records": []
            }
    
    # Save complete backup file
    backup_file = os.path.join(backup_dir, "complete_backup.json")
    with open(backup_file, "w", encoding="utf-8") as f:
        json.dump(backup_data, f, indent=2)
    
    # Create a summary file
    summary = {
        "customer_id": customer_id,
        "backup_name": backup_name,
        "created_at": backup_data["metadata"]["created_at"],
        "total_records": total_records,
        "entities": {
            entity: len(data) if isinstance(data, list) else 0
            for entity, data in backup_data["data"].items()
        },
        "backup_location": backup_dir,
    }
    
    summary_file = os.path.join(backup_dir, "summary.json")
    with open(summary_file, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)
    
    print()
    print(f"✓ Backup complete!")
    print(f"  Total records: {total_records}")
    print(f"  Location: {backup_dir}")
    
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Create a Google Ads account backup")
    parser.add_argument("customer_id", help="Customer ID to backup")
    parser.add_argument("--name", help="Backup name (default: timestamp)")
    parser.add_argument("--login-customer-id", help="MCC login customer ID")
    
    args = parser.parse_args()
    
    create_backup(
        customer_id=args.customer_id,
        backup_name=args.name,
        login_customer_id=args.login_customer_id,
    )

