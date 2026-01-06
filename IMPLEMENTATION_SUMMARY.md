# Google Ads MCP Server - Implementation Summary

## Overview

This document summarizes the mutation and backup capabilities added to the Google Ads MCP Server fork.

**Repository:** `brianfdevore/google_ads_mcp` (forked from `google-marketing-solutions/google_ads_mcp`)

## What Was Implemented

### 1. Mutation System (Plan-and-Apply Workflow)

**Location:** `ads_mcp/tools/mutations.py`

#### Features
- ✅ **Two-Step Workflow** - Plan first, then apply with explicit confirmation
- ✅ **Account Allowlist** - Only pre-approved customer IDs can be mutated
- ✅ **Plan Preview** - See exactly what will change before execution
- ✅ **Safety Checks** - Multiple validation layers prevent accidents

#### Available Operations

**Add Keywords**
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

# Step 2: Review and apply
apply_mutation_plan(plan_id=plan["plan_id"], confirm=True)
```

**Add Negative Keywords**
```python
# Campaign-level
plan = plan_add_negative_keywords(
    customer_id="7782061295",
    campaign_id="23395006972",
    keywords=[{"text": "free", "match_type": "BROAD"}]
)

# Shared set
plan = plan_add_negative_keywords(
    customer_id="7782061295",
    shared_set_id="123456789",
    keywords=[{"text": "competitor", "match_type": "PHRASE"}]
)

apply_mutation_plan(plan_id=plan["plan_id"], confirm=True)
```

**Plan Management**
```python
# List pending plans
list_pending_plans()

# Cancel a plan
cancel_mutation_plan(plan_id="abc123")
```

#### Configuration

**Allowlist Setup:**
```bash
# Copy example file
cp mutation_allowlist.json.example mutation_allowlist.json

# Edit to add your customer IDs
{
  "allowed_customer_ids": ["7782061295"]
}
```

Or use the tool:
```python
configure_mutation_allowlist(allowed_customer_ids=["7782061295"])
```

#### Safety Features

1. **Account Allowlist** - Only configured customer IDs can be mutated
2. **Two-Step Process** - Plan creation and execution are separate
3. **Explicit Confirmation** - Must pass `confirm=True` to execute
4. **Validation** - Match types, targets, and parameters are validated
5. **Error Handling** - Clear error messages for all failure cases

### 2. Backup System

**Location:** `ads_mcp/tools/backup.py`

#### Features
- ✅ **Complete Account Snapshots** - Export all critical data
- ✅ **Local Storage** - JSON files stored in `backups/` directory
- ✅ **Change Tracking** - Compare backups to see differences
- ✅ **Audit Trail** - Historical record of account state

#### What Gets Backed Up

**338 total records** for account 7782061295:
- 1 campaign (settings, budgets, targeting)
- 3 ad groups (bids, settings)
- 41 keywords (text, match types, bids, URLs)
- 24 campaign negative keywords
- 6 shared sets (negative keyword lists)
- 245 shared criteria (negative keywords in lists)
- 3 ads (RSAs with headlines/descriptions)
- 1 campaign budget
- 4 sitelink assets
- 8 callout assets
- 2 structured snippet assets

#### Available Operations

**Create Backup**
```python
# Via MCP tool
backup_account(customer_id="7782061295", backup_name="before_changes")

# Via script
GOOGLE_ADS_CREDENTIALS=~/Desktop/GoogleAdsMCP/google-ads.yaml \
  uv run python scripts/create_backup.py 7782061295 --name before_changes
