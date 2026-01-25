# Campaign Intelligence Data

This directory contains all intelligence data gathered for building new product line-aligned campaigns.

## Directory Structure

### Phase 1: Search Behavior & Targeting
**`phase-1-search-behavior/`** - What customers search for
- `search-terms.yaml` - Actual search queries that triggered ads
  - Organized by product line (aggregated metrics)
  - Organized by campaign (which terms appeared where)
  - Complete list with full details
- `keywords.yaml` - Keyword performance analysis
  - Organized by product line and campaign
- `negative-keywords.yaml` - Negative keyword opportunities
- `query-to-product.yaml` - Mapping search terms to product lines

**`phase-1-targeting/`** - Where, when, and how to target
- `geographic.yaml` - Performance by state/region
- `temporal.yaml` - Performance by day of week and hour
- `device.yaml` - Mobile vs desktop vs tablet performance
- `audience.yaml` - Audience segment performance

**`phase-1-creative/`** - What messaging works
- `ad-performance.yaml` - Overall ad performance
- `headlines.yaml` - Best performing headlines
- `descriptions.yaml` - Best performing descriptions
- `extensions.yaml` - Sitelink, callout, and other extension performance

### Phase 2: Customer Value
**`phase-2-customer-value/`** - Customer behavior and lifetime value
- `lifetime-value.yaml` - CLV analysis from Shopify
- `repeat-purchase.yaml` - Repeat customer patterns
- `product-affinity.yaml` - Products frequently bought together
- `segmentation.yaml` - Customer segments (high-value, one-time, etc.)

### Phase 3: Competitive Intelligence
**`phase-3-competitive/`** - Market and competitor insights
- `auction-insights.yaml` - Who you're competing against
- `impression-share.yaml` - Market share trends
- `competitive-gaps.yaml` - Opportunity analysis

### Recommendations
**`recommendations/`** - AI-generated insights and campaign plans
- `insights.yaml` - Cross-cutting insights and recommendations
- `campaign-plans/` - Campaign blueprints by product line
  - `pro-series-ssdna.yaml`
  - `pro-series-ssc.yaml`
  - `accessories.yaml`
  - etc.

## Data Collection

### Automated Scripts
Location: `scripts/intelligence/`

Run these scripts to populate the intelligence data:

```bash
# Phase 1: Search Behavior
python3 scripts/intelligence/collect-search-terms.py
python3 scripts/intelligence/collect-geographic.py
python3 scripts/intelligence/collect-temporal.py
python3 scripts/intelligence/collect-device.py
python3 scripts/intelligence/collect-ad-performance.py

# Phase 2: Customer Value
python3 scripts/intelligence/analyze-customer-lifetime-value.py
python3 scripts/intelligence/analyze-product-affinity.py

# Phase 3: Competitive
python3 scripts/intelligence/collect-auction-insights.py

# Generate Campaign Plans
python3 scripts/intelligence/generate-campaign-plans.py
```

### Manual Updates
Some data may need manual input:
- Competitive intelligence from industry knowledge
- Strategic priorities
- Budget constraints

## Update Frequency

- **Phase 1 Data**: Weekly (search behavior changes frequently)
- **Phase 2 Data**: Monthly (customer patterns change slowly)
- **Phase 3 Data**: Monthly (competitive landscape)
- **Campaign Plans**: On-demand (when ready to build campaigns)

## Usage Workflow

1. **Collect Data**: Run intelligence collection scripts
2. **Review Intelligence**: AI analyzes YAML files for patterns
3. **Generate Plans**: AI creates campaign blueprints per product line
4. **Human Review**: Review and approve campaign plans
5. **Build Campaigns**: Use MCP mutation tools to create campaigns
6. **Monitor**: Track performance in `analytics/` directory

## Data Sources

- **Google Ads API**: Search terms, keywords, geographic, device, ad performance, auction insights
- **Shopify API**: Customer lifetime value, repeat purchases, product affinity
- **Manual Input**: Strategic priorities, competitive intelligence, budget constraints

## Next Steps

1. Run Phase 1 data collection to understand current search behavior
2. Analyze existing campaign performance
3. Map search terms to product lines
4. Generate campaign plans for each product line
5. Review and approve plans
6. Build campaigns using MCP tools

