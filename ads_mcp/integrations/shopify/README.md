# Shopify Integration

Python library for accessing Shopify store data to enhance Google Ads marketing intelligence.

## Installation

The Shopify integration requires the `httpx` library:

```bash
pip install httpx
```

Or add to your `pyproject.toml`:

```toml
[project.dependencies]
httpx = "^0.27.0"
```

## Configuration

Set environment variables:

```bash
export SHOPIFY_STORE_URL="your-store.myshopify.com"
export SHOPIFY_ACCESS_TOKEN="shpat_xxxxxxxxxxxxxxxxxxxxxxxxxxxxx"
```

See [docs/guides/shopify-setup.md](../../../docs/guides/shopify-setup.md) for detailed setup instructions.

## Quick Start

```python
from ads_mcp.integrations.shopify import ShopifyClient, get_store_overview

# Create client (reads from environment variables)
client = ShopifyClient()

# Get store overview
overview = get_store_overview(client, days_back=30)
print(f"Total orders: {overview['orders']['total_orders']}")
print(f"Revenue: ${overview['orders']['total_revenue']}")

# Always close the client
client.close()

# Or use context manager
with ShopifyClient() as client:
    overview = get_store_overview(client, days_back=30)
```

## Available Modules

### `client.py`
Core Shopify API client with HTTP request handling.

### `products.py`
Product-related functions:
- `get_products()` - Get product catalog
- `get_product()` - Get single product
- `get_product_summary()` - Product statistics
- `extract_keywords_from_products()` - Extract keywords for ads

### `orders.py`
Order-related functions:
- `get_orders()` - Get orders with filters
- `get_orders_by_date_range()` - Get orders for date range
- `calculate_order_metrics()` - Calculate revenue, AOV, etc.
- `get_top_selling_products()` - Identify best sellers
- `match_orders_to_utm_source()` - Filter by traffic source

### `analytics.py`
Analytics and reporting:
- `get_store_overview()` - Comprehensive store summary
- `calculate_product_roi()` - ROI for specific product
- `get_vendor_performance()` - Performance by vendor/brand
- `get_product_type_performance()` - Performance by category
- `analyze_product_lines_by_tag()` - Analyze product lines organized by Shopify tags

## Example Use Cases

### 1. Find Top Sellers
```python
from ads_mcp.integrations.shopify import ShopifyClient
from ads_mcp.integrations.shopify.orders import get_orders_by_date_range, get_top_selling_products

with ShopifyClient() as client:
    orders = get_orders_by_date_range(client, days_back=30)
    top_products = get_top_selling_products(orders, top_n=10)
    
    for product in top_products:
        print(f"{product['title']}: ${product['total_revenue']:.2f}")
```

### 2. Analyze Vendor Performance
```python
from ads_mcp.integrations.shopify import ShopifyClient, get_vendor_performance

with ShopifyClient() as client:
    vendors = get_vendor_performance(client, days_back=30)
    
    for vendor in vendors:
        print(f"{vendor['vendor']}: {vendor['units_sold']} units, ${vendor['revenue']:.2f}")
```

### 3. Extract Keywords for Google Ads
```python
from ads_mcp.integrations.shopify import ShopifyClient, get_products, extract_keywords_from_products

with ShopifyClient() as client:
    products = get_products(client, limit=100)
    keywords = extract_keywords_from_products(products)
    
    print(f"Found {len(keywords)} potential keywords:")
    for keyword in keywords[:20]:
        print(f"  - {keyword}")
```

### 4. Calculate Product ROI
```python
from ads_mcp.integrations.shopify import ShopifyClient, calculate_product_roi

with ShopifyClient() as client:
    # Product ID from Shopify, ad spend from Google Ads
    roi = calculate_product_roi(
        client,
        product_id=1234567890,
        ad_spend=500.00,
        days_back=30
    )

    print(f"Product: {roi['product_title']}")
    print(f"Revenue: ${roi['revenue']:.2f}")
    print(f"Ad Spend: ${roi['ad_spend']:.2f}")
    print(f"ROAS: {roi['roas']:.2f}x")
    print(f"ROI: {roi['roi_percent']:.1f}%")
```

### 5. Analyze Product Lines by Tag
```python
from ads_mcp.integrations.shopify import ShopifyClient, analyze_product_lines_by_tag

# Define product lines with their Shopify tags
product_lines = {
    'pro-series-kit-ssdna': {
        'name': 'Pro-Series Enclosure Kits (SSDNA)',
        'target_margin': 25,
        'priority': 1
    },
    'pro-series-kit-ssc': {
        'name': 'Pro-Series Enclosure Kits (SSC)',
        'target_margin': 45,
        'priority': 2
    }
}

with ShopifyClient() as client:
    results = analyze_product_lines_by_tag(
        client=client,
        product_line_tags=product_lines,
        days_back=90
    )

    for tag, data in results.items():
        print(f"\n{data['name']}")
        print(f"  Revenue: ${data['revenue']:,.2f}")
        print(f"  COGS: ${data['cogs']:,.2f}")
        print(f"  Margin: {data['margin_pct']}% (target: {data['target_margin']}%)")
        print(f"  Cost Coverage: {data['cost_coverage_pct']}%")
```

**Note:** This function includes critical bug fixes:
- Uses `get_all_orders()` to fetch ALL orders (not just `status=open`)
- Implements retry logic for cost data retrieval to avoid API rate limiting
- Pre-builds variant-to-cost map for accurate COGS calculation

## Error Handling

```python
from ads_mcp.integrations.shopify import ShopifyClient
import httpx

try:
    client = ShopifyClient()
    overview = get_store_overview(client, days_back=30)
except ValueError as e:
    print(f"Configuration error: {e}")
except httpx.HTTPError as e:
    print(f"API error: {e}")
finally:
    if 'client' in locals():
        client.close()
```

## API Reference

See individual module docstrings for detailed API documentation:
- `client.py` - ShopifyClient class
- `products.py` - Product functions
- `orders.py` - Order functions
- `analytics.py` - Analytics functions

