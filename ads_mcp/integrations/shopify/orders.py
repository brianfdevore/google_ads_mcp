"""Shopify order operations.

This module provides functions for accessing Shopify order data.
"""

from typing import Any, Dict, List, Optional
from datetime import datetime, timedelta
from .client import ShopifyClient


def get_orders(
    client: ShopifyClient,
    limit: Optional[int] = None,
    status: str = "any",
    created_at_min: Optional[str] = None,
    created_at_max: Optional[str] = None,
    financial_status: Optional[str] = None
) -> List[Dict[str, Any]]:
    """Get orders from Shopify.

    CRITICAL: Shopify's /orders.json endpoint has a default 60-day limit!
    To get ALL orders, we must use the undocumented trick of passing limit=250
    without any other parameters, then paginate through ALL results.

    Note: Shopify's REST API pagination with page_info doesn't support filter parameters.
    We fetch all orders and filter client-side.

    Args:
        client: ShopifyClient instance
        limit: Maximum number of orders to return
        status: Order status (open, closed, cancelled, any)
        created_at_min: Minimum creation date (ISO 8601 format)
        created_at_max: Maximum creation date (ISO 8601 format)
        financial_status: Financial status filter (paid, pending, refunded, etc.)

    Returns:
        List of order dictionaries
    """
    # CRITICAL: Use get_all_orders() to fetch orders across all statuses
    # The /orders.json endpoint defaults to status=open, missing 99% of orders!
    all_orders = client.get_all_orders()

    # Filter client-side
    filtered_orders = []
    for order in all_orders:
        # Apply status filter
        if status != "any" and order.get("status") != status:
            continue

        # Apply date filters
        created_at = order.get("created_at")
        if created_at:
            if created_at_min and created_at < created_at_min:
                continue
            if created_at_max and created_at > created_at_max:
                continue

        # Apply financial status filter
        if financial_status and order.get("financial_status") != financial_status:
            continue

        filtered_orders.append(order)

    # Apply limit
    if limit:
        filtered_orders = filtered_orders[:limit]

    return filtered_orders


def get_order(client: ShopifyClient, order_id: int) -> Dict[str, Any]:
    """Get a single order by ID.
    
    Args:
        client: ShopifyClient instance
        order_id: Shopify order ID
        
    Returns:
        Order dictionary
    """
    response = client.get(f"/orders/{order_id}.json")
    return response.get("order", {})


def get_orders_by_date_range(
    client: ShopifyClient,
    days_back: int = 30,
    status: str = "any"
) -> List[Dict[str, Any]]:
    """Get orders from the last N days.
    
    Args:
        client: ShopifyClient instance
        days_back: Number of days to look back
        status: Order status filter
        
    Returns:
        List of order dictionaries
    """
    end_date = datetime.now()
    start_date = end_date - timedelta(days=days_back)
    
    created_at_min = start_date.isoformat()
    created_at_max = end_date.isoformat()
    
    return get_orders(
        client,
        status=status,
        created_at_min=created_at_min,
        created_at_max=created_at_max
    )