```

**List Backups**
```python
list_backups(customer_id="7782061295")
```

**Get Details**
```python
get_backup_details(customer_id="7782061295", backup_name="before_changes")
```

**Compare Backups**
```python
compare_backups(
    customer_id="7782061295",
    backup_name_1="before_changes",
    backup_name_2="after_changes"
)
```

**Export Report**
```python
export_backup_report(customer_id="7782061295", backup_name="before_changes")
```

#### Backup Storage

```
backups/
└── 7782061295/
    └── complete_with_assets_2026_01_06/
        ├── summary.json (600 B)
        ├── complete_backup.json (115 KB)
        ├── campaigns.json (758 B)
        ├── ad_groups.json (962 B)
        ├── keywords.json (18 KB)
        ├── ads.json (13 KB)
        ├── negative_keywords_campaign.json (6.8 KB)
        ├── shared_sets.json (1.0 KB)
        ├── shared_criteria.json (57 KB)
        ├── campaign_budgets.json (300 B)
        ├── assets_sitelinks.json (2.5 KB)
        ├── assets_callouts.json (3.7 KB)
        ├── assets_structured_snippets.json (800 B)
        ├── assets_call.json (2 B)
        └── assets_price.json (2 B)
```

**Note:** Backups are excluded from git (in `.gitignore`)

## Files Created/Modified

### New Files
- `ads_mcp/tools/mutations.py` - Mutation operations
- `ads_mcp/tools/backup.py` - Backup operations
- `docs/MUTATIONS.md` - Mutation documentation
- `docs/BACKUPS.md` - Backup documentation
- `tests/test_mutations.py` - Mutation tests (9 tests, all passing)
- `scripts/create_backup.py` - Standalone backup script
- `mutation_allowlist.json` - Account allowlist (gitignored)
- `mutation_allowlist.json.example` - Example allowlist
- `backups/` - Backup storage directory (gitignored)
- `backups/README.md` - Backup directory documentation

### Modified Files
- `ads_mcp/server.py` - Registered mutation and backup modules
- `.gitignore` - Added mutation_allowlist.json and backups/
- `README.md` - Added mutation and backup documentation

## Testing

### Mutation Tests
```bash
uv run python -m pytest tests/test_mutations.py -v
```

**Results:** ✅ 9/9 tests passing
- Account allowlist validation
- Plan creation (keywords and negative keywords)
- Match type validation
- Target validation
- Plan management (list, cancel)

### Backup Test
```bash
GOOGLE_ADS_CREDENTIALS=~/Desktop/GoogleAdsMCP/google-ads.yaml \
  uv run python scripts/create_backup.py 7782061295 --name test_backup
```

**Results:** ✅ Successfully backed up 338 records (including assets)

## Documentation

- **[docs/MUTATIONS.md](docs/MUTATIONS.md)** - Complete mutation system guide
- **[docs/BACKUPS.md](docs/BACKUPS.md)** - Complete backup system guide
- **[backups/README.md](backups/README.md)** - Quick backup reference

## Best Practices

### Before Making Changes
1. **Create a backup**
   ```python
   backup_account(customer_id="7782061295", backup_name="before_optimization")
   ```

2. **Make changes via mutations**
   ```python
   plan = plan_add_keywords(...)
   apply_mutation_plan(plan_id=plan["plan_id"], confirm=True)
   ```

3. **Create another backup**
   ```python
   backup_account(customer_id="7782061295", backup_name="after_optimization")
   ```

4. **Compare to verify**
   ```python
   compare_backups(
       customer_id="7782061295",
       backup_name_1="before_optimization",
       backup_name_2="after_optimization"
   )
   ```

## Security Considerations

1. **Mutation Allowlist** - Keep `mutation_allowlist.json` secure and minimal
2. **Backups** - Contain complete account data, keep private
3. **Git Exclusions** - Both allowlist and backups are gitignored
4. **Credentials** - Never commit `google-ads.yaml` or credentials

## Future Enhancements

Potential additions:
- Update keyword bids
- Pause/enable keywords
- Create/update ads
- Modify campaign settings
- Budget adjustments
- Restore from backup (currently read-only)

## Support

For issues or questions:
1. Check documentation in `docs/`
2. Review test files for examples
3. Open an issue on GitHub

---

**Implementation Date:** January 6, 2026  
**Account:** Heavy Equipment Directory (7782061295)  
**Status:** ✅ Fully functional and tested

