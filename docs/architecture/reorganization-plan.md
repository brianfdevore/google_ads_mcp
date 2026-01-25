# Repository Reorganization Plan

## Current Issues
- Markdown files scattered in root directory
- Inconsistent naming (UPPERCASE.md vs lowercase.md)
- Single business context (needs multi-business support)
- No organized location for Shopify integration scripts
- Business context mixed with technical docs

## Proposed New Structure

```
google_ads_mcp/
├── README.md                          # Main project readme
├── LICENSE
├── pyproject.toml
├── uv.lock
├── augment-mcp-config.json
├── mutation_allowlist.json
├── mutation_allowlist.json.example
│
├── docs/                              # ALL documentation
│   ├── setup/                         # Setup & configuration
│   │   ├── augment-setup.md          # Renamed from AUGMENT_SETUP.md
│   │   ├── refresh-api-token.md      # Renamed from REFRESH_API_TOKEN.md
│   │   └── quick-start.md            # New: Getting started guide
│   │
│   ├── features/                      # Feature documentation
│   │   ├── backups.md                # Renamed from BACKUPS.md
│   │   ├── mutations.md              # Renamed from MUTATIONS.md
│   │   ├── keyword-research.md       # New: Keyword tools docs
│   │   └── reporting.md              # New: Reporting docs
│   │
│   ├── architecture/                  # Technical architecture
│   │   ├── overview.md               # System architecture
│   │   ├── multi-business.md         # Multi-business design
│   │   └── integrations.md           # Integration patterns
│   │
│   ├── guides/                        # How-to guides
│   │   ├── campaign-optimization.md  # Optimization workflows
│   │   ├── shopify-integration.md    # Shopify setup (from SHOPIFY_INTEGRATION_PROPOSAL.md)
│   │   └── business-context.md       # Managing business context
│   │
│   └── legacy/                        # Old docs for reference
│       ├── asset-enhancement-checklist.md
│       ├── campaign-structure-recommendation.md
│       ├── extension-migration-summary.md
│       ├── gemini.md
│       └── implementation-summary.md
│
├── ads_mcp/                           # Main package
│   ├── __init__.py
│   ├── server.py
│   ├── coordinator.py
│   ├── stdio.py
│   ├── utils.py
│   │
│   ├── tools/                         # MCP tools
│   │   ├── __init__.py
│   │   ├── query.py
│   │   ├── mutations.py
│   │   ├── keyword_research.py
│   │   └── backups.py
│   │
│   ├── integrations/                  # NEW: External integrations
│   │   ├── __init__.py
│   │   ├── shopify/
│   │   │   ├── __init__.py
│   │   │   ├── client.py          # Shopify API client
│   │   │   ├── products.py        # Product operations
│   │   │   ├── orders.py          # Order operations
│   │   │   ├── analytics.py       # Analytics operations
│   │   │   └── inventory.py       # Inventory operations
│   │   │
│   │   └── google_analytics/      # Future: GA4 integration
│   │       └── __init__.py
│   │
│   ├── context/                       # Context system
│   │   ├── GAQL.md
│   │   ├── Google_Ads_API_Reporting_Views.md
│   │   ├── views/
│   │   │   └── *.yaml
│   │   │
│   │   └── businesses/                # NEW: Multi-business context
│   │       ├── README.md
│   │       │
│   │       ├── skidsteercabs/
│   │       │   ├── profile.yaml
│   │       │   ├── products/
│   │       │   │   ├── catalog.yaml
│   │       │   │   └── categories.yaml
│   │       │   ├── marketing/
│   │       │   │   ├── strategy.yaml
│   │       │   │   └── audiences.yaml
│   │       │   ├── campaigns/
│   │       │   │   ├── optimization-log.yaml
│   │       │   │   └── history.yaml
│   │       │   └── analytics/
│   │       │       ├── kpis.yaml
│   │       │       └── benchmarks.yaml
│   │       │
│   │       ├── heavyequipmentdirectory/
│   │       │   ├── profile.yaml
│   │       │   └── [same structure]
│   │       │
│   │       ├── briandevoreconsulting/
│   │       │   ├── profile.yaml
│   │       │   └── [same structure]
│   │       │
│   │       └── getamplifylocal/
│   │           ├── profile.yaml
│   │           └── [same structure]
│   │
│   └── scripts/                       # Utility scripts
│       ├── __init__.py
│       └── [existing scripts]
│
├── scripts/                           # Top-level utility scripts
│   ├── create_backup.py
│   ├── generate_user_credentials.py
│   ├── remove_target_cpa.py
│   ├── test_account_query.py
│   └── test_credentials.py
│
├── tests/                             # Tests
│   ├── __init__.py
│   ├── test_server.py
│   ├── test_mutations.py
│   └── [other tests]
│
└── backups/                           # Account backups
    ├── README.md
    ├── 1297582970/                    # skidsteercabs
    ├── 7782061295/                    # other account
    └── [other accounts]/
```

## Migration Steps

### Phase 1: Reorganize Documentation
1. Create new docs structure
2. Move and rename all markdown files
3. Update internal links
4. Remove old files from root

### Phase 2: Multi-Business Context
1. Create `ads_mcp/context/businesses/` directory
2. Create subdirectory for each business
3. Move existing business context to `skidsteercabs/`
4. Create templates for other businesses

### Phase 3: Shopify Integration Structure
1. Create `ads_mcp/integrations/shopify/` package
2. Implement Shopify client
3. Add product, order, inventory modules
4. Create configuration system

### Phase 4: Update References
1. Update README.md with new structure
2. Update import paths if needed
3. Update documentation links
4. Test all functionality

## Business Mapping

| Business | Google Ads Customer ID | Shopify Store | Primary Focus |
|----------|----------------------|---------------|---------------|
| skidsteercabs.com | 1297582970 | skidsteercabs.myshopify.com | E-commerce |
| heavyequipmentdirectory.com | TBD | TBD | Directory/Leads |
| briandevoreconsulting.com | TBD | N/A | Services |
| getamplifylocal.com | TBD | TBD | SaaS/Services |

## File Naming Conventions

- All markdown files: `lowercase-with-hyphens.md`
- All YAML files: `lowercase-with-hyphens.yaml`
- Python files: `lowercase_with_underscores.py`
- Directories: `lowercase_with_underscores/`

## Next Steps

1. Review and approve this plan
2. Execute reorganization
3. Update all documentation
4. Test functionality
5. Commit changes

