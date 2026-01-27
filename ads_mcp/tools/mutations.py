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

"""This module contains tools for mutating Google Ads entities with plan-and-apply workflow."""

import hashlib
import json
import os
from typing import Any, Literal
from datetime import datetime, timezone

from fastmcp.exceptions import ToolError
from google.ads.googleads.errors import GoogleAdsException
from google.protobuf.field_mask_pb2 import FieldMask

from ads_mcp.coordinator import mcp_server as mcp
from ads_mcp.tools.api import get_ads_client
from ads_mcp.utils import ROOT_DIR


# Store for pending mutation plans
_PENDING_PLANS: dict[str, dict[str, Any]] = {}

# Allowlist of customer IDs that can be mutated (loaded from config)
_ALLOWED_CUSTOMER_IDS: set[str] = set()


def load_allowed_customers() -> set[str]:
    """Loads the list of customer IDs allowed for mutations from config file."""
    global _ALLOWED_CUSTOMER_IDS
    
    config_path = os.path.join(ROOT_DIR, "mutation_allowlist.json")
    if os.path.exists(config_path):
        with open(config_path, "r", encoding="utf-8") as f:
            config = json.load(f)
            _ALLOWED_CUSTOMER_IDS = set(config.get("allowed_customer_ids", []))
    
    return _ALLOWED_CUSTOMER_IDS


def check_customer_allowed(customer_id: str) -> None:
    """Checks if a customer ID is allowed for mutations.
    
    Args:
        customer_id: The customer ID to check.
        
    Raises:
        ToolError: If the customer ID is not in the allowlist.
    """
    allowed = load_allowed_customers()
    if not allowed:
        raise ToolError(
            "No customer IDs are configured in the mutation allowlist. "
            f"Create {ROOT_DIR}/mutation_allowlist.json with allowed_customer_ids."
        )
    
    if customer_id not in allowed:
        raise ToolError(
            f"Customer ID {customer_id} is not in the mutation allowlist. "
            f"Allowed IDs: {', '.join(sorted(allowed))}"
        )


def generate_plan_id(plan_data: dict[str, Any]) -> str:
    """Generates a unique plan ID based on plan content.
    
    Args:
        plan_data: The plan data dictionary.
        
    Returns:
        A unique plan ID (hash of plan content).
    """
    plan_json = json.dumps(plan_data, sort_keys=True)
    return hashlib.sha256(plan_json.encode()).hexdigest()[:16]


