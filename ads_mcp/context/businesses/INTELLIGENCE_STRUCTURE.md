# Campaign Intelligence Data Structure

This document defines how we capture and store campaign intelligence data for building new product line-aligned campaigns.

## Directory Structure

```
{business_name}/
├── profile.yaml                    # Business profile and goals
├── product-lines.yaml              # Product line definitions (existing)
├── products/
│   └── catalog.yaml               # Product catalog (existing)
├── campaigns/
│   ├── optimization-log.yaml      # Historical changes (existing)
│   └── existing/                  # Current campaign analysis
│       ├── overview.yaml          # All campaigns summary
│       ├── {campaign-id}.yaml     # Individual campaign deep-dive
│       └── search-terms.yaml      # Search term performance across all campaigns
├── intelligence/                   # NEW: Campaign planning intelligence
│   ├── phase-1-search-behavior/   # What customers search for
│   │   ├── search-terms.yaml      # Actual search queries & performance
│   │   ├── keywords.yaml          # Keyword performance analysis
│   │   ├── negative-keywords.yaml # Negative keyword opportunities
│   │   └── query-to-product.yaml  # Map search terms to product lines
│   ├── phase-1-targeting/         # Where/when/how to target
│   │   ├── geographic.yaml        # Location performance
│   │   ├── temporal.yaml          # Day/hour performance
│   │   ├── device.yaml            # Mobile/desktop/tablet
│   │   └── audience.yaml          # Audience segment performance
│   ├── phase-1-creative/          # What messaging works
│   │   ├── ad-performance.yaml    # Ad copy performance
│   │   ├── headlines.yaml         # Best performing headlines
│   │   ├── descriptions.yaml      # Best performing descriptions
│   │   └── extensions.yaml        # Sitelink/callout performance
│   ├── phase-2-customer-value/    # Customer behavior & value
│   │   ├── lifetime-value.yaml    # CLV analysis
│   │   ├── repeat-purchase.yaml   # Repeat customer patterns
│   │   ├── product-affinity.yaml  # Products bought together
│   │   └── segmentation.yaml      # Customer segments
│   ├── phase-3-competitive/       # Market intelligence
│   │   ├── auction-insights.yaml  # Competitor analysis
│   │   ├── impression-share.yaml  # Market share trends
│   │   └── competitive-gaps.yaml  # Opportunity analysis
│   └── recommendations/           # AI-generated insights
│       ├── campaign-plans/        # NEW: Campaign blueprints by product line
│       │   ├── pro-series-ssdna.yaml
│       │   ├── pro-series-ssc.yaml
│       │   └── accessories.yaml
│       └── insights.yaml          # Cross-cutting insights
└── analytics/                      # Performance tracking (future)
    ├── kpis.yaml
    └── benchmarks.yaml
```

## File Formats & Standards

### Phase 1: Search Behavior Files

**`intelligence/phase-1-search-behavior/search-terms.yaml`**
```yaml
# Last Updated: YYYY-MM-DD
# Data Period: Last 90 days
# Source: Google Ads Search Term View

summary:
  total_search_terms: 1234
  converting_terms: 456
  total_conversions: 789
  total_cost: 12345.67
  
search_terms:
  - term: "case 1845c cab enclosure"
    impressions: 1234
    clicks: 56
    conversions: 12
    cost: 234.56
    conversion_value: 2400.00
    ctr: 4.5
    conversion_rate: 21.4
    cost_per_conversion: 19.55
    roas: 10.2
    product_line: "pro-series-ssc"  # Mapped to product line
    match_type_triggered: "EXACT"
    keyword_triggered: "case 1845c cab enclosure"
    recommendation: "HIGH PRIORITY - Add as exact match keyword"
```

**`intelligence/phase-1-targeting/geographic.yaml`**
```yaml
# Geographic performance analysis

summary:
  top_states: ["TX", "CA", "FL"]
  worst_states: ["AK", "HI"]
  
states:
  - state: "TX"
    state_name: "Texas"
    impressions: 5000
    clicks: 250
    conversions: 25
    cost: 1250.00
    conversion_value: 12500.00
    roas: 10.0
    cost_per_conversion: 50.00
    recommendation: "INCREASE BIDS +20%"
```

