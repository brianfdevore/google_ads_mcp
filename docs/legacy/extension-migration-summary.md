# Extension Functions Migration Summary

## Overview
Migrated extension functions from deprecated `ExtensionFeedItemService` to modern `AssetService` + `CampaignAssetService` approach.

## Changes Made

### 1. Callouts (`_execute_add_callouts`)
**Before:** Used `ExtensionFeedItemService` with `CampaignExtensionSettingService`
**After:** Uses `AssetService` to create callout assets, then `CampaignAssetService` to link them

**Key Changes:**
- Create assets using `AssetService.mutate_assets()` with `callout_asset` field
- Link assets to campaign using `CampaignAssetService.mutate_campaign_assets()` with `field_type = CALLOUT`
- Removed complex logic for checking/updating existing campaign extension settings

### 2. Structured Snippets (`_execute_add_structured_snippets`)
**Before:** Used `ExtensionFeedItemService` with `CampaignExtensionSettingService`
**After:** Uses `AssetService` to create structured snippet assets, then `CampaignAssetService` to link them

**Key Changes:**
- Create assets using `AssetService.mutate_assets()` with `structured_snippet_asset` field
- Link assets to campaign using `CampaignAssetService.mutate_campaign_assets()` with `field_type = STRUCTURED_SNIPPET`
- Removed complex logic for checking/updating existing campaign extension settings

### 3. Sitelinks (`_execute_add_sitelinks`)
**Before:** Used `ExtensionFeedItemService` with `CampaignExtensionSettingService`
**After:** Uses `AssetService` to create sitelink assets, then `CampaignAssetService` to link them

**Key Changes:**
- Create assets using `AssetService.mutate_assets()` with `sitelink_asset` field
- Note: `final_urls` is set on the asset itself, not on the sitelink_asset
- Link assets to campaign using `CampaignAssetService.mutate_campaign_assets()` with `field_type = SITELINK`
- Removed complex logic for checking/updating existing campaign extension settings

## Benefits of New Approach

1. **Simpler Code:** No need to check for existing campaign extension settings
2. **Modern API:** Uses the current Google Ads API approach
3. **Better Asset Management:** Assets can be reused across campaigns
4. **Consistent Pattern:** All three functions now follow the same two-step pattern:
   - Step 1: Create assets
   - Step 2: Link assets to campaign

## Testing

All three functions have been tested and confirmed working:
- ✓ `plan_add_callouts`
- ✓ `plan_add_structured_snippets`
- ✓ `plan_add_sitelinks`

## Migration Pattern

The migration follows this pattern for all extension types:

```python
# Step 1: Create assets
asset_service = ads_client.get_service("AssetService")
asset_operations = []

for item in items:
    operation = ads_client.get_type("AssetOperation")
    asset = operation.create
    # Set asset-specific fields (e.g., callout_asset, sitelink_asset, etc.)
    asset_operations.append(operation)

asset_response = asset_service.mutate_assets(
    customer_id=customer_id, operations=asset_operations
)

# Step 2: Link assets to campaign
campaign_asset_service = ads_client.get_service("CampaignAssetService")
campaign_asset_operations = []

for result in asset_response.results:
    operation = ads_client.get_type("CampaignAssetOperation")
    campaign_asset = operation.create
    campaign_asset.asset = result.resource_name
    campaign_asset.campaign = campaign_path
    campaign_asset.field_type = ads_client.enums.AssetFieldTypeEnum.{TYPE}
    campaign_asset_operations.append(operation)

campaign_asset_response = campaign_asset_service.mutate_campaign_assets(
    customer_id=customer_id, operations=campaign_asset_operations
)
```

## References

- Google Ads API Documentation: https://developers.google.com/google-ads/api/docs/extensions/overview
- Python Example: https://github.com/googleads/google-ads-python/blob/main/examples/extensions/add_sitelinks.py

