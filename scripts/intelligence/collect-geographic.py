#!/usr/bin/env python3
"""
Collect geographic performance intelligence from Google Ads.

Analyzes performance by state/region to identify bid adjustment opportunities.

Usage:
    python3 collect-geographic.py --customer-id 1297582970 --all-time
    python3 collect-geographic.py --customer-id 1297582970 --days 90
"""

import argparse
import os
import sys
from datetime import datetime, timedelta
from pathlib import Path
import yaml

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from google.ads.googleads.client import GoogleAdsClient
from google.ads.googleads.errors import GoogleAdsException
from google.ads.googleads.util import get_nested_attr
from ads_mcp.utils import ROOT_DIR


def generate_bid_adjustment_recommendation(roas, conversion_rate, avg_roas, avg_conv_rate):
    """Generate bid adjustment recommendation based on performance vs average."""
    
    if roas >= avg_roas * 1.5 and conversion_rate >= avg_conv_rate * 1.3:
        return "+30% bid adjustment - Excellent performance"
    elif roas >= avg_roas * 1.3:
        return "+20% bid adjustment - Strong performance"
    elif roas >= avg_roas * 1.1:
        return "+10% bid adjustment - Above average"
    elif roas >= avg_roas * 0.7:
        return "No adjustment - Average performance"
    elif roas >= avg_roas * 0.5:
        return "-10% bid adjustment - Below average"
    elif roas >= avg_roas * 0.3:
        return "-20% bid adjustment - Poor performance"
    else:
        return "-30% bid adjustment or exclude - Very poor performance"


def collect_geographic_data(customer_id: str, days: int = None):
    """Collect geographic performance data from Google Ads."""
    
    # Build date filter
    if days:
        start_date = (datetime.now() - timedelta(days=days)).strftime('%Y-%m-%d')
        date_filter = f"AND segments.date >= '{start_date}'"
        period_desc = f"Last {days} days"
    else:
        date_filter = ""
        period_desc = "All-time"
    
    # GAQL query
    query = f"""
        SELECT
            geographic_view.country_criterion_id,
            geographic_view.location_type,
            campaign.id,
            campaign.name,
            segments.geo_target_region,
            metrics.impressions,
            metrics.clicks,
            metrics.conversions,
            metrics.conversions_value,
            metrics.cost_micros,
            metrics.ctr,
            metrics.average_cpc
        FROM geographic_view
        WHERE metrics.impressions > 0
        {date_filter}
        AND geographic_view.location_type IN ('LOCATION_OF_PRESENCE')
        ORDER BY metrics.conversions DESC, metrics.clicks DESC
    """
    
    print(f"Collecting geographic data for customer {customer_id}...")
    print(f"  Using {period_desc} data")
    print(f"  Executing GAQL query...")
    
    # Load Google Ads client
    default_path = os.path.expanduser("~/Desktop/GoogleAdsMCP/google-ads.yaml")
    credentials_path = os.environ.get("GOOGLE_ADS_CREDENTIALS", default_path)
    
    if not os.path.exists(credentials_path):
        credentials_path = f"{ROOT_DIR}/google-ads.yaml"
    
    print(f"  Loading credentials from: {credentials_path}")
    client = GoogleAdsClient.load_from_storage(credentials_path)
    ads_service = client.get_service("GoogleAdsService")
    
    # Execute query
    try:
        query_res = ads_service.search_stream(query=query, customer_id=customer_id)
        results = []
        
        for batch in query_res:
            for row in batch.results:
                row_data = {}
                for field in batch.field_mask.paths:
                    value = get_nested_attr(row, field)
                    if hasattr(value, 'name'):
                        value = value.name
                    row_data[field] = value
                results.append(row_data)
        
        print(f"  Retrieved {len(results)} geographic records")
        
    except GoogleAdsException as ex:
        print(f"Google Ads API error: {ex}")
        return None
    
    # Aggregate by region
    aggregated = {}
    for row in results:
        region = row.get('segments.geo_target_region', 'Unknown')
        campaign_name = row.get('campaign.name', '')
        
        key = region
        
        if key not in aggregated:
            aggregated[key] = {
                'region': region,
                'campaigns': set(),
                'impressions': 0,
                'clicks': 0,
                'conversions': 0.0,
                'conversion_value': 0.0,
                'cost': 0.0
            }
        
        aggregated[key]['campaigns'].add(campaign_name)
        aggregated[key]['impressions'] += row.get('metrics.impressions', 0)
        aggregated[key]['clicks'] += row.get('metrics.clicks', 0)
        aggregated[key]['conversions'] += row.get('metrics.conversions', 0.0)
        aggregated[key]['conversion_value'] += row.get('metrics.conversions_value', 0.0)
        aggregated[key]['cost'] += row.get('metrics.cost_micros', 0) / 1_000_000
    
    # Process into final format
    processed_regions = []
    for key, data in aggregated.items():
        # Calculate metrics
        ctr = round((data['clicks'] / data['impressions'] * 100) if data['impressions'] > 0 else 0, 2)
        conversion_rate = round((data['conversions'] / data['clicks'] * 100) if data['clicks'] > 0 else 0, 2)
        cost_per_conversion = round((data['cost'] / data['conversions']) if data['conversions'] > 0 else 0, 2)
        roas = round((data['conversion_value'] / data['cost']) if data['cost'] > 0 else 0, 2)
        
        processed_regions.append({
            'region': data['region'],
            'campaigns': sorted(list(data['campaigns'])),
            'impressions': data['impressions'],
            'clicks': data['clicks'],
            'conversions': round(data['conversions'], 2),
            'conversion_value': round(data['conversion_value'], 2),
            'cost': round(data['cost'], 2),
            'ctr': ctr,
            'conversion_rate': conversion_rate,
            'cost_per_conversion': cost_per_conversion,
            'roas': roas
        })

    # Sort by conversions desc
    processed_regions.sort(key=lambda x: (x['conversions'], x['clicks']), reverse=True)

    # Calculate summary stats
    total_impressions = sum(r['impressions'] for r in processed_regions)
    total_clicks = sum(r['clicks'] for r in processed_regions)
    total_conversions = sum(r['conversions'] for r in processed_regions)
    total_cost = sum(r['cost'] for r in processed_regions)
    total_value = sum(r['conversion_value'] for r in processed_regions)
    avg_roas = (total_value / total_cost) if total_cost > 0 else 0
    avg_conv_rate = (total_conversions / total_clicks * 100) if total_clicks > 0 else 0

    # Add recommendations
    for region in processed_regions:
        region['recommendation'] = generate_bid_adjustment_recommendation(
            region['roas'],
            region['conversion_rate'],
            avg_roas,
            avg_conv_rate
        )

    output = {
        'metadata': {
            'generated_at': datetime.now().isoformat(),
            'customer_id': customer_id,
            'data_period': period_desc,
            'total_regions': len(processed_regions)
        },
        'summary': {
            'total_regions': len(processed_regions),
            'total_impressions': total_impressions,
            'total_clicks': total_clicks,
            'total_conversions': round(total_conversions, 2),
            'total_cost': round(total_cost, 2),
            'total_conversion_value': round(total_value, 2),
            'overall_ctr': round((total_clicks / total_impressions * 100) if total_impressions > 0 else 0, 2),
            'overall_conversion_rate': round(avg_conv_rate, 2),
            'overall_roas': round(avg_roas, 2)
        },
        'regions': processed_regions
    }

    return output


