"""Shopify analytics and reporting.

This module provides analytics functions combining product and order data.
"""

from typing import Any, Dict, List, Optional
from datetime import datetime, timedelta
import time
from .client import ShopifyClient
from .products import get_products, get_product
from .orders import get_orders_by_date_range, calculate_order_metrics, get_top_selling_products
from .inventory import build_variant_cost_map, enrich_orders_with_costs


def get_store_overview(
    client: ShopifyClient,
    days_back: int = 30
) -> Dict[str, Any]:
    """Get comprehensive store overview with cost data.

    Args:
        client: ShopifyClient instance
        days_back: Number of days to analyze

    Returns:
        Dictionary with store overview metrics including gross margin
    """
    # Get products (needed for cost mapping)
    products = get_products(client, status="active")

    # Get recent orders
    orders = get_orders_by_date_range(client, days_back=days_back)

    # Enrich orders with cost data from inventory items
    orders = enrich_orders_with_costs(client, orders, products)

    # Calculate metrics (now includes cost/margin data)
    order_metrics = calculate_order_metrics(orders)
    top_products = get_top_selling_products(orders, top_n=10, sort_by="margin")

    # Product stats
    total_products = len(products)
    vendors = set(p.get("vendor", "Unknown") for p in products)
    product_types = set(p.get("product_type", "Unknown") for p in products)

    return {
        "period": f"Last {days_back} days",
        "products": {
            "total_active": total_products,
            "vendors_count": len(vendors),
            "product_types_count": len(product_types)
        },
        "orders": order_metrics,
        "top_selling_products": top_products
    }


def calculate_product_roi(
    client: ShopifyClient,
    product_id: int,
    ad_spend: float,
    days_back: int = 30
) -> Dict[str, Any]:
    """Calculate ROI for a specific product using gross margin.

    This function calculates true profitability by using gross margin
    (revenue - COGS) instead of just revenue. This tells you if the
    ad spend is actually profitable.

    Key metrics:
    - ROAS (Revenue): Revenue / Ad Spend (traditional metric)
    - ROAS (Margin): Gross Margin / Ad Spend (profitability metric)
    - ROI: (Gross Margin - Ad Spend) / Ad Spend * 100
    - Profit: Gross Margin - Ad Spend (actual profit after ads)

    Args:
        client: ShopifyClient instance
        product_id: Shopify product ID
        ad_spend: Amount spent on ads for this product
        days_back: Number of days to analyze

    Returns:
        Dictionary with ROI metrics based on gross margin
    """
    # Get product details
    product = get_product(client, product_id)

    # Get orders
    orders = get_orders_by_date_range(client, days_back=days_back)

    # Calculate revenue, cost, and margin from this product
    revenue = 0
    cost = 0
    units_sold = 0

    for order in orders:
        for item in order.get("line_items", []):
            if item.get("product_id") == product_id:
                quantity = item.get("quantity", 0)
                price = float(item.get("price", 0))

                # Get product cost
                cost_per_unit = 0
                if "cost" in item:
                    try:
                        cost_per_unit = float(item.get("cost", 0))
                    except (ValueError, TypeError):
                        pass

                revenue += quantity * price
                cost += quantity * cost_per_unit
                units_sold += quantity

    # Calculate gross margin
    gross_margin = revenue - cost
    margin_percent = (gross_margin / revenue * 100) if revenue > 0 else 0

    # Calculate ROI based on gross margin (true profitability)
    roi = ((gross_margin - ad_spend) / ad_spend * 100) if ad_spend > 0 else 0

    # Calculate ROAS (both revenue and margin based)
    roas_revenue = (revenue / ad_spend) if ad_spend > 0 else 0
    roas_margin = (gross_margin / ad_spend) if ad_spend > 0 else 0

    # True profit after ad spend
    profit = gross_margin - ad_spend

    # Determine if profitable
    is_profitable = profit > 0

    return {
        "product_id": product_id,
        "product_title": product.get("title", "Unknown"),
        "period_days": days_back,
        "units_sold": units_sold,
        "revenue": round(revenue, 2),
        "cost": round(cost, 2),
        "gross_margin": round(gross_margin, 2),
        "margin_percent": round(margin_percent, 2),
        "ad_spend": round(ad_spend, 2),
        "profit_after_ads": round(profit, 2),
        "roi_percent": round(roi, 2),
        "roas_revenue": round(roas_revenue, 2),
        "roas_margin": round(roas_margin, 2),
        "is_profitable": is_profitable,
        "recommendation": "Increase ad spend" if roas_margin > 3 else
                         "Maintain ad spend" if roas_margin > 1.5 else
                         "Reduce ad spend" if roas_margin > 1 else
                         "Stop advertising - not profitable"
    }


