"""Shopify integration for Google Ads MCP Server.

This package provides Python functions to access Shopify store data:
- Products and inventory
- Orders and sales
- Analytics and metrics
- Vendor and product type performance

This enables true ROAS calculations and product-level optimization.

Usage:
    from ads_mcp.integrations.shopify import ShopifyClient
    from ads_mcp.integrations.shopify.analytics import get_store_overview

    client = ShopifyClient()
    overview = get_store_overview(client, days_back=30)
    client.close()
"""

from .client import ShopifyClient
from .products import (
    get_products,
    get_product,
    get_product_summary,
    extract_keywords_from_products
)
from .orders import (
    get_orders,
    get_orders_by_date_range,
    calculate_order_metrics,
    get_top_selling_products,
    match_orders_to_utm_source
)
from .inventory import (
    get_inventory_item,
    get_inventory_items,
    build_variant_cost_map,
    enrich_orders_with_costs
)
from .analytics import (
    get_store_overview,
    calculate_product_roi,
    get_vendor_performance,
    get_product_type_performance,
    analyze_product_lines_by_tag
)

__all__ = [
    # Client
    "ShopifyClient",

    # Products
    "get_products",
    "get_product",
    "get_product_summary",
    "extract_keywords_from_products",

    # Orders
    "get_orders",
    "get_orders_by_date_range",
    "calculate_order_metrics",
    "get_top_selling_products",
    "match_orders_to_utm_source",

    # Inventory
    "get_inventory_item",
    "get_inventory_items",
    "build_variant_cost_map",
    "enrich_orders_with_costs",

    # Analytics
    "get_store_overview",
    "calculate_product_roi",
    "get_vendor_performance",
    "get_product_type_performance",
    "analyze_product_lines_by_tag"
]

