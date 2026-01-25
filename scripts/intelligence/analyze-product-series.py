#!/usr/bin/env python3
"""Analyze product catalog for ad group creation.

This script:
1. Fetches Pro-Series products from Shopify using existing integration (DRY)
2. Filters out generic products (replacement parts, accessories)
3. Creates one ad group per product for maximum relevance
4. Generates structured data for campaign building

Strategy: One ad group per product = maximum relevance
- Search term → Product-specific ad → Exact product landing page
- Perfect Quality Score optimization

Usage:
    python3 scripts/intelligence/analyze-product-series.py
"""

import os
import sys
import yaml
from pathlib import Path
from typing import Dict, List, Any, Optional
from datetime import datetime
from dotenv import load_dotenv

# Add project root to path
ROOT_DIR = Path(__file__).parent.parent.parent
sys.path.insert(0, str(ROOT_DIR))

load_dotenv()

# Import existing Shopify integration (DRY - reuse existing code)
from ads_mcp.integrations.shopify import ShopifyClient, get_products


def is_generic_product(product: Dict[str, Any]) -> bool:
    """Check if a product is a generic replacement part or accessory.

    Args:
        product: Shopify product dictionary

    Returns:
        True if product is generic (not a machine-specific enclosure kit)
    """
    title = product.get("title", "").upper()

    # Keywords that indicate generic products (not machine-specific enclosures)
    generic_keywords = [
        "REPLACEMENT",
        "SIDE WINDOW PANELS",
        "DOOR SEAL",
        "DOOR HANDLE",
        "DOOR LATCH",
        "DOOR THRESHOLD",
        "HINGE KIT",
        "HINGE BASE"
    ]

    # Check if title contains any generic keywords
    for keyword in generic_keywords:
        if keyword in title:
            return True

    return False


def analyze_product_line(
    client: ShopifyClient,
    product_line_key: str,
    product_line_name: str,
    shopify_tag: str,
    target_margin_pct: int
) -> Dict[str, Any]:
    """Analyze products for a single product line.

    Strategy: One ad group per product for maximum relevance.

    Args:
        client: ShopifyClient instance
        product_line_key: Key for product line (e.g., 'pro_series_ssdna')
        product_line_name: Display name
        shopify_tag: Shopify tag to filter products
        target_margin_pct: Target margin percentage

    Returns:
        Analysis results with list of products for advertising
    """
    print(f"\n{'='*80}")
    print(f"Analyzing: {product_line_name}")
    print(f"Shopify Tag: {shopify_tag}")
    print(f"{'='*80}")

    # Fetch products using existing integration (DRY)
    print(f"Fetching products with tag '{shopify_tag}'...")
    all_products = get_products(client, status="active")

    # Filter by tag (Shopify API doesn't support tag filtering directly)
    products = []
    for product in all_products:
        tags = product.get("tags", "").lower().split(",")
        tags = [t.strip() for t in tags]
        if shopify_tag.lower() in tags:
            products.append(product)

    print(f"Found {len(products)} products with tag '{shopify_tag}'")

    # Separate machine-specific enclosures from generic products
    ad_group_products = []
    excluded_products = []

    for product in products:
        if is_generic_product(product):
            excluded_products.append({
                "id": product.get("id"),
                "title": product.get("title"),
                "handle": product.get("handle"),
                "reason": "Generic product (replacement part or accessory)"
            })
        else:
            # This is a machine-specific enclosure kit - create ad group for it
            ad_group_products.append({
                "id": product.get("id"),
                "title": product.get("title"),
                "handle": product.get("handle"),
                "url": f"https://skidsteercabs.com/products/{product.get('handle')}",
                "tags": [t.strip() for t in product.get("tags", "").split(",")],
                "variants_count": len(product.get("variants", [])),
                "ad_group_name": product.get("title", "").replace(" | PRO-SERIES | ", " - ").replace(" | ", " - ")
            })

    # Print summary
    print(f"\n📊 Machine-Specific Enclosure Kits (One Ad Group Per Product):")
    for i, product in enumerate(ad_group_products, 1):
        print(f"  {i}. {product['title']}")

    print(f"\n  TOTAL AD GROUPS: {len(ad_group_products)}")

    if excluded_products:
        print(f"\n🚫 Excluded Products (Generic/Parts - Not for Advertising): {len(excluded_products)}")
        for p in excluded_products[:3]:  # Show first 3
            print(f"    - {p['title']}")
        if len(excluded_products) > 3:
            print(f"    ... and {len(excluded_products) - 3} more")

    return {
        "product_line": product_line_name,
        "product_line_key": product_line_key,
        "shopify_tag": shopify_tag,
        "target_margin_pct": target_margin_pct,
        "total_products": len(products),
        "ad_groups": ad_group_products,
        "excluded_products": excluded_products,
        "ad_group_count": len(ad_group_products)
    }


