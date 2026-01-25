# Shopify Integration Setup

This guide explains how to set up Shopify integration for the Google Ads MCP Server.

## Overview

The Shopify integration allows the AI assistant to access your Shopify store data to:
- Analyze product performance
- Calculate true ROAS (matching Google Ads conversions to actual Shopify orders)
- Identify top-selling products and vendors
- Extract keywords from your product catalog
- Make data-driven advertising recommendations

## Setup Steps

### 1. Create Shopify Custom App

1. Log in to your Shopify admin panel
2. Go to **Settings** → **Apps and sales channels**
3. Click **Develop apps**
4. Click **Create an app**
5. Name it: "Google Ads MCP Integration"
6. Click **Create app**

### 2. Configure API Permissions

1. Click **Configure Admin API scopes**
2. Grant **read** access to:
   - `read_products` - Product catalog
   - `read_orders` - Order history
   - `read_inventory` - Inventory levels
   - `read_analytics` - Store analytics
3. Click **Save**

### 3. Install the App

1. Click **Install app**
2. Confirm the installation

### 4. Get Admin API Access Token

1. Click **API credentials** tab
2. Under **Admin API access token**, click **Reveal token once**
3. **Copy the token immediately** (you won't be able to see it again!)

### 5. Configure Environment Variables

Add these to your `.env` file or environment:

```bash
# Shopify Configuration
SHOPIFY_STORE_URL=your-store.myshopify.com
SHOPIFY_ACCESS_TOKEN=shpat_xxxxxxxxxxxxxxxxxxxxxxxxxxxxx
```

**Important**: 
- Replace `your-store` with your actual store name
- Replace `shpat_xxx...` with the Admin API access token you copied
- Keep the `.myshopify.com` domain

## Usage

The AI assistant can now call Shopify functions directly. Here are the available functions:

### Get Store Overview
```python
from ads_mcp.integrations.shopify import ShopifyClient, get_store_overview

client = ShopifyClient()
overview = get_store_overview(client, days_back=30)
client.close()
```

### Get Top Selling Products
```python
from ads_mcp.integrations.shopify import ShopifyClient
from ads_mcp.integrations.shopify.orders import get_orders_by_date_range, get_top_selling_products

client = ShopifyClient()
orders = get_orders_by_date_range(client, days_back=30)
top_products = get_top_selling_products(orders, top_n=10)
client.close()
```

### Get Vendor Performance
```python
from ads_mcp.integrations.shopify import ShopifyClient, get_vendor_performance

client = ShopifyClient()
vendors = get_vendor_performance(client, days_back=30)
client.close()
```

### Extract Keywords from Products
```python
from ads_mcp.integrations.shopify import ShopifyClient, get_products, extract_keywords_from_products

client = ShopifyClient()
products = get_products(client, limit=100)
keywords = extract_keywords_from_products(products)
client.close()
```

## What the AI Can Do

Once configured, the AI assistant can:

1. **Analyze Product Performance**
   - "What are my top-selling products in the last 30 days?"
   - "Which vendors are performing best?"
   - "What product types generate the most revenue?"

2. **Generate Keyword Ideas**
   - "Extract keywords from my Shopify product catalog"
   - "What keywords am I missing in Google Ads based on my products?"

3. **Calculate True ROAS**
   - "Match my Google Ads conversions to actual Shopify orders"
   - "What's my real ROAS for the Kubota campaign?"

4. **Optimize Ad Spend**
   - "Which products should I advertise more based on sales data?"
   - "What's the ROI for advertising this specific product?"

## Security Notes

- ✅ Store the access token in environment variables (never in code)
- ✅ Use read-only API permissions
- ✅ The token is scoped to your store only
- ✅ You can revoke access anytime in Shopify admin

## Troubleshooting

### "Shopify credentials not configured"
- Check that `SHOPIFY_STORE_URL` and `SHOPIFY_ACCESS_TOKEN` are set in your environment
- Verify the store URL format: `your-store.myshopify.com` (no https://)

### "Authentication failed"
- Verify the access token is correct
- Check that the custom app is installed
- Ensure API scopes are configured correctly

### "No data returned"
- Check that you have products/orders in your store
- Verify the date range (e.g., `days_back=30`)
- Check API rate limits (Shopify has rate limits per plan)

## Next Steps

After setup:
1. Ask the AI to analyze your store: "Give me a Shopify store overview"
2. Compare with Google Ads data: "How do my top Shopify products align with my Google Ads campaigns?"
3. Get recommendations: "What products should I advertise more based on Shopify sales?"

## API Rate Limits

Shopify has API rate limits based on your plan:
- **Shopify Basic**: 2 requests/second
- **Shopify**: 4 requests/second
- **Advanced/Plus**: Higher limits

The integration handles this automatically with proper timeouts.