def calculate_order_metrics(orders: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Calculate metrics from orders including gross margin.

    This function calculates both revenue and gross margin metrics.
    Gross margin = Revenue - Cost of Goods Sold (COGS)

    For accurate ROAS calculations, use gross_margin instead of revenue
    to determine if ad spend is profitable.

    Args:
        orders: List of order dictionaries

    Returns:
        Dictionary with order metrics including:
        - total_orders: Number of orders
        - total_revenue: Total revenue (including tax/shipping)
        - total_cost: Total COGS from product costs
        - gross_margin: Revenue - COGS (profit before ad spend)
        - gross_margin_percent: Margin as % of revenue
        - total_items_sold: Total items sold
        - average_order_value: Average revenue per order
        - average_order_margin: Average gross margin per order
    """
    total_orders = len(orders)

    # Revenue and cost calculations
    total_revenue = 0
    total_cost = 0
    total_items = 0

    for order in orders:
        # Total price includes tax and shipping
        total_price = order.get("total_price", "0")
        try:
            total_revenue += float(total_price)
        except (ValueError, TypeError):
            pass

        # Calculate cost from line items
        line_items = order.get("line_items", [])
        for item in line_items:
            quantity = item.get("quantity", 0)
            total_items += quantity

            # Get product cost (COGS per unit)
            # Shopify stores this in different places depending on setup
            cost_per_unit = 0

            # Try line item price (for cost tracking)
            if "price" in item and "compare_at_price" in item:
                # Some stores use compare_at_price for cost
                try:
                    cost_per_unit = float(item.get("cost", 0))
                except (ValueError, TypeError):
                    pass

            # If cost is directly on line item (Shopify Plus feature)
            if cost_per_unit == 0 and "cost" in item:
                try:
                    cost_per_unit = float(item.get("cost", 0))
                except (ValueError, TypeError):
                    pass

            total_cost += quantity * cost_per_unit

    # Calculate margins
    gross_margin = total_revenue - total_cost
    gross_margin_percent = (gross_margin / total_revenue * 100) if total_revenue > 0 else 0

    # Averages
    aov = total_revenue / total_orders if total_orders > 0 else 0
    avg_margin = gross_margin / total_orders if total_orders > 0 else 0
    avg_items = total_items / total_orders if total_orders > 0 else 0

    return {
        "total_orders": total_orders,
        "total_revenue": round(total_revenue, 2),
        "total_cost": round(total_cost, 2),
        "gross_margin": round(gross_margin, 2),
        "gross_margin_percent": round(gross_margin_percent, 2),
        "average_order_value": round(aov, 2),
        "average_order_margin": round(avg_margin, 2),
        "total_items_sold": total_items,
        "average_items_per_order": round(avg_items, 2)
    }


def get_top_selling_products(
    orders: List[Dict[str, Any]],
    top_n: int = 10,
    sort_by: str = "margin"
) -> List[Dict[str, Any]]:
    """Get top selling products from orders.

    Args:
        orders: List of order dictionaries
        top_n: Number of top products to return
        sort_by: Sort by 'margin' (default), 'revenue', or 'quantity'

    Returns:
        List of top products with sales data including gross margin
    """
    product_sales = {}

    for order in orders:
        for item in order.get("line_items", []):
            product_id = item.get("product_id")
            if not product_id:
                continue

            if product_id not in product_sales:
                product_sales[product_id] = {
                    "product_id": product_id,
                    "title": item.get("title", "Unknown"),
                    "sku": item.get("sku", ""),
                    "quantity_sold": 0,
                    "total_revenue": 0,
                    "total_cost": 0,
                    "gross_margin": 0,
                    "orders_count": 0
                }

            quantity = item.get("quantity", 0)
            price = float(item.get("price", 0))

            # Get product cost
            cost_per_unit = 0
            if "cost" in item:
                try:
                    cost_per_unit = float(item.get("cost", 0))
                except (ValueError, TypeError):
                    pass

            revenue = quantity * price
            cost = quantity * cost_per_unit
            margin = revenue - cost

            product_sales[product_id]["quantity_sold"] += quantity
            product_sales[product_id]["total_revenue"] += revenue
            product_sales[product_id]["total_cost"] += cost
            product_sales[product_id]["gross_margin"] += margin
            product_sales[product_id]["orders_count"] += 1

    # Calculate margin percentage for each product
    for product in product_sales.values():
        if product["total_revenue"] > 0:
            product["margin_percent"] = round(
                (product["gross_margin"] / product["total_revenue"]) * 100, 2
            )
        else:
            product["margin_percent"] = 0

        # Round values
        product["total_revenue"] = round(product["total_revenue"], 2)
        product["total_cost"] = round(product["total_cost"], 2)
        product["gross_margin"] = round(product["gross_margin"], 2)

    # Sort by specified metric
    sort_key = {
        "margin": lambda x: x["gross_margin"],
        "revenue": lambda x: x["total_revenue"],
        "quantity": lambda x: x["quantity_sold"]
    }.get(sort_by, lambda x: x["gross_margin"])

    sorted_products = sorted(
        product_sales.values(),
        key=sort_key,
        reverse=True
    )

    return sorted_products[:top_n]


def match_orders_to_utm_source(
    orders: List[Dict[str, Any]],
    utm_source: str = "google"
) -> List[Dict[str, Any]]:
    """Filter orders by UTM source (e.g., Google Ads).
    
    Args:
        orders: List of order dictionaries
        utm_source: UTM source to filter by
        
    Returns:
        List of orders from the specified source
    """
    matched_orders = []
    
    for order in orders:
        # Check landing_site_ref or source_name
        landing_site = order.get("landing_site_ref", "")
        source_name = order.get("source_name", "")
        
        if utm_source.lower() in landing_site.lower() or utm_source.lower() in source_name.lower():
            matched_orders.append(order)
    
    return matched_orders