def main():
    """Main execution."""
    print("="*80)
    print("PRODUCT CATALOG ANALYSIS")
    print("="*80)

    # Load product line configuration
    print("\nLoading product line configuration...")
    config_path = ROOT_DIR / "ads_mcp" / "context" / "businesses" / "skidsteercabs" / "product-lines.yaml"

    with open(config_path, 'r') as f:
        product_lines_config = yaml.safe_load(f)

    # Initialize Shopify client (reuse existing integration)
    print("Initializing Shopify client...")

    with ShopifyClient() as client:
        # Analyze both product lines
        results = {}

        # Pro-Series SSDNA
        ssdna_config = product_lines_config.get("pro_series_ssdna", {})
        results["pro_series_ssdna"] = analyze_product_line(
            client,
            "pro_series_ssdna",
            ssdna_config.get("name", "Pro-Series Enclosure Kits (SSDNA)"),
            ssdna_config.get("shopify_tag", "pro-series-kit-ssdna"),
            ssdna_config.get("targets", {}).get("margin_pct", 25)
        )

        # Pro-Series SSC
        ssc_config = product_lines_config.get("pro_series_ssc", {})
        results["pro_series_ssc"] = analyze_product_line(
            client,
            "pro_series_ssc",
            ssc_config.get("name", "Pro-Series Enclosure Kits (SSC)"),
            ssc_config.get("shopify_tag", "pro-series-kit-ssc"),
            ssc_config.get("targets", {}).get("margin_pct", 45)
        )

        # Save results
        output_dir = ROOT_DIR / "ads_mcp" / "context" / "businesses" / "skidsteercabs" / "intelligence" / "phase-1-search-behavior"
        output_dir.mkdir(parents=True, exist_ok=True)
        output_file = output_dir / "product-catalog.yaml"

        output_data = {
            "generated_at": datetime.now().isoformat(),
            "product_lines": results
        }

        with open(output_file, 'w') as f:
            yaml.dump(output_data, f, default_flow_style=False, sort_keys=False)

        print(f"\n✅ Results saved to: {output_file}")

        # Print final summary
        print(f"\n{'='*80}")
        print("CAMPAIGN STRUCTURE SUMMARY")
        print(f"{'='*80}")
        for pl_key, data in results.items():
            print(f"\n{data['product_line']}:")
            print(f"  Total Products in Shopify: {data['total_products']}")
            print(f"  Products for Advertising: {data['ad_group_count']}")
            print(f"  Ad Groups (One Per Product): {data['ad_group_count']}")
            print(f"  Excluded (Generic/Parts): {len(data['excluded_products'])}")

        # Calculate totals
        total_ad_groups = sum(data['ad_group_count'] for data in results.values())

        print(f"\n{'='*80}")
        print(f"TOTAL AD GROUPS ACROSS BOTH CAMPAIGNS: {total_ad_groups}")
        print(f"Strategy: One ad group per product = maximum relevance")
        print(f"{'='*80}")


if __name__ == "__main__":
    main()

