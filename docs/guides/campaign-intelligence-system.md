# Campaign Intelligence System

A structured approach to gathering, storing, and using data for building product line-aligned Google Ads campaigns.

## Overview

This system captures intelligence from three sources:
1. **Google Ads** - Search behavior, targeting, creative performance
2. **Shopify** - Customer value, product affinity, repeat purchases
3. **Competitive** - Auction insights, market share, opportunities

All data is stored in YAML files organized by business and intelligence phase, making it easy for AI to analyze and generate campaign plans.

## Directory Structure

```
ads_mcp/context/businesses/{business}/
├── profile.yaml                              # Business profile
├── product-lines.yaml                        # Product line definitions
├── campaigns/
│   ├── optimization-log.yaml                 # Historical changes
│   └── existing/                             # Current campaign analysis
│       ├── overview.yaml                     # All campaigns summary
│       └── {campaign-id}.yaml                # Individual campaign data
└── intelligence/                             # ⭐ NEW: Campaign planning data
    ├── phase-1-search-behavior/              # What customers search for
    │   ├── search-terms.yaml                 # Actual queries & performance
    │   │                                     # - by_product_line: aggregated metrics
    │   │                                     # - by_campaign: which terms in each campaign
    │   │                                     # - all_search_terms: complete details
    │   ├── keywords.yaml                     # Keyword analysis (by product line & campaign)
    │   ├── negative-keywords.yaml            # Negative opportunities
    │   └── query-to-product.yaml             # Map queries to product lines
    ├── phase-1-targeting/                    # Where/when/how to target
    │   ├── geographic.yaml                   # Location performance
    │   ├── temporal.yaml                     # Day/hour performance
    │   ├── device.yaml                       # Mobile/desktop/tablet
    │   └── audience.yaml                     # Audience segments
    ├── phase-1-creative/                     # What messaging works
    │   ├── ad-performance.yaml               # Ad copy performance
    │   ├── headlines.yaml                    # Best headlines
    │   ├── descriptions.yaml                 # Best descriptions
    │   └── extensions.yaml                   # Extension performance
    ├── phase-2-customer-value/               # Customer behavior & value
    │   ├── lifetime-value.yaml               # CLV analysis
    │   ├── repeat-purchase.yaml              # Repeat patterns
    │   ├── product-affinity.yaml             # Products bought together
    │   └── segmentation.yaml                 # Customer segments
    ├── phase-3-competitive/                  # Market intelligence
    │   ├── auction-insights.yaml             # Competitor analysis
    │   ├── impression-share.yaml             # Market share trends
    │   └── competitive-gaps.yaml             # Opportunities
    └── recommendations/                      # AI-generated insights
        ├── insights.yaml                     # Cross-cutting insights
        └── campaign-plans/                   # Campaign blueprints
            ├── pro-series-ssdna.yaml         # Campaign plan per product line
            ├── pro-series-ssc.yaml
            └── accessories.yaml
```

## Data Collection Workflow

### Step 1: Run Intelligence Scripts

```bash
# Phase 1: Search Behavior & Targeting (Weekly)
python3 scripts/intelligence/collect-search-terms.py --customer-id 1297582970 --days 90
python3 scripts/intelligence/collect-geographic.py --customer-id 1297582970 --days 90
python3 scripts/intelligence/collect-temporal.py --customer-id 1297582970 --days 90
python3 scripts/intelligence/collect-device.py --customer-id 1297582970 --days 90
python3 scripts/intelligence/collect-ad-performance.py --customer-id 1297582970 --days 90

# Phase 2: Customer Value (Monthly)
python3 scripts/intelligence/analyze-customer-lifetime-value.py
python3 scripts/intelligence/analyze-repeat-purchase.py
python3 scripts/intelligence/analyze-product-affinity.py

# Phase 3: Competitive Intelligence (Monthly)
python3 scripts/intelligence/collect-auction-insights.py --customer-id 1297582970 --days 90
```

### Step 2: AI Analyzes Intelligence Data

The AI assistant reads all YAML files and identifies:
- High-performing search terms to add as keywords
- Negative keyword opportunities
- Geographic bid adjustment opportunities
- Device bid adjustments
- Ad copy that resonates
- Customer segments worth targeting
- Competitive gaps to exploit

