# Multi-Business Context Directory

This directory contains business-specific context for each business managed by this Google Ads MCP server.

## Structure

Each business has its own subdirectory with the following structure:

```
{business_name}/
├── profile.yaml              # Business profile and goals
├── products/                 # Product catalog
│   ├── catalog.yaml         # Full product list
│   └── categories.yaml      # Product categories
├── marketing/               # Marketing strategy
│   ├── strategy.yaml        # Overall marketing approach
│   └── audiences.yaml       # Target audiences
├── campaigns/               # Campaign tracking
│   ├── optimization-log.yaml # Historical optimizations
│   └── history.yaml         # Campaign performance history
└── analytics/               # Analytics and KPIs
    ├── kpis.yaml           # Key performance indicators
    └── benchmarks.yaml     # Performance benchmarks
```

## Current Businesses

### skidsteercabs.com
- **Google Ads Customer ID**: 1297582970
- **Type**: E-commerce
- **Shopify Store**: skidsteercabs.myshopify.com
- **Products**: Skid steer cab enclosures, doors, windows, vinyl enclosures
- **Status**: Active, fully configured

### heavyequipmentdirectory.com
- **Google Ads Customer ID**: TBD
- **Type**: Directory/Leads
- **Status**: Template created, needs configuration

### briandevoreconsulting.com
- **Google Ads Customer ID**: TBD
- **Type**: Professional Services
- **Status**: Template created, needs configuration

### getamplifylocal.com
- **Google Ads Customer ID**: TBD
- **Type**: SaaS/Services
- **Status**: Template created, needs configuration

## Usage

When making recommendations or analyzing campaigns, the AI assistant will:
1. Identify which business the request is for
2. Load the relevant business context
3. Use business-specific goals, products, and strategy
4. Track optimizations in the business-specific optimization log

## Adding a New Business

1. Create a new subdirectory with the business name (lowercase, no spaces)
2. Copy the template structure from an existing business
3. Fill out `profile.yaml` with business details
4. Add products, marketing strategy, and KPIs
5. Update this README with the new business information

## File Naming Conventions

- All YAML files: `lowercase-with-hyphens.yaml`
- All directories: `lowercase_without_hyphens/`
- Business names: Use domain name without TLD (e.g., `skidsteercabs` not `skidsteercabs.com`)

