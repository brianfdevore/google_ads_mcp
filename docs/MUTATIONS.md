# Google Ads Mutations - Plan and Apply Workflow

This document describes the safe mutation system for making changes to Google Ads accounts.

## Overview

The mutation system uses a **plan-and-apply workflow** to ensure all changes are reviewed before execution:

1. **Plan** - Create a mutation plan that previews the changes
2. **Review** - Examine the plan details
3. **Apply** - Execute the approved plan with explicit confirmation

## Safety Features

### 1. Account Allowlist
Only customer IDs in the allowlist can be mutated. This prevents accidental changes to the wrong accounts.

**Configuration:**
```bash
# Create mutation_allowlist.json in the repository root
{
  "allowed_customer_ids": ["7782061295"],
  "updated_at": "2026-01-06T12:00:00"
}
```

Or use the tool:
```python
configure_mutation_allowlist(allowed_customer_ids=["7782061295"])
```

### 2. Two-Step Workflow
All mutations require two separate tool calls:
- Step 1: Create a plan (returns plan_id)
- Step 2: Apply the plan with `confirm=True`

### 3. Plan Preview
Every plan shows exactly what will change before execution.

## Available Operations

The mutation system provides 17 operations organized by priority:

### High Priority Operations (Daily Account Management)

#### 1. Pause/Enable Keywords

Update keyword status to pause or enable keywords:

```python
# Step 1: Create plan
plan = plan_update_keyword_status(
    customer_id="7782061295",
    ad_group_id="189860276839",
    criterion_ids=["87766325", "88502952"],
    status="PAUSED"  # or "ENABLED"
)

# Step 2: Apply
result = apply_mutation_plan(plan_id=plan["plan_id"], confirm=True)
```

#### 2. Update Keyword Bids

Adjust CPC bids for specific keywords:

```python
plan = plan_update_keyword_bids(
    customer_id="7782061295",
    ad_group_id="189860276839",
    keyword_bids=[
        {"criterion_id": "87766325", "cpc_bid_micros": 1500000},  # $1.50
        {"criterion_id": "88502952", "cpc_bid_micros": 2000000}   # $2.00
    ]
)

result = apply_mutation_plan(plan_id=plan["plan_id"], confirm=True)
```

**Note:** Bids are in micros (1,000,000 micros = $1.00)

#### 3. Pause/Enable Campaigns

Update campaign status:

```python
plan = plan_update_campaign_status(
    customer_id="7782061295",
    campaign_ids=["23395006972", "23395006973"],
    status="PAUSED"  # or "ENABLED"
)

result = apply_mutation_plan(plan_id=plan["plan_id"], confirm=True)
```

#### 4. Pause/Enable Ad Groups

Update ad group status:

```python
plan = plan_update_ad_group_status(
    customer_id="7782061295",
    ad_group_ids=["189860276839", "189860276840"],
    status="PAUSED"  # or "ENABLED"
)

result = apply_mutation_plan(plan_id=plan["plan_id"], confirm=True)
```

#### 5. Update Campaign Budgets

Adjust daily budgets for campaigns:

```python
plan = plan_update_campaign_budget(
    customer_id="7782061295",
    campaign_budgets=[
        {"campaign_budget_id": "12345", "amount_micros": 50000000},  # $50/day
        {"campaign_budget_id": "67890", "amount_micros": 100000000}  # $100/day
    ]
)

result = apply_mutation_plan(plan_id=plan["plan_id"], confirm=True)
```

### Medium Priority Operations (Optimization & Expansion)

#### 6. Add Keywords

Add positive keywords to an ad group:

```python
# Step 1: Create plan
plan = plan_add_keywords(
    customer_id="7782061295",
    ad_group_id="189860276839",
    keywords=[
        {"text": "heavy equipment financing", "match_type": "PHRASE"},
        {"text": "tractor loans", "match_type": "EXACT"}
    ]
)

# Step 2: Review plan output, then apply
result = apply_mutation_plan(
    plan_id=plan["plan_id"],
    confirm=True
)
```

**Match Types:** `EXACT`, `PHRASE`, `BROAD`

#### 7. Update Keyword Match Types

Change the match type of existing keywords (removes old, adds new):

```python
plan = plan_update_keyword_match_type(
    customer_id="7782061295",
    ad_group_id="189860276839",
    keyword_updates=[
        {
            "criterion_id": "87766325",
            "text": "heavy equipment financing",
            "new_match_type": "EXACT"  # Change from PHRASE to EXACT
        }
    ]
)

result = apply_mutation_plan(plan_id=plan["plan_id"], confirm=True)
```

