"""Shopify product operations.

This module provides functions for accessing Shopify product data.
"""

from typing import Any, Dict, List, Optional
from .client import ShopifyClient


def get_products(
    client: ShopifyClient,
    limit: Optional[int] = None,
    status: str = "active",
    vendor: Optional[str] = None,
    product_type: Optional[str] = None
) -> List[Dict[str, Any]]:
    """Get products from Shopify.

    Args:
        client: ShopifyClient instance
        limit: Maximum number of products to return (None = all)
        status: Product status (active, archived, draft)
        vendor: Filter by vendor
        product_type: Filter by product type

    Returns:
        List of product dictionaries
    """
    # Note: Don't use status filter with since_id pagination as it causes issues
    # Instead, fetch all products and filter after
    params = {}

    if vendor:
        params["vendor"] = vendor
    if product_type:
        params["product_type"] = product_type

    # Get all products without status filter (for proper pagination)
    all_products = client.get_paginated("/products.json", params=params, max_results=None)

    # Filter by status after fetching
    if status:
        all_products = [p for p in all_products if p.get("status") == status]

    # Apply limit if specified
    if limit:
        all_products = all_products[:limit]

    return all_products


def get_product(client: ShopifyClient, product_id: int) -> Dict[str, Any]:
    """Get a single product by ID.
    
    Args:
        client: ShopifyClient instance
        product_id: Shopify product ID
        
    Returns:
        Product dictionary
    """
    response = client.get(f"/products/{product_id}.json")
    return response.get("product", {})


def get_product_variants(client: ShopifyClient, product_id: int) -> List[Dict[str, Any]]:
    """Get variants for a product.
    
    Args:
        client: ShopifyClient instance
        product_id: Shopify product ID
        
    Returns:
        List of variant dictionaries
    """
    response = client.get(f"/products/{product_id}/variants.json")
    return response.get("variants", [])


def get_inventory_levels(
    client: ShopifyClient,
    location_ids: Optional[List[int]] = None,
    inventory_item_ids: Optional[List[int]] = None
) -> List[Dict[str, Any]]:
    """Get inventory levels.
    
    Args:
        client: ShopifyClient instance
        location_ids: Filter by location IDs
        inventory_item_ids: Filter by inventory item IDs
        
    Returns:
        List of inventory level dictionaries
    """
    params = {}
    
    if location_ids:
        params["location_ids"] = ",".join(map(str, location_ids))
    if inventory_item_ids:
        params["inventory_item_ids"] = ",".join(map(str, inventory_item_ids))
    
    response = client.get("/inventory_levels.json", params=params)
    return response.get("inventory_levels", [])


def get_product_summary(client: ShopifyClient, limit: Optional[int] = None) -> Dict[str, Any]:
    """Get a summary of products with key metrics.
    
    Args:
        client: ShopifyClient instance
        limit: Maximum number of products to analyze
        
    Returns:
        Dictionary with product summary statistics
    """
    products = get_products(client, limit=limit)
    
    total_products = len(products)
    total_variants = sum(len(p.get("variants", [])) for p in products)
    
    # Group by vendor
    vendors = {}
    for product in products:
        vendor = product.get("vendor", "Unknown")
        vendors[vendor] = vendors.get(vendor, 0) + 1
    
    # Group by product type
    product_types = {}
    for product in products:
        ptype = product.get("product_type", "Unknown")
        product_types[ptype] = product_types.get(ptype, 0) + 1
    
    # Price ranges
    prices = []
    for product in products:
        for variant in product.get("variants", []):
            price = variant.get("price")
            if price:
                try:
                    prices.append(float(price))
                except (ValueError, TypeError):
                    pass
    
    return {
        "total_products": total_products,
        "total_variants": total_variants,
        "vendors": vendors,
        "product_types": product_types,
        "price_stats": {
            "min": min(prices) if prices else 0,
            "max": max(prices) if prices else 0,
            "avg": sum(prices) / len(prices) if prices else 0
        },
        "products": products
    }


def extract_keywords_from_products(products: List[Dict[str, Any]]) -> List[str]:
    """Extract potential keywords from product data.
    
    Args:
        products: List of product dictionaries
        
    Returns:
        List of potential keywords
    """
    keywords = set()
    
    for product in products:
        # Product title
        title = product.get("title", "")
        if title:
            keywords.add(title.lower())
        
        # Product type
        ptype = product.get("product_type", "")
        if ptype:
            keywords.add(ptype.lower())
        
        # Vendor
        vendor = product.get("vendor", "")
        if vendor:
            keywords.add(vendor.lower())
        
        # Tags
        tags = product.get("tags", "")
        if tags:
            for tag in tags.split(","):
                tag = tag.strip().lower()
                if tag:
                    keywords.add(tag)
    
    return sorted(list(keywords))

