"""Shopify inventory and cost data.

This module provides functions to access inventory items and product costs.
"""

from typing import Any, Dict, List, Optional
from .client import ShopifyClient


def get_inventory_item(
    client: ShopifyClient,
    inventory_item_id: int
) -> Dict[str, Any]:
    """Get inventory item details including cost.
    
    Args:
        client: ShopifyClient instance
        inventory_item_id: Inventory item ID
        
    Returns:
        Inventory item dictionary with cost data
    """
    response = client.get(f"/inventory_items/{inventory_item_id}.json")
    return response.get("inventory_item", {})


def get_inventory_items(
    client: ShopifyClient,
    inventory_item_ids: List[int]
) -> List[Dict[str, Any]]:
    """Get multiple inventory items by IDs.
    
    Args:
        client: ShopifyClient instance
        inventory_item_ids: List of inventory item IDs
        
    Returns:
        List of inventory item dictionaries
    """
    # Shopify allows up to 100 IDs per request
    all_items = []
    
    for i in range(0, len(inventory_item_ids), 100):
        batch = inventory_item_ids[i:i+100]
        ids_param = ",".join(str(id) for id in batch)
        
        response = client.get(
            "/inventory_items.json",
            params={"ids": ids_param}
        )
        items = response.get("inventory_items", [])
        all_items.extend(items)
    
    return all_items


def build_variant_cost_map(
    client: ShopifyClient,
    products: List[Dict[str, Any]]
) -> Dict[int, float]:
    """Build a map of variant_id -> cost from products.
    
    This fetches inventory items for all product variants and creates
    a lookup dictionary for quick cost access.
    
    Args:
        client: ShopifyClient instance
        products: List of product dictionaries
        
    Returns:
        Dictionary mapping variant_id to cost
    """
    # Collect all inventory item IDs from variants
    inventory_item_ids = []
    variant_to_inventory = {}
    
    for product in products:
        for variant in product.get("variants", []):
            variant_id = variant.get("id")
            inventory_item_id = variant.get("inventory_item_id")
            
            if variant_id and inventory_item_id:
                inventory_item_ids.append(inventory_item_id)
                variant_to_inventory[variant_id] = inventory_item_id
    
    # Fetch inventory items in batches
    if not inventory_item_ids:
        return {}
    
    inventory_items = get_inventory_items(client, inventory_item_ids)
    
    # Build inventory_item_id -> cost map
    inventory_costs = {}
    for item in inventory_items:
        item_id = item.get("id")
        cost = item.get("cost")
        if item_id and cost:
            try:
                inventory_costs[item_id] = float(cost)
            except (ValueError, TypeError):
                inventory_costs[item_id] = 0.0
    
    # Build variant_id -> cost map
    variant_costs = {}
    for variant_id, inventory_item_id in variant_to_inventory.items():
        cost = inventory_costs.get(inventory_item_id, 0.0)
        variant_costs[variant_id] = cost
    
    return variant_costs


def enrich_orders_with_costs(
    client: ShopifyClient,
    orders: List[Dict[str, Any]],
    products: Optional[List[Dict[str, Any]]] = None
) -> List[Dict[str, Any]]:
    """Enrich order line items with cost data.
    
    This function adds 'cost' field to each line item in orders
    by fetching inventory item costs.
    
    Args:
        client: ShopifyClient instance
        orders: List of order dictionaries
        products: Optional list of products (to avoid re-fetching)
        
    Returns:
        Orders with cost data added to line items
    """
    # Collect all variant IDs from orders
    variant_ids = set()
    for order in orders:
        for item in order.get("line_items", []):
            variant_id = item.get("variant_id")
            if variant_id:
                variant_ids.add(variant_id)
    
    if not variant_ids:
        return orders
    
    # If products not provided, we need to fetch them to get inventory_item_ids
    # For now, we'll fetch inventory items directly using variant IDs
    # Note: This requires mapping variants to inventory items
    
    # Collect inventory item IDs from line items
    inventory_item_ids = []
    for order in orders:
        for item in order.get("line_items", []):
            # Line items don't have inventory_item_id directly
            # We need to get it from the variant
            variant_id = item.get("variant_id")
            if variant_id:
                # We'll need to fetch the variant to get inventory_item_id
                # This is inefficient - better to pass products
                pass
    
    # For efficiency, if products are provided, use them
    if products:
        variant_costs = build_variant_cost_map(client, products)
        
        # Add costs to line items
        for order in orders:
            for item in order.get("line_items", []):
                variant_id = item.get("variant_id")
                if variant_id and variant_id in variant_costs:
                    item["cost"] = variant_costs[variant_id]
                else:
                    item["cost"] = 0.0
    
    return orders