**Note:** This operation removes the old keyword and creates a new one with the updated match type.

#### 8. Create Responsive Search Ads

Create new responsive search ads with multiple headlines and descriptions:

```python
plan = plan_create_responsive_search_ad(
    customer_id="7782061295",
    ad_group_id="189860276839",
    headlines=[
        "Heavy Equipment Loans",
        "Fast Approval Process",
        "Low Interest Rates",
        "Flexible Terms Available"
    ],
    descriptions=[
        "Get financing for your heavy equipment today",
        "Apply online in minutes. Quick decisions."
    ],
    final_urls=["https://example.com/equipment-loans"],
    path1="Equipment",  # Optional
    path2="Financing"   # Optional
)

result = apply_mutation_plan(plan_id=plan["plan_id"], confirm=True)
```

**Requirements:**
- Headlines: 3-15 required, max 30 characters each
- Descriptions: 2-4 required, max 90 characters each
- Final URLs: At least 1 required
- Paths: Optional, max 15 characters each

#### 9. Add Callout Extensions

Add callout extensions to campaigns to highlight key selling points:

```python
plan = plan_add_callouts(
    customer_id="7782061295",
    campaign_id="23395006972",
    callouts=[
        "Made in the USA",
        "Lifetime Warranty",
        "Free Shipping",
        "24/7 Support",
        "In Stock Now"
    ]
)

result = apply_mutation_plan(plan_id=plan["plan_id"], confirm=True)
```

**Requirements:**
- Max 25 characters per callout
- Recommended: 10-20 callouts per campaign
- Non-clickable text snippets

#### 10. Add Structured Snippet Extensions

Add structured snippet extensions to showcase specific aspects of products/services:

```python
plan = plan_add_structured_snippets(
    customer_id="7782061295",
    campaign_id="23395006972",
    snippets=[
        {
            "header": "Brands",
            "values": ["Bobcat", "Kubota", "Case", "Caterpillar"]
        },
        {
            "header": "Features",
            "values": ["Lifetime Warranty", "Made in USA", "Easy Install"]
        }
    ]
)

result = apply_mutation_plan(plan_id=plan["plan_id"], confirm=True)
```

**Requirements:**
- 3-10 values per snippet
- Max 25 characters per value
- Valid headers: AMENITIES, BRANDS, COURSES, DEGREE_PROGRAMS, DESTINATIONS, FEATURED_HOTELS, INSURANCE_COVERAGE, MODELS, NEIGHBORHOODS, SERVICE_CATALOG, SHOWS, STYLES, TYPES

#### 11. Add Sitelink Extensions

Add sitelink extensions to campaigns:

```python
plan = plan_add_sitelinks(
    customer_id="7782061295",
    campaign_id="23395006972",
    sitelinks=[
        {
            "text": "Apply Now",
            "final_url": "https://example.com/apply",
            "description1": "Quick application process",
            "description2": "Get approved in minutes"
        },
        {
            "text": "Learn More",
            "final_url": "https://example.com/about"
        }
    ]
)

result = apply_mutation_plan(plan_id=plan["plan_id"], confirm=True)
```

**Requirements:**
- Text: Max 25 characters
- Description1/2: Optional, max 35 characters each

#### 12. Update Ad Group Bids

Update default CPC bids for ad groups:

```python
plan = plan_update_ad_group_bid(
    customer_id="7782061295",
    ad_group_bids=[
        {"ad_group_id": "189860276839", "cpc_bid_micros": 1500000},  # $1.50
        {"ad_group_id": "189860276840", "cpc_bid_micros": 2000000}   # $2.00
    ]
)

result = apply_mutation_plan(plan_id=plan["plan_id"], confirm=True)
```

#### 13. Add Audiences to Campaigns

Target specific audiences (user lists) in campaigns:

```python
plan = plan_add_audience_to_campaign(
    customer_id="7782061295",
    campaign_id="23395006972",
    audience_id="5555555555",
    bid_modifier=1.3  # +30% bid adjustment for this audience
)

result = apply_mutation_plan(plan_id=plan["plan_id"], confirm=True)
```

**Bid Modifier:** 0.1 to 10.0 (1.0 = no adjustment, 1.2 = +20%, 0.8 = -20%)

### Lower Priority Operations (Account Setup & Advanced)

#### 14. Create Campaigns

Create new campaigns with budgets and bidding strategies:

```python
plan = plan_create_campaign(
    customer_id="7782061295",
    campaign_name="New Search Campaign",
    budget_amount_micros=50000000,  # $50/day
    campaign_type="SEARCH",  # SEARCH, DISPLAY, VIDEO, etc.
    bidding_strategy="TARGET_CPA",  # MAXIMIZE_CONVERSIONS, TARGET_CPA, MANUAL_CPC, etc.
    target_cpa_micros=25000000  # $25 target CPA (required for TARGET_CPA)
)

result = apply_mutation_plan(plan_id=plan["plan_id"], confirm=True)
```

**Note:** Campaigns are created in PAUSED status for safety. Enable when ready.

#### 15. Create Ad Groups

Create new ad groups within campaigns:

```python
plan = plan_create_ad_group(
    customer_id="7782061295",
    campaign_id="23395006972",
    ad_group_name="Heavy Equipment Keywords",
    cpc_bid_micros=1500000  # $1.50 (optional if campaign uses automated bidding)
)

result = apply_mutation_plan(plan_id=plan["plan_id"], confirm=True)
```

#### 16. Update Bid Adjustments

Set device bid adjustments for campaigns:

```python
plan = plan_update_bid_adjustments(
    customer_id="7782061295",
    campaign_id="23395006972",
    adjustments={
        "device_mobile": 1.2,   # +20% for mobile
        "device_desktop": 0.9,  # -10% for desktop
        "device_tablet": 1.0    # No adjustment for tablet
    }
)

result = apply_mutation_plan(plan_id=plan["plan_id"], confirm=True)
```

**Adjustment Range:** 0.1 to 10.0, or 0 to remove adjustment

#### 17. Update Campaign Settings

Modify campaign settings like name, dates, and ad rotation:

```python
plan = plan_update_campaign_settings(
    customer_id="7782061295",
    campaign_id="23395006972",
    settings={
        "name": "Updated Campaign Name",
        "start_date": "2026-02-01",  # YYYY-MM-DD
        "end_date": "2026-12-31",
        "ad_rotation_mode": "OPTIMIZE"  # OPTIMIZE or ROTATE_FOREVER
    }
)

result = apply_mutation_plan(plan_id=plan["plan_id"], confirm=True)
```

### Negative Keyword Operations

#### Add Negative Keywords

Add negative keywords at campaign, ad group, or shared set level:

```python
# Campaign-level negatives
plan = plan_add_negative_keywords(
    customer_id="7782061295",
    campaign_id="23395006972",
    keywords=[
        {"text": "free", "match_type": "BROAD"},
        {"text": "cheap", "match_type": "BROAD"}
    ]
)

# Shared set negatives
plan = plan_add_negative_keywords(
    customer_id="7782061295",
    shared_set_id="123456789",
    keywords=[
        {"text": "competitor name", "match_type": "PHRASE"}
    ]
)

# Apply the plan
result = apply_mutation_plan(plan_id=plan["plan_id"], confirm=True)
```

**Note:** Specify exactly ONE of: `campaign_id`, `ad_group_id`, or `shared_set_id`

#### Remove Negative Keywords

Remove negative keywords from campaigns, ad groups, or shared sets:

```python
# Remove from campaign
plan = plan_remove_negative_keywords(
    customer_id="7782061295",
    campaign_id="23395006972",
    criterion_ids=["111111111", "222222222"]
)

# Remove from shared set
plan = plan_remove_negative_keywords(
    customer_id="7782061295",
    shared_set_id="123456789",
    criterion_ids=["333333333"]
)

result = apply_mutation_plan(plan_id=plan["plan_id"], confirm=True)
```

### Keyword Management Operations

#### Remove Keywords

Remove keywords from an ad group by criterion ID:

```python
# Step 1: Create plan
plan = plan_remove_keywords(
    customer_id="7782061295",
    ad_group_id="189860276839",
    criterion_ids=["2458685148467", "2458685148468"]
)

# Step 2: Review plan output, then apply
result = apply_mutation_plan(
    plan_id=plan["plan_id"],
    confirm=True
)
```

**Note:** You need the criterion IDs (not just keyword text). Get these from a GAQL query:
```sql
SELECT
  ad_group_criterion.criterion_id,
  ad_group_criterion.keyword.text,
  ad_group_criterion.keyword.match_type
FROM ad_group_criterion
WHERE ad_group.id = 189860276839
```

## Plan Management

### List Pending Plans
```python
plans = list_pending_plans()
# Returns all plans waiting for approval
```

### Cancel a Plan
```python
cancel_mutation_plan(plan_id="abc123def456")
# Cancels a plan without executing it
```

## Example Workflow

