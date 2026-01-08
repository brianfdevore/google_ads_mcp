# Copyright 2025 Google LLC
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""This module contains tools for backing up and restoring Google Ads accounts."""

import json
import os
from datetime import datetime, timezone
from typing import Any

from fastmcp.exceptions import ToolError

from google.ads.googleads.errors import GoogleAdsException
from google.ads.googleads.util import get_nested_attr
import proto

from ads_mcp.coordinator import mcp_server as mcp
from ads_mcp.tools.api import get_ads_client, format_value
from ads_mcp.utils import ROOT_DIR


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
            ad_group_ad.ad.name,
            ad_group_ad.ad.expanded_text_ad.headline_part1,
            ad_group_ad.ad.expanded_text_ad.headline_part2,
            ad_group_ad.ad.expanded_text_ad.headline_part3,
            ad_group_ad.ad.expanded_text_ad.description,
            ad_group_ad.ad.expanded_text_ad.description2,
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
    "extensions_sitelinks": """
        SELECT
            campaign.id,
            campaign_extension_setting.extension_feed_items,
            extension_feed_item.sitelink_feed_item.link_text,
            extension_feed_item.sitelink_feed_item.line1,
            extension_feed_item.sitelink_feed_item.line2,
            extension_feed_item.sitelink_feed_item.final_urls
        FROM campaign_extension_setting
        WHERE campaign_extension_setting.extension_type = 'SITELINK'
    """,
    "extensions_callouts": """
        SELECT
            campaign.id,
            campaign_extension_setting.extension_feed_items,
            extension_feed_item.callout_feed_item.callout_text
        FROM campaign_extension_setting
        WHERE campaign_extension_setting.extension_type = 'CALLOUT'
    """,
    "extensions_structured_snippets": """
        SELECT
            campaign.id,
            campaign_extension_setting.extension_feed_items,
            extension_feed_item.structured_snippet_feed_item.header,
            extension_feed_item.structured_snippet_feed_item.values
        FROM campaign_extension_setting
        WHERE campaign_extension_setting.extension_type = 'STRUCTURED_SNIPPET'
    """,
}


@mcp.tool()
def backup_account(
    customer_id: str,
    backup_name: str | None = None,
    login_customer_id: str | None = None,
) -> dict[str, Any]:
    """Creates a complete backup of a Google Ads account.

    Exports all campaigns, ad groups, keywords, ads, extensions, and settings
    to local JSON files. This backup can be used to restore the account if
    data is accidentally corrupted.

    The backup folder name ALWAYS includes a timestamp in the format YYYYMMDD_HHMMSS.
    If a custom backup_name is provided, it will be appended to the timestamp:
    "20260108_125308_before_major_changes"

    Args:
        customer_id: The customer ID to backup (digits only).
        backup_name: Optional custom description to append to the timestamp.
                     If not provided, only the timestamp is used.
        login_customer_id: Optional MCC login customer ID.

    Returns:
        Information about the created backup, including the full backup_name
        with timestamp.

    Example:
        # Without custom name - creates folder: "20260108_125308"
        backup_account(customer_id="7782061295")

        # With custom name - creates folder: "20260108_125308_before_major_changes"
        backup_account(
            customer_id="7782061295",
            backup_name="before_major_changes"
        )
    """
    # Always include timestamp in backup folder name
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    if backup_name:
        # If custom name provided, append it to timestamp: "20260108_125308_custom_name"
        backup_folder_name = f"{timestamp}_{backup_name}"
    else:
        # If no custom name, just use timestamp
        backup_folder_name = timestamp

    # Create backup directory
    backup_dir = os.path.join(ROOT_DIR, "backups", customer_id, backup_folder_name)
    os.makedirs(backup_dir, exist_ok=True)

    backup_data = {
        "metadata": {
            "customer_id": customer_id,
            "backup_name": backup_folder_name,
            "custom_name": backup_name,  # Store the custom name separately if provided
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
            # Execute query using Google Ads API directly
            query_res = ads_service.search_stream(query=query, customer_id=customer_id)
            results = []

            for batch in query_res:
                for row in batch.results:
                    try:
                        row_data = {
                            field: format_value(get_nested_attr(row, field))
                            for field in batch.field_mask.paths
                        }
                        results.append(row_data)
                    except Exception as row_error:
                        # Log row-level errors but continue processing
                        print(f"Warning: Error processing row in {entity_type}: {row_error}")
                        continue

            backup_data["data"][entity_type] = results
            total_records += len(results)

            # Save individual entity file with explicit error handling
            entity_file = os.path.join(backup_dir, f"{entity_type}.json")
            try:
                with open(entity_file, "w", encoding="utf-8") as f:
                    json.dump(results, f, indent=2, ensure_ascii=False)
            except (TypeError, ValueError) as json_error:
                # JSON serialization error - save error info
                error_file = os.path.join(backup_dir, f"{entity_type}_error.txt")
                with open(error_file, "w", encoding="utf-8") as f:
                    f.write(f"JSON serialization error: {json_error}\n")
                    f.write(f"Number of records attempted: {len(results)}\n")
                raise

        except GoogleAdsException as e:
            # Continue with other entities even if one fails
            error_msg = "\n".join(str(err) for err in e.failure.errors)
            backup_data["data"][entity_type] = {
                "error": error_msg,
                "records": []
            }
            # Save error to file
            error_file = os.path.join(backup_dir, f"{entity_type}_error.txt")
            with open(error_file, "w", encoding="utf-8") as f:
                f.write(error_msg)
        except Exception as e:
            # Continue with other entities even if one fails
            error_msg = f"{type(e).__name__}: {str(e)}"
            backup_data["data"][entity_type] = {
                "error": error_msg,
                "records": []
            }
            # Save error to file
            error_file = os.path.join(backup_dir, f"{entity_type}_error.txt")
            with open(error_file, "w", encoding="utf-8") as f:
                f.write(error_msg)

    # Save complete backup file
    backup_file = os.path.join(backup_dir, "complete_backup.json")
    with open(backup_file, "w", encoding="utf-8") as f:
        json.dump(backup_data, f, indent=2)

    # Create a summary file
    summary = {
        "customer_id": customer_id,
        "backup_name": backup_folder_name,
        "custom_name": backup_name,  # Store the custom name separately if provided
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

    return {
        "status": "success",
        "backup_name": backup_folder_name,
        "custom_name": backup_name,  # Include custom name in response if provided
        "backup_location": backup_dir,
        "total_records": total_records,
        "entities_backed_up": list(backup_data["data"].keys()),
        "summary": summary,
    }


@mcp.tool()
def list_backups(customer_id: str | None = None) -> dict[str, Any]:
    """Lists all available backups.

    Args:
        customer_id: Optional customer ID to filter backups. If not provided,
                     lists backups for all customers.

    Returns:
        List of available backups with metadata.
    """
    backups_root = os.path.join(ROOT_DIR, "backups")

    if not os.path.exists(backups_root):
        return {"backups": [], "count": 0}

    backups = []

    if customer_id:
        customer_dirs = [customer_id]
    else:
        customer_dirs = [d for d in os.listdir(backups_root)
                        if os.path.isdir(os.path.join(backups_root, d))]

    for cust_id in customer_dirs:
        customer_backup_dir = os.path.join(backups_root, cust_id)
        if not os.path.exists(customer_backup_dir):
            continue

        backup_names = [d for d in os.listdir(customer_backup_dir)
                       if os.path.isdir(os.path.join(customer_backup_dir, d))]

        for backup_name in backup_names:
            summary_file = os.path.join(customer_backup_dir, backup_name, "summary.json")
            if os.path.exists(summary_file):
                with open(summary_file, "r", encoding="utf-8") as f:
                    summary = json.load(f)
                    backups.append(summary)

    # Sort by created_at descending (newest first)
    backups.sort(key=lambda x: x.get("created_at", ""), reverse=True)

    return {
        "backups": backups,
        "count": len(backups),
    }


@mcp.tool()
def get_backup_details(
    customer_id: str,
    backup_name: str,
) -> dict[str, Any]:
    """Gets detailed information about a specific backup.

    Args:
        customer_id: The customer ID.
        backup_name: The backup name.

    Returns:
        Detailed backup information including entity counts.
    """
    backup_dir = os.path.join(ROOT_DIR, "backups", customer_id, backup_name)
    summary_file = os.path.join(backup_dir, "summary.json")

    if not os.path.exists(summary_file):
        raise ToolError(
            f"Backup not found: {backup_name} for customer {customer_id}"
        )

    with open(summary_file, "r", encoding="utf-8") as f:
        summary = json.load(f)

    # Add file sizes
    files = {}
    for filename in os.listdir(backup_dir):
        filepath = os.path.join(backup_dir, filename)
        if os.path.isfile(filepath):
            files[filename] = {
                "size_bytes": os.path.getsize(filepath),
                "size_kb": round(os.path.getsize(filepath) / 1024, 2),
            }

    summary["files"] = files

    return summary


@mcp.tool()
def compare_backups(
    customer_id: str,
    backup_name_1: str,
    backup_name_2: str,
) -> dict[str, Any]:
    """Compares two backups to see what changed.

    Args:
        customer_id: The customer ID.
        backup_name_1: First backup name (older).
        backup_name_2: Second backup name (newer).

    Returns:
        Comparison showing differences between backups.
    """
    backup_dir_1 = os.path.join(ROOT_DIR, "backups", customer_id, backup_name_1)
    backup_dir_2 = os.path.join(ROOT_DIR, "backups", customer_id, backup_name_2)

    summary_file_1 = os.path.join(backup_dir_1, "summary.json")
    summary_file_2 = os.path.join(backup_dir_2, "summary.json")

    if not os.path.exists(summary_file_1):
        raise ToolError(f"Backup not found: {backup_name_1}")
    if not os.path.exists(summary_file_2):
        raise ToolError(f"Backup not found: {backup_name_2}")

    with open(summary_file_1, "r", encoding="utf-8") as f:
        summary_1 = json.load(f)
    with open(summary_file_2, "r", encoding="utf-8") as f:
        summary_2 = json.load(f)

    differences = {
        "backup_1": {
            "name": backup_name_1,
            "created_at": summary_1.get("created_at"),
            "total_records": summary_1.get("total_records"),
        },
        "backup_2": {
            "name": backup_name_2,
            "created_at": summary_2.get("created_at"),
            "total_records": summary_2.get("total_records"),
        },
        "changes": {},
    }

    # Compare entity counts
    entities_1 = summary_1.get("entities", {})
    entities_2 = summary_2.get("entities", {})

    all_entities = set(entities_1.keys()) | set(entities_2.keys())

    for entity in all_entities:
        count_1 = entities_1.get(entity, 0)
        count_2 = entities_2.get(entity, 0)

        if count_1 != count_2:
            differences["changes"][entity] = {
                "before": count_1,
                "after": count_2,
                "change": count_2 - count_1,
            }

    differences["total_records_change"] = (
        summary_2.get("total_records", 0) - summary_1.get("total_records", 0)
    )

    return differences


@mcp.tool()
def export_backup_report(
    customer_id: str,
    backup_name: str,
) -> dict[str, Any]:
    """Exports a human-readable report of a backup.

    Args:
        customer_id: The customer ID.
        backup_name: The backup name.

    Returns:
        Path to the generated report file.
    """
    backup_dir = os.path.join(ROOT_DIR, "backups", customer_id, backup_name)
    summary_file = os.path.join(backup_dir, "summary.json")

    if not os.path.exists(summary_file):
        raise ToolError(f"Backup not found: {backup_name}")

    with open(summary_file, "r", encoding="utf-8") as f:
        summary = json.load(f)

    # Generate markdown report
    report_lines = [
        f"# Google Ads Account Backup Report",
        f"",
        f"**Customer ID:** {customer_id}",
        f"**Backup Name:** {backup_name}",
        f"**Created:** {summary.get('created_at')}",
        f"**Total Records:** {summary.get('total_records')}",
        f"",
        f"## Entity Breakdown",
        f"",
    ]

    entities = summary.get("entities", {})
    for entity, count in sorted(entities.items()):
        report_lines.append(f"- **{entity}**: {count} records")

    report_lines.extend([
        f"",
        f"## Backup Location",
        f"",
        f"```",
        f"{backup_dir}",
        f"```",
        f"",
        f"## Files",
        f"",
    ])

    for filename in sorted(os.listdir(backup_dir)):
        filepath = os.path.join(backup_dir, filename)
        if os.path.isfile(filepath):
            size_kb = round(os.path.getsize(filepath) / 1024, 2)
            report_lines.append(f"- `{filename}` ({size_kb} KB)")

    report_content = "\n".join(report_lines)

    report_file = os.path.join(backup_dir, "BACKUP_REPORT.md")
    with open(report_file, "w", encoding="utf-8") as f:
        f.write(report_content)

    return {
        "status": "success",
        "report_file": report_file,
        "report_content": report_content,
    }


