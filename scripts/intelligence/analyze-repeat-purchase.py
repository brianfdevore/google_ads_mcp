#!/usr/bin/env python3
"""
Analyze repeat purchase patterns from Shopify data.

Identifies repeat customer behavior, time between purchases, and cross-product-line purchasing
to inform retention strategies and campaign planning.

Usage:
    python3 analyze-repeat-purchase.py
"""

import os
import sys
from datetime import datetime, timedelta
from pathlib import Path
from collections import defaultdict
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


def analyze_repeat_purchase_patterns():
    """Analyze repeat purchase patterns from Shopify orders."""
    
    print("=" * 70)
    print("REPEAT PURCHASE PATTERN ANALYSIS")
    print("=" * 70)
    
    try:
        with ShopifyClient() as client:
            # Get all products
            print("Fetching all products...")
            all_products = get_products(client, status='active')
            print(f"  Retrieved {len(all_products)} products")
            
            # Build product ID to tags map
            product_tags_map = {}
            for product in all_products:
                product_id = product.get('id')
                tags = [t.strip() for t in product.get('tags', '').split(',') if t.strip()]
                product_tags_map[product_id] = tags
            
            # Get ALL orders
            print("Fetching all orders...")
            all_orders = client.get_all_orders()
            print(f"  Retrieved {len(all_orders)} orders")
            
            # Filter out $0 orders and sort by date
            valid_orders = [o for o in all_orders if float(o.get('total_price', 0)) > 0]
            valid_orders.sort(key=lambda x: x.get('created_at', ''))
            print(f"  Valid orders (excluding $0): {len(valid_orders)}")
            
            # Group orders by customer
            customer_orders = defaultdict(list)
            for order in valid_orders:
                email = order.get('email')
                if not email:
                    continue
                
                customer_id = order.get('customer', {}).get('id') if order.get('customer') else None
                key = customer_id if customer_id else email
                
                customer_orders[key].append(order)
            
            print(f"\nAnalyzing {len(customer_orders)} unique customers...")
            
            # Analyze repeat customers
            repeat_customers = {k: v for k, v in customer_orders.items() if len(v) > 1}
            print(f"  Repeat customers: {len(repeat_customers)}")
            
            # Calculate time between purchases
            days_between_purchases = []
            product_line_repeat_patterns = defaultdict(lambda: {
                'repeat_customers': 0,
                'total_repeat_orders': 0,
                'days_between_purchases': []
            })
            
            for customer_key, orders in repeat_customers.items():
                # Sort orders by date
                orders.sort(key=lambda x: x.get('created_at', ''))
                
                # Calculate days between each purchase
                for i in range(1, len(orders)):
                    prev_date = datetime.fromisoformat(orders[i-1].get('created_at', '').replace('Z', '+00:00'))
                    curr_date = datetime.fromisoformat(orders[i].get('created_at', '').replace('Z', '+00:00'))
                    days_diff = (curr_date - prev_date).days
                    days_between_purchases.append(days_diff)
                    
                    # Track by product line
                    for item in orders[i].get('line_items', []):
                        product_id = item.get('product_id')
                        if product_id in product_tags_map:
                            tags = product_tags_map[product_id]
                            product_line = map_product_to_line(tags)
                            product_line_repeat_patterns[product_line]['days_between_purchases'].append(days_diff)
                
                # Track product lines for this repeat customer
                product_lines_purchased = set()
                for order in orders:
                    for item in order.get('line_items', []):
                        product_id = item.get('product_id')
                        if product_id in product_tags_map:
                            tags = product_tags_map[product_id]
                            product_line = map_product_to_line(tags)
                            product_lines_purchased.add(product_line)
                
                for product_line in product_lines_purchased:
                    product_line_repeat_patterns[product_line]['repeat_customers'] += 1
                    # Count repeat orders for this product line
                    pl_order_count = sum(1 for order in orders for item in order.get('line_items', []) 
                                        if item.get('product_id') in product_tags_map and 
                                        map_product_to_line(product_tags_map[item.get('product_id')]) == product_line)
                    if pl_order_count > 1:
                        product_line_repeat_patterns[product_line]['total_repeat_orders'] += (pl_order_count - 1)

            # Calculate overall stats
            avg_days_between = sum(days_between_purchases) / len(days_between_purchases) if days_between_purchases else 0
            median_days_between = sorted(days_between_purchases)[len(days_between_purchases)//2] if days_between_purchases else 0

            # Process product line stats
            processed_product_lines = []
            for line_name, stats in product_line_repeat_patterns.items():
                if stats['days_between_purchases']:
                    avg_days = sum(stats['days_between_purchases']) / len(stats['days_between_purchases'])
                    median_days = sorted(stats['days_between_purchases'])[len(stats['days_between_purchases'])//2]
                else:
                    avg_days = 0
                    median_days = 0

                processed_product_lines.append({
                    'product_line': line_name,
                    'repeat_customers': stats['repeat_customers'],
                    'total_repeat_orders': stats['total_repeat_orders'],
                    'avg_days_between_purchases': round(avg_days, 1),
                    'median_days_between_purchases': median_days,
                    'recommended_retargeting_window': round(avg_days * 0.8, 0) if avg_days > 0 else 30  # 80% of avg
                })

            # Sort by repeat customers
            processed_product_lines.sort(key=lambda x: x['repeat_customers'], reverse=True)

            # Analyze cross-product-line purchases
            cross_purchases = defaultdict(lambda: defaultdict(int))
            for customer_key, orders in repeat_customers.items():
                product_lines_by_order = []
                for order in orders:
                    order_product_lines = set()
                    for item in order.get('line_items', []):
                        product_id = item.get('product_id')
                        if product_id in product_tags_map:
                            tags = product_tags_map[product_id]
                            product_line = map_product_to_line(tags)
                            order_product_lines.add(product_line)
                    product_lines_by_order.append(order_product_lines)

                # Track transitions between product lines
                for i in range(1, len(product_lines_by_order)):
                    prev_lines = product_lines_by_order[i-1]
                    curr_lines = product_lines_by_order[i]

                    for prev_line in prev_lines:
                        for curr_line in curr_lines:
                            if prev_line != curr_line:
                                cross_purchases[prev_line][curr_line] += 1

            # Process cross-purchase patterns
            cross_purchase_patterns = []
            for from_line, to_lines in cross_purchases.items():
                for to_line, count in to_lines.items():
                    if count >= 2:  # Only include patterns that happened at least twice
                        cross_purchase_patterns.append({
                            'from_product_line': from_line,
                            'to_product_line': to_line,
                            'customer_count': count
                        })

            cross_purchase_patterns.sort(key=lambda x: x['customer_count'], reverse=True)

            # Build output
            output = {
                'metadata': {
                    'generated_at': datetime.now().isoformat(),
                    'analysis_period': 'All-time',
                    'total_orders_analyzed': len(valid_orders)
                },
                'summary': {
                    'total_customers': len(customer_orders),
                    'repeat_customers': len(repeat_customers),
                    'repeat_rate_percent': round((len(repeat_customers) / len(customer_orders) * 100) if customer_orders else 0, 1),
                    'avg_days_between_purchases': round(avg_days_between, 1),
                    'median_days_between_purchases': median_days_between,
                    'total_repeat_purchases': len(days_between_purchases)
                },
                'by_product_line': processed_product_lines,
                'cross_product_line_patterns': cross_purchase_patterns[:20]  # Top 20
            }

            return output

    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
        return None


def main():
    output = analyze_repeat_purchase_patterns()

    if not output:
        print("Failed to analyze repeat purchase patterns")
        sys.exit(1)

    # Save to file
    output_dir = Path(ROOT_DIR) / "ads_mcp" / "context" / "businesses" / "skidsteercabs" / "intelligence" / "phase-2-customer-value"
    output_dir.mkdir(parents=True, exist_ok=True)
    output_file = output_dir / "repeat-purchase.yaml"

    with open(output_file, 'w') as f:
        yaml.dump(output, f, default_flow_style=False, sort_keys=False, allow_unicode=True)

    print(f"\n✅ Output saved to: {output_file}")
    print("\n" + "=" * 70)
    print("SUMMARY")
    print("=" * 70)
    print(f"Total Customers: {output['summary']['total_customers']:,}")
    print(f"Repeat Customers: {output['summary']['repeat_customers']:,}")
    print(f"Repeat Rate: {output['summary']['repeat_rate_percent']}%")
    print(f"Avg Days Between Purchases: {output['summary']['avg_days_between_purchases']}")
    print(f"Median Days Between Purchases: {output['summary']['median_days_between_purchases']}")

    print(f"\nTop 5 Product Lines by Repeat Customers:")
    for i, pl in enumerate(output['by_product_line'][:5], 1):
        print(f"  {i}. {pl['product_line']}")
        print(f"     Repeat Customers: {pl['repeat_customers']:,} | Avg Days: {pl['avg_days_between_purchases']}")
        print(f"     Recommended Retargeting Window: {pl['recommended_retargeting_window']:.0f} days")

    if output['cross_product_line_patterns']:
        print(f"\nTop 5 Cross-Product-Line Purchase Patterns:")
        for i, pattern in enumerate(output['cross_product_line_patterns'][:5], 1):
            print(f"  {i}. {pattern['from_product_line']} → {pattern['to_product_line']}")
            print(f"     {pattern['customer_count']} customers")

    print("\n" + "=" * 70)
    print(f"✅ Complete! Data saved to {output_file}")
    print("=" * 70)


if __name__ == '__main__':
    main()