### Step 3: Generate Campaign Plans

```bash
python3 scripts/intelligence/generate-campaign-plans.py --business skidsteercabs
```

This creates campaign blueprint files like:
- `intelligence/recommendations/campaign-plans/pro-series-ssdna.yaml`
- `intelligence/recommendations/campaign-plans/pro-series-ssc.yaml`

Each blueprint contains:
- Campaign structure (name, type, budget, bidding)
- Ad groups with keywords
- Negative keywords
- Ad copy (headlines, descriptions)
- Targeting (locations, devices, schedules)
- Extensions (sitelinks, callouts)
- Performance targets

### Step 4: Review & Approve

Human reviews the campaign plans and approves or requests changes.

### Step 5: Build Campaigns

Use MCP mutation tools to create campaigns from approved plans:

```python
# AI uses MCP tools to build campaigns
plan_create_campaign(...)
plan_create_ad_group(...)
plan_add_keywords(...)
plan_add_negative_keywords(...)
plan_create_responsive_search_ad(...)
apply_mutation_plan(plan_id, confirm=True)
```

## Key Benefits

### 1. **Structured Data Storage**
- All intelligence in version-controlled YAML files
- Easy to review, edit, and track changes
- AI can easily parse and analyze

### 2. **Product Line Alignment**
- Each campaign mapped to a specific product line
- Uses actual Shopify sales data and margins
- Margin-based ROAS targeting (not revenue-based)

### 3. **Data-Driven Decisions**
- Search terms from actual customer queries
- Geographic/temporal patterns from real data
- Customer lifetime value from Shopify
- Competitive insights from auction data

### 4. **Repeatable Process**
- Same workflow for all product lines
- Scripts can be re-run to update intelligence
- Campaign plans can be regenerated as data changes

### 5. **AI-Assisted Campaign Building**
- AI analyzes intelligence data
- AI generates campaign blueprints
- AI uses MCP tools to build campaigns
- Human reviews and approves at each step

## Example: Pro-Series SSDNA Campaign

### Intelligence Gathered
- **Search Terms**: "ssdna cab enclosure", "ssdna door kit" convert well
- **Geographic**: Texas, California, Florida have highest ROAS
- **Temporal**: Weekdays 9am-5pm convert 30% better
- **Device**: Desktop converts 15% better than mobile
- **Customer Value**: Average CLV is $1,250, can spend up to $300 on acquisition

### Campaign Plan Generated
- Campaign: "Pro-Series SSDNA | Search"
- Budget: $75/day
- Bidding: Target ROAS 5x (margin-based)
- Keywords: 15 high-intent keywords from search term analysis
- Negatives: 20 negative keywords to avoid waste
- Ad Copy: Headlines and descriptions from top performers
- Targeting: +20% bid adjustment for Texas, +15% for business hours
- Extensions: Sitelinks to product pages, callouts highlighting USPs

### Campaign Built
- AI uses MCP tools to create campaign
- All settings applied automatically
- Conversion tracking configured for gross margin
- Ready to launch!

## Update Frequency

- **Phase 1 Data**: Weekly (search behavior changes)
- **Phase 2 Data**: Monthly (customer patterns slower)
- **Phase 3 Data**: Monthly (competitive landscape)
- **Campaign Plans**: On-demand (when ready to build)

## Next Steps

1. ✅ Directory structure created
2. ✅ Templates and documentation in place
3. ⏳ Create data collection scripts
4. ⏳ Run Phase 1 intelligence gathering
5. ⏳ Generate first campaign plan
6. ⏳ Review and approve
7. ⏳ Build campaign using MCP tools
8. ⏳ Monitor and optimize

## Related Documentation

- [Intelligence Structure](../../ads_mcp/context/businesses/INTELLIGENCE_STRUCTURE.md) - Detailed file formats
- [Intelligence Scripts](../../scripts/intelligence/README.md) - Script documentation
- [Shopify Integration](./shopify-integration.md) - Customer value analysis
- [Mutations Guide](../features/mutations.md) - Campaign building tools

