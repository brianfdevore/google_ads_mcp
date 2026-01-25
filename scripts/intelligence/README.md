# Intelligence Data Collection Scripts

These scripts collect campaign intelligence data from Google Ads and Shopify to inform new campaign creation.

## Scripts Overview

### Phase 1: Search Behavior & Targeting

**`collect-search-terms.py`**
- Extracts actual search queries that triggered ads
- Maps search terms to product lines
- Identifies high-performing queries
- Finds negative keyword opportunities
- **Groups data by product line** (aggregated metrics per product line)
- **Groups data by campaign** (shows which terms appeared in each campaign)
- Output: `intelligence/phase-1-search-behavior/search-terms.yaml`
- Usage: `--all-time` for full history or `--days N` for recent data

**`collect-keywords.py`**
- Analyzes keyword performance
- Identifies top performers and underperformers
- Output: `intelligence/phase-1-search-behavior/keywords.yaml`

**`collect-geographic.py`**
- Analyzes performance by state/region
- Identifies geographic bid adjustment opportunities
- Output: `intelligence/phase-1-targeting/geographic.yaml`

**`collect-temporal.py`**
- Analyzes performance by day of week and hour
- Identifies optimal bidding schedules
- Output: `intelligence/phase-1-targeting/temporal.yaml`

**`collect-device.py`**
- Analyzes mobile vs desktop vs tablet performance
- Identifies device bid adjustment opportunities
- Output: `intelligence/phase-1-targeting/device.yaml`

**`collect-ad-performance.py`**
- Analyzes ad copy performance
- Extracts best performing headlines and descriptions
- Output: `intelligence/phase-1-creative/ad-performance.yaml`

### Phase 2: Customer Value

**`analyze-customer-lifetime-value.py`**
- Calculates CLV from Shopify order data
- Segments customers by value
- Determines acquisition cost tolerance
- Output: `intelligence/phase-2-customer-value/lifetime-value.yaml`

**`analyze-repeat-purchase.py`**
- Analyzes repeat purchase patterns
- Identifies time to second purchase
- Output: `intelligence/phase-2-customer-value/repeat-purchase.yaml`

**`analyze-product-affinity.py`**
- Identifies products frequently bought together
- Finds cross-sell opportunities
- Output: `intelligence/phase-2-customer-value/product-affinity.yaml`

### Phase 3: Competitive Intelligence

**`collect-auction-insights.py`**
- Extracts competitor data from auction insights
- Analyzes impression share trends
- Output: `intelligence/phase-3-competitive/auction-insights.yaml`

### Campaign Planning

**`generate-campaign-plans.py`**
- Combines all intelligence data
- Generates campaign blueprints for each product line
- Output: `intelligence/recommendations/campaign-plans/{product-line}.yaml`

## Usage

### Run All Phase 1 Scripts
```bash
cd /path/to/google_ads_mcp
python3 scripts/intelligence/collect-search-terms.py --customer-id 1297582970 --days 90
python3 scripts/intelligence/collect-geographic.py --customer-id 1297582970 --days 90
python3 scripts/intelligence/collect-temporal.py --customer-id 1297582970 --days 90
python3 scripts/intelligence/collect-device.py --customer-id 1297582970 --days 90
python3 scripts/intelligence/collect-ad-performance.py --customer-id 1297582970 --days 90
```

### Run All Phase 2 Scripts
```bash
python3 scripts/intelligence/analyze-customer-lifetime-value.py
python3 scripts/intelligence/analyze-repeat-purchase.py
python3 scripts/intelligence/analyze-product-affinity.py
```

### Run All Phase 3 Scripts
```bash
python3 scripts/intelligence/collect-auction-insights.py --customer-id 1297582970 --days 90
```

### Generate Campaign Plans
```bash
python3 scripts/intelligence/generate-campaign-plans.py --business skidsteercabs
```

## Requirements

- Google Ads API credentials configured
- Shopify API credentials configured
- Python packages: `google-ads`, `httpx`, `pyyaml`

## Data Output

All scripts output YAML files to the appropriate `intelligence/` subdirectories:
- `ads_mcp/context/businesses/{business}/intelligence/phase-1-search-behavior/`
- `ads_mcp/context/businesses/{business}/intelligence/phase-1-targeting/`
- `ads_mcp/context/businesses/{business}/intelligence/phase-1-creative/`
- `ads_mcp/context/businesses/{business}/intelligence/phase-2-customer-value/`
- `ads_mcp/context/businesses/{business}/intelligence/phase-3-competitive/`
- `ads_mcp/context/businesses/{business}/intelligence/recommendations/campaign-plans/`

## Automation

Set up cron jobs to run these scripts automatically:

```bash
# Weekly Phase 1 updates (every Monday at 6am)
0 6 * * 1 cd /path/to/google_ads_mcp && python3 scripts/intelligence/collect-search-terms.py

# Monthly Phase 2 updates (first day of month at 7am)
0 7 1 * * cd /path/to/google_ads_mcp && python3 scripts/intelligence/analyze-customer-lifetime-value.py

# Monthly Phase 3 updates (first day of month at 8am)
0 8 1 * * cd /path/to/google_ads_mcp && python3 scripts/intelligence/collect-auction-insights.py
```

## Next Steps

1. Run Phase 1 scripts to collect search behavior data
2. Review intelligence data in YAML files
3. Run campaign plan generator
4. Review and approve campaign plans
5. Use MCP mutation tools to build campaigns