def get_vendor_performance(
    client: ShopifyClient,
    days_back: int = 30
) -> List[Dict[str, Any]]:
    """Get performance metrics by vendor.
    
    Args:
        client: ShopifyClient instance
        days_back: Number of days to analyze
        
    Returns:
        List of vendor performance dictionaries
    """
    # Get products
    products = get_products(client, status="active")
    
    # Get orders
    orders = get_orders_by_date_range(client, days_back=days_back)
    
    # Build vendor map
    vendor_products = {}
    for product in products:
        vendor = product.get("vendor", "Unknown")
        if vendor not in vendor_products:
            vendor_products[vendor] = []
        vendor_products[vendor].append(product.get("id"))
    
    # Calculate sales by vendor
    vendor_sales = {}
    for vendor, product_ids in vendor_products.items():
        vendor_sales[vendor] = {
            "vendor": vendor,
            "products_count": len(product_ids),
            "units_sold": 0,
            "revenue": 0,
            "cost": 0,
            "gross_margin": 0,
            "orders_count": 0
        }

    for order in orders:
        for item in order.get("line_items", []):
            product_id = item.get("product_id")

            # Find vendor for this product
            for vendor, product_ids in vendor_products.items():
                if product_id in product_ids:
                    quantity = item.get("quantity", 0)
                    price = float(item.get("price", 0))

                    # Get cost
                    cost_per_unit = 0
                    if "cost" in item:
                        try:
                            cost_per_unit = float(item.get("cost", 0))
                        except (ValueError, TypeError):
                            pass

                    revenue = quantity * price
                    cost = quantity * cost_per_unit

                    vendor_sales[vendor]["units_sold"] += quantity
                    vendor_sales[vendor]["revenue"] += revenue
                    vendor_sales[vendor]["cost"] += cost
                    vendor_sales[vendor]["gross_margin"] += (revenue - cost)
                    vendor_sales[vendor]["orders_count"] += 1
                    break

    # Calculate margin percentages and round values
    for vendor_data in vendor_sales.values():
        if vendor_data["revenue"] > 0:
            vendor_data["margin_percent"] = round(
                (vendor_data["gross_margin"] / vendor_data["revenue"]) * 100, 2
            )
        else:
            vendor_data["margin_percent"] = 0

        vendor_data["revenue"] = round(vendor_data["revenue"], 2)
        vendor_data["cost"] = round(vendor_data["cost"], 2)
        vendor_data["gross_margin"] = round(vendor_data["gross_margin"], 2)

    # Sort by gross margin (profitability)
    sorted_vendors = sorted(
        vendor_sales.values(),
        key=lambda x: x["gross_margin"],
        reverse=True
    )

    return sorted_vendors


def get_product_type_performance(
    client: ShopifyClient,
    days_back: int = 30
) -> List[Dict[str, Any]]:
    """Get performance metrics by product type.
    
    Args:
        client: ShopifyClient instance
        days_back: Number of days to analyze
        
    Returns:
        List of product type performance dictionaries
    """
    # Get products
    products = get_products(client, status="active")
    
    # Get orders
    orders = get_orders_by_date_range(client, days_back=days_back)
    
    # Build product type map
    type_products = {}
    for product in products:
        ptype = product.get("product_type", "Unknown")
        if ptype not in type_products:
            type_products[ptype] = []
        type_products[ptype].append(product.get("id"))
    
    # Calculate sales by product type
    type_sales = {}
    for ptype, product_ids in type_products.items():
        type_sales[ptype] = {
            "product_type": ptype,
            "products_count": len(product_ids),
            "units_sold": 0,
            "revenue": 0,
            "cost": 0,
            "gross_margin": 0
        }

    for order in orders:
        for item in order.get("line_items", []):
            product_id = item.get("product_id")

            # Find product type
            for ptype, product_ids in type_products.items():
                if product_id in product_ids:
                    quantity = item.get("quantity", 0)
                    price = float(item.get("price", 0))

                    # Get cost
                    cost_per_unit = 0
                    if "cost" in item:
                        try:
                            cost_per_unit = float(item.get("cost", 0))
                        except (ValueError, TypeError):
                            pass

                    revenue = quantity * price
                    cost = quantity * cost_per_unit

                    type_sales[ptype]["units_sold"] += quantity
                    type_sales[ptype]["revenue"] += revenue
                    type_sales[ptype]["cost"] += cost
                    type_sales[ptype]["gross_margin"] += (revenue - cost)
                    break

    # Calculate margin percentages and round values
    for type_data in type_sales.values():
        if type_data["revenue"] > 0:
            type_data["margin_percent"] = round(
                (type_data["gross_margin"] / type_data["revenue"]) * 100, 2
            )
        else:
            type_data["margin_percent"] = 0

        type_data["revenue"] = round(type_data["revenue"], 2)
        type_data["cost"] = round(type_data["cost"], 2)
        type_data["gross_margin"] = round(type_data["gross_margin"], 2)

    # Sort by gross margin (profitability)
    sorted_types = sorted(
        type_sales.values(),
        key=lambda x: x["gross_margin"],
        reverse=True
    )

    return sorted_types