def _plan_add_keywords_impl(
    customer_id: str,
    ad_group_id: str,
    keywords: list[dict[str, str]],
    login_customer_id: str | None = None,
) -> dict[str, Any]:
    """Creates a plan to add keywords to an ad group.
    
    This is step 1 of the plan-and-apply workflow. Review the plan, then use
    apply_mutation_plan() with the returned plan_id to execute it.
    
    Args:
        customer_id: The customer ID (digits only).
        ad_group_id: The ad group ID (digits only).
        keywords: List of keywords to add. Each keyword should have:
            - text: The keyword text
            - match_type: EXACT, PHRASE, or BROAD
        login_customer_id: Optional MCC login customer ID.
        
    Returns:
        A mutation plan with plan_id and preview of changes.
        
    Example:
        plan_add_keywords(
            customer_id="1234567890",
            ad_group_id="9876543210",
            keywords=[
                {"text": "heavy equipment financing", "match_type": "PHRASE"},
                {"text": "tractor loans", "match_type": "EXACT"}
            ]
        )
    """
    check_customer_allowed(customer_id)
    
    # Validate match types
    valid_match_types = {"EXACT", "PHRASE", "BROAD"}
    for kw in keywords:
        if kw.get("match_type") not in valid_match_types:
            raise ToolError(
                f"Invalid match_type '{kw.get('match_type')}' for keyword '{kw.get('text')}'. "
                f"Must be one of: {', '.join(valid_match_types)}"
            )
    
    plan_data = {
        "operation_type": "add_keywords",
        "customer_id": customer_id,
        "ad_group_id": ad_group_id,
        "keywords": keywords,
        "login_customer_id": login_customer_id,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    
    plan_id = generate_plan_id(plan_data)
    _PENDING_PLANS[plan_id] = plan_data
    
    return {
        "plan_id": plan_id,
        "status": "pending_approval",
        "operation": "add_keywords",
        "customer_id": customer_id,
        "ad_group_id": ad_group_id,
        "changes": {
            "keywords_to_add": keywords,
            "count": len(keywords),
        },
        "next_step": f"Review the changes above. If approved, call apply_mutation_plan(plan_id='{plan_id}')",
    }


@mcp.tool()
def plan_add_keywords(
    customer_id: str,
    ad_group_id: str,
    keywords: list[dict[str, str]],
    login_customer_id: str | None = None,
) -> dict[str, Any]:
    """Creates a plan to add keywords to an ad group.

    This is step 1 of the plan-and-apply workflow. Review the plan, then use
    apply_mutation_plan() with the returned plan_id to execute it.

    Args:
        customer_id: The customer ID (digits only).
        ad_group_id: The ad group ID (digits only).
        keywords: List of keywords to add. Each keyword should have:
            - text: The keyword text
            - match_type: EXACT, PHRASE, or BROAD
        login_customer_id: Optional MCC login customer ID.

    Returns:
        A mutation plan with plan_id and preview of changes.

    Example:
        plan_add_keywords(
            customer_id="1234567890",
            ad_group_id="9876543210",
            keywords=[
                {"text": "heavy equipment financing", "match_type": "PHRASE"},
                {"text": "tractor loans", "match_type": "EXACT"}
            ]
        )
    """
    return _plan_add_keywords_impl(customer_id, ad_group_id, keywords, login_customer_id)


def _plan_add_negative_keywords_impl(
    customer_id: str,
    campaign_id: str | None = None,
    ad_group_id: str | None = None,
    shared_set_id: str | None = None,
    keywords: list[dict[str, str]] = None,
    login_customer_id: str | None = None,
) -> dict[str, Any]:
    """Creates a plan to add negative keywords.

    Negative keywords can be added at campaign level, ad group level, or to a shared set.
    Provide exactly ONE of: campaign_id, ad_group_id, or shared_set_id.

    Args:
        customer_id: The customer ID (digits only).
        campaign_id: Campaign ID to add negatives to (optional).
        ad_group_id: Ad group ID to add negatives to (optional).
        shared_set_id: Shared set ID to add negatives to (optional).
        keywords: List of negative keywords. Each should have:
            - text: The keyword text
            - match_type: EXACT, PHRASE, or BROAD
        login_customer_id: Optional MCC login customer ID.

    Returns:
        A mutation plan with plan_id and preview of changes.
    """
    check_customer_allowed(customer_id)

    # Validate exactly one target is specified
    targets = [campaign_id, ad_group_id, shared_set_id]
    if sum(t is not None for t in targets) != 1:
        raise ToolError(
            "Must specify exactly ONE of: campaign_id, ad_group_id, or shared_set_id"
        )

    # Validate match types
    valid_match_types = {"EXACT", "PHRASE", "BROAD"}
    for kw in keywords:
        if kw.get("match_type") not in valid_match_types:
            raise ToolError(
                f"Invalid match_type '{kw.get('match_type')}' for keyword '{kw.get('text')}'. "
                f"Must be one of: {', '.join(valid_match_types)}"
            )

    plan_data = {
        "operation_type": "add_negative_keywords",
        "customer_id": customer_id,
        "campaign_id": campaign_id,
        "ad_group_id": ad_group_id,
        "shared_set_id": shared_set_id,
        "keywords": keywords,
        "login_customer_id": login_customer_id,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }

    plan_id = generate_plan_id(plan_data)
    _PENDING_PLANS[plan_id] = plan_data

    target_type = "campaign" if campaign_id else ("ad_group" if ad_group_id else "shared_set")
    target_id = campaign_id or ad_group_id or shared_set_id

    return {
        "plan_id": plan_id,
        "status": "pending_approval",
        "operation": "add_negative_keywords",
        "customer_id": customer_id,
        "target_type": target_type,
        "target_id": target_id,
        "changes": {
            "negative_keywords_to_add": keywords,
            "count": len(keywords),
        },
        "next_step": f"Review the changes above. If approved, call apply_mutation_plan(plan_id='{plan_id}')",
    }


@mcp.tool()
def plan_add_negative_keywords(
    customer_id: str,
    campaign_id: str | None = None,
    ad_group_id: str | None = None,
    shared_set_id: str | None = None,
    keywords: list[dict[str, str]] = None,
    login_customer_id: str | None = None,
) -> dict[str, Any]:
    """Creates a plan to add negative keywords.

    Negative keywords can be added at campaign level, ad group level, or to a shared set.
    Provide exactly ONE of: campaign_id, ad_group_id, or shared_set_id.

    Args:
        customer_id: The customer ID (digits only).
        campaign_id: Campaign ID to add negatives to (optional).
        ad_group_id: Ad group ID to add negatives to (optional).
        shared_set_id: Shared set ID to add negatives to (optional).
        keywords: List of negative keywords. Each should have:
            - text: The keyword text
            - match_type: EXACT, PHRASE, or BROAD
        login_customer_id: Optional MCC login customer ID.

    Returns:
        A mutation plan with plan_id and preview of changes.
    """
    return _plan_add_negative_keywords_impl(
        customer_id, campaign_id, ad_group_id, shared_set_id, keywords, login_customer_id
    )


def _plan_remove_keywords_impl(
    customer_id: str,
    ad_group_id: str,
    criterion_ids: list[str],
    login_customer_id: str | None = None,
) -> dict[str, Any]:
    """Creates a plan to remove keywords from an ad group.

    This is step 1 of the plan-and-apply workflow. Review the plan, then use
    apply_mutation_plan() with the returned plan_id to execute it.

    Args:
        customer_id: The customer ID (digits only).
        ad_group_id: The ad group ID (digits only).
        criterion_ids: List of criterion IDs to remove (digits only).
        login_customer_id: Optional MCC login customer ID.

    Returns:
        A mutation plan with plan_id and preview of changes.

    Example:
        plan_remove_keywords(
            customer_id="1234567890",
            ad_group_id="9876543210",
            criterion_ids=["111111111", "222222222"]
        )
    """
    check_customer_allowed(customer_id)

    plan_data = {
        "operation_type": "remove_keywords",
        "customer_id": customer_id,
        "ad_group_id": ad_group_id,
        "criterion_ids": criterion_ids,
        "login_customer_id": login_customer_id,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }

    plan_id = generate_plan_id(plan_data)
    _PENDING_PLANS[plan_id] = plan_data

    return {
        "plan_id": plan_id,
        "status": "pending_approval",
        "operation": "remove_keywords",
        "customer_id": customer_id,
        "ad_group_id": ad_group_id,
        "changes": {
            "criterion_ids_to_remove": criterion_ids,
            "count": len(criterion_ids),
        },
        "next_step": f"Review the changes above. If approved, call apply_mutation_plan(plan_id='{plan_id}')",
    }


@mcp.tool()
def plan_remove_keywords(
    customer_id: str,
    ad_group_id: str,
    criterion_ids: list[str],
    login_customer_id: str | None = None,
) -> dict[str, Any]:
    """Creates a plan to remove keywords from an ad group.

    This is step 1 of the plan-and-apply workflow. Review the plan, then use
    apply_mutation_plan() with the returned plan_id to execute it.

    Args:
        customer_id: The customer ID (digits only).
        ad_group_id: The ad group ID (digits only).
        criterion_ids: List of criterion IDs to remove (digits only).
        login_customer_id: Optional MCC login customer ID.

    Returns:
        A mutation plan with plan_id and preview of changes.

    Example:
        plan_remove_keywords(
            customer_id="1234567890",
            ad_group_id="9876543210",
            criterion_ids=["111111111", "222222222"]
        )
    """
    return _plan_remove_keywords_impl(customer_id, ad_group_id, criterion_ids, login_customer_id)


def _plan_update_keyword_status_impl(
    customer_id: str,
    ad_group_id: str,
    criterion_ids: list[str],
    status: Literal["ENABLED", "PAUSED"],
    login_customer_id: str | None = None,
) -> dict[str, Any]:
    """Creates a plan to update keyword status (enable/pause).

    Args:
        customer_id: The customer ID (digits only).
        ad_group_id: The ad group ID (digits only).
        criterion_ids: List of criterion IDs to update (digits only).
        status: New status - either "ENABLED" or "PAUSED".
        login_customer_id: Optional MCC login customer ID.

    Returns:
        A mutation plan with plan_id and preview of changes.
    """
    check_customer_allowed(customer_id)

    # Validate status
    if status not in ["ENABLED", "PAUSED"]:
        raise ToolError(f"Invalid status '{status}'. Must be 'ENABLED' or 'PAUSED'")

    plan_data = {
        "operation_type": "update_keyword_status",
        "customer_id": customer_id,
        "ad_group_id": ad_group_id,
        "criterion_ids": criterion_ids,
        "status": status,
        "login_customer_id": login_customer_id,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }

    plan_id = generate_plan_id(plan_data)
    _PENDING_PLANS[plan_id] = plan_data

    return {
        "plan_id": plan_id,
        "status": "pending_approval",
        "operation": "update_keyword_status",
        "customer_id": customer_id,
        "ad_group_id": ad_group_id,
        "changes": {
            "criterion_ids_to_update": criterion_ids,
            "new_status": status,
            "count": len(criterion_ids),
        },
        "next_step": f"Review the changes above. If approved, call apply_mutation_plan(plan_id='{plan_id}')",
    }


@mcp.tool()
def plan_update_keyword_status(
    customer_id: str,
    ad_group_id: str,
    criterion_ids: list[str],
    status: Literal["ENABLED", "PAUSED"],
    login_customer_id: str | None = None,
) -> dict[str, Any]:
    """Creates a plan to update keyword status (enable/pause).

    This is step 1 of the plan-and-apply workflow. Review the plan, then use
    apply_mutation_plan() with the returned plan_id to execute it.

    Args:
        customer_id: The customer ID (digits only).
        ad_group_id: The ad group ID (digits only).
        criterion_ids: List of criterion IDs to update (digits only).
        status: New status - either "ENABLED" or "PAUSED".
        login_customer_id: Optional MCC login customer ID.

    Returns:
        A mutation plan with plan_id and preview of changes.

    Example:
        plan_update_keyword_status(
            customer_id="1234567890",
            ad_group_id="9876543210",
            criterion_ids=["111111111", "222222222"],
            status="PAUSED"
        )
    """
    return _plan_update_keyword_status_impl(
        customer_id, ad_group_id, criterion_ids, status, login_customer_id
    )


def _plan_update_keyword_bids_impl(
    customer_id: str,
    ad_group_id: str,
    keyword_bids: list[dict[str, Any]],
    login_customer_id: str | None = None,
) -> dict[str, Any]:
    """Creates a plan to update keyword bids.

    Args:
        customer_id: The customer ID (digits only).
        ad_group_id: The ad group ID (digits only).
        keyword_bids: List of keyword bid updates. Each should have:
            - criterion_id: The criterion ID (digits only)
            - cpc_bid_micros: The new CPC bid in micros (e.g., 1000000 = $1.00)
        login_customer_id: Optional MCC login customer ID.

    Returns:
        A mutation plan with plan_id and preview of changes.
    """
    check_customer_allowed(customer_id)

    # Validate bid data
    for bid in keyword_bids:
        if "criterion_id" not in bid or "cpc_bid_micros" not in bid:
            raise ToolError(
                "Each keyword_bid must have 'criterion_id' and 'cpc_bid_micros'"
            )
        if not isinstance(bid["cpc_bid_micros"], int) or bid["cpc_bid_micros"] < 0:
            raise ToolError(
                f"cpc_bid_micros must be a positive integer (micros), got: {bid['cpc_bid_micros']}"
            )

    plan_data = {
        "operation_type": "update_keyword_bids",
        "customer_id": customer_id,
        "ad_group_id": ad_group_id,
        "keyword_bids": keyword_bids,
        "login_customer_id": login_customer_id,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }

    plan_id = generate_plan_id(plan_data)
    _PENDING_PLANS[plan_id] = plan_data

    return {
        "plan_id": plan_id,
        "status": "pending_approval",
        "operation": "update_keyword_bids",
        "customer_id": customer_id,
        "ad_group_id": ad_group_id,
        "changes": {
            "keyword_bids_to_update": keyword_bids,
            "count": len(keyword_bids),
        },
        "next_step": f"Review the changes above. If approved, call apply_mutation_plan(plan_id='{plan_id}')",
    }


@mcp.tool()
def plan_update_keyword_bids(
    customer_id: str,
    ad_group_id: str,
    keyword_bids: list[dict[str, Any]],
    login_customer_id: str | None = None,
) -> dict[str, Any]:
    """Creates a plan to update keyword bids.

    This is step 1 of the plan-and-apply workflow. Review the plan, then use
    apply_mutation_plan() with the returned plan_id to execute it.

    Args:
        customer_id: The customer ID (digits only).
        ad_group_id: The ad group ID (digits only).
        keyword_bids: List of keyword bid updates. Each should have:
            - criterion_id: The criterion ID (digits only)
            - cpc_bid_micros: The new CPC bid in micros (e.g., 1000000 = $1.00)
        login_customer_id: Optional MCC login customer ID.

    Returns:
        A mutation plan with plan_id and preview of changes.

    Example:
        plan_update_keyword_bids(
            customer_id="1234567890",
            ad_group_id="9876543210",
            keyword_bids=[
                {"criterion_id": "111111111", "cpc_bid_micros": 1500000},  # $1.50
                {"criterion_id": "222222222", "cpc_bid_micros": 2000000}   # $2.00
            ]
        )
    """
    return _plan_update_keyword_bids_impl(
        customer_id, ad_group_id, keyword_bids, login_customer_id
    )


def _plan_update_campaign_status_impl(
    customer_id: str,
    campaign_ids: list[str],
    status: Literal["ENABLED", "PAUSED"],
    login_customer_id: str | None = None,
) -> dict[str, Any]:
    """Creates a plan to update campaign status (enable/pause).

    Args:
        customer_id: The customer ID (digits only).
        campaign_ids: List of campaign IDs to update (digits only).
        status: New status - either "ENABLED" or "PAUSED".
        login_customer_id: Optional MCC login customer ID.

    Returns:
        A mutation plan with plan_id and preview of changes.
    """
    check_customer_allowed(customer_id)

    # Validate status
    if status not in ["ENABLED", "PAUSED"]:
        raise ToolError(f"Invalid status '{status}'. Must be 'ENABLED' or 'PAUSED'")

    plan_data = {
        "operation_type": "update_campaign_status",
        "customer_id": customer_id,
        "campaign_ids": campaign_ids,
        "status": status,
        "login_customer_id": login_customer_id,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }

    plan_id = generate_plan_id(plan_data)
    _PENDING_PLANS[plan_id] = plan_data

    return {
        "plan_id": plan_id,
        "status": "pending_approval",
        "operation": "update_campaign_status",
        "customer_id": customer_id,
        "changes": {
            "campaign_ids_to_update": campaign_ids,
            "new_status": status,
            "count": len(campaign_ids),
        },
        "next_step": f"Review the changes above. If approved, call apply_mutation_plan(plan_id='{plan_id}')",
    }


@mcp.tool()
def plan_update_campaign_status(
    customer_id: str,
    campaign_ids: list[str],
    status: Literal["ENABLED", "PAUSED"],
    login_customer_id: str | None = None,
) -> dict[str, Any]:
    """Creates a plan to update campaign status (enable/pause).

    This is step 1 of the plan-and-apply workflow. Review the plan, then use
    apply_mutation_plan() with the returned plan_id to execute it.

    Args:
        customer_id: The customer ID (digits only).
        campaign_ids: List of campaign IDs to update (digits only).
        status: New status - either "ENABLED" or "PAUSED".
        login_customer_id: Optional MCC login customer ID.

    Returns:
        A mutation plan with plan_id and preview of changes.

    Example:
        plan_update_campaign_status(
            customer_id="1234567890",
            campaign_ids=["111111111", "222222222"],
            status="PAUSED"
        )
    """
    return _plan_update_campaign_status_impl(
        customer_id, campaign_ids, status, login_customer_id
    )


def _plan_update_ad_group_status_impl(
    customer_id: str,
    ad_group_ids: list[str],
    status: Literal["ENABLED", "PAUSED"],
    login_customer_id: str | None = None,
) -> dict[str, Any]:
    """Creates a plan to update ad group status (enable/pause).

    Args:
        customer_id: The customer ID (digits only).
        ad_group_ids: List of ad group IDs to update (digits only).
        status: New status - either "ENABLED" or "PAUSED".
        login_customer_id: Optional MCC login customer ID.

    Returns:
        A mutation plan with plan_id and preview of changes.
    """
    check_customer_allowed(customer_id)

    # Validate status
    if status not in ["ENABLED", "PAUSED"]:
        raise ToolError(f"Invalid status '{status}'. Must be 'ENABLED' or 'PAUSED'")

    plan_data = {
        "operation_type": "update_ad_group_status",
        "customer_id": customer_id,
        "ad_group_ids": ad_group_ids,
        "status": status,
        "login_customer_id": login_customer_id,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }

    plan_id = generate_plan_id(plan_data)
    _PENDING_PLANS[plan_id] = plan_data

    return {
        "plan_id": plan_id,
        "status": "pending_approval",
        "operation": "update_ad_group_status",
        "customer_id": customer_id,
        "changes": {
            "ad_group_ids_to_update": ad_group_ids,
            "new_status": status,
            "count": len(ad_group_ids),
        },
        "next_step": f"Review the changes above. If approved, call apply_mutation_plan(plan_id='{plan_id}')",
    }


@mcp.tool()
def plan_update_ad_group_status(
    customer_id: str,
    ad_group_ids: list[str],
    status: Literal["ENABLED", "PAUSED"],
    login_customer_id: str | None = None,
) -> dict[str, Any]:
    """Creates a plan to update ad group status (enable/pause).

    This is step 1 of the plan-and-apply workflow. Review the plan, then use
    apply_mutation_plan() with the returned plan_id to execute it.

    Args:
        customer_id: The customer ID (digits only).
        ad_group_ids: List of ad group IDs to update (digits only).
        status: New status - either "ENABLED" or "PAUSED".
        login_customer_id: Optional MCC login customer ID.

    Returns:
        A mutation plan with plan_id and preview of changes.

    Example:
        plan_update_ad_group_status(
            customer_id="1234567890",
            ad_group_ids=["111111111", "222222222"],
            status="PAUSED"
        )
    """
    return _plan_update_ad_group_status_impl(
        customer_id, ad_group_ids, status, login_customer_id
    )


def _plan_update_campaign_budget_impl(
    customer_id: str,
    campaign_budgets: list[dict[str, Any]],
    login_customer_id: str | None = None,
) -> dict[str, Any]:
    """Creates a plan to update campaign budgets.

    Args:
        customer_id: The customer ID (digits only).
        campaign_budgets: List of budget updates. Each should have:
            - campaign_budget_id: The campaign budget ID (digits only)
            - amount_micros: The new budget amount in micros (e.g., 50000000 = $50.00)
        login_customer_id: Optional MCC login customer ID.

    Returns:
        A mutation plan with plan_id and preview of changes.
    """
    check_customer_allowed(customer_id)

    # Validate budget data
    for budget in campaign_budgets:
        if "campaign_budget_id" not in budget or "amount_micros" not in budget:
            raise ToolError(
                "Each campaign_budget must have 'campaign_budget_id' and 'amount_micros'"
            )
        if not isinstance(budget["amount_micros"], int) or budget["amount_micros"] < 0:
            raise ToolError(
                f"amount_micros must be a positive integer (micros), got: {budget['amount_micros']}"
            )

    plan_data = {
        "operation_type": "update_campaign_budget",
        "customer_id": customer_id,
        "campaign_budgets": campaign_budgets,
        "login_customer_id": login_customer_id,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }

    plan_id = generate_plan_id(plan_data)
    _PENDING_PLANS[plan_id] = plan_data

    return {
        "plan_id": plan_id,
        "status": "pending_approval",
        "operation": "update_campaign_budget",
        "customer_id": customer_id,
        "changes": {
            "campaign_budgets_to_update": campaign_budgets,
            "count": len(campaign_budgets),
        },
        "next_step": f"Review the changes above. If approved, call apply_mutation_plan(plan_id='{plan_id}')",
    }


@mcp.tool()
def plan_update_campaign_budget(
    customer_id: str,
    campaign_budgets: list[dict[str, Any]],
    login_customer_id: str | None = None,
) -> dict[str, Any]:
    """Creates a plan to update campaign budgets.

    This is step 1 of the plan-and-apply workflow. Review the plan, then use
    apply_mutation_plan() with the returned plan_id to execute it.

    Args:
        customer_id: The customer ID (digits only).
        campaign_budgets: List of budget updates. Each should have:
            - campaign_budget_id: The campaign budget ID (digits only)
            - amount_micros: The new budget amount in micros (e.g., 50000000 = $50.00)
        login_customer_id: Optional MCC login customer ID.

    Returns:
        A mutation plan with plan_id and preview of changes.

    Example:
        plan_update_campaign_budget(
            customer_id="1234567890",
            campaign_budgets=[
                {"campaign_budget_id": "111111111", "amount_micros": 50000000},  # $50.00
                {"campaign_budget_id": "222222222", "amount_micros": 100000000}  # $100.00
            ]
        )
    """
    return _plan_update_campaign_budget_impl(
        customer_id, campaign_budgets, login_customer_id
    )


def _plan_update_ad_group_bid_impl(
    customer_id: str,
    ad_group_bids: list[dict[str, Any]],
    login_customer_id: str | None = None,
) -> dict[str, Any]:
    """Creates a plan to update ad group default bids.

    Args:
        customer_id: The customer ID (digits only).
        ad_group_bids: List of ad group bid updates. Each should have:
            - ad_group_id: The ad group ID (digits only)
            - cpc_bid_micros: The new default CPC bid in micros (e.g., 1000000 = $1.00)
        login_customer_id: Optional MCC login customer ID.

    Returns:
        A mutation plan with plan_id and preview of changes.
    """
    check_customer_allowed(customer_id)

    # Validate bid data
    for bid in ad_group_bids:
        if "ad_group_id" not in bid or "cpc_bid_micros" not in bid:
            raise ToolError(
                "Each ad_group_bid must have 'ad_group_id' and 'cpc_bid_micros'"
            )
        if not isinstance(bid["cpc_bid_micros"], int) or bid["cpc_bid_micros"] < 0:
            raise ToolError(
                f"cpc_bid_micros must be a positive integer (micros), got: {bid['cpc_bid_micros']}"
            )

    plan_data = {
        "operation_type": "update_ad_group_bid",
        "customer_id": customer_id,
        "ad_group_bids": ad_group_bids,
        "login_customer_id": login_customer_id,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }

    plan_id = generate_plan_id(plan_data)
    _PENDING_PLANS[plan_id] = plan_data

    return {
        "plan_id": plan_id,
        "status": "pending_approval",
        "operation": "update_ad_group_bid",
        "customer_id": customer_id,
        "changes": {
            "ad_group_bids_to_update": ad_group_bids,
            "count": len(ad_group_bids),
        },
        "next_step": f"Review the changes above. If approved, call apply_mutation_plan(plan_id='{plan_id}')",
    }


@mcp.tool()
def plan_update_ad_group_bid(
    customer_id: str,
    ad_group_bids: list[dict[str, Any]],
    login_customer_id: str | None = None,
) -> dict[str, Any]:
    """Creates a plan to update ad group default bids.

    This is step 1 of the plan-and-apply workflow. Review the plan, then use
    apply_mutation_plan() with the returned plan_id to execute it.

    Args:
        customer_id: The customer ID (digits only).
        ad_group_bids: List of ad group bid updates. Each should have:
            - ad_group_id: The ad group ID (digits only)
            - cpc_bid_micros: The new default CPC bid in micros (e.g., 1000000 = $1.00)
        login_customer_id: Optional MCC login customer ID.

    Returns:
        A mutation plan with plan_id and preview of changes.

    Example:
        plan_update_ad_group_bid(
            customer_id="1234567890",
            ad_group_bids=[
                {"ad_group_id": "111111111", "cpc_bid_micros": 1500000},  # $1.50
                {"ad_group_id": "222222222", "cpc_bid_micros": 2000000}   # $2.00
            ]
        )
    """
    return _plan_update_ad_group_bid_impl(
        customer_id, ad_group_bids, login_customer_id
    )


def _plan_remove_negative_keywords_impl(
    customer_id: str,
    campaign_id: str | None = None,
    ad_group_id: str | None = None,
    shared_set_id: str | None = None,
    criterion_ids: list[str] = None,
    login_customer_id: str | None = None,
) -> dict[str, Any]:
    """Creates a plan to remove negative keywords.

    Negative keywords can be removed from campaign level, ad group level, or shared set.
    Provide exactly ONE of: campaign_id, ad_group_id, or shared_set_id.

    Args:
        customer_id: The customer ID (digits only).
        campaign_id: Campaign ID to remove negatives from (optional).
        ad_group_id: Ad group ID to remove negatives from (optional).
        shared_set_id: Shared set ID to remove negatives from (optional).
        criterion_ids: List of criterion IDs to remove (digits only).
        login_customer_id: Optional MCC login customer ID.

    Returns:
        A mutation plan with plan_id and preview of changes.
    """
    check_customer_allowed(customer_id)

    # Validate exactly one target is specified
    targets = [campaign_id, ad_group_id, shared_set_id]
    if sum(t is not None for t in targets) != 1:
        raise ToolError(
            "Must specify exactly ONE of: campaign_id, ad_group_id, or shared_set_id"
        )

    plan_data = {
        "operation_type": "remove_negative_keywords",
        "customer_id": customer_id,
        "campaign_id": campaign_id,
        "ad_group_id": ad_group_id,
        "shared_set_id": shared_set_id,
        "criterion_ids": criterion_ids,
        "login_customer_id": login_customer_id,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }

    plan_id = generate_plan_id(plan_data)
    _PENDING_PLANS[plan_id] = plan_data

    target_type = "campaign" if campaign_id else ("ad_group" if ad_group_id else "shared_set")
    target_id = campaign_id or ad_group_id or shared_set_id

    return {
        "plan_id": plan_id,
        "status": "pending_approval",
        "operation": "remove_negative_keywords",
        "customer_id": customer_id,
        "target_type": target_type,
        "target_id": target_id,
        "changes": {
            "criterion_ids_to_remove": criterion_ids,
            "count": len(criterion_ids),
        },
        "next_step": f"Review the changes above. If approved, call apply_mutation_plan(plan_id='{plan_id}')",
    }


@mcp.tool()
def plan_remove_negative_keywords(
    customer_id: str,
    campaign_id: str | None = None,
    ad_group_id: str | None = None,
    shared_set_id: str | None = None,
    criterion_ids: list[str] = None,
    login_customer_id: str | None = None,
) -> dict[str, Any]:
    """Creates a plan to remove negative keywords.

    Negative keywords can be removed from campaign level, ad group level, or shared set.
    Provide exactly ONE of: campaign_id, ad_group_id, or shared_set_id.

    Args:
        customer_id: The customer ID (digits only).
        campaign_id: Campaign ID to remove negatives from (optional).
        ad_group_id: Ad group ID to remove negatives from (optional).
        shared_set_id: Shared set ID to remove negatives from (optional).
        criterion_ids: List of criterion IDs to remove (digits only).
        login_customer_id: Optional MCC login customer ID.

    Returns:
        A mutation plan with plan_id and preview of changes.

    Example:
        plan_remove_negative_keywords(
            customer_id="1234567890",
            campaign_id="9876543210",
            criterion_ids=["111111111", "222222222"]
        )
    """
    return _plan_remove_negative_keywords_impl(
        customer_id, campaign_id, ad_group_id, shared_set_id, criterion_ids, login_customer_id
    )


def _plan_apply_shared_sets_to_campaigns_impl(
    customer_id: str,
    campaign_ids: list[str],
    shared_set_ids: list[str],
    login_customer_id: str | None = None,
) -> dict[str, Any]:
    """Creates a plan to apply shared sets to campaigns.

    This links existing shared negative keyword lists to campaigns.

    Args:
        customer_id: The customer ID (digits only).
        campaign_ids: List of campaign IDs to apply shared sets to (digits only).
        shared_set_ids: List of shared set IDs to apply (digits only).
        login_customer_id: Optional MCC login customer ID.

    Returns:
        A mutation plan with plan_id and preview of changes.
    """
    check_customer_allowed(customer_id)

    if not campaign_ids:
        raise ToolError("Must specify at least one campaign_id")

    if not shared_set_ids:
        raise ToolError("Must specify at least one shared_set_id")

    plan_data = {
        "operation_type": "apply_shared_sets_to_campaigns",
        "customer_id": customer_id,
        "campaign_ids": campaign_ids,
        "shared_set_ids": shared_set_ids,
        "login_customer_id": login_customer_id,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }

    plan_id = generate_plan_id(plan_data)
    _PENDING_PLANS[plan_id] = plan_data

    total_associations = len(campaign_ids) * len(shared_set_ids)

    return {
        "plan_id": plan_id,
        "status": "pending_approval",
        "operation": "apply_shared_sets_to_campaigns",
        "customer_id": customer_id,
        "changes": {
            "campaign_ids": campaign_ids,
            "shared_set_ids": shared_set_ids,
            "total_associations_to_create": total_associations,
            "description": f"Will apply {len(shared_set_ids)} shared set(s) to {len(campaign_ids)} campaign(s)",
        },
        "next_step": f"Review the changes above. If approved, call apply_mutation_plan(plan_id='{plan_id}')",
    }


@mcp.tool()
def plan_apply_shared_sets_to_campaigns(
    customer_id: str,
    campaign_ids: list[str],
    shared_set_ids: list[str],
    login_customer_id: str | None = None,
) -> dict[str, Any]:
    """Creates a plan to apply shared sets to campaigns.

    This is step 1 of the plan-and-apply workflow. Review the plan, then use
    apply_mutation_plan() with the returned plan_id to execute it.

    This tool links existing shared negative keyword lists to campaigns, allowing
    you to apply the same negative keywords to multiple campaigns efficiently.

    Args:
        customer_id: The customer ID (digits only).
        campaign_ids: List of campaign IDs to apply shared sets to (digits only).
        shared_set_ids: List of shared set IDs to apply (digits only).
        login_customer_id: Optional MCC login customer ID.

    Returns:
        A mutation plan with plan_id and preview of changes.

    Example:
        plan_apply_shared_sets_to_campaigns(
            customer_id="1234567890",
            campaign_ids=["111111111", "222222222"],
            shared_set_ids=["333333333", "444444444"]
        )
    """
    return _plan_apply_shared_sets_to_campaigns_impl(
        customer_id, campaign_ids, shared_set_ids, login_customer_id
    )


def _plan_update_keyword_match_type_impl(
    customer_id: str,
    ad_group_id: str,
    keyword_updates: list[dict[str, Any]],
    login_customer_id: str | None = None,
) -> dict[str, Any]:
    """Creates a plan to update keyword match types.

    Note: Changing match type requires removing the old keyword and adding a new one.

    Args:
        customer_id: The customer ID (digits only).
        ad_group_id: The ad group ID (digits only).
        keyword_updates: List of keyword updates. Each should have:
            - criterion_id: The criterion ID to remove (digits only)
            - text: The keyword text
            - new_match_type: EXACT, PHRASE, or BROAD
        login_customer_id: Optional MCC login customer ID.

    Returns:
        A mutation plan with plan_id and preview of changes.
    """
    check_customer_allowed(customer_id)

    # Validate match types
    valid_match_types = {"EXACT", "PHRASE", "BROAD"}
    for update in keyword_updates:
        if "criterion_id" not in update or "text" not in update or "new_match_type" not in update:
            raise ToolError(
                "Each keyword_update must have 'criterion_id', 'text', and 'new_match_type'"
            )
        if update["new_match_type"] not in valid_match_types:
            raise ToolError(
                f"Invalid match_type: {update['new_match_type']}. Must be one of: {valid_match_types}"
            )

    plan_data = {
        "operation_type": "update_keyword_match_type",
        "customer_id": customer_id,
        "ad_group_id": ad_group_id,
        "keyword_updates": keyword_updates,
        "login_customer_id": login_customer_id,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }

    plan_id = generate_plan_id(plan_data)
    _PENDING_PLANS[plan_id] = plan_data

    return {
        "plan_id": plan_id,
        "status": "pending_approval",
        "operation": "update_keyword_match_type",
        "customer_id": customer_id,
        "ad_group_id": ad_group_id,
        "changes": {
            "keywords_to_update": keyword_updates,
            "count": len(keyword_updates),
            "note": "This will remove old keywords and add new ones with updated match types",
        },
        "next_step": f"Review the changes above. If approved, call apply_mutation_plan(plan_id='{plan_id}')",
    }


@mcp.tool()
def plan_update_keyword_match_type(
    customer_id: str,
    ad_group_id: str,
    keyword_updates: list[dict[str, Any]],
    login_customer_id: str | None = None,
) -> dict[str, Any]:
    """Creates a plan to update keyword match types.

    Note: Changing match type requires removing the old keyword and adding a new one.
    This is step 1 of the plan-and-apply workflow. Review the plan, then use
    apply_mutation_plan() with the returned plan_id to execute it.

    Args:
        customer_id: The customer ID (digits only).
        ad_group_id: The ad group ID (digits only).
        keyword_updates: List of keyword updates. Each should have:
            - criterion_id: The criterion ID to remove (digits only)
            - text: The keyword text
            - new_match_type: EXACT, PHRASE, or BROAD
        login_customer_id: Optional MCC login customer ID.

    Returns:
        A mutation plan with plan_id and preview of changes.

    Example:
        plan_update_keyword_match_type(
            customer_id="1234567890",
            ad_group_id="9876543210",
            keyword_updates=[
                {"criterion_id": "111111111", "text": "heavy equipment", "new_match_type": "EXACT"}
            ]
        )
    """
    return _plan_update_keyword_match_type_impl(
        customer_id, ad_group_id, keyword_updates, login_customer_id
    )


def _plan_create_campaign_impl(
    customer_id: str,
    campaign_name: str,
    budget_amount_micros: int,
    campaign_type: str = "SEARCH",
    bidding_strategy: str = "MAXIMIZE_CONVERSIONS",
    target_cpa_micros: int | None = None,
    login_customer_id: str | None = None,
) -> dict[str, Any]:
    """Creates a plan to create a new campaign.

    Args:
        customer_id: The customer ID (digits only).
        campaign_name: Name for the new campaign.
        budget_amount_micros: Daily budget in micros (e.g., 50000000 = $50.00).
        campaign_type: Campaign type (default: SEARCH). Options: SEARCH, DISPLAY, VIDEO, etc.
        bidding_strategy: Bidding strategy (default: MAXIMIZE_CONVERSIONS).
            Options: MAXIMIZE_CONVERSIONS, MAXIMIZE_CONVERSION_VALUE, TARGET_CPA, MANUAL_CPC, etc.
        target_cpa_micros: Target CPA in micros (required for TARGET_CPA strategy).
        login_customer_id: Optional MCC login customer ID.

    Returns:
        A mutation plan with plan_id and preview of changes.
    """
    check_customer_allowed(customer_id)

    # Validate budget
    if not isinstance(budget_amount_micros, int) or budget_amount_micros <= 0:
        raise ToolError(
            f"budget_amount_micros must be a positive integer (micros), got: {budget_amount_micros}"
        )

    # Validate TARGET_CPA requires target_cpa_micros
    if bidding_strategy == "TARGET_CPA" and target_cpa_micros is None:
        raise ToolError("target_cpa_micros is required when using TARGET_CPA bidding strategy")

    plan_data = {
        "operation_type": "create_campaign",
        "customer_id": customer_id,
        "campaign_name": campaign_name,
        "budget_amount_micros": budget_amount_micros,
        "campaign_type": campaign_type,
        "bidding_strategy": bidding_strategy,
        "target_cpa_micros": target_cpa_micros,
        "login_customer_id": login_customer_id,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }

    plan_id = generate_plan_id(plan_data)
    _PENDING_PLANS[plan_id] = plan_data

    return {
        "plan_id": plan_id,
        "status": "pending_approval",
        "operation": "create_campaign",
        "customer_id": customer_id,
        "changes": {
            "campaign_name": campaign_name,
            "budget_amount_micros": budget_amount_micros,
            "campaign_type": campaign_type,
            "bidding_strategy": bidding_strategy,
            "target_cpa_micros": target_cpa_micros,
        },
        "next_step": f"Review the changes above. If approved, call apply_mutation_plan(plan_id='{plan_id}')",
    }


@mcp.tool()
def plan_create_campaign(
    customer_id: str,
    campaign_name: str,
    budget_amount_micros: int,
    campaign_type: str = "SEARCH",
    bidding_strategy: str = "MAXIMIZE_CONVERSIONS",
    target_cpa_micros: int | None = None,
    login_customer_id: str | None = None,
) -> dict[str, Any]:
    """Creates a plan to create a new campaign.

    This is step 1 of the plan-and-apply workflow. Review the plan, then use
    apply_mutation_plan() with the returned plan_id to execute it.

    Args:
        customer_id: The customer ID (digits only).
        campaign_name: Name for the new campaign.
        budget_amount_micros: Daily budget in micros (e.g., 50000000 = $50.00).
        campaign_type: Campaign type (default: SEARCH). Options: SEARCH, DISPLAY, VIDEO, etc.
        bidding_strategy: Bidding strategy (default: MAXIMIZE_CONVERSIONS).
            Options: MAXIMIZE_CONVERSIONS, MAXIMIZE_CONVERSION_VALUE, TARGET_CPA, MANUAL_CPC, etc.
        target_cpa_micros: Target CPA in micros (required for TARGET_CPA strategy).
        login_customer_id: Optional MCC login customer ID.

    Returns:
        A mutation plan with plan_id and preview of changes.

    Example:
        plan_create_campaign(
            customer_id="1234567890",
            campaign_name="New Search Campaign",
            budget_amount_micros=50000000,  # $50/day
            bidding_strategy="TARGET_CPA",
            target_cpa_micros=25000000  # $25 target CPA
        )
    """
    return _plan_create_campaign_impl(
        customer_id, campaign_name, budget_amount_micros, campaign_type,
        bidding_strategy, target_cpa_micros, login_customer_id
    )


def _plan_create_ad_group_impl(
    customer_id: str,
    campaign_id: str,
    ad_group_name: str,
    cpc_bid_micros: int | None = None,
    login_customer_id: str | None = None,
) -> dict[str, Any]:
    """Creates a plan to create a new ad group.

    Args:
        customer_id: The customer ID (digits only).
        campaign_id: The campaign ID to create the ad group in (digits only).
        ad_group_name: Name for the new ad group.
        cpc_bid_micros: Default CPC bid in micros (e.g., 1000000 = $1.00).
            Optional if campaign uses automated bidding.
        login_customer_id: Optional MCC login customer ID.

    Returns:
        A mutation plan with plan_id and preview of changes.
    """
    check_customer_allowed(customer_id)

    # Validate bid if provided
    if cpc_bid_micros is not None:
        if not isinstance(cpc_bid_micros, int) or cpc_bid_micros <= 0:
            raise ToolError(
                f"cpc_bid_micros must be a positive integer (micros), got: {cpc_bid_micros}"
            )

    plan_data = {
        "operation_type": "create_ad_group",
        "customer_id": customer_id,
        "campaign_id": campaign_id,
        "ad_group_name": ad_group_name,
        "cpc_bid_micros": cpc_bid_micros,
        "login_customer_id": login_customer_id,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }

    plan_id = generate_plan_id(plan_data)
    _PENDING_PLANS[plan_id] = plan_data

    return {
        "plan_id": plan_id,
        "status": "pending_approval",
        "operation": "create_ad_group",
        "customer_id": customer_id,
        "campaign_id": campaign_id,
        "changes": {
            "ad_group_name": ad_group_name,
            "cpc_bid_micros": cpc_bid_micros,
        },
        "next_step": f"Review the changes above. If approved, call apply_mutation_plan(plan_id='{plan_id}')",
    }


@mcp.tool()
def plan_create_ad_group(
    customer_id: str,
    campaign_id: str,
    ad_group_name: str,
    cpc_bid_micros: int | None = None,
    login_customer_id: str | None = None,
) -> dict[str, Any]:
    """Creates a plan to create a new ad group.

    This is step 1 of the plan-and-apply workflow. Review the plan, then use
    apply_mutation_plan() with the returned plan_id to execute it.

    Args:
        customer_id: The customer ID (digits only).
        campaign_id: The campaign ID to create the ad group in (digits only).
        ad_group_name: Name for the new ad group.
        cpc_bid_micros: Default CPC bid in micros (e.g., 1000000 = $1.00).
            Optional if campaign uses automated bidding.
        login_customer_id: Optional MCC login customer ID.

    Returns:
        A mutation plan with plan_id and preview of changes.

    Example:
        plan_create_ad_group(
            customer_id="1234567890",
            campaign_id="9876543210",
            ad_group_name="Heavy Equipment Keywords",
            cpc_bid_micros=1500000  # $1.50
        )
    """
    return _plan_create_ad_group_impl(
        customer_id, campaign_id, ad_group_name, cpc_bid_micros, login_customer_id
    )


def _plan_create_responsive_search_ad_impl(
    customer_id: str,
    ad_group_id: str,
    headlines: list[str],
    descriptions: list[str],
    final_urls: list[str],
    path1: str | None = None,
    path2: str | None = None,
    login_customer_id: str | None = None,
) -> dict[str, Any]:
    """Creates a plan to create a responsive search ad.

    Args:
        customer_id: The customer ID (digits only).
        ad_group_id: The ad group ID (digits only).
        headlines: List of headlines (3-15 required, max 30 chars each).
        descriptions: List of descriptions (2-4 required, max 90 chars each).
        final_urls: List of final URLs (at least 1 required).
        path1: Optional path 1 for display URL (max 15 chars).
        path2: Optional path 2 for display URL (max 15 chars).
        login_customer_id: Optional MCC login customer ID.

    Returns:
        A mutation plan with plan_id and preview of changes.
    """
    check_customer_allowed(customer_id)

    # Validate headlines
    if len(headlines) < 3 or len(headlines) > 15:
        raise ToolError(f"Must provide 3-15 headlines, got {len(headlines)}")
    for i, headline in enumerate(headlines):
        if len(headline) > 30:
            raise ToolError(f"Headline {i+1} exceeds 30 characters: '{headline}'")

    # Validate descriptions
    if len(descriptions) < 2 or len(descriptions) > 4:
        raise ToolError(f"Must provide 2-4 descriptions, got {len(descriptions)}")
    for i, desc in enumerate(descriptions):
        if len(desc) > 90:
            raise ToolError(f"Description {i+1} exceeds 90 characters: '{desc}'")

    # Validate final URLs
    if not final_urls:
        raise ToolError("Must provide at least 1 final URL")

    # Validate paths
    if path1 and len(path1) > 15:
        raise ToolError(f"path1 exceeds 15 characters: '{path1}'")
    if path2 and len(path2) > 15:
        raise ToolError(f"path2 exceeds 15 characters: '{path2}'")

    plan_data = {
        "operation_type": "create_responsive_search_ad",
        "customer_id": customer_id,
        "ad_group_id": ad_group_id,
        "headlines": headlines,
        "descriptions": descriptions,
        "final_urls": final_urls,
        "path1": path1,
        "path2": path2,
        "login_customer_id": login_customer_id,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }

    plan_id = generate_plan_id(plan_data)
    _PENDING_PLANS[plan_id] = plan_data

    return {
        "plan_id": plan_id,
        "status": "pending_approval",
        "operation": "create_responsive_search_ad",
        "customer_id": customer_id,
        "ad_group_id": ad_group_id,
        "changes": {
            "headlines": headlines,
            "descriptions": descriptions,
            "final_urls": final_urls,
            "path1": path1,
            "path2": path2,
        },
        "next_step": f"Review the changes above. If approved, call apply_mutation_plan(plan_id='{plan_id}')",
    }


@mcp.tool()
def plan_create_responsive_search_ad(
    customer_id: str,
    ad_group_id: str,
    headlines: list[str],
    descriptions: list[str],
    final_urls: list[str],
    path1: str | None = None,
    path2: str | None = None,
    login_customer_id: str | None = None,
) -> dict[str, Any]:
    """Creates a plan to create a responsive search ad.

    This is step 1 of the plan-and-apply workflow. Review the plan, then use
    apply_mutation_plan() with the returned plan_id to execute it.

    Args:
        customer_id: The customer ID (digits only).
        ad_group_id: The ad group ID (digits only).
        headlines: List of headlines (3-15 required, max 30 chars each).
        descriptions: List of descriptions (2-4 required, max 90 chars each).
        final_urls: List of final URLs (at least 1 required).
        path1: Optional path 1 for display URL (max 15 chars).
        path2: Optional path 2 for display URL (max 15 chars).
        login_customer_id: Optional MCC login customer ID.

    Returns:
        A mutation plan with plan_id and preview of changes.

    Example:
        plan_create_responsive_search_ad(
            customer_id="1234567890",
            ad_group_id="9876543210",
            headlines=["Heavy Equipment Loans", "Fast Approval", "Low Rates"],
            descriptions=["Get financing for your equipment", "Apply today"],
            final_urls=["https://example.com/equipment-loans"]
        )
    """
    return _plan_create_responsive_search_ad_impl(
        customer_id, ad_group_id, headlines, descriptions, final_urls,
        path1, path2, login_customer_id
    )


def _plan_update_campaign_settings_impl(
    customer_id: str,
    campaign_id: str,
    settings: dict[str, Any],
    login_customer_id: str | None = None,
) -> dict[str, Any]:
    """Creates a plan to update campaign settings.

    Args:
        customer_id: The customer ID (digits only).
        campaign_id: The campaign ID (digits only).
        settings: Dictionary of settings to update. Supported keys:
            - name: Campaign name
            - start_date: Start date (YYYY-MM-DD)
            - end_date: End date (YYYY-MM-DD)
            - ad_rotation_mode: OPTIMIZE, ROTATE_FOREVER
        login_customer_id: Optional MCC login customer ID.

    Returns:
        A mutation plan with plan_id and preview of changes.
    """
    check_customer_allowed(customer_id)

    # Validate settings
    valid_keys = {"name", "start_date", "end_date", "ad_rotation_mode"}
    invalid_keys = set(settings.keys()) - valid_keys
    if invalid_keys:
        raise ToolError(f"Invalid setting keys: {invalid_keys}. Valid keys: {valid_keys}")

    plan_data = {
        "operation_type": "update_campaign_settings",
        "customer_id": customer_id,
        "campaign_id": campaign_id,
        "settings": settings,
        "login_customer_id": login_customer_id,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }

    plan_id = generate_plan_id(plan_data)
    _PENDING_PLANS[plan_id] = plan_data

    return {
        "plan_id": plan_id,
        "status": "pending_approval",
        "operation": "update_campaign_settings",
        "customer_id": customer_id,
        "campaign_id": campaign_id,
        "changes": settings,
        "next_step": f"Review the changes above. If approved, call apply_mutation_plan(plan_id='{plan_id}')",
    }


@mcp.tool()
def plan_update_campaign_settings(
    customer_id: str,
    campaign_id: str,
    settings: dict[str, Any],
    login_customer_id: str | None = None,
) -> dict[str, Any]:
    """Creates a plan to update campaign settings.

    This is step 1 of the plan-and-apply workflow. Review the plan, then use
    apply_mutation_plan() with the returned plan_id to execute it.

    Args:
        customer_id: The customer ID (digits only).
        campaign_id: The campaign ID (digits only).
        settings: Dictionary of settings to update. Supported keys:
            - name: Campaign name
            - start_date: Start date (YYYY-MM-DD)
            - end_date: End date (YYYY-MM-DD)
            - ad_rotation_mode: OPTIMIZE, ROTATE_FOREVER
        login_customer_id: Optional MCC login customer ID.

    Returns:
        A mutation plan with plan_id and preview of changes.

    Example:
        plan_update_campaign_settings(
            customer_id="1234567890",
            campaign_id="9876543210",
            settings={
                "name": "Updated Campaign Name",
                "end_date": "2026-12-31"
            }
        )
    """
    return _plan_update_campaign_settings_impl(
        customer_id, campaign_id, settings, login_customer_id
    )


def _plan_add_callouts_impl(
    customer_id: str,
    campaign_id: str,
    callouts: list[str],
    login_customer_id: str | None = None,
) -> dict[str, Any]:
    """Creates a plan to add callout extensions to a campaign.

    Args:
        customer_id: The customer ID (digits only).
        campaign_id: The campaign ID (digits only).
        callouts: List of callout texts (max 25 chars each).
        login_customer_id: Optional MCC login customer ID.

    Returns:
        A mutation plan with plan_id and preview of changes.
    """
    check_customer_allowed(customer_id)

    # Validate callouts
    for i, callout in enumerate(callouts):
        if len(callout) > 25:
            raise ToolError(f"Callout {i+1} exceeds 25 characters: '{callout}'")

    plan_data = {
        "operation_type": "add_callouts",
        "customer_id": customer_id,
        "campaign_id": campaign_id,
        "callouts": callouts,
        "login_customer_id": login_customer_id,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }

    plan_id = generate_plan_id(plan_data)
    _PENDING_PLANS[plan_id] = plan_data

    return {
        "plan_id": plan_id,
        "status": "pending_approval",
        "operation": "add_callouts",
        "customer_id": customer_id,
        "campaign_id": campaign_id,
        "changes": {
            "callouts_to_add": callouts,
            "count": len(callouts),
        },
        "next_step": f"Review the changes above. If approved, call apply_mutation_plan(plan_id='{plan_id}')",
    }


@mcp.tool()
def plan_add_callouts(
    customer_id: str,
    campaign_id: str,
    callouts: list[str],
    login_customer_id: str | None = None,
) -> dict[str, Any]:
    """Creates a plan to add callout extensions to a campaign.

    This is step 1 of the plan-and-apply workflow. Review the plan, then use
    apply_mutation_plan() with the returned plan_id to execute it.

    Args:
        customer_id: The customer ID (digits only).
        campaign_id: The campaign ID (digits only).
        callouts: List of callout texts (max 25 chars each).
        login_customer_id: Optional MCC login customer ID.

    Returns:
        A mutation plan with plan_id and preview of changes.

    Example:
        plan_add_callouts(
            customer_id="1234567890",
            campaign_id="9876543210",
            callouts=[
                "Made in the USA",
                "Lifetime Warranty",
                "Free Shipping"
            ]
        )
    """
    return _plan_add_callouts_impl(
        customer_id, campaign_id, callouts, login_customer_id
    )


def _plan_add_structured_snippets_impl(
    customer_id: str,
    campaign_id: str,
    snippets: list[dict[str, Any]],
    login_customer_id: str | None = None,
) -> dict[str, Any]:
    """Creates a plan to add structured snippet extensions to a campaign.

    Args:
        customer_id: The customer ID (digits only).
        campaign_id: The campaign ID (digits only).
        snippets: List of structured snippets. Each should have:
            - header: The header (e.g., "Brands", "Types", "Features")
            - values: List of values (3-10 values, max 25 chars each)
        login_customer_id: Optional MCC login customer ID.

    Returns:
        A mutation plan with plan_id and preview of changes.
    """
    check_customer_allowed(customer_id)

    # Valid headers for structured snippets
    valid_headers = {
        "AMENITIES", "BRANDS", "COURSES", "DEGREE_PROGRAMS", "DESTINATIONS",
        "FEATURED_HOTELS", "INSURANCE_COVERAGE", "MODELS", "NEIGHBORHOODS",
        "SERVICE_CATALOG", "SHOWS", "STYLES", "TYPES"
    }

    # Validate snippets
    for i, snippet in enumerate(snippets):
        if "header" not in snippet or "values" not in snippet:
            raise ToolError(f"Snippet {i+1} must have 'header' and 'values'")

        header = snippet["header"].upper()
        if header not in valid_headers:
            raise ToolError(
                f"Snippet {i+1} has invalid header '{snippet['header']}'. "
                f"Must be one of: {', '.join(sorted(valid_headers))}"
            )

        values = snippet["values"]
        if not isinstance(values, list) or len(values) < 3 or len(values) > 10:
            raise ToolError(f"Snippet {i+1} must have 3-10 values")

        for j, value in enumerate(values):
            if len(value) > 25:
                raise ToolError(f"Snippet {i+1}, value {j+1} exceeds 25 characters: '{value}'")

    plan_data = {
        "operation_type": "add_structured_snippets",
        "customer_id": customer_id,
        "campaign_id": campaign_id,
        "snippets": snippets,
        "login_customer_id": login_customer_id,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }

    plan_id = generate_plan_id(plan_data)
    _PENDING_PLANS[plan_id] = plan_data

    return {
        "plan_id": plan_id,
        "status": "pending_approval",
        "operation": "add_structured_snippets",
        "customer_id": customer_id,
        "campaign_id": campaign_id,
        "changes": {
            "snippets_to_add": snippets,
            "count": len(snippets),
        },
        "next_step": f"Review the changes above. If approved, call apply_mutation_plan(plan_id='{plan_id}')",
    }


@mcp.tool()
def plan_add_structured_snippets(
    customer_id: str,
    campaign_id: str,
    snippets: list[dict[str, Any]],
    login_customer_id: str | None = None,
) -> dict[str, Any]:
    """Creates a plan to add structured snippet extensions to a campaign.

    This is step 1 of the plan-and-apply workflow. Review the plan, then use
    apply_mutation_plan() with the returned plan_id to execute it.

    Args:
        customer_id: The customer ID (digits only).
        campaign_id: The campaign ID (digits only).
        snippets: List of structured snippets. Each should have:
            - header: The header (e.g., "Brands", "Types", "Features")
            - values: List of values (3-10 values, max 25 chars each)
        login_customer_id: Optional MCC login customer ID.

    Returns:
        A mutation plan with plan_id and preview of changes.

    Example:
        plan_add_structured_snippets(
            customer_id="1234567890",
            campaign_id="9876543210",
            snippets=[
                {
                    "header": "Brands",
                    "values": ["Bobcat", "Kubota", "Case", "Cat"]
                },
                {
                    "header": "Features",
                    "values": ["Lifetime Warranty", "Made in USA", "Easy Install"]
                }
            ]
        )
    """
    return _plan_add_structured_snippets_impl(
        customer_id, campaign_id, snippets, login_customer_id
    )


def _plan_add_sitelinks_impl(
    customer_id: str,
    campaign_id: str,
    sitelinks: list[dict[str, Any]],
    login_customer_id: str | None = None,
) -> dict[str, Any]:
    """Creates a plan to add sitelink extensions to a campaign.

    Args:
        customer_id: The customer ID (digits only).
        campaign_id: The campaign ID (digits only).
        sitelinks: List of sitelinks. Each should have:
            - text: Sitelink text (max 25 chars)
            - final_url: Final URL
            - description1: Optional first description (max 35 chars)
            - description2: Optional second description (max 35 chars)
        login_customer_id: Optional MCC login customer ID.

    Returns:
        A mutation plan with plan_id and preview of changes.
    """
    check_customer_allowed(customer_id)

    # Validate sitelinks
    for i, sitelink in enumerate(sitelinks):
        if "text" not in sitelink or "final_url" not in sitelink:
            raise ToolError(f"Sitelink {i+1} must have 'text' and 'final_url'")
        if len(sitelink["text"]) > 25:
            raise ToolError(f"Sitelink {i+1} text exceeds 25 characters: '{sitelink['text']}'")
        if "description1" in sitelink and len(sitelink["description1"]) > 35:
            raise ToolError(f"Sitelink {i+1} description1 exceeds 35 characters")
        if "description2" in sitelink and len(sitelink["description2"]) > 35:
            raise ToolError(f"Sitelink {i+1} description2 exceeds 35 characters")

    plan_data = {
        "operation_type": "add_sitelinks",
        "customer_id": customer_id,
        "campaign_id": campaign_id,
        "sitelinks": sitelinks,
        "login_customer_id": login_customer_id,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }

    plan_id = generate_plan_id(plan_data)
    _PENDING_PLANS[plan_id] = plan_data

    return {
        "plan_id": plan_id,
        "status": "pending_approval",
        "operation": "add_sitelinks",
        "customer_id": customer_id,
        "campaign_id": campaign_id,
        "changes": {
            "sitelinks_to_add": sitelinks,
            "count": len(sitelinks),
        },
        "next_step": f"Review the changes above. If approved, call apply_mutation_plan(plan_id='{plan_id}')",
    }


@mcp.tool()
def plan_add_sitelinks(
    customer_id: str,
    campaign_id: str,
    sitelinks: list[dict[str, Any]],
    login_customer_id: str | None = None,
) -> dict[str, Any]:
    """Creates a plan to add sitelink extensions to a campaign.

    This is step 1 of the plan-and-apply workflow. Review the plan, then use
    apply_mutation_plan() with the returned plan_id to execute it.

    Args:
        customer_id: The customer ID (digits only).
        campaign_id: The campaign ID (digits only).
        sitelinks: List of sitelinks. Each should have:
            - text: Sitelink text (max 25 chars)
            - final_url: Final URL
            - description1: Optional first description (max 35 chars)
            - description2: Optional second description (max 35 chars)
        login_customer_id: Optional MCC login customer ID.

    Returns:
        A mutation plan with plan_id and preview of changes.

    Example:
        plan_add_sitelinks(
            customer_id="1234567890",
            campaign_id="9876543210",
            sitelinks=[
                {
                    "text": "Apply Now",
                    "final_url": "https://example.com/apply",
                    "description1": "Quick application",
                    "description2": "Get approved fast"
                }
            ]
        )
    """
    return _plan_add_sitelinks_impl(
        customer_id, campaign_id, sitelinks, login_customer_id
    )


def _plan_update_bid_adjustments_impl(
    customer_id: str,
    campaign_id: str,
    adjustments: dict[str, Any],
    login_customer_id: str | None = None,
) -> dict[str, Any]:
    """Creates a plan to update bid adjustments for a campaign.

    Args:
        customer_id: The customer ID (digits only).
        campaign_id: The campaign ID (digits only).
        adjustments: Dictionary of bid adjustments. Supported keys:
            - device_mobile: Mobile device bid adjustment (e.g., 1.2 = +20%, 0.8 = -20%)
            - device_desktop: Desktop device bid adjustment
            - device_tablet: Tablet device bid adjustment
        login_customer_id: Optional MCC login customer ID.

    Returns:
        A mutation plan with plan_id and preview of changes.
    """
    check_customer_allowed(customer_id)

    # Validate adjustments
    valid_keys = {"device_mobile", "device_desktop", "device_tablet"}
    invalid_keys = set(adjustments.keys()) - valid_keys
    if invalid_keys:
        raise ToolError(f"Invalid adjustment keys: {invalid_keys}. Valid keys: {valid_keys}")

    # Validate adjustment values (0.1 to 10.0, or 0 to remove)
    for key, value in adjustments.items():
        if not isinstance(value, (int, float)):
            raise ToolError(f"{key} must be a number, got: {value}")
        if value != 0 and (value < 0.1 or value > 10.0):
            raise ToolError(f"{key} must be between 0.1 and 10.0 (or 0 to remove), got: {value}")

    plan_data = {
        "operation_type": "update_bid_adjustments",
        "customer_id": customer_id,
        "campaign_id": campaign_id,
        "adjustments": adjustments,
        "login_customer_id": login_customer_id,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }

    plan_id = generate_plan_id(plan_data)
    _PENDING_PLANS[plan_id] = plan_data

    return {
        "plan_id": plan_id,
        "status": "pending_approval",
        "operation": "update_bid_adjustments",
        "customer_id": customer_id,
        "campaign_id": campaign_id,
        "changes": adjustments,
        "next_step": f"Review the changes above. If approved, call apply_mutation_plan(plan_id='{plan_id}')",
    }


@mcp.tool()
def plan_update_bid_adjustments(
    customer_id: str,
    campaign_id: str,
    adjustments: dict[str, Any],
    login_customer_id: str | None = None,
) -> dict[str, Any]:
    """Creates a plan to update bid adjustments for a campaign.

    This is step 1 of the plan-and-apply workflow. Review the plan, then use
    apply_mutation_plan() with the returned plan_id to execute it.

    Args:
        customer_id: The customer ID (digits only).
        campaign_id: The campaign ID (digits only).
        adjustments: Dictionary of bid adjustments. Supported keys:
            - device_mobile: Mobile device bid adjustment (e.g., 1.2 = +20%, 0.8 = -20%)
            - device_desktop: Desktop device bid adjustment
            - device_tablet: Tablet device bid adjustment
        login_customer_id: Optional MCC login customer ID.

    Returns:
        A mutation plan with plan_id and preview of changes.

    Example:
        plan_update_bid_adjustments(
            customer_id="1234567890",
            campaign_id="9876543210",
            adjustments={
                "device_mobile": 1.2,  # +20% for mobile
                "device_desktop": 0.9   # -10% for desktop
            }
        )
    """
    return _plan_update_bid_adjustments_impl(
        customer_id, campaign_id, adjustments, login_customer_id
    )


def _plan_add_audience_to_campaign_impl(
    customer_id: str,
    campaign_id: str,
    audience_id: str,
    bid_modifier: float = 1.0,
    login_customer_id: str | None = None,
) -> dict[str, Any]:
    """Creates a plan to add an audience (user list) to a campaign.

    Args:
        customer_id: The customer ID (digits only).
        campaign_id: The campaign ID (digits only).
        audience_id: The audience/user list ID (digits only).
        bid_modifier: Bid adjustment for this audience (e.g., 1.2 = +20%, 0.8 = -20%).
            Default is 1.0 (no adjustment).
        login_customer_id: Optional MCC login customer ID.

    Returns:
        A mutation plan with plan_id and preview of changes.
    """
    check_customer_allowed(customer_id)

    # Validate bid modifier
    if not isinstance(bid_modifier, (int, float)):
        raise ToolError(f"bid_modifier must be a number, got: {bid_modifier}")
    if bid_modifier < 0.1 or bid_modifier > 10.0:
        raise ToolError(f"bid_modifier must be between 0.1 and 10.0, got: {bid_modifier}")

    plan_data = {
        "operation_type": "add_audience_to_campaign",
        "customer_id": customer_id,
        "campaign_id": campaign_id,
        "audience_id": audience_id,
        "bid_modifier": bid_modifier,
        "login_customer_id": login_customer_id,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }

    plan_id = generate_plan_id(plan_data)
    _PENDING_PLANS[plan_id] = plan_data

    return {
        "plan_id": plan_id,
        "status": "pending_approval",
        "operation": "add_audience_to_campaign",
        "customer_id": customer_id,
        "campaign_id": campaign_id,
        "changes": {
            "audience_id": audience_id,
            "bid_modifier": bid_modifier,
        },
        "next_step": f"Review the changes above. If approved, call apply_mutation_plan(plan_id='{plan_id}')",
    }


@mcp.tool()
def plan_add_audience_to_campaign(
    customer_id: str,
    campaign_id: str,
    audience_id: str,
    bid_modifier: float = 1.0,
    login_customer_id: str | None = None,
) -> dict[str, Any]:
    """Creates a plan to add an audience (user list) to a campaign.

    This is step 1 of the plan-and-apply workflow. Review the plan, then use
    apply_mutation_plan() with the returned plan_id to execute it.

    Args:
        customer_id: The customer ID (digits only).
        campaign_id: The campaign ID (digits only).
        audience_id: The audience/user list ID (digits only).
        bid_modifier: Bid adjustment for this audience (e.g., 1.2 = +20%, 0.8 = -20%).
            Default is 1.0 (no adjustment).
        login_customer_id: Optional MCC login customer ID.

    Returns:
        A mutation plan with plan_id and preview of changes.

    Example:
        plan_add_audience_to_campaign(
            customer_id="1234567890",
            campaign_id="9876543210",
            audience_id="5555555555",
            bid_modifier=1.3  # +30% for this audience
        )
    """
    return _plan_add_audience_to_campaign_impl(
        customer_id, campaign_id, audience_id, bid_modifier, login_customer_id
    )


def _apply_mutation_plan_impl(
    plan_id: str,
    confirm: bool = False,
) -> dict[str, Any]:
    """Applies a previously created mutation plan.

    This is step 2 of the plan-and-apply workflow. Only call this after reviewing
    the plan created by plan_add_keywords() or plan_add_negative_keywords().

    Args:
        plan_id: The plan ID returned from a plan_* function.
        confirm: Must be set to True to execute the plan (safety check).

    Returns:
        Results of the mutation operation.

    Raises:
        ToolError: If plan_id not found or confirm is not True.
    """
    if not confirm:
        raise ToolError(
            "Must set confirm=True to execute the mutation plan. "
            "This is a safety check to prevent accidental execution."
        )

    if plan_id not in _PENDING_PLANS:
        raise ToolError(
            f"Plan ID '{plan_id}' not found. "
            f"Available plans: {', '.join(_PENDING_PLANS.keys()) if _PENDING_PLANS else 'none'}"
        )

    plan = _PENDING_PLANS[plan_id]
    operation_type = plan["operation_type"]

    try:
        if operation_type == "add_keywords":
            result = _execute_add_keywords(plan)
        elif operation_type == "add_negative_keywords":
            result = _execute_add_negative_keywords(plan)
        elif operation_type == "remove_keywords":
            result = _execute_remove_keywords(plan)
        elif operation_type == "update_keyword_status":
            result = _execute_update_keyword_status(plan)
        elif operation_type == "update_keyword_bids":
            result = _execute_update_keyword_bids(plan)
        elif operation_type == "update_campaign_status":
            result = _execute_update_campaign_status(plan)
        elif operation_type == "update_ad_group_status":
            result = _execute_update_ad_group_status(plan)
        elif operation_type == "update_campaign_budget":
            result = _execute_update_campaign_budget(plan)
        elif operation_type == "update_ad_group_bid":
            result = _execute_update_ad_group_bid(plan)
        elif operation_type == "remove_negative_keywords":
            result = _execute_remove_negative_keywords(plan)
        elif operation_type == "update_keyword_match_type":
            result = _execute_update_keyword_match_type(plan)
        elif operation_type == "create_campaign":
            result = _execute_create_campaign(plan)
        elif operation_type == "create_ad_group":
            result = _execute_create_ad_group(plan)
        elif operation_type == "create_responsive_search_ad":
            result = _execute_create_responsive_search_ad(plan)
        elif operation_type == "update_campaign_settings":
            result = _execute_update_campaign_settings(plan)
        elif operation_type == "add_callouts":
            result = _execute_add_callouts(plan)
        elif operation_type == "add_structured_snippets":
            result = _execute_add_structured_snippets(plan)
        elif operation_type == "add_sitelinks":
            result = _execute_add_sitelinks(plan)
        elif operation_type == "update_bid_adjustments":
            result = _execute_update_bid_adjustments(plan)
        elif operation_type == "add_audience_to_campaign":
            result = _execute_add_audience_to_campaign(plan)
        elif operation_type == "apply_shared_sets_to_campaigns":
            result = _execute_apply_shared_sets_to_campaigns(plan)
        elif operation_type == "update_location_targeting":
            result = _execute_update_location_targeting(plan)
        elif operation_type == "update_device_bid_adjustments":
            result = _execute_update_device_bid_adjustments(plan)
        elif operation_type == "update_network_settings":
            result = _execute_update_network_settings(plan)
        else:
            raise ToolError(f"Unknown operation type: {operation_type}")

        # Remove plan after successful execution
        del _PENDING_PLANS[plan_id]

        return {
            "status": "success",
            "plan_id": plan_id,
            "operation": operation_type,
            "result": result,
        }

    except GoogleAdsException as e:
        error_messages = "\n".join(str(err) for err in e.failure.errors)
        raise ToolError(f"Google Ads API error:\n{error_messages}") from e
    except Exception as e:
        raise ToolError(f"Unexpected error during mutation: {type(e).__name__}: {str(e)}") from e


@mcp.tool()
def apply_mutation_plan(
    plan_id: str,
    confirm: bool = False,
) -> dict[str, Any]:
    """Applies a previously created mutation plan.

    This is step 2 of the plan-and-apply workflow. Only call this after reviewing
    the plan created by plan_add_keywords() or plan_add_negative_keywords().

    Args:
        plan_id: The plan ID returned from a plan_* function.
        confirm: Must be set to True to execute the plan (safety check).

    Returns:
        Results of the mutation operation.

    Raises:
        ToolError: If plan_id not found or confirm is not True.
    """
    return _apply_mutation_plan_impl(plan_id, confirm)


def _execute_add_keywords(plan: dict[str, Any]) -> dict[str, Any]:
    """Executes the add_keywords operation."""
    ads_client = get_ads_client()
    if plan.get("login_customer_id"):
        ads_client.login_customer_id = plan["login_customer_id"]

    customer_id = plan["customer_id"]
    ad_group_id = plan["ad_group_id"]
    keywords = plan["keywords"]

    ad_group_criterion_service = ads_client.get_service("AdGroupCriterionService")

    operations = []
    for kw in keywords:
        operation = ads_client.get_type("AdGroupCriterionOperation")
        criterion = operation.create
        criterion.ad_group = ads_client.get_service("AdGroupService").ad_group_path(
            customer_id, ad_group_id
        )
        criterion.status = ads_client.enums.AdGroupCriterionStatusEnum.ENABLED
        criterion.keyword.text = kw["text"]
        criterion.keyword.match_type = getattr(
            ads_client.enums.KeywordMatchTypeEnum, kw["match_type"]
        )
        operations.append(operation)

    response = ad_group_criterion_service.mutate_ad_group_criteria(
        customer_id=customer_id, operations=operations
    )

    return {
        "keywords_added": len(response.results),
        "resource_names": [result.resource_name for result in response.results],
    }


def _execute_remove_keywords(plan: dict[str, Any]) -> dict[str, Any]:
    """Executes the remove_keywords operation."""
    ads_client = get_ads_client()
    if plan.get("login_customer_id"):
        ads_client.login_customer_id = plan["login_customer_id"]

    customer_id = plan["customer_id"]
    ad_group_id = plan["ad_group_id"]
    criterion_ids = plan["criterion_ids"]

    ad_group_criterion_service = ads_client.get_service("AdGroupCriterionService")

    operations = []
    for criterion_id in criterion_ids:
        operation = ads_client.get_type("AdGroupCriterionOperation")
        resource_name = ads_client.get_service("AdGroupCriterionService").ad_group_criterion_path(
            customer_id, ad_group_id, criterion_id
        )
        operation.remove = resource_name
        operations.append(operation)

    response = ad_group_criterion_service.mutate_ad_group_criteria(
        customer_id=customer_id, operations=operations
    )

    return {
        "keywords_removed": len(response.results),
        "resource_names": [result.resource_name for result in response.results],
    }


def _execute_update_keyword_status(plan: dict[str, Any]) -> dict[str, Any]:
    """Executes the update_keyword_status operation."""
    ads_client = get_ads_client()
    if plan.get("login_customer_id"):
        ads_client.login_customer_id = plan["login_customer_id"]

    customer_id = plan["customer_id"]
    ad_group_id = plan["ad_group_id"]
    criterion_ids = plan["criterion_ids"]
    status = plan["status"]

    ad_group_criterion_service = ads_client.get_service("AdGroupCriterionService")

    # Get the status enum value
    status_enum = getattr(ads_client.enums.AdGroupCriterionStatusEnum, status)

    operations = []
    for criterion_id in criterion_ids:
        operation = ads_client.get_type("AdGroupCriterionOperation")
        resource_name = ads_client.get_service("AdGroupCriterionService").ad_group_criterion_path(
            customer_id, ad_group_id, criterion_id
        )
        operation.update.resource_name = resource_name
        operation.update.status = status_enum
        operation.update_mask = FieldMask(paths=["status"])
        operations.append(operation)

    response = ad_group_criterion_service.mutate_ad_group_criteria(
        customer_id=customer_id, operations=operations
    )

    return {
        "keywords_updated": len(response.results),
        "new_status": status,
        "resource_names": [result.resource_name for result in response.results],
    }


def _execute_update_keyword_bids(plan: dict[str, Any]) -> dict[str, Any]:
    """Executes the update_keyword_bids operation."""
    ads_client = get_ads_client()
    if plan.get("login_customer_id"):
        ads_client.login_customer_id = plan["login_customer_id"]

    customer_id = plan["customer_id"]
    ad_group_id = plan["ad_group_id"]
    keyword_bids = plan["keyword_bids"]

    ad_group_criterion_service = ads_client.get_service("AdGroupCriterionService")

    operations = []
    for bid in keyword_bids:
        operation = ads_client.get_type("AdGroupCriterionOperation")
        resource_name = ads_client.get_service("AdGroupCriterionService").ad_group_criterion_path(
            customer_id, ad_group_id, bid["criterion_id"]
        )
        operation.update.resource_name = resource_name
        operation.update.cpc_bid_micros = bid["cpc_bid_micros"]
        operation.update_mask = FieldMask(paths=["cpc_bid_micros"])
        operations.append(operation)

    response = ad_group_criterion_service.mutate_ad_group_criteria(
        customer_id=customer_id, operations=operations
    )

    return {
        "keywords_updated": len(response.results),
        "resource_names": [result.resource_name for result in response.results],
    }


def _execute_update_campaign_status(plan: dict[str, Any]) -> dict[str, Any]:
    """Executes the update_campaign_status operation."""
    ads_client = get_ads_client()
    if plan.get("login_customer_id"):
        ads_client.login_customer_id = plan["login_customer_id"]

    customer_id = plan["customer_id"]
    campaign_ids = plan["campaign_ids"]
    status = plan["status"]

    campaign_service = ads_client.get_service("CampaignService")

    # Get the status enum value
    status_enum = getattr(ads_client.enums.CampaignStatusEnum, status)

    operations = []
    for campaign_id in campaign_ids:
        operation = ads_client.get_type("CampaignOperation")
        resource_name = ads_client.get_service("CampaignService").campaign_path(
            customer_id, campaign_id
        )
        operation.update.resource_name = resource_name
        operation.update.status = status_enum
        operation.update_mask = FieldMask(paths=["status"])
        operations.append(operation)

    response = campaign_service.mutate_campaigns(
        customer_id=customer_id, operations=operations
    )

    return {
        "campaigns_updated": len(response.results),
        "new_status": status,
        "resource_names": [result.resource_name for result in response.results],
    }


def _execute_update_ad_group_status(plan: dict[str, Any]) -> dict[str, Any]:
    """Executes the update_ad_group_status operation."""
    ads_client = get_ads_client()
    if plan.get("login_customer_id"):
        ads_client.login_customer_id = plan["login_customer_id"]

    customer_id = plan["customer_id"]
    ad_group_ids = plan["ad_group_ids"]
    status = plan["status"]

    ad_group_service = ads_client.get_service("AdGroupService")

    # Get the status enum value
    status_enum = getattr(ads_client.enums.AdGroupStatusEnum, status)

    operations = []
    for ad_group_id in ad_group_ids:
        operation = ads_client.get_type("AdGroupOperation")
        resource_name = ads_client.get_service("AdGroupService").ad_group_path(
            customer_id, ad_group_id
        )
        operation.update.resource_name = resource_name
        operation.update.status = status_enum
        operation.update_mask = FieldMask(paths=["status"])
        operations.append(operation)

    response = ad_group_service.mutate_ad_groups(
        customer_id=customer_id, operations=operations
    )

    return {
        "ad_groups_updated": len(response.results),
        "new_status": status,
        "resource_names": [result.resource_name for result in response.results],
    }


def _execute_update_campaign_budget(plan: dict[str, Any]) -> dict[str, Any]:
    """Executes the update_campaign_budget operation."""
    ads_client = get_ads_client()
    if plan.get("login_customer_id"):
        ads_client.login_customer_id = plan["login_customer_id"]

    customer_id = plan["customer_id"]
    campaign_budgets = plan["campaign_budgets"]

    campaign_budget_service = ads_client.get_service("CampaignBudgetService")

    operations = []
    for budget in campaign_budgets:
        operation = ads_client.get_type("CampaignBudgetOperation")
        resource_name = ads_client.get_service("CampaignBudgetService").campaign_budget_path(
            customer_id, budget["campaign_budget_id"]
        )
        operation.update.resource_name = resource_name
        operation.update.amount_micros = budget["amount_micros"]
        operation.update_mask = FieldMask(paths=["amount_micros"])
        operations.append(operation)

    response = campaign_budget_service.mutate_campaign_budgets(
        customer_id=customer_id, operations=operations
    )

    return {
        "budgets_updated": len(response.results),
        "resource_names": [result.resource_name for result in response.results],
    }


def _execute_update_ad_group_bid(plan: dict[str, Any]) -> dict[str, Any]:
    """Executes the update_ad_group_bid operation."""
    ads_client = get_ads_client()
    if plan.get("login_customer_id"):
        ads_client.login_customer_id = plan["login_customer_id"]

    customer_id = plan["customer_id"]
    ad_group_bids = plan["ad_group_bids"]

    ad_group_service = ads_client.get_service("AdGroupService")

    operations = []
    for bid in ad_group_bids:
        operation = ads_client.get_type("AdGroupOperation")
        resource_name = ads_client.get_service("AdGroupService").ad_group_path(
            customer_id, bid["ad_group_id"]
        )
        operation.update.resource_name = resource_name
        operation.update.cpc_bid_micros = bid["cpc_bid_micros"]
        operation.update_mask = FieldMask(paths=["cpc_bid_micros"])
        operations.append(operation)

    response = ad_group_service.mutate_ad_groups(
        customer_id=customer_id, operations=operations
    )

    return {
        "ad_groups_updated": len(response.results),
        "resource_names": [result.resource_name for result in response.results],
    }


def _execute_remove_negative_keywords(plan: dict[str, Any]) -> dict[str, Any]:
    """Executes the remove_negative_keywords operation."""
    ads_client = get_ads_client()
    if plan.get("login_customer_id"):
        ads_client.login_customer_id = plan["login_customer_id"]

    customer_id = plan["customer_id"]
    criterion_ids = plan["criterion_ids"]

    # Determine which service to use based on target
    if plan.get("campaign_id"):
        return _remove_campaign_negative_keywords(ads_client, customer_id, plan["campaign_id"], criterion_ids)
    elif plan.get("ad_group_id"):
        return _remove_ad_group_negative_keywords(ads_client, customer_id, plan["ad_group_id"], criterion_ids)
    elif plan.get("shared_set_id"):
        return _remove_shared_set_negative_keywords(ads_client, customer_id, plan["shared_set_id"], criterion_ids)
    else:
        raise ToolError("No target specified for negative keywords")


def _remove_campaign_negative_keywords(
    ads_client, customer_id: str, campaign_id: str, criterion_ids: list[str]
) -> dict[str, Any]:
    """Removes negative keywords from a campaign."""
    campaign_criterion_service = ads_client.get_service("CampaignCriterionService")

    operations = []
    for criterion_id in criterion_ids:
        operation = ads_client.get_type("CampaignCriterionOperation")
        resource_name = ads_client.get_service("CampaignCriterionService").campaign_criterion_path(
            customer_id, campaign_id, criterion_id
        )
        operation.remove = resource_name
        operations.append(operation)

    response = campaign_criterion_service.mutate_campaign_criteria(
        customer_id=customer_id, operations=operations
    )

    return {
        "negative_keywords_removed": len(response.results),
        "resource_names": [result.resource_name for result in response.results],
    }


def _remove_ad_group_negative_keywords(
    ads_client, customer_id: str, ad_group_id: str, criterion_ids: list[str]
) -> dict[str, Any]:
    """Removes negative keywords from an ad group."""
    ad_group_criterion_service = ads_client.get_service("AdGroupCriterionService")

    operations = []
    for criterion_id in criterion_ids:
        operation = ads_client.get_type("AdGroupCriterionOperation")
        resource_name = ads_client.get_service("AdGroupCriterionService").ad_group_criterion_path(
            customer_id, ad_group_id, criterion_id
        )
        operation.remove = resource_name
        operations.append(operation)

    response = ad_group_criterion_service.mutate_ad_group_criteria(
        customer_id=customer_id, operations=operations
    )

    return {
        "negative_keywords_removed": len(response.results),
        "resource_names": [result.resource_name for result in response.results],
    }


def _remove_shared_set_negative_keywords(
    ads_client, customer_id: str, shared_set_id: str, criterion_ids: list[str]
) -> dict[str, Any]:
    """Removes negative keywords from a shared set."""
    shared_criterion_service = ads_client.get_service("SharedCriterionService")

    operations = []
    for criterion_id in criterion_ids:
        operation = ads_client.get_type("SharedCriterionOperation")
        resource_name = ads_client.get_service("SharedCriterionService").shared_criterion_path(
            customer_id, shared_set_id, criterion_id
        )
        operation.remove = resource_name
        operations.append(operation)

    response = shared_criterion_service.mutate_shared_criteria(
        customer_id=customer_id, operations=operations
    )

    return {
        "negative_keywords_removed": len(response.results),
        "resource_names": [result.resource_name for result in response.results],
    }


def _execute_apply_shared_sets_to_campaigns(plan: dict[str, Any]) -> dict[str, Any]:
    """Executes the apply_shared_sets_to_campaigns operation."""
    ads_client = get_ads_client()
    if plan.get("login_customer_id"):
        ads_client.login_customer_id = plan["login_customer_id"]

    customer_id = plan["customer_id"]
    campaign_ids = plan["campaign_ids"]
    shared_set_ids = plan["shared_set_ids"]

    campaign_shared_set_service = ads_client.get_service("CampaignSharedSetService")

    operations = []
    for campaign_id in campaign_ids:
        for shared_set_id in shared_set_ids:
            operation = ads_client.get_type("CampaignSharedSetOperation")
            campaign_shared_set = operation.create
            campaign_shared_set.campaign = ads_client.get_service("CampaignService").campaign_path(
                customer_id, campaign_id
            )
            campaign_shared_set.shared_set = ads_client.get_service("SharedSetService").shared_set_path(
                customer_id, shared_set_id
            )
            operations.append(operation)

    response = campaign_shared_set_service.mutate_campaign_shared_sets(
        customer_id=customer_id, operations=operations
    )

    return {
        "shared_sets_applied": len(response.results),
        "resource_names": [result.resource_name for result in response.results],
        "campaigns_count": len(campaign_ids),
        "shared_sets_count": len(shared_set_ids),
    }


def _execute_update_keyword_match_type(plan: dict[str, Any]) -> dict[str, Any]:
    """Executes the update_keyword_match_type operation.

    This removes old keywords and adds new ones with updated match types.
    """
    ads_client = get_ads_client()
    if plan.get("login_customer_id"):
        ads_client.login_customer_id = plan["login_customer_id"]

    customer_id = plan["customer_id"]
    ad_group_id = plan["ad_group_id"]
    keyword_updates = plan["keyword_updates"]

    ad_group_criterion_service = ads_client.get_service("AdGroupCriterionService")

    operations = []

    # First, remove old keywords
    for update in keyword_updates:
        remove_operation = ads_client.get_type("AdGroupCriterionOperation")
        resource_name = ads_client.get_service("AdGroupCriterionService").ad_group_criterion_path(
            customer_id, ad_group_id, update["criterion_id"]
        )
        remove_operation.remove = resource_name
        operations.append(remove_operation)

    # Then, add new keywords with updated match types
    for update in keyword_updates:
        add_operation = ads_client.get_type("AdGroupCriterionOperation")
        criterion = add_operation.create
        criterion.ad_group = ads_client.get_service("AdGroupService").ad_group_path(
            customer_id, ad_group_id
        )
        criterion.keyword.text = update["text"]
        criterion.keyword.match_type = getattr(
            ads_client.enums.KeywordMatchTypeEnum, update["new_match_type"]
        )
        criterion.status = ads_client.enums.AdGroupCriterionStatusEnum.ENABLED
        operations.append(add_operation)

    response = ad_group_criterion_service.mutate_ad_group_criteria(
        customer_id=customer_id, operations=operations
    )

    return {
        "keywords_updated": len(keyword_updates),
        "operations_performed": len(response.results),
        "resource_names": [result.resource_name for result in response.results],
    }


def _execute_create_campaign(plan: dict[str, Any]) -> dict[str, Any]:
    """Executes the create_campaign operation."""
    ads_client = get_ads_client()
    if plan.get("login_customer_id"):
        ads_client.login_customer_id = plan["login_customer_id"]

    customer_id = plan["customer_id"]

    # Create campaign budget with unique name (using timestamp to avoid duplicates)
    import time
    timestamp = int(time.time())
    campaign_budget_service = ads_client.get_service("CampaignBudgetService")
    budget_operation = ads_client.get_type("CampaignBudgetOperation")
    budget = budget_operation.create
    budget.name = f"{plan['campaign_name']} Budget {timestamp}"
    budget.amount_micros = plan["budget_amount_micros"]
    budget.delivery_method = ads_client.enums.BudgetDeliveryMethodEnum.STANDARD
    budget.explicitly_shared = False  # Not a shared budget

    budget_response = campaign_budget_service.mutate_campaign_budgets(
        customer_id=customer_id, operations=[budget_operation]
    )
    budget_resource_name = budget_response.results[0].resource_name

    # Create campaign
    campaign_service = ads_client.get_service("CampaignService")
    campaign_operation = ads_client.get_type("CampaignOperation")
    campaign = campaign_operation.create
    campaign.name = plan["campaign_name"]
    campaign.campaign_budget = budget_resource_name
    campaign.advertising_channel_type = getattr(
        ads_client.enums.AdvertisingChannelTypeEnum, plan["campaign_type"]
    )
    campaign.status = ads_client.enums.CampaignStatusEnum.PAUSED  # Start paused for safety

    # Set required field for EU political advertising compliance
    campaign.contains_eu_political_advertising = ads_client.enums.EuPoliticalAdvertisingStatusEnum.DOES_NOT_CONTAIN_EU_POLITICAL_ADVERTISING

    # Set bidding strategy
    bidding_strategy = plan["bidding_strategy"]
    if bidding_strategy == "MAXIMIZE_CONVERSIONS":
        # For MAXIMIZE_CONVERSIONS, just set target_cpa_micros to 0 (no target)
        campaign.maximize_conversions.target_cpa_micros = 0
    elif bidding_strategy == "MAXIMIZE_CONVERSION_VALUE":
        # For MAXIMIZE_CONVERSION_VALUE, set target_roas to 0 (no target)
        campaign.maximize_conversion_value.target_roas = 0
    elif bidding_strategy == "TARGET_CPA":
        campaign.target_cpa.target_cpa_micros = plan["target_cpa_micros"]
    elif bidding_strategy == "MANUAL_CPC":
        # For MANUAL_CPC, set enhanced_cpc_enabled to False
        campaign.manual_cpc.enhanced_cpc_enabled = False

    campaign_response = campaign_service.mutate_campaigns(
        customer_id=customer_id, operations=[campaign_operation]
    )

    return {
        "campaign_created": True,
        "campaign_resource_name": campaign_response.results[0].resource_name,
        "budget_resource_name": budget_resource_name,
        "status": "PAUSED",
        "note": "Campaign created in PAUSED status for safety. Enable when ready.",
    }


def _execute_create_ad_group(plan: dict[str, Any]) -> dict[str, Any]:
    """Executes the create_ad_group operation."""
    ads_client = get_ads_client()
    if plan.get("login_customer_id"):
        ads_client.login_customer_id = plan["login_customer_id"]

    customer_id = plan["customer_id"]
    campaign_id = plan["campaign_id"]

    ad_group_service = ads_client.get_service("AdGroupService")
    ad_group_operation = ads_client.get_type("AdGroupOperation")
    ad_group = ad_group_operation.create
    ad_group.name = plan["ad_group_name"]
    ad_group.campaign = ads_client.get_service("CampaignService").campaign_path(
        customer_id, campaign_id
    )
    ad_group.status = ads_client.enums.AdGroupStatusEnum.ENABLED

    # Set CPC bid if provided
    if plan.get("cpc_bid_micros"):
        ad_group.cpc_bid_micros = plan["cpc_bid_micros"]

    response = ad_group_service.mutate_ad_groups(
        customer_id=customer_id, operations=[ad_group_operation]
    )

    return {
        "ad_group_created": True,
        "ad_group_resource_name": response.results[0].resource_name,
        "status": "ENABLED",
    }


def _execute_create_responsive_search_ad(plan: dict[str, Any]) -> dict[str, Any]:
    """Executes the create_responsive_search_ad operation."""
    ads_client = get_ads_client()
    if plan.get("login_customer_id"):
        ads_client.login_customer_id = plan["login_customer_id"]

    customer_id = plan["customer_id"]
    ad_group_id = plan["ad_group_id"]

    ad_group_ad_service = ads_client.get_service("AdGroupAdService")
    ad_group_ad_operation = ads_client.get_type("AdGroupAdOperation")
    ad_group_ad = ad_group_ad_operation.create

    ad_group_ad.ad_group = ads_client.get_service("AdGroupService").ad_group_path(
        customer_id, ad_group_id
    )
    ad_group_ad.status = ads_client.enums.AdGroupAdStatusEnum.ENABLED

    # Set final URLs
    ad_group_ad.ad.final_urls.extend(plan["final_urls"])

    # Set responsive search ad
    rsa = ad_group_ad.ad.responsive_search_ad

    # Add headlines
    for headline_text in plan["headlines"]:
        headline = ads_client.get_type("AdTextAsset")
        headline.text = headline_text
        rsa.headlines.append(headline)

    # Add descriptions
    for description_text in plan["descriptions"]:
        description = ads_client.get_type("AdTextAsset")
        description.text = description_text
        rsa.descriptions.append(description)

    # Set paths if provided
    if plan.get("path1"):
        rsa.path1 = plan["path1"]
    if plan.get("path2"):
        rsa.path2 = plan["path2"]

    response = ad_group_ad_service.mutate_ad_group_ads(
        customer_id=customer_id, operations=[ad_group_ad_operation]
    )

    return {
        "ad_created": True,
        "ad_resource_name": response.results[0].resource_name,
        "status": "ENABLED",
        "headlines_count": len(plan["headlines"]),
        "descriptions_count": len(plan["descriptions"]),
    }


def _execute_update_campaign_settings(plan: dict[str, Any]) -> dict[str, Any]:
    """Executes the update_campaign_settings operation."""
    ads_client = get_ads_client()
    if plan.get("login_customer_id"):
        ads_client.login_customer_id = plan["login_customer_id"]

    customer_id = plan["customer_id"]
    campaign_id = plan["campaign_id"]
    settings = plan["settings"]

    campaign_service = ads_client.get_service("CampaignService")
    campaign_operation = ads_client.get_type("CampaignOperation")

    resource_name = ads_client.get_service("CampaignService").campaign_path(
        customer_id, campaign_id
    )
    campaign_operation.update.resource_name = resource_name

    # Build field mask paths
    paths = []

    if "name" in settings:
        campaign_operation.update.name = settings["name"]
        paths.append("name")

    if "start_date" in settings:
        campaign_operation.update.start_date = settings["start_date"]
        paths.append("start_date")

    if "end_date" in settings:
        campaign_operation.update.end_date = settings["end_date"]
        paths.append("end_date")

    if "ad_rotation_mode" in settings:
        campaign_operation.update.ad_serving_optimization_status = getattr(
            ads_client.enums.AdServingOptimizationStatusEnum, settings["ad_rotation_mode"]
        )
        paths.append("ad_serving_optimization_status")

    campaign_operation.update_mask = FieldMask(paths=paths)

    response = campaign_service.mutate_campaigns(
        customer_id=customer_id, operations=[campaign_operation]
    )

    return {
        "campaign_updated": True,
        "resource_name": response.results[0].resource_name,
        "settings_updated": list(settings.keys()),
    }


def _execute_add_callouts(plan: dict[str, Any]) -> dict[str, Any]:
    """Executes the add_callouts operation using Asset-based approach."""
    ads_client = get_ads_client()
    if plan.get("login_customer_id"):
        ads_client.login_customer_id = plan["login_customer_id"]

    customer_id = plan["customer_id"]
    campaign_id = plan["campaign_id"]
    callouts = plan["callouts"]

    # Step 1: Create callout assets
    asset_service = ads_client.get_service("AssetService")
    asset_operations = []

    for callout_text in callouts:
        operation = ads_client.get_type("AssetOperation")
        asset = operation.create
        asset.callout_asset.callout_text = callout_text
        asset_operations.append(operation)

    # Create the callout assets
    asset_response = asset_service.mutate_assets(
        customer_id=customer_id, operations=asset_operations
    )

    # Step 2: Link assets to campaign
    campaign_asset_service = ads_client.get_service("CampaignAssetService")
    campaign_service = ads_client.get_service("CampaignService")
    campaign_asset_operations = []

    for result in asset_response.results:
        operation = ads_client.get_type("CampaignAssetOperation")
        campaign_asset = operation.create
        campaign_asset.asset = result.resource_name
        campaign_asset.campaign = campaign_service.campaign_path(customer_id, campaign_id)
        campaign_asset.field_type = ads_client.enums.AssetFieldTypeEnum.CALLOUT
        campaign_asset_operations.append(operation)

    campaign_asset_response = campaign_asset_service.mutate_campaign_assets(
        customer_id=customer_id, operations=campaign_asset_operations
    )

    return {
        "callouts_added": len(callouts),
        "asset_resource_names": [r.resource_name for r in asset_response.results],
        "campaign_asset_resource_names": [r.resource_name for r in campaign_asset_response.results],
    }


def _execute_add_structured_snippets(plan: dict[str, Any]) -> dict[str, Any]:
    """Executes the add_structured_snippets operation using Asset-based approach."""
    ads_client = get_ads_client()
    if plan.get("login_customer_id"):
        ads_client.login_customer_id = plan["login_customer_id"]

    customer_id = plan["customer_id"]
    campaign_id = plan["campaign_id"]
    snippets = plan["snippets"]

    # Step 1: Create structured snippet assets
    asset_service = ads_client.get_service("AssetService")
    asset_operations = []

    for snippet in snippets:
        operation = ads_client.get_type("AssetOperation")
        asset = operation.create
        asset.structured_snippet_asset.header = snippet["header"]
        for value in snippet["values"]:
            asset.structured_snippet_asset.values.append(value)
        asset_operations.append(operation)

    # Create the structured snippet assets
    asset_response = asset_service.mutate_assets(
        customer_id=customer_id, operations=asset_operations
    )

    # Step 2: Link assets to campaign
    campaign_asset_service = ads_client.get_service("CampaignAssetService")
    campaign_service = ads_client.get_service("CampaignService")
    campaign_asset_operations = []

    for result in asset_response.results:
        operation = ads_client.get_type("CampaignAssetOperation")
        campaign_asset = operation.create
        campaign_asset.asset = result.resource_name
        campaign_asset.campaign = campaign_service.campaign_path(customer_id, campaign_id)
        campaign_asset.field_type = ads_client.enums.AssetFieldTypeEnum.STRUCTURED_SNIPPET
        campaign_asset_operations.append(operation)

    campaign_asset_response = campaign_asset_service.mutate_campaign_assets(
        customer_id=customer_id, operations=campaign_asset_operations
    )

    return {
        "structured_snippets_added": len(snippets),
        "asset_resource_names": [r.resource_name for r in asset_response.results],
        "campaign_asset_resource_names": [r.resource_name for r in campaign_asset_response.results],
    }


def _execute_add_sitelinks(plan: dict[str, Any]) -> dict[str, Any]:
    """Executes the add_sitelinks operation using Asset-based approach."""
    ads_client = get_ads_client()
    if plan.get("login_customer_id"):
        ads_client.login_customer_id = plan["login_customer_id"]

    customer_id = plan["customer_id"]
    campaign_id = plan["campaign_id"]
    sitelinks = plan["sitelinks"]

    # Step 1: Create sitelink assets
    asset_service = ads_client.get_service("AssetService")
    asset_operations = []

    for sitelink in sitelinks:
        operation = ads_client.get_type("AssetOperation")
        asset = operation.create
        asset.sitelink_asset.link_text = sitelink["text"]
        asset.sitelink_asset.description1 = sitelink.get("description1", "")
        asset.sitelink_asset.description2 = sitelink.get("description2", "")
        asset.final_urls.append(sitelink["final_url"])
        asset_operations.append(operation)

    # Create the sitelink assets
    asset_response = asset_service.mutate_assets(
        customer_id=customer_id, operations=asset_operations
    )

    # Step 2: Link assets to campaign
    campaign_asset_service = ads_client.get_service("CampaignAssetService")
    campaign_service = ads_client.get_service("CampaignService")
    campaign_asset_operations = []

    for result in asset_response.results:
        operation = ads_client.get_type("CampaignAssetOperation")
        campaign_asset = operation.create
        campaign_asset.asset = result.resource_name
        campaign_asset.campaign = campaign_service.campaign_path(customer_id, campaign_id)
        campaign_asset.field_type = ads_client.enums.AssetFieldTypeEnum.SITELINK
        campaign_asset_operations.append(operation)

    campaign_asset_response = campaign_asset_service.mutate_campaign_assets(
        customer_id=customer_id, operations=campaign_asset_operations
    )

    return {
        "sitelinks_added": len(sitelinks),
        "asset_resource_names": [r.resource_name for r in asset_response.results],
        "campaign_asset_resource_names": [r.resource_name for r in campaign_asset_response.results],
    }


def _execute_update_bid_adjustments(plan: dict[str, Any]) -> dict[str, Any]:
    """Executes the update_bid_adjustments operation."""
    ads_client = get_ads_client()
    if plan.get("login_customer_id"):
        ads_client.login_customer_id = plan["login_customer_id"]

    customer_id = plan["customer_id"]
    campaign_id = plan["campaign_id"]
    adjustments = plan["adjustments"]

    campaign_criterion_service = ads_client.get_service("CampaignCriterionService")
    operations = []

    # Map adjustment keys to device types
    device_map = {
        "device_mobile": "MOBILE",
        "device_desktop": "DESKTOP",
        "device_tablet": "TABLET",
    }

    for adj_key, adj_value in adjustments.items():
        device_type = device_map[adj_key]

        operation = ads_client.get_type("CampaignCriterionOperation")
        criterion = operation.create
        criterion.campaign = ads_client.get_service("CampaignService").campaign_path(
            customer_id, campaign_id
        )
        criterion.device.type_ = getattr(ads_client.enums.DeviceEnum, device_type)

        # Set bid modifier (0 means remove adjustment)
        if adj_value == 0:
            criterion.bid_modifier = 0
        else:
            criterion.bid_modifier = adj_value

        operations.append(operation)

    response = campaign_criterion_service.mutate_campaign_criteria(
        customer_id=customer_id, operations=operations
    )

    return {
        "bid_adjustments_updated": len(adjustments),
        "resource_names": [result.resource_name for result in response.results],
    }


def _execute_add_audience_to_campaign(plan: dict[str, Any]) -> dict[str, Any]:
    """Executes the add_audience_to_campaign operation."""
    ads_client = get_ads_client()
    if plan.get("login_customer_id"):
        ads_client.login_customer_id = plan["login_customer_id"]

    customer_id = plan["customer_id"]
    campaign_id = plan["campaign_id"]
    audience_id = plan["audience_id"]
    bid_modifier = plan["bid_modifier"]

    campaign_criterion_service = ads_client.get_service("CampaignCriterionService")
    campaign_criterion_operation = ads_client.get_type("CampaignCriterionOperation")

    criterion = campaign_criterion_operation.create
    criterion.campaign = ads_client.get_service("CampaignService").campaign_path(
        customer_id, campaign_id
    )
    criterion.user_list.user_list = ads_client.get_service("UserListService").user_list_path(
        customer_id, audience_id
    )
    criterion.bid_modifier = bid_modifier

    response = campaign_criterion_service.mutate_campaign_criteria(
        customer_id=customer_id, operations=[campaign_criterion_operation]
    )

    return {
        "audience_added": True,
        "resource_name": response.results[0].resource_name,
        "bid_modifier": bid_modifier,
    }


def _execute_update_location_targeting(plan: dict[str, Any]) -> dict[str, Any]:
    """Executes the update_location_targeting operation."""
    ads_client = get_ads_client()
    if plan.get("login_customer_id"):
        ads_client.login_customer_id = plan["login_customer_id"]

    customer_id = plan["customer_id"]
    campaign_ids = plan["campaign_ids"]
    location_ids = plan["location_ids"]
    excluded_location_ids = plan["excluded_location_ids"]

    campaign_criterion_service = ads_client.get_service("CampaignCriterionService")

    operations = []

    # Add positive location targets
    for campaign_id in campaign_ids:
        for location_id in location_ids:
            operation = ads_client.get_type("CampaignCriterionOperation")
            criterion = operation.create
            criterion.campaign = ads_client.get_service("CampaignService").campaign_path(
                customer_id, campaign_id
            )
            criterion.location.geo_target_constant = ads_client.get_service(
                "GeoTargetConstantService"
            ).geo_target_constant_path(location_id)
            criterion.negative = False
            operations.append(operation)

    # Add negative location exclusions
    for campaign_id in campaign_ids:
        for location_id in excluded_location_ids:
            operation = ads_client.get_type("CampaignCriterionOperation")
            criterion = operation.create
            criterion.campaign = ads_client.get_service("CampaignService").campaign_path(
                customer_id, campaign_id
            )
            criterion.location.geo_target_constant = ads_client.get_service(
                "GeoTargetConstantService"
            ).geo_target_constant_path(location_id)
            criterion.negative = True
            operations.append(operation)

    response = campaign_criterion_service.mutate_campaign_criteria(
        customer_id=customer_id, operations=operations
    )

    return {
        "locations_added": len(response.results),
        "positive_targets": len(campaign_ids) * len(location_ids),
        "negative_exclusions": len(campaign_ids) * len(excluded_location_ids),
    }


def _execute_update_device_bid_adjustments(plan: dict[str, Any]) -> dict[str, Any]:
    """Executes the update_device_bid_adjustments operation."""
    ads_client = get_ads_client()
    if plan.get("login_customer_id"):
        ads_client.login_customer_id = plan["login_customer_id"]

    customer_id = plan["customer_id"]
    campaign_ids = plan["campaign_ids"]
    adjustments = plan["adjustments"]

    campaign_criterion_service = ads_client.get_service("CampaignCriterionService")

    operations = []

    # Map device names to Google Ads device types
    device_map = {
        "mobile": "MOBILE",
        "desktop": "DESKTOP",
        "tablet": "TABLET",
    }

    # Map device names to criterion IDs
    device_criterion_ids = {
        "mobile": "30001",
        "desktop": "30000",
        "tablet": "30002",
    }

    for campaign_id in campaign_ids:
        for device_name, adjustment in adjustments.items():
            criterion_id = device_criterion_ids.get(device_name)
            if not criterion_id:
                continue

            operation = ads_client.get_type("CampaignCriterionOperation")
            criterion = operation.update

            # Build resource name for the device criterion
            criterion.resource_name = ads_client.get_service("CampaignCriterionService").campaign_criterion_path(
                customer_id, campaign_id, criterion_id
            )

            # Set bid modifier (0.0 means -100%, 1.0 means no change, 1.2 means +20%)
            criterion.bid_modifier = adjustment

            operation.update_mask.CopyFrom(FieldMask(paths=["bid_modifier"]))
            operations.append(operation)

    response = campaign_criterion_service.mutate_campaign_criteria(
        customer_id=customer_id, operations=operations
    )

    return {
        "adjustments_updated": len(response.results),
        "campaigns_updated": len(campaign_ids),
        "devices_updated": list(adjustments.keys()),
    }


def _execute_update_network_settings(plan: dict[str, Any]) -> dict[str, Any]:
    """Executes the update_network_settings operation."""
    ads_client = get_ads_client()
    if plan.get("login_customer_id"):
        ads_client.login_customer_id = plan["login_customer_id"]

    customer_id = plan["customer_id"]
    campaign_ids = plan["campaign_ids"]
    search_network = plan["search_network"]
    partner_search_network = plan["partner_search_network"]

    campaign_service = ads_client.get_service("CampaignService")

    operations = []

    for campaign_id in campaign_ids:
        operation = ads_client.get_type("CampaignOperation")
        campaign = operation.update
        campaign.resource_name = campaign_service.campaign_path(customer_id, campaign_id)

        # Update network settings
        campaign.network_settings.target_google_search = search_network
        campaign.network_settings.target_search_network = partner_search_network

        operation.update_mask.CopyFrom(
            FieldMask(paths=["network_settings.target_google_search", "network_settings.target_search_network"])
        )
        operations.append(operation)

    response = campaign_service.mutate_campaigns(
        customer_id=customer_id, operations=operations
    )

    return {
        "campaigns_updated": len(response.results),
        "search_network": search_network,
        "partner_search_network": partner_search_network,
    }


def _execute_add_negative_keywords(plan: dict[str, Any]) -> dict[str, Any]:
    """Executes the add_negative_keywords operation."""
    ads_client = get_ads_client()
    if plan.get("login_customer_id"):
        ads_client.login_customer_id = plan["login_customer_id"]

    customer_id = plan["customer_id"]
    keywords = plan["keywords"]

    # Determine which service to use based on target
    if plan.get("campaign_id"):
        return _add_campaign_negative_keywords(ads_client, customer_id, plan["campaign_id"], keywords)
    elif plan.get("ad_group_id"):
        return _add_ad_group_negative_keywords(ads_client, customer_id, plan["ad_group_id"], keywords)
    elif plan.get("shared_set_id"):
        return _add_shared_set_negative_keywords(ads_client, customer_id, plan["shared_set_id"], keywords)
    else:
        raise ToolError("No target specified for negative keywords")


def _add_campaign_negative_keywords(
    ads_client, customer_id: str, campaign_id: str, keywords: list[dict[str, str]]
) -> dict[str, Any]:
    """Adds negative keywords to a campaign."""
    campaign_criterion_service = ads_client.get_service("CampaignCriterionService")

    operations = []
    for kw in keywords:
        operation = ads_client.get_type("CampaignCriterionOperation")
        criterion = operation.create
        criterion.campaign = ads_client.get_service("CampaignService").campaign_path(
            customer_id, campaign_id
        )
        criterion.negative = True
        criterion.keyword.text = kw["text"]
        criterion.keyword.match_type = getattr(
            ads_client.enums.KeywordMatchTypeEnum, kw["match_type"]
        )
        operations.append(operation)

    response = campaign_criterion_service.mutate_campaign_criteria(
        customer_id=customer_id, operations=operations
    )

    return {
        "negative_keywords_added": len(response.results),
        "resource_names": [result.resource_name for result in response.results],
    }


def _add_ad_group_negative_keywords(
    ads_client, customer_id: str, ad_group_id: str, keywords: list[dict[str, str]]
) -> dict[str, Any]:
    """Adds negative keywords to an ad group."""
    ad_group_criterion_service = ads_client.get_service("AdGroupCriterionService")

    operations = []
    for kw in keywords:
        operation = ads_client.get_type("AdGroupCriterionOperation")
        criterion = operation.create
        criterion.ad_group = ads_client.get_service("AdGroupService").ad_group_path(
            customer_id, ad_group_id
        )
        criterion.negative = True
        criterion.keyword.text = kw["text"]
        criterion.keyword.match_type = getattr(
            ads_client.enums.KeywordMatchTypeEnum, kw["match_type"]
        )
        operations.append(operation)

    response = ad_group_criterion_service.mutate_ad_group_criteria(
        customer_id=customer_id, operations=operations
    )

    return {
        "negative_keywords_added": len(response.results),
        "resource_names": [result.resource_name for result in response.results],
    }


def _add_shared_set_negative_keywords(
    ads_client, customer_id: str, shared_set_id: str, keywords: list[dict[str, str]]
) -> dict[str, Any]:
    """Adds negative keywords to a shared set."""
    shared_criterion_service = ads_client.get_service("SharedCriterionService")

    operations = []
    for kw in keywords:
        operation = ads_client.get_type("SharedCriterionOperation")
        criterion = operation.create
        criterion.shared_set = ads_client.get_service("SharedSetService").shared_set_path(
            customer_id, shared_set_id
        )
        criterion.keyword.text = kw["text"]
        criterion.keyword.match_type = getattr(
            ads_client.enums.KeywordMatchTypeEnum, kw["match_type"]
        )
        operations.append(operation)

    response = shared_criterion_service.mutate_shared_criteria(
        customer_id=customer_id, operations=operations
    )

    return {
        "negative_keywords_added": len(response.results),
        "resource_names": [result.resource_name for result in response.results],
    }


def _list_pending_plans_impl() -> dict[str, Any]:
    """Lists all pending mutation plans that haven't been applied yet.

    Returns:
        Dictionary of pending plans with their details.
    """
    if not _PENDING_PLANS:
        return {"pending_plans": [], "count": 0}

    plans = []
    for plan_id, plan in _PENDING_PLANS.items():
        plans.append({
            "plan_id": plan_id,
            "operation": plan["operation_type"],
            "customer_id": plan["customer_id"],
            "created_at": plan["created_at"],
        })

    return {
        "pending_plans": plans,
        "count": len(plans),
    }


@mcp.tool()
def list_pending_plans() -> dict[str, Any]:
    """Lists all pending mutation plans that haven't been applied yet.

    Returns:
        Dictionary of pending plans with their details.
    """
    return _list_pending_plans_impl()


def _cancel_mutation_plan_impl(plan_id: str) -> dict[str, Any]:
    """Cancels a pending mutation plan.

    Args:
        plan_id: The plan ID to cancel.

    Returns:
        Confirmation of cancellation.
    """
    if plan_id not in _PENDING_PLANS:
        raise ToolError(f"Plan ID '{plan_id}' not found")

    plan = _PENDING_PLANS[plan_id]
    del _PENDING_PLANS[plan_id]

    return {
        "status": "cancelled",
        "plan_id": plan_id,
        "operation": plan["operation_type"],
    }


@mcp.tool()
def cancel_mutation_plan(plan_id: str) -> dict[str, Any]:
    """Cancels a pending mutation plan.

    Args:
        plan_id: The plan ID to cancel.

    Returns:
        Confirmation of cancellation.
    """
    return _cancel_mutation_plan_impl(plan_id)


def _configure_mutation_allowlist_impl(
    allowed_customer_ids: list[str],
) -> dict[str, Any]:
    """Configures which customer IDs are allowed for mutations.

    This creates/updates the mutation_allowlist.json file with the specified
    customer IDs. Only these accounts can be mutated via the mutation tools.

    Args:
        allowed_customer_ids: List of customer IDs (digits only) to allow.

    Returns:
        Confirmation of the configuration.

    Example:
        configure_mutation_allowlist(allowed_customer_ids=["7782061295"])
    """
    config_path = os.path.join(ROOT_DIR, "mutation_allowlist.json")

    config = {
        "allowed_customer_ids": allowed_customer_ids,
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }

    with open(config_path, "w", encoding="utf-8") as f:
        json.dump(config, f, indent=2)

    # Reload the allowlist
    load_allowed_customers()

    return {
        "status": "configured",
        "allowed_customer_ids": allowed_customer_ids,
        "config_file": config_path,
    }


@mcp.tool()
def configure_mutation_allowlist(
    allowed_customer_ids: list[str],
) -> dict[str, Any]:
    """Configures which customer IDs are allowed for mutations.

    This creates/updates the mutation_allowlist.json file with the specified
    customer IDs. Only these accounts can be mutated via the mutation tools.

    Args:
        allowed_customer_ids: List of customer IDs (digits only) to allow.

    Returns:
        Confirmation of the configuration.

    Example:
        configure_mutation_allowlist(allowed_customer_ids=["7782061295"])
    """
    return _configure_mutation_allowlist_impl(allowed_customer_ids)


# ============================================================================
# LOCATION TARGETING
# ============================================================================

def _plan_update_location_targeting_impl(
    customer_id: str,
    campaign_ids: list[str],
    location_ids: list[str],
    excluded_location_ids: list[str] | None = None,
    login_customer_id: str | None = None,
) -> dict[str, Any]:
    """Creates a plan to update location targeting for campaigns.

    Args:
        customer_id: The customer ID (digits only).
        campaign_ids: List of campaign IDs to update (digits only).
        location_ids: List of location IDs to target (e.g., ["2840"] for USA).
        excluded_location_ids: Optional list of location IDs to exclude (e.g., ["21133", "21134"] for AK, HI).
        login_customer_id: Optional MCC login customer ID.

    Returns:
        A mutation plan with plan_id and preview of changes.
    """
    check_customer_allowed(customer_id)

    if not campaign_ids:
        raise ToolError("Must specify at least one campaign_id")

    if not location_ids:
        raise ToolError("Must specify at least one location_id")

    plan_data = {
        "operation_type": "update_location_targeting",
        "customer_id": customer_id,
        "campaign_ids": campaign_ids,
        "location_ids": location_ids,
        "excluded_location_ids": excluded_location_ids or [],
        "login_customer_id": login_customer_id,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }

    plan_id = generate_plan_id(plan_data)
    _PENDING_PLANS[plan_id] = plan_data

    total_targets = len(campaign_ids) * len(location_ids)
    total_exclusions = len(campaign_ids) * len(excluded_location_ids or [])

    return {
        "plan_id": plan_id,
        "status": "pending_approval",
        "operation": "update_location_targeting",
        "customer_id": customer_id,
        "changes": {
            "campaign_ids": campaign_ids,
            "location_ids": location_ids,
            "excluded_location_ids": excluded_location_ids or [],
            "total_targets_to_add": total_targets,
            "total_exclusions_to_add": total_exclusions,
            "description": f"Will add {len(location_ids)} location target(s) and {len(excluded_location_ids or [])} exclusion(s) to {len(campaign_ids)} campaign(s)",
        },
        "next_step": f"Review the changes above. If approved, call apply_mutation_plan(plan_id='{plan_id}', confirm=True)",
    }


@mcp.tool()
def plan_update_location_targeting(
    customer_id: str,
    campaign_ids: list[str],
    location_ids: list[str],
    excluded_location_ids: list[str] | None = None,
    login_customer_id: str | None = None,
) -> dict[str, Any]:
    """Creates a plan to update location targeting for campaigns.

    This is step 1 of the plan-and-apply workflow. Review the plan, then use
    apply_mutation_plan() with the returned plan_id to execute it.

    Args:
        customer_id: The customer ID (digits only).
        campaign_ids: List of campaign IDs to update (digits only).
        location_ids: List of location IDs to target (e.g., ["2840"] for USA).
            See: https://developers.google.com/google-ads/api/reference/data/geotargets
        excluded_location_ids: Optional list of location IDs to exclude (e.g., ["21133", "21134"] for AK, HI).
        login_customer_id: Optional MCC login customer ID.

    Returns:
        A mutation plan with plan_id and preview of changes.

    Example:
        plan_update_location_targeting(
            customer_id="1234567890",
            campaign_ids=["111111111", "222222222"],
            location_ids=["2840"],  # USA
            excluded_location_ids=["21133", "21134"]  # Exclude AK, HI
        )
    """
    return _plan_update_location_targeting_impl(
        customer_id, campaign_ids, location_ids, excluded_location_ids, login_customer_id
    )


# ============================================================================
# DEVICE BID ADJUSTMENTS
# ============================================================================

def _plan_update_device_bid_adjustments_impl(
    customer_id: str,
    campaign_ids: list[str],
    mobile_adjustment: float | None = None,
    desktop_adjustment: float | None = None,
    tablet_adjustment: float | None = None,
    login_customer_id: str | None = None,
) -> dict[str, Any]:
    """Creates a plan to update device bid adjustments for campaigns.

    Args:
        customer_id: The customer ID (digits only).
        campaign_ids: List of campaign IDs to update (digits only).
        mobile_adjustment: Mobile bid adjustment (e.g., 1.2 = +20%, 0.8 = -20%, 0.0 = -100%).
        desktop_adjustment: Desktop bid adjustment (e.g., 1.2 = +20%, 0.8 = -20%).
        tablet_adjustment: Tablet bid adjustment (e.g., 1.2 = +20%, 0.8 = -20%, 0.0 = -100%).
        login_customer_id: Optional MCC login customer ID.

    Returns:
        A mutation plan with plan_id and preview of changes.
    """
    check_customer_allowed(customer_id)

    if not campaign_ids:
        raise ToolError("Must specify at least one campaign_id")

    adjustments = {}
    if mobile_adjustment is not None:
        adjustments["mobile"] = mobile_adjustment
    if desktop_adjustment is not None:
        adjustments["desktop"] = desktop_adjustment
    if tablet_adjustment is not None:
        adjustments["tablet"] = tablet_adjustment

    if not adjustments:
        raise ToolError("Must specify at least one device adjustment")

    plan_data = {
        "operation_type": "update_device_bid_adjustments",
        "customer_id": customer_id,
        "campaign_ids": campaign_ids,
        "adjustments": adjustments,
        "login_customer_id": login_customer_id,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }

    plan_id = generate_plan_id(plan_data)
    _PENDING_PLANS[plan_id] = plan_data

    # Format adjustments for display
    adj_display = []
    for device, adj in adjustments.items():
        pct = (adj - 1.0) * 100
        if adj == 0.0:
            adj_display.append(f"{device.capitalize()}: -100% (disabled)")
        else:
            adj_display.append(f"{device.capitalize()}: {pct:+.0f}%")

    return {
        "plan_id": plan_id,
        "status": "pending_approval",
        "operation": "update_device_bid_adjustments",
        "customer_id": customer_id,
        "changes": {
            "campaign_ids": campaign_ids,
            "adjustments": adjustments,
            "adjustments_display": adj_display,
            "description": f"Will update device bid adjustments for {len(campaign_ids)} campaign(s): {', '.join(adj_display)}",
        },
        "next_step": f"Review the changes above. If approved, call apply_mutation_plan(plan_id='{plan_id}', confirm=True)",
    }


@mcp.tool()
def plan_update_device_bid_adjustments(
    customer_id: str,
    campaign_ids: list[str],
    mobile_adjustment: float | None = None,
    desktop_adjustment: float | None = None,
    tablet_adjustment: float | None = None,
    login_customer_id: str | None = None,
) -> dict[str, Any]:
    """Creates a plan to update device bid adjustments for campaigns.

    This is step 1 of the plan-and-apply workflow. Review the plan, then use
    apply_mutation_plan() with the returned plan_id to execute it.

    Args:
        customer_id: The customer ID (digits only).
        campaign_ids: List of campaign IDs to update (digits only).
        mobile_adjustment: Mobile bid adjustment (e.g., 1.2 = +20%, 0.8 = -20%, 0.0 = -100% to disable).
        desktop_adjustment: Desktop bid adjustment (e.g., 1.2 = +20%, 0.8 = -20%).
        tablet_adjustment: Tablet bid adjustment (e.g., 1.2 = +20%, 0.8 = -20%, 0.0 = -100% to disable).
        login_customer_id: Optional MCC login customer ID.

    Returns:
        A mutation plan with plan_id and preview of changes.

    Example:
        plan_update_device_bid_adjustments(
            customer_id="1234567890",
            campaign_ids=["111111111", "222222222"],
            mobile_adjustment=1.0,  # 0% (baseline)
            desktop_adjustment=1.2,  # +20%
            tablet_adjustment=0.0  # -100% (disable)
        )
    """
    return _plan_update_device_bid_adjustments_impl(
        customer_id, campaign_ids, mobile_adjustment, desktop_adjustment, tablet_adjustment, login_customer_id
    )


# ============================================================================
# SEARCH PARTNER NETWORK SETTINGS
# ============================================================================

def _plan_update_network_settings_impl(
    customer_id: str,
    campaign_ids: list[str],
    search_network: bool = True,
    partner_search_network: bool = True,
    login_customer_id: str | None = None,
) -> dict[str, Any]:
    """Creates a plan to update network settings for campaigns.

    Args:
        customer_id: The customer ID (digits only).
        campaign_ids: List of campaign IDs to update (digits only).
        search_network: Enable Google Search Network (default: True).
        partner_search_network: Enable Search Partner Network (default: True).
        login_customer_id: Optional MCC login customer ID.

    Returns:
        A mutation plan with plan_id and preview of changes.
    """
    check_customer_allowed(customer_id)

    if not campaign_ids:
        raise ToolError("Must specify at least one campaign_id")

    plan_data = {
        "operation_type": "update_network_settings",
        "customer_id": customer_id,
        "campaign_ids": campaign_ids,
        "search_network": search_network,
        "partner_search_network": partner_search_network,
        "login_customer_id": login_customer_id,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }

    plan_id = generate_plan_id(plan_data)
    _PENDING_PLANS[plan_id] = plan_data

    return {
        "plan_id": plan_id,
        "status": "pending_approval",
        "operation": "update_network_settings",
        "customer_id": customer_id,
        "changes": {
            "campaign_ids": campaign_ids,
            "search_network": "Enabled" if search_network else "Disabled",
            "partner_search_network": "Enabled" if partner_search_network else "Disabled",
            "description": f"Will update network settings for {len(campaign_ids)} campaign(s): Google Search = {search_network}, Search Partners = {partner_search_network}",
        },
        "next_step": f"Review the changes above. If approved, call apply_mutation_plan(plan_id='{plan_id}', confirm=True)",
    }


@mcp.tool()
def plan_update_network_settings(
    customer_id: str,
    campaign_ids: list[str],
    search_network: bool = True,
    partner_search_network: bool = True,
    login_customer_id: str | None = None,
) -> dict[str, Any]:
    """Creates a plan to update network settings for campaigns.

    This is step 1 of the plan-and-apply workflow. Review the plan, then use
    apply_mutation_plan() with the returned plan_id to execute it.

    Args:
        customer_id: The customer ID (digits only).
        campaign_ids: List of campaign IDs to update (digits only).
        search_network: Enable Google Search Network (default: True).
        partner_search_network: Enable Search Partner Network (default: True).
        login_customer_id: Optional MCC login customer ID.

    Returns:
        A mutation plan with plan_id and preview of changes.

    Example:
        plan_update_network_settings(
            customer_id="1234567890",
            campaign_ids=["111111111", "222222222"],
            search_network=True,
            partner_search_network=False  # Disable search partners
        )
    """
    return _plan_update_network_settings_impl(
        customer_id, campaign_ids, search_network, partner_search_network, login_customer_id
    )


