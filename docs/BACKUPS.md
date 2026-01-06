# Google Ads Account Backups

This document describes the backup and restore system for Google Ads accounts.

## Overview

The backup system creates complete snapshots of your Google Ads account data, storing it locally as JSON files. This provides:

- **Disaster Recovery** - Restore your account if data is accidentally corrupted
- **Change Tracking** - Compare backups to see what changed over time
- **Audit Trail** - Historical record of your account configuration
- **Peace of Mind** - Safe experimentation knowing you can restore

## What Gets Backed Up

The backup system exports all critical account data:

### Campaign Structure
- ✅ Campaigns (settings, budgets, targeting)
- ✅ Ad Groups (bids, settings)
- ✅ Keywords (text, match types, bids, URLs)
- ✅ Ads (all ad types including RSAs)

### Negative Keywords
- ✅ Campaign-level negative keywords
- ✅ Ad Group-level negative keywords
- ✅ Shared negative keyword lists
- ✅ Shared set configurations

### Extensions
- ✅ Sitelinks
- ✅ Callouts
- ✅ Structured Snippets

### Settings
- ✅ Campaign budgets
- ✅ Bidding strategies
- ✅ Network settings

## Usage

### Create a Backup

```python
# Create a backup with automatic timestamp name
backup_account(customer_id="7782061295")

# Create a backup with custom name
backup_account(
    customer_id="7782061295",
    backup_name="before_major_changes"
)
```

**Output:**
```json
{
  "status": "success",
  "backup_name": "before_major_changes",
  "backup_location": "/path/to/backups/7782061295/before_major_changes",
  "total_records": 1247,
  "entities_backed_up": [
    "campaigns", "ad_groups", "keywords", "ads", 
    "negative_keywords_campaign", "shared_sets", ...
  ],
  "summary": {
    "campaigns": 3,
    "ad_groups": 8,
    "keywords": 156,
    "ads": 12,
    ...
  }
}
```

### List All Backups

```python
# List all backups for all customers
list_backups()

# List backups for specific customer
list_backups(customer_id="7782061295")
```

**Output:**
```json
{
  "backups": [
    {
      "customer_id": "7782061295",
      "backup_name": "20260106_143022",
      "created_at": "2026-01-06T14:30:22Z",
      "total_records": 1247,
      "entities": {...}
    },
    ...
  ],
  "count": 5
}
```

### Get Backup Details

```python
get_backup_details(
    customer_id="7782061295",
    backup_name="before_major_changes"
)
```

### Compare Two Backups

```python
compare_backups(
    customer_id="7782061295",
    backup_name_1="20260106_100000",  # Before changes
    backup_name_2="20260106_150000"   # After changes
)
```

**Output:**
```json
{
  "backup_1": {
    "name": "20260106_100000",
    "total_records": 1200
  },
  "backup_2": {
    "name": "20260106_150000",
    "total_records": 1247
  },
  "changes": {
    "keywords": {
      "before": 150,
      "after": 156,
      "change": +6
    },
    "negative_keywords_campaign": {
      "before": 45,
      "after": 56,
      "change": +11
    }
  },
  "total_records_change": +47
}
```

### Export Backup Report

```python
export_backup_report(
    customer_id="7782061295",
    backup_name="before_major_changes"
)
```

Generates a human-readable Markdown report saved in the backup directory.

## Backup Storage

Backups are stored in the repository under:

```
backups/
└── {customer_id}/
    └── {backup_name}/
        ├── complete_backup.json      # Full backup in one file
        ├── summary.json               # Quick summary
        ├── BACKUP_REPORT.md          # Human-readable report
        ├── campaigns.json             # Individual entity files
        ├── ad_groups.json
        ├── keywords.json
        ├── ads.json
        ├── negative_keywords_campaign.json
        ├── negative_keywords_ad_group.json
        ├── shared_sets.json
        ├── shared_criteria.json
        ├── extensions_sitelinks.json
        ├── extensions_callouts.json
        └── extensions_structured_snippets.json
```

**Note:** Backups are excluded from git (in `.gitignore`) to avoid repository bloat.

## Best Practices

### When to Create Backups

1. **Before Major Changes**
   ```python
   backup_account(customer_id="7782061295", backup_name="before_keyword_expansion")
   ```

2. **Before Using Mutation Tools**
   ```python
   # Always backup first!
   backup_account(customer_id="7782061295", backup_name="before_mutations")
   
   # Then make changes
   plan = plan_add_keywords(...)
   ```

3. **Regular Scheduled Backups**
   - Weekly backups for active accounts
   - Daily backups during optimization periods

4. **Before Testing**
   ```python
   backup_account(customer_id="7782061295", backup_name="before_experiment")
   ```

### Backup Naming Conventions

- **Timestamps** (automatic): `20260106_143022`
- **Descriptive**: `before_major_changes`, `after_q1_optimization`
- **Versioned**: `v1_baseline`, `v2_after_keywords`, `v3_after_ads`

## Limitations

### What's NOT Backed Up

- ❌ Performance metrics/statistics (use reporting for this)
- ❌ Conversion tracking settings
- ❌ Audience lists
- ❌ Remarketing lists
- ❌ Account-level settings (time zone, currency)
- ❌ Billing information

### Restore Process

**Currently:** Backups are read-only snapshots for reference and comparison.

**Future:** A restore tool could be implemented to recreate entities from backup files.

For now, use backups to:
1. Reference what settings were before changes
2. Manually recreate deleted items
3. Compare configurations over time

## Example Workflow

```python
# 1. Create a backup before making changes
backup_result = backup_account(
    customer_id="7782061295",
    backup_name="before_optimization_2026_01_06"
)

# 2. Make your changes (via mutations or manually)
plan = plan_add_keywords(...)
apply_mutation_plan(plan_id=plan["plan_id"], confirm=True)

# 3. Create another backup after changes
backup_account(
    customer_id="7782061295",
    backup_name="after_optimization_2026_01_06"
)

# 4. Compare to see what changed
comparison = compare_backups(
    customer_id="7782061295",
    backup_name_1="before_optimization_2026_01_06",
    backup_name_2="after_optimization_2026_01_06"
)

# 5. Export a report for documentation
export_backup_report(
    customer_id="7782061295",
    backup_name="after_optimization_2026_01_06"
)
```

## Storage Management

Backups can grow large over time. Manage storage by:

1. **Delete old backups** manually from `backups/{customer_id}/`
2. **Keep important milestones** (e.g., end-of-month, before major changes)
3. **Archive to external storage** for long-term retention

## Security Note

Backup files contain your complete account configuration. Keep them secure:

- ✅ Backups are in `.gitignore` (won't be committed to git)
- ✅ Store in secure location
- ✅ Don't share backup files publicly
- ✅ Consider encrypting sensitive backups

