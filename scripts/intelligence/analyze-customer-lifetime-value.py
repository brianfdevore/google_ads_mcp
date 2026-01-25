#!/usr/bin/env python3
"""
Analyze customer lifetime value from Shopify data.

Calculates CLV, average order value, repeat purchase rate, and other customer metrics
organized by product line to inform campaign budgeting and bidding strategies.

Usage:
    python3 analyze-customer-lifetime-value.py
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
from ads_mcp.integrations.shopify.inventory import build_variant_cost_map, enrich_orders_with_costs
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


def analyze_customer_lifetime_value():
    """Analyze customer lifetime value from Shopify orders."""
    
    print("=" * 70)
    print("CUSTOMER LIFETIME VALUE ANALYSIS")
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
            
            # Enrich with costs
            print("Enriching orders with cost data...")
            all_orders = enrich_orders_with_costs(client, all_orders, all_products)
            
            # Filter out $0 orders
            valid_orders = [o for o in all_orders if float(o.get('total_price', 0)) > 0]
            print(f"  Valid orders (excluding $0): {len(valid_orders)}")
            
            # Analyze by customer
            customer_data = defaultdict(lambda: {
                'email': None,
                'orders': [],
                'total_revenue': 0,
                'total_cost': 0,
                'total_margin': 0,
                'order_count': 0,
                'first_order_date': None,
                'last_order_date': None,
                'product_lines': set()
            })
            
            for order in valid_orders:
                email = order.get('email')
                if not email:
                    continue
                
                customer_id = order.get('customer', {}).get('id') if order.get('customer') else None
                key = customer_id if customer_id else email
                
                order_date = order.get('created_at', '')[:10]
                revenue = float(order.get('total_price', 0))
                
                # Calculate order cost and margin
                order_cost = 0
                for item in order.get('line_items', []):
                    quantity = item.get('quantity', 1)
                    cost = item.get('cost', 0)
                    order_cost += cost * quantity
                
                margin = revenue - order_cost
                
                customer_data[key]['email'] = email
                customer_data[key]['orders'].append(order)
                customer_data[key]['total_revenue'] += revenue
                customer_data[key]['total_cost'] += order_cost
                customer_data[key]['total_margin'] += margin
                customer_data[key]['order_count'] += 1
                
                if not customer_data[key]['first_order_date'] or order_date < customer_data[key]['first_order_date']:
                    customer_data[key]['first_order_date'] = order_date
                if not customer_data[key]['last_order_date'] or order_date > customer_data[key]['last_order_date']:
                    customer_data[key]['last_order_date'] = order_date
                
                # Track product lines purchased
                for item in order.get('line_items', []):
                    product_id = item.get('product_id')
                    if product_id in product_tags_map:
                        tags = product_tags_map[product_id]
                        product_line = map_product_to_line(tags)
                        customer_data[key]['product_lines'].add(product_line)
            
            print(f"\nAnalyzing {len(customer_data)} unique customers...")

            # Calculate overall metrics
            total_customers = len(customer_data)
            one_time_customers = len([c for c in customer_data.values() if c['order_count'] == 1])
            repeat_customers = len([c for c in customer_data.values() if c['order_count'] > 1])

            total_revenue = sum(c['total_revenue'] for c in customer_data.values())
            total_cost = sum(c['total_cost'] for c in customer_data.values())
            total_margin = sum(c['total_margin'] for c in customer_data.values())

            avg_clv = total_revenue / total_customers if total_customers > 0 else 0
            avg_margin_per_customer = total_margin / total_customers if total_customers > 0 else 0
            avg_orders_per_customer = sum(c['order_count'] for c in customer_data.values()) / total_customers if total_customers > 0 else 0
            repeat_rate = (repeat_customers / total_customers * 100) if total_customers > 0 else 0

            # Segment customers
            high_value_customers = [c for c in customer_data.values() if c['total_revenue'] >= 1000]
            medium_value_customers = [c for c in customer_data.values() if 500 <= c['total_revenue'] < 1000]
            low_value_customers = [c for c in customer_data.values() if c['total_revenue'] < 500]

            # Analyze by product line
            product_line_stats = defaultdict(lambda: {
                'customers': set(),
                'orders': 0,
                'revenue': 0,
                'cost': 0,
                'margin': 0
            })

            for customer_key, customer in customer_data.items():
                for product_line in customer['product_lines']:
                    product_line_stats[product_line]['customers'].add(customer_key)

                    # Count orders and revenue for this product line
                    for order in customer['orders']:
                        has_product_line = False
                        order_revenue = 0
                        order_cost = 0

                        for item in order.get('line_items', []):
                            product_id = item.get('product_id')
                            if product_id in product_tags_map:
                                tags = product_tags_map[product_id]
                                item_product_line = map_product_to_line(tags)

                                if item_product_line == product_line:
                                    has_product_line = True
                                    quantity = item.get('quantity', 1)
                                    price = float(item.get('price', 0))
                                    cost = item.get('cost', 0)

                                    order_revenue += price * quantity
                                    order_cost += cost * quantity

                        if has_product_line:
                            product_line_stats[product_line]['orders'] += 1
                            product_line_stats[product_line]['revenue'] += order_revenue
                            product_line_stats[product_line]['cost'] += order_cost
                            product_line_stats[product_line]['margin'] += (order_revenue - order_cost)

            # Process product line stats
            processed_product_lines = []
            for line_name, stats in product_line_stats.items():
                customer_count = len(stats['customers'])
                avg_clv_pl = stats['revenue'] / customer_count if customer_count > 0 else 0
                avg_orders_pl = stats['orders'] / customer_count if customer_count > 0 else 0

                # Get target margin for this product line from PRODUCT_LINES
                target_margin_pct = PRODUCT_LINES.get(line_name, {}).get('target_margin_pct', 30)

                # Calculate estimated margin based on TARGET margin percentage (not actual cost data)
                estimated_total_margin = stats['revenue'] * (target_margin_pct / 100)
                avg_margin_pl = estimated_total_margin / customer_count if customer_count > 0 else 0

                processed_product_lines.append({
                    'product_line': line_name,
                    'customer_count': customer_count,
                    'total_orders': stats['orders'],
                    'total_revenue': round(stats['revenue'], 2),
                    'target_margin_percent': target_margin_pct,  # Use target margin from product-lines.yaml
                    'estimated_total_margin': round(estimated_total_margin, 2),  # Based on target margin
                    'avg_clv': round(avg_clv_pl, 2),
                    'avg_margin_per_customer': round(avg_margin_pl, 2),  # Based on target margin
                    'avg_orders_per_customer': round(avg_orders_pl, 2),
                    'max_cpa_recommendation': round(avg_margin_pl * 0.3, 2)  # 30% of target margin
                })

            # Sort by revenue
            processed_product_lines.sort(key=lambda x: x['total_revenue'], reverse=True)

            # Build output
            output = {
                'metadata': {
                    'generated_at': datetime.now().isoformat(),
                    'analysis_period': 'All-time',
                    'total_orders_analyzed': len(valid_orders)
                },
                'summary': {
                    'total_customers': total_customers,
                    'one_time_customers': one_time_customers,
                    'repeat_customers': repeat_customers,
                    'repeat_rate_percent': round(repeat_rate, 1),
                    'total_revenue': round(total_revenue, 2),
                    'avg_clv': round(avg_clv, 2),
                    'avg_orders_per_customer': round(avg_orders_per_customer, 2),
                    'high_value_customers': len(high_value_customers),
                    'medium_value_customers': len(medium_value_customers),
                    'low_value_customers': len(low_value_customers),
                    'note': 'Margins calculated using target margins from product-lines.yaml'
                },
                'by_product_line': processed_product_lines,
                'customer_segments': {
                    'high_value': {
                        'definition': 'CLV >= $1,000',
                        'count': len(high_value_customers),
                        'avg_clv': round(sum(c['total_revenue'] for c in high_value_customers) / len(high_value_customers), 2) if high_value_customers else 0,
                        'avg_orders': round(sum(c['order_count'] for c in high_value_customers) / len(high_value_customers), 2) if high_value_customers else 0
                    },
                    'medium_value': {
                        'definition': '$500 <= CLV < $1,000',
                        'count': len(medium_value_customers),
                        'avg_clv': round(sum(c['total_revenue'] for c in medium_value_customers) / len(medium_value_customers), 2) if medium_value_customers else 0,
                        'avg_orders': round(sum(c['order_count'] for c in medium_value_customers) / len(medium_value_customers), 2) if medium_value_customers else 0
                    },
                    'low_value': {
                        'definition': 'CLV < $500',
                        'count': len(low_value_customers),
                        'avg_clv': round(sum(c['total_revenue'] for c in low_value_customers) / len(low_value_customers), 2) if low_value_customers else 0,
                        'avg_orders': round(sum(c['order_count'] for c in low_value_customers) / len(low_value_customers), 2) if low_value_customers else 0
                    }
                }
            }

            return output

    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
        return None


def main():
    output = analyze_customer_lifetime_value()

    if not output:
        print("Failed to analyze customer lifetime value")
        sys.exit(1)

    # Save to file
    output_dir = Path(ROOT_DIR) / "ads_mcp" / "context" / "businesses" / "skidsteercabs" / "intelligence" / "phase-2-customer-value"
    output_dir.mkdir(parents=True, exist_ok=True)
    output_file = output_dir / "lifetime-value.yaml"

    with open(output_file, 'w') as f:
        yaml.dump(output, f, default_flow_style=False, sort_keys=False, allow_unicode=True)

    print(f"\n✅ Output saved to: {output_file}")
    print("\n" + "=" * 70)
    print("SUMMARY")
    print("=" * 70)
    print(f"Total Customers: {output['summary']['total_customers']:,}")
    print(f"Repeat Rate: {output['summary']['repeat_rate_percent']}%")
    print(f"Avg CLV: ${output['summary']['avg_clv']:,.2f}")
    print(f"Avg Orders per Customer: {output['summary']['avg_orders_per_customer']:.2f}")
    print(f"\nNote: Using TARGET margins from product-lines.yaml (not calculated from cost data)")

    print(f"\nTop 5 Product Lines by Revenue:")
    for i, pl in enumerate(output['by_product_line'][:5], 1):
        print(f"  {i}. {pl['product_line']}")
        print(f"     Customers: {pl['customer_count']:,} | Avg CLV: ${pl['avg_clv']:,.2f} | Target Margin: {pl['target_margin_percent']}%")
        print(f"     Max CPA Recommendation: ${pl['max_cpa_recommendation']:,.2f} (30% of margin)")

    print("\n" + "=" * 70)
    print(f"✅ Complete! Data saved to {output_file}")
    print("=" * 70)


if __name__ == '__main__':
    main()

