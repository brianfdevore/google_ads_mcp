#!/usr/bin/env python3
"""
Analyze product affinity from Shopify data.

Identifies which products are frequently bought together to inform
cross-selling strategies, bundle opportunities, and campaign planning.

Usage:
    python3 analyze-product-affinity.py
"""

import os
import sys
from datetime import datetime
from pathlib import Path
from collections import defaultdict
from itertools import combinations
import yaml
from dotenv import load_dotenv

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

load_dotenv()

from ads_mcp.integrations.shopify import ShopifyClient, get_products
from ads_mcp.utils import ROOT_DIR


# Product line definitions with tags and TARGET MARGINS
# Using target margins from product-lines.yaml instead of calculating from potentially incomplete cost data
PRODUCT_LINES = {
    'Replacement Doors & Windows (SSC)': {
        'tags': ['replacement-doors-and-windows-ssc'],
        'target_margin_pct': 60
    },
    'Pro-Series Enclosure Kits (SSC)': {
        'tags': ['pro-series-kit-ssc'],
        'target_margin_pct': 45
    },
    'Accessories': {
        'tags': ['accessories'],
        'target_margin_pct': 40
    },
    'Replacement Doors & Windows (Shields)': {
        'tags': ['replacement-doors-and-windows-shields'],
        'target_margin_pct': 40
    },
    'Replacement Doors & Windows (Depco)': {
        'tags': ['replacement-doors-and-windows-depco'],
        'target_margin_pct': 35
    },
    'Nylon Cab Enclosure Kits': {
        'tags': ['nylon-cab-enclosure-kit'],
        'target_margin_pct': 30
    },
    'Pro-Series Enclosure Kits (SSDNA)': {
        'tags': ['pro-series-kit-ssdna'],
        'target_margin_pct': 25
    },
    'Heavy Equipment Parts': {
        'tags': ['parts'],
        'target_margin_pct': 25
    },
    'Attachments': {
        'tags': ['attachment'],
        'target_margin_pct': 20
    },
    'Final Drives': {
        'tags': ['excavator-final-drive', 'excavator-swing-drive'],
        'target_margin_pct': 20
    },
    'Hydraulic Breakers': {
        'tags': ['excavator-hydraulic-breaker'],
        'target_margin_pct': 20
    }
}


def map_product_to_line(product_tags: list) -> str:
    """Map product tags to product line."""
    product_tags_lower = [t.lower() for t in product_tags]

    for line_name, line_info in PRODUCT_LINES.items():
        line_tags = line_info['tags']
        if any(tag.lower() in product_tags_lower for tag in line_tags):
            return line_name

    return 'Uncategorized'


