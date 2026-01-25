# Using Gross Margin for True ROAS Calculations

## Why Gross Margin Matters

Traditional ROAS (Return on Ad Spend) calculations use **revenue**, but this doesn't tell you if your ads are actually profitable. 

**The Problem with Revenue-Based ROAS:**
- Product sells for $100
- Ad spend: $50
- Revenue ROAS: 2.0x (looks good!)
- But if the product cost you $60... you lost $10!

**The Solution: Margin-Based ROAS:**
- Product sells for $100
- Product cost (COGS): $60
- Gross margin: $40
- Ad spend: $50
- Margin ROAS: 0.8x (unprofitable!)
- True profit: $40 - $50 = **-$10 loss**

## Key Metrics Explained

### 1. **Revenue**
Total sales price (what customer pays)

### 2. **Cost (COGS)**
Cost of Goods Sold - what you paid for the product

### 3. **Gross Margin**
```
Gross Margin = Revenue - COGS
```
This is your profit BEFORE ad spend

### 4. **ROAS (Revenue)**
```
ROAS (Revenue) = Revenue / Ad Spend
```
Traditional metric - doesn't account for product costs

### 5. **ROAS (Margin)** ⭐ **Use This!**
```
ROAS (Margin) = Gross Margin / Ad Spend
```
True profitability metric - tells you if ads are profitable

### 6. **ROI**
```
ROI = (Gross Margin - Ad Spend) / Ad Spend × 100
```
Percentage return on your ad investment

### 7. **Profit After Ads**
```
Profit = Gross Margin - Ad Spend
```
Actual dollars you made (or lost) after paying for ads

## Profitability Thresholds

### ROAS (Margin) Targets:

| ROAS (Margin) | Meaning | Action |
|---------------|---------|--------|
| **> 3.0x** | Highly profitable | Increase ad spend aggressively |
| **1.5 - 3.0x** | Profitable | Maintain or increase ad spend |
| **1.0 - 1.5x** | Barely profitable | Optimize or reduce ad spend |
| **< 1.0x** | **LOSING MONEY** | Stop advertising immediately |

### Example Scenarios:

#### Scenario 1: High-Margin Product (Profitable)
```
Revenue: $2,400 (Kubota cab enclosure)
Cost: $1,200 (50% margin)
Gross Margin: $1,200
Ad Spend: $300
ROAS (Margin): 4.0x ✅
Profit: $900
Action: INCREASE bids!
```

#### Scenario 2: Low-Margin Product (Unprofitable)
```
Revenue: $500
Cost: $450 (10% margin)
Gross Margin: $50
Ad Spend: $100
ROAS (Margin): 0.5x ❌
Profit: -$50 (LOSS)
Action: STOP advertising!
```

#### Scenario 3: Medium-Margin Product (Marginal)
```
Revenue: $800
Cost: $500 (37.5% margin)
Gross Margin: $300
Ad Spend: $250
ROAS (Margin): 1.2x ⚠️
Profit: $50
Action: Optimize or reduce spend
```

## How Shopify Integration Uses This

All Shopify analytics functions now calculate gross margin:

### 1. **Order Metrics**
```python
metrics = calculate_order_metrics(orders)
# Returns:
{
    "total_revenue": 10000.00,
    "total_cost": 6000.00,
    "gross_margin": 4000.00,
    "gross_margin_percent": 40.00,
    "average_order_margin": 133.33
}
```

### 2. **Top Selling Products**
```python
top_products = get_top_selling_products(orders, top_n=10, sort_by="margin")
# Sorted by gross margin (most profitable first)
# Each product includes:
{
    "title": "Kubota Cab Enclosure",
    "total_revenue": 2400.00,
    "total_cost": 1200.00,
    "gross_margin": 1200.00,
    "margin_percent": 50.00
}
```

### 3. **Product ROI**
```python
roi = calculate_product_roi(client, product_id=123, ad_spend=300)
# Returns:
{
    "revenue": 2400.00,
    "cost": 1200.00,
    "gross_margin": 1200.00,
    "ad_spend": 300.00,
    "profit_after_ads": 900.00,
    "roas_margin": 4.0,
    "roi_percent": 300.0,
    "is_profitable": True,
    "recommendation": "Increase ad spend"
}
```

### 4. **Vendor Performance**
```python
vendors = get_vendor_performance(client, days_back=30)
# Sorted by gross margin
# Shows which brands are most profitable
```

### 5. **Product Type Performance**
```python
types = get_product_type_performance(client, days_back=30)
# Sorted by gross margin
# Shows which categories are most profitable
```

## Setting Up Product Costs in Shopify

For accurate margin calculations, you need product costs configured in Shopify:

1. Go to **Products** in Shopify admin
2. Edit a product
3. Scroll to **Pricing** section
4. Enter **Cost per item** (your COGS)
5. Save

The Shopify integration will automatically use these costs to calculate margins.

## AI Recommendations

When you ask the AI for recommendations, it will use gross margin to:

1. **Identify profitable products** to advertise more
2. **Flag unprofitable products** to stop advertising
3. **Calculate true ROAS** for campaigns
4. **Recommend bid adjustments** based on profitability
5. **Prioritize high-margin products** in keyword selection

## Example AI Queries

- "Which products are profitable to advertise based on gross margin?"
- "Calculate true ROAS for my Google Ads campaigns using Shopify margin data"
- "What's my actual profit after ad spend for Kubota products?"
- "Which vendors have the best margins and should I advertise more?"
- "Am I losing money on any products I'm currently advertising?"

## Summary

✅ **Use ROAS (Margin)** instead of ROAS (Revenue)  
✅ **Target > 1.5x margin ROAS** for profitability  
✅ **Configure product costs** in Shopify  
✅ **Let AI analyze** margin data for recommendations  
✅ **Stop advertising** products with < 1.0x margin ROAS  

This approach ensures you're making data-driven decisions based on **actual profitability**, not just revenue!