def analyze_product_lines_by_tag(
    client: ShopifyClient,
    product_line_tags: Dict[str, Dict[str, Any]],
    days_back: int = 90
) -> Dict[str, Dict[str, Any]]:
    """Analyze product lines organized by Shopify tags with accurate COGS calculation.

    This function properly handles cost data retrieval with retry logic to avoid
    API rate limiting issues that can cause incomplete COGS calculations.

    Args:
        client: ShopifyClient instance
        product_line_tags: Dictionary mapping tag names to product line info
            Example: {
                'pro-series-kit-ssdna': {
                    'name': 'Pro-Series Enclosure Kits (SSDNA)',
                    'target_margin': 25,
                    'priority': 1
                }
            }
        days_back: Number of days to analyze (default: 90)

    Returns:
        Dictionary mapping tag names to performance metrics including:
        - products: Number of products with this tag
        - variants: Total number of variants
        - variants_with_cost: Number of variants with cost data
        - cost_coverage_pct: Percentage of variants with cost data
        - orders: Number of orders containing these products
        - revenue: Total revenue
        - cogs: Total cost of goods sold
        - gross_margin: Revenue - COGS
        - margin_pct: Gross margin percentage
        - units_sold: Total units sold
    """
    # Get all active products
    all_products = get_products(client, status='active')

    # Get ALL orders (using get_all_orders to avoid status=open bug)
    all_orders = client.get_all_orders()

    # Filter for date range
    cutoff_date = (datetime.now() - timedelta(days=days_back)).isoformat()
    recent_orders = [
        o for o in all_orders
        if o.get('created_at', '') >= cutoff_date and float(o.get('total_price', 0)) > 0
    ]

    results = {}

    # Analyze each product line
    for tag, info in product_line_tags.items():
        # Find products with this tag
        tagged_products = []
        for product in all_products:
            product_tags = [t.strip().lower() for t in product.get('tags', '').split(',') if t.strip()]
            if tag.lower() in product_tags:
                tagged_products.append(product)

        # Build variant ID to cost mapping WITH RETRY LOGIC (critical fix!)
        variant_cost_map = {}
        variant_ids = set()

        for product in tagged_products:
            for variant in product.get('variants', []):
                variant_id = variant['id']
                variant_ids.add(variant_id)

                inventory_item_id = variant.get('inventory_item_id')
                if inventory_item_id:
                    # Retry up to 3 times to handle API rate limiting
                    for attempt in range(3):
                        try:
                            inv_item = client.get(f'/inventory_items/{inventory_item_id}.json')
                            cost = inv_item.get('inventory_item', {}).get('cost')
                            if cost and float(cost) > 0:
                                variant_cost_map[variant_id] = float(cost)
                                break
                        except Exception:
                            if attempt < 2:
                                time.sleep(0.5)  # Wait before retry

        # Calculate cost coverage
        cost_coverage_pct = (len(variant_cost_map) / len(variant_ids) * 100) if len(variant_ids) > 0 else 0

        # Analyze sales using the variant_cost_map
        revenue = 0
        cogs = 0
        units_sold = 0
        order_count = 0

        for order in recent_orders:
            order_has_product = False
            for item in order.get('line_items', []):
                variant_id = item.get('variant_id')
                if variant_id in variant_ids:
                    if not order_has_product:
                        order_count += 1
                        order_has_product = True

                    quantity = item.get('quantity', 0)
                    price = float(item.get('price', 0))
                    revenue += price * quantity
                    units_sold += quantity

                    # Get cost from map (critical: use pre-built map, not nested loop!)
                    item_cost = variant_cost_map.get(variant_id, 0)
                    cogs += item_cost * quantity

        # Calculate metrics
        gross_margin = revenue - cogs
        margin_pct = (gross_margin / revenue * 100) if revenue > 0 else 0

        results[tag] = {
            'name': info.get('name', tag),
            'priority': info.get('priority', 999),
            'target_margin': info.get('target_margin', 0),
            'products': len(tagged_products),
            'variants': len(variant_ids),
            'variants_with_cost': len(variant_cost_map),
            'cost_coverage_pct': round(cost_coverage_pct, 1),
            'orders': order_count,
            'revenue': round(revenue, 2),
            'cogs': round(cogs, 2),
            'gross_margin': round(gross_margin, 2),
            'margin_pct': round(margin_pct, 1),
            'units_sold': units_sold
        }

    return results