def analyze_product_affinity():
    """Analyze product affinity from Shopify orders."""
    
    print("=" * 70)
    print("PRODUCT AFFINITY ANALYSIS")
    print("=" * 70)
    
    try:
        with ShopifyClient() as client:
            # Get all products
            print("Fetching all products...")
            all_products = get_products(client, status='active')
            print(f"  Retrieved {len(all_products)} products")
            
            # Build product ID to info map
            product_info_map = {}
            for product in all_products:
                product_id = product.get('id')
                tags = [t.strip() for t in product.get('tags', '').split(',') if t.strip()]
                product_info_map[product_id] = {
                    'title': product.get('title', 'Unknown'),
                    'tags': tags,
                    'product_line': map_product_to_line(tags)
                }
            
            # Get ALL orders
            print("Fetching all orders...")
            all_orders = client.get_all_orders()
            print(f"  Retrieved {len(all_orders)} orders")
            
            # Filter out $0 orders
            valid_orders = [o for o in all_orders if float(o.get('total_price', 0)) > 0]
            print(f"  Valid orders (excluding $0): {len(valid_orders)}")
            
            print(f"\nAnalyzing product combinations...")
            
            # Track product pairs bought together
            product_pairs = defaultdict(int)
            product_line_pairs = defaultdict(int)
            
            # Track individual product purchase counts
            product_purchase_counts = defaultdict(int)
            product_line_purchase_counts = defaultdict(int)
            
            for order in valid_orders:
                # Get unique products in this order
                order_products = set()
                order_product_lines = set()
                
                for item in order.get('line_items', []):
                    product_id = item.get('product_id')
                    if product_id and product_id in product_info_map:
                        order_products.add(product_id)
                        product_line = product_info_map[product_id]['product_line']
                        order_product_lines.add(product_line)
                        
                        # Count individual purchases
                        product_purchase_counts[product_id] += 1
                        product_line_purchase_counts[product_line] += 1
                
                # Count product pairs
                if len(order_products) > 1:
                    for prod1, prod2 in combinations(sorted(order_products), 2):
                        pair_key = (prod1, prod2)
                        product_pairs[pair_key] += 1
                
                # Count product line pairs
                if len(order_product_lines) > 1:
                    for pl1, pl2 in combinations(sorted(order_product_lines), 2):
                        pair_key = (pl1, pl2)
                        product_line_pairs[pair_key] += 1
            
            # Process product pairs
            processed_product_pairs = []
            for (prod1_id, prod2_id), count in product_pairs.items():
                if count >= 3:  # Only include pairs bought together at least 3 times
                    prod1_info = product_info_map.get(prod1_id, {})
                    prod2_info = product_info_map.get(prod2_id, {})
                    
                    # Calculate affinity score (how often bought together vs individually)
                    prod1_count = product_purchase_counts[prod1_id]
                    prod2_count = product_purchase_counts[prod2_id]
                    affinity_score = (count / min(prod1_count, prod2_count) * 100) if min(prod1_count, prod2_count) > 0 else 0
                    
                    processed_product_pairs.append({
                        'product_1': prod1_info.get('title', 'Unknown'),
                        'product_2': prod2_info.get('title', 'Unknown'),
                        'product_line_1': prod1_info.get('product_line', 'Unknown'),
                        'product_line_2': prod2_info.get('product_line', 'Unknown'),
                        'times_bought_together': count,
                        'affinity_score': round(affinity_score, 1)
                    })
            
            # Sort by times bought together
            processed_product_pairs.sort(key=lambda x: x['times_bought_together'], reverse=True)

            # Process product line pairs
            processed_product_line_pairs = []
            for (pl1, pl2), count in product_line_pairs.items():
                if count >= 5:  # Only include pairs bought together at least 5 times
                    # Calculate affinity score
                    pl1_count = product_line_purchase_counts[pl1]
                    pl2_count = product_line_purchase_counts[pl2]
                    affinity_score = (count / min(pl1_count, pl2_count) * 100) if min(pl1_count, pl2_count) > 0 else 0

                    processed_product_line_pairs.append({
                        'product_line_1': pl1,
                        'product_line_2': pl2,
                        'times_bought_together': count,
                        'affinity_score': round(affinity_score, 1),
                        'cross_sell_opportunity': 'High' if affinity_score >= 30 else 'Medium' if affinity_score >= 15 else 'Low'
                    })

            # Sort by affinity score
            processed_product_line_pairs.sort(key=lambda x: x['affinity_score'], reverse=True)

            # Analyze bundle opportunities (3+ products bought together)
            bundle_opportunities = defaultdict(int)
            for order in valid_orders:
                order_products = []
                for item in order.get('line_items', []):
                    product_id = item.get('product_id')
                    if product_id and product_id in product_info_map:
                        order_products.append(product_id)

                if len(order_products) >= 3:
                    # Create bundle key (sorted product IDs)
                    bundle_key = tuple(sorted(order_products[:3]))  # Top 3 products
                    bundle_opportunities[bundle_key] += 1

            # Process bundle opportunities
            processed_bundles = []
            for bundle_products, count in bundle_opportunities.items():
                if count >= 2:  # Only include bundles that happened at least twice
                    product_titles = [product_info_map.get(pid, {}).get('title', 'Unknown') for pid in bundle_products]
                    product_lines = [product_info_map.get(pid, {}).get('product_line', 'Unknown') for pid in bundle_products]

                    processed_bundles.append({
                        'products': product_titles,
                        'product_lines': product_lines,
                        'times_purchased_together': count
                    })

            processed_bundles.sort(key=lambda x: x['times_purchased_together'], reverse=True)

            # Build output
            output = {
                'metadata': {
                    'generated_at': datetime.now().isoformat(),
                    'analysis_period': 'All-time',
                    'total_orders_analyzed': len(valid_orders)
                },
                'summary': {
                    'total_product_pairs': len(processed_product_pairs),
                    'total_product_line_pairs': len(processed_product_line_pairs),
                    'total_bundle_opportunities': len(processed_bundles),
                    'orders_with_multiple_products': len([o for o in valid_orders if len(o.get('line_items', [])) > 1])
                },
                'product_pairs': processed_product_pairs[:50],  # Top 50
                'product_line_pairs': processed_product_line_pairs,
                'bundle_opportunities': processed_bundles[:20]  # Top 20
            }

            return output

    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
        return None


def main():
    output = analyze_product_affinity()

    if not output:
        print("Failed to analyze product affinity")
        sys.exit(1)

    # Save to file
    output_dir = Path(ROOT_DIR) / "ads_mcp" / "context" / "businesses" / "skidsteercabs" / "intelligence" / "phase-2-customer-value"
    output_dir.mkdir(parents=True, exist_ok=True)
    output_file = output_dir / "product-affinity.yaml"

    with open(output_file, 'w') as f:
        yaml.dump(output, f, default_flow_style=False, sort_keys=False, allow_unicode=True)

    print(f"\n✅ Output saved to: {output_file}")
    print("\n" + "=" * 70)
    print("SUMMARY")
    print("=" * 70)
    print(f"Total Product Pairs: {output['summary']['total_product_pairs']}")
    print(f"Total Product Line Pairs: {output['summary']['total_product_line_pairs']}")
    print(f"Total Bundle Opportunities: {output['summary']['total_bundle_opportunities']}")
    print(f"Orders with Multiple Products: {output['summary']['orders_with_multiple_products']:,}")

    if output['product_line_pairs']:
        print(f"\nTop 5 Product Line Affinities:")
        for i, pair in enumerate(output['product_line_pairs'][:5], 1):
            print(f"  {i}. {pair['product_line_1']} + {pair['product_line_2']}")
            print(f"     Bought together: {pair['times_bought_together']} times | Affinity: {pair['affinity_score']}%")
            print(f"     Cross-sell opportunity: {pair['cross_sell_opportunity']}")

    if output['product_pairs']:
        print(f"\nTop 5 Product Pairs:")
        for i, pair in enumerate(output['product_pairs'][:5], 1):
            print(f"  {i}. {pair['product_1'][:40]}...")
            print(f"     + {pair['product_2'][:40]}...")
            print(f"     Bought together: {pair['times_bought_together']} times | Affinity: {pair['affinity_score']}%")

    if output['bundle_opportunities']:
        print(f"\nTop 3 Bundle Opportunities:")
        for i, bundle in enumerate(output['bundle_opportunities'][:3], 1):
            print(f"  {i}. Bundle purchased {bundle['times_purchased_together']} times:")
            for product in bundle['products']:
                print(f"     - {product[:50]}...")

    print("\n" + "=" * 70)
    print(f"✅ Complete! Data saved to {output_file}")
    print("=" * 70)


if __name__ == '__main__':
    main()

