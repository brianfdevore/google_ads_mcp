# Quick Start: Campaign Intelligence for SkidSteerCabs

This guide shows you how to gather intelligence and build product line-aligned campaigns.

## Current Status

✅ **Directory structure created**
✅ **Templates in place**
⏳ **Ready to collect intelligence data**

## Step-by-Step Process

### Phase 1: Gather Search Behavior & Targeting Data (Week 1)

**Goal**: Understand what customers search for, where they are, when they search, and what devices they use.

**Scripts to Run**:
```bash
# From repo root
cd /path/to/google_ads_mcp

# Collect search terms (what customers actually search for)
python3 scripts/intelligence/collect-search-terms.py --customer-id 1297582970 --days 90

# Collect geographic data (where customers are)
python3 scripts/intelligence/collect-geographic.py --customer-id 1297582970 --days 90

# Collect temporal data (when customers search)
python3 scripts/intelligence/collect-temporal.py --customer-id 1297582970 --days 90

# Collect device data (mobile vs desktop)
python3 scripts/intelligence/collect-device.py --customer-id 1297582970 --days 90

# Collect ad performance (what messaging works)
python3 scripts/intelligence/collect-ad-performance.py --customer-id 1297582970 --days 90
```

**Output Files**:
- `phase-1-search-behavior/search-terms.yaml`
- `phase-1-targeting/geographic.yaml`
- `phase-1-targeting/temporal.yaml`
- `phase-1-targeting/device.yaml`
- `phase-1-creative/ad-performance.yaml`

### Phase 2: Analyze Customer Value (Week 2)

**Goal**: Understand customer lifetime value, repeat purchases, and product affinity.

**Scripts to Run**:
```bash
# Analyze customer lifetime value
python3 scripts/intelligence/analyze-customer-lifetime-value.py

# Analyze repeat purchase patterns
python3 scripts/intelligence/analyze-repeat-purchase.py

# Analyze product affinity (what's bought together)
python3 scripts/intelligence/analyze-product-affinity.py
```

**Output Files**:
- `phase-2-customer-value/lifetime-value.yaml`
- `phase-2-customer-value/repeat-purchase.yaml`
- `phase-2-customer-value/product-affinity.yaml`

### Phase 3: Gather Competitive Intelligence (Week 3)

**Goal**: Understand who you're competing against and where opportunities exist.

**Scripts to Run**:
```bash
# Collect auction insights
python3 scripts/intelligence/collect-auction-insights.py --customer-id 1297582970 --days 90
```

**Output Files**:
- `phase-3-competitive/auction-insights.yaml`

### Generate Campaign Plans (Week 4)

**Goal**: AI analyzes all intelligence data and generates campaign blueprints for each product line.

**Script to Run**:
```bash
# Generate campaign plans for all product lines
python3 scripts/intelligence/generate-campaign-plans.py --business skidsteercabs
```

**Output Files**:
- `recommendations/campaign-plans/pro-series-ssdna.yaml`
- `recommendations/campaign-plans/pro-series-ssc.yaml`
- `recommendations/campaign-plans/accessories.yaml`
- `recommendations/campaign-plans/replacement-doors-depco.yaml`
- etc. (one per product line)

### Review & Approve (Week 5)

**Goal**: Human reviews campaign plans and approves or requests changes.

**Actions**:
1. Review each campaign plan YAML file
2. Check keywords, ad copy, targeting, budget
3. Approve or request AI to make changes
4. Mark approved plans as `status: APPROVED`

### Build Campaigns (Week 6)

**Goal**: Use MCP mutation tools to create campaigns in Google Ads.

**Process**:
1. AI reads approved campaign plan
2. AI uses MCP tools to create campaign structure
3. AI creates ad groups, keywords, ads, extensions
4. Human reviews mutation plans
5. Human confirms and applies mutations
6. Campaign goes live!

## Priority Product Lines

Based on `product-lines.yaml`, these are ready to launch:

### 1. Pro-Series SSDNA (HIGHEST PRIORITY)
- ✅ 100% cost coverage
- ✅ $116K revenue (90 days)
- ✅ 25.8% margin (target: 25%)
- ✅ Ready for margin-based ROAS

### 2. Pro-Series SSC
- ✅ 100% cost coverage
- ✅ $77K revenue (90 days)
- ✅ 50.4% margin (target: 45%)
- ✅ Ready for margin-based ROAS

### 3. Accessories
- ⚠️ Need to verify cost coverage
- $51K revenue (90 days)
- High volume (227 orders)

## Next Immediate Steps

1. **Create intelligence collection scripts** (AI can help with this)
2. **Run Phase 1 scripts** to gather search behavior data
3. **Review Phase 1 data** to understand current performance
4. **Map search terms to product lines** to inform campaign structure
5. **Generate first campaign plan** for Pro-Series SSDNA

## Questions to Answer with Intelligence Data

### Phase 1 Questions
- What search terms convert best for each product line?
- Which states/regions have the highest ROAS?
- What days/hours have the best conversion rates?
- Do mobile or desktop users convert better?
- What ad copy resonates most with customers?

### Phase 2 Questions
- What is the average customer lifetime value?
- How many customers make repeat purchases?
- What products are frequently bought together?
- Can we identify high-value customer segments?

### Phase 3 Questions
- Who are our main competitors in the auction?
- Are we gaining or losing impression share?
- Where are the competitive gaps we can exploit?

## Success Metrics

After building campaigns, track:
- **ROAS (Margin-based)**: Target 5x minimum
- **Cost per Conversion**: Target <$50
- **Conversion Rate**: Target >3%
- **Impression Share**: Target >50%
- **Quality Score**: Target >7

## Need Help?

Ask the AI assistant to:
- Create intelligence collection scripts
- Run data analysis
- Generate campaign plans
- Review and optimize plans
- Build campaigns using MCP tools