```python
# 1. Configure allowlist (one-time setup)
configure_mutation_allowlist(allowed_customer_ids=["7782061295"])

# 2. Create a plan to add keywords
plan = plan_add_keywords(
    customer_id="7782061295",
    ad_group_id="189860276839",
    keywords=[
        {"text": "excavator financing", "match_type": "PHRASE"},
        {"text": "skid steer loans", "match_type": "EXACT"}
    ]
)

# 3. Review the plan output
print(plan)
# {
#   "plan_id": "a1b2c3d4e5f6g7h8",
#   "status": "pending_approval",
#   "operation": "add_keywords",
#   "changes": {
#     "keywords_to_add": [...],
#     "count": 2
#   },
#   "next_step": "Review the changes above. If approved, call apply_mutation_plan(...)"
# }

# 4. Apply the plan
result = apply_mutation_plan(
    plan_id="a1b2c3d4e5f6g7h8",
    confirm=True
)

# 5. Check results
print(result)
# {
#   "status": "success",
#   "operation": "add_keywords",
#   "result": {
#     "keywords_added": 2,
#     "resource_names": [...]
#   }
# }
```

## Error Handling

### Account Not in Allowlist
```
ToolError: Customer ID 1234567890 is not in the mutation allowlist.
Allowed IDs: 7782061295
```

**Solution:** Add the customer ID to the allowlist or verify you're using the correct ID.

### Invalid Match Type
```
ToolError: Invalid match_type 'MODIFIED' for keyword 'test'. 
Must be one of: EXACT, PHRASE, BROAD
```

**Solution:** Use only valid match types: EXACT, PHRASE, or BROAD.

### Plan Not Found
```
ToolError: Plan ID 'xyz' not found. Available plans: abc123, def456
```

**Solution:** Use a valid plan_id from a recent plan_* call, or check `list_pending_plans()`.

### Missing Confirmation
```
ToolError: Must set confirm=True to execute the mutation plan.
```

**Solution:** Add `confirm=True` to the `apply_mutation_plan()` call.

## Best Practices

1. **Always review plans** before applying them
2. **Use specific match types** - EXACT for high intent, PHRASE for moderate, BROAD carefully
3. **Test with small batches** first (1-2 keywords) before bulk operations
4. **Keep allowlist minimal** - only include accounts you actively manage
5. **Cancel unused plans** to keep the pending list clean

## Developer Guide

### Implementing New Mutation Operations

When adding new mutation operations to the MCP server, follow this pattern:

#### 1. Create Implementation Function

Create a private implementation function (with `_impl` suffix) in `ads_mcp/tools/mutations.py`:

```python
def _plan_your_operation_impl(
    customer_id: str,
    # ... other parameters
    login_customer_id: str | None = None,
) -> dict[str, Any]:
    """Implementation of your operation."""
    # 1. Check customer is allowed
    check_customer_allowed(customer_id)

    # 2. Validate inputs
    # ... your validation logic

    # 3. Create plan data
    plan_data = {
        "operation_type": "your_operation",
        "customer_id": customer_id,
        # ... other fields
        "login_customer_id": login_customer_id,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }

    # 4. Generate plan ID and store
    plan_id = generate_plan_id(plan_data)
    _PENDING_PLANS[plan_id] = plan_data

    # 5. Return plan preview
    return {
        "plan_id": plan_id,
        "status": "pending_approval",
        "operation": "your_operation",
        "changes": {
            # ... preview of changes
        },
        "next_step": f"Review the changes above. If approved, call apply_mutation_plan(plan_id='{plan_id}')",
    }
```

#### 2. Create MCP Tool Wrapper

Add the `@mcp.tool()` decorated function that calls the implementation:

```python
@mcp.tool()
def plan_your_operation(
    customer_id: str,
    # ... same parameters as implementation
    login_customer_id: str | None = None,
) -> dict[str, Any]:
    """Public MCP tool - include full docstring for AI context."""
    return _plan_your_operation_impl(customer_id, ..., login_customer_id)
```

#### 3. Create Execution Function

Add the execution logic:

```python
def _execute_your_operation(plan: dict[str, Any]) -> dict[str, Any]:
    """Executes your operation."""
    ads_client = get_ads_client()
    if plan.get("login_customer_id"):
        ads_client.login_customer_id = plan["login_customer_id"]

    # Extract plan data
    customer_id = plan["customer_id"]
    # ... other fields

    # Create Google Ads API operations
    service = ads_client.get_service("YourService")
    operations = []
    # ... build operations

    # Execute
    response = service.mutate_your_entities(
        customer_id=customer_id,
        operations=operations
    )

    # Return results
    return {
        "entities_modified": len(response.results),
        "resource_names": [result.resource_name for result in response.results],
    }
```