### Phase 2: Customer Value Files

**`intelligence/phase-2-customer-value/lifetime-value.yaml`**
```yaml
# Customer Lifetime Value Analysis
# Data Source: Shopify order history

summary:
  total_customers: 2500
  repeat_customer_rate: 15.2
  average_clv: 1250.00
  average_first_order: 850.00
  average_repeat_order: 650.00
  
segments:
  - segment: "High Value"
    customer_count: 250
    avg_clv: 3500.00
    avg_orders: 4.2
    product_lines_purchased:
      - "pro-series-ssdna"
      - "accessories"
    acquisition_cost_tolerance: 500.00  # Can spend up to this on first conversion
```

### Campaign Plan Files

**`intelligence/recommendations/campaign-plans/pro-series-ssdna.yaml`**
```yaml
# Campaign Plan: Pro-Series SSDNA Enclosures
# Status: READY TO BUILD
# Last Updated: YYYY-MM-DD

product_line:
  name: "Pro-Series Enclosure Kits (SSDNA)"
  shopify_tag: "pro-series-kit-ssdna"
  target_margin: 25
  actual_margin: 25.8
  revenue_90d: 116002.34
  
campaign_structure:
  campaign_name: "Pro-Series SSDNA | Search"
  campaign_type: "SEARCH"
  budget_daily: 75.00
  bidding_strategy: "TARGET_ROAS"
  target_roas: 500  # 5x margin-based ROAS
  
  ad_groups:
    - name: "SSDNA | Exact Match | High Intent"
      keywords:
        - text: "ssdna cab enclosure"
          match_type: "EXACT"
          max_cpc: 5.00
          source: "search_term_analysis"
          conversions_historical: 12
          
    - name: "SSDNA | Phrase Match | Discovery"
      keywords:
        - text: "ssdna enclosure kit"
          match_type: "PHRASE"
          max_cpc: 3.00
          
  negative_keywords:
    - text: "used"
      match_type: "PHRASE"
    - text: "for sale"
      match_type: "PHRASE"
      
  ad_copy:
    headlines:
      - "SSDNA Cab Enclosures"
      - "Direct from Manufacturer"
      - "Free Shipping"
    descriptions:
      - "Premium quality SSDNA enclosure kits"
      - "Easy installation. Lifetime warranty"
      
  targeting:
    locations:
      include: ["US"]
      bid_adjustments:
        - location: "Texas"
          adjustment: 1.20  # +20%
    devices:
      mobile: 1.00
      desktop: 1.10  # +10%
    schedule:
      - day: "MONDAY"
        hours: "9-17"
        adjustment: 1.15  # +15%
        
  extensions:
    sitelinks:
      - text: "View SSDNA Kits"
        url: "https://skidsteercabs.com/collections/ssdna"
    callouts:
      - "Free Shipping"
      - "Lifetime Warranty"
      - "Made in USA"
```

## Data Collection Scripts

Location: `scripts/intelligence/`

- `collect-search-terms.py` - Extract search term data
- `collect-geographic.py` - Extract location data
- `collect-temporal.py` - Extract time-based data
- `analyze-clv.py` - Calculate customer lifetime value
- `generate-campaign-plans.py` - Create campaign blueprints

## Update Frequency

- **Phase 1 Data**: Weekly (search behavior changes)
- **Phase 2 Data**: Monthly (customer patterns are slower)
- **Phase 3 Data**: Monthly (competitive landscape)
- **Campaign Plans**: On-demand (when ready to build)

## Usage Workflow

1. **Collect Intelligence**: Run data collection scripts
2. **Review Data**: AI analyzes YAML files for insights
3. **Generate Plans**: AI creates campaign blueprints
4. **Review Plans**: Human reviews and approves
5. **Build Campaigns**: Use MCP mutation tools to create campaigns
6. **Track Performance**: Update analytics/ directory