def main():
    parser = argparse.ArgumentParser(description='Collect geographic performance intelligence from Google Ads')
    parser.add_argument('--customer-id', required=True, help='Google Ads customer ID')
    parser.add_argument('--days', type=int, help='Number of days to look back (omit for all-time)')
    parser.add_argument('--all-time', action='store_true', help='Collect all-time data')

    args = parser.parse_args()

    days = None if args.all_time else args.days

    print("=" * 70)
    print("GEOGRAPHIC PERFORMANCE INTELLIGENCE COLLECTION")
    print("=" * 70)

    output = collect_geographic_data(args.customer_id, days)

    if not output:
        print("Failed to collect geographic data")
        sys.exit(1)

    # Save to file
    output_dir = Path(ROOT_DIR) / "ads_mcp" / "context" / "businesses" / "skidsteercabs" / "intelligence" / "phase-1-targeting"
    output_dir.mkdir(parents=True, exist_ok=True)
    output_file = output_dir / "geographic.yaml"

    with open(output_file, 'w') as f:
        yaml.dump(output, f, default_flow_style=False, sort_keys=False, allow_unicode=True)

    print(f"\n✅ Output saved to: {output_file}")
    print("\n" + "=" * 70)
    print("SUMMARY")
    print("=" * 70)
    print(f"Total Regions: {output['summary']['total_regions']}")
    print(f"Total Conversions: {output['summary']['total_conversions']}")
    print(f"Total Cost: ${output['summary']['total_cost']:,.2f}")
    print(f"Overall ROAS: {output['summary']['overall_roas']}x")
    print(f"\nTop 10 Performing Regions:")
    for i, region in enumerate(output['regions'][:10], 1):
        if region['conversions'] > 0:
            print(f"  {i}. {region['region']} - {region['conversions']} conv, ${region['cost']:.2f}, {region['roas']}x ROAS")
            print(f"      {region['recommendation']}")

    print("\n" + "=" * 70)
    print(f"✅ Complete! Data saved to {output_file}")
    print("=" * 70)


if __name__ == '__main__':
    main()