#### 4. Register in Apply Function

Add your operation to `_apply_mutation_plan_impl`:

```python
def _apply_mutation_plan_impl(plan_id: str, confirm: bool = False) -> dict[str, Any]:
    # ... existing code

    try:
        if operation_type == "add_keywords":
            result = _execute_add_keywords(plan)
        elif operation_type == "your_operation":  # Add this
            result = _execute_your_operation(plan)
        # ... other operations
```

#### 5. Testing and Deployment

**Important Notes:**

1. **Direct Python Calls:** The `@mcp.tool()` decorator wraps functions in a `FunctionTool` object. To call mutation functions directly from Python scripts, use the `_impl` version:
   ```python
   # ❌ Won't work in scripts
   plan = plan_add_keywords(...)

   # ✅ Use implementation function
   from ads_mcp.tools.mutations import _plan_add_keywords_impl
   plan = _plan_add_keywords_impl(...)
   ```

2. **MCP Server Restart:** After adding new tools, you must restart the MCP server to pick up changes:
   - **VS Code/Augment:** Fully quit and restart the application
   - **Disabling/re-enabling** the MCP server in settings is NOT sufficient
   - The MCP server process must be killed and restarted

3. **Testing Workflow:**
   ```python
   # Test with a small operation first
   plan = plan_your_operation(customer_id="...", ...)
   print(plan)  # Review the plan

   # Apply if it looks correct
   result = apply_mutation_plan(plan_id=plan["plan_id"], confirm=True)
   print(result)  # Verify success
   ```

4. **Allowlist Configuration:** Always test with a development/test account first:
   ```python
   configure_mutation_allowlist(allowed_customer_ids=["test_account_id"])
   ```

## Quick Reference

### All 17 Available Operations

| Priority | Operation | Tool Name |
|----------|-----------|-----------|
| **High** | Pause/Enable Keywords | `plan_update_keyword_status` |
| **High** | Update Keyword Bids | `plan_update_keyword_bids` |
| **High** | Pause/Enable Campaigns | `plan_update_campaign_status` |
| **High** | Pause/Enable Ad Groups | `plan_update_ad_group_status` |
| **High** | Update Campaign Budgets | `plan_update_campaign_budget` |
| **Medium** | Add Keywords | `plan_add_keywords` |
| **Medium** | Update Keyword Match Types | `plan_update_keyword_match_type` |
| **Medium** | Create Responsive Search Ads | `plan_create_responsive_search_ad` |
| **Medium** | Add Callout Extensions | `plan_add_callouts` |
| **Medium** | Add Structured Snippet Extensions | `plan_add_structured_snippets` |
| **Medium** | Add Sitelink Extensions | `plan_add_sitelinks` |
| **Medium** | Update Ad Group Bids | `plan_update_ad_group_bid` |
| **Medium** | Add Audiences to Campaign | `plan_add_audience_to_campaign` |
| **Lower** | Create Campaigns | `plan_create_campaign` |
| **Lower** | Create Ad Groups | `plan_create_ad_group` |
| **Lower** | Update Bid Adjustments | `plan_update_bid_adjustments` |
| **Lower** | Update Campaign Settings | `plan_update_campaign_settings` |
| **Any** | Add Negative Keywords | `plan_add_negative_keywords` |
| **Any** | Remove Negative Keywords | `plan_remove_negative_keywords` |
| **Any** | Remove Keywords | `plan_remove_keywords` |

### Common Workflows

#### Daily Optimization
1. Review performance metrics via GAQL queries
2. Pause underperforming keywords with `plan_update_keyword_status`
3. Adjust bids with `plan_update_keyword_bids`
4. Update budgets with `plan_update_campaign_budget`

#### Campaign Expansion
1. Create new campaign with `plan_create_campaign`
2. Create ad groups with `plan_create_ad_group`
3. Add keywords with `plan_add_keywords`
4. Create ads with `plan_create_responsive_search_ad`
5. Add callouts with `plan_add_callouts`
6. Add structured snippets with `plan_add_structured_snippets`
7. Add sitelinks with `plan_add_sitelinks`

#### Testing & Refinement
1. Add new keyword variations with `plan_add_keywords`
2. Test different match types with `plan_update_keyword_match_type`
3. Add negative keywords with `plan_add_negative_keywords`
4. Adjust device bids with `plan_update_bid_adjustments`

