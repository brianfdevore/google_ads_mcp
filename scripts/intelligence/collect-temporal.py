#!/usr/bin/env python3
"""
Collect temporal performance intelligence from Google Ads.

Analyzes performance by day of week and hour of day to identify optimal bidding schedules.

Usage:
    python3 collect-temporal.py --customer-id 1297582970 --all-time
    python3 collect-temporal.py --customer-id 1297582970 --days 90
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


def collect_temporal_data(customer_id: str, days: int = None):
    """Collect temporal performance data from Google Ads."""
    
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
            segments.day_of_week,
            segments.hour,
            campaign.id,
            campaign.name,
            metrics.impressions,
            metrics.clicks,
            metrics.conversions,
            metrics.conversions_value,
            metrics.cost_micros,
            metrics.ctr,
            metrics.average_cpc
        FROM campaign
        WHERE metrics.impressions > 0
        {date_filter}
        ORDER BY metrics.conversions DESC, metrics.clicks DESC
    """
    
    print(f"Collecting temporal data for customer {customer_id}...")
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
        
        print(f"  Retrieved {len(results)} temporal records")
        
    except GoogleAdsException as ex:
        print(f"Google Ads API error: {ex}")
        return None
    
    # Aggregate by day of week
    by_day = {}
    # Aggregate by hour
    by_hour = {}
    
    for row in results:
        day = row.get('segments.day_of_week', 'UNKNOWN')
        hour = row.get('segments.hour', -1)
        
        # By day
        if day not in by_day:
            by_day[day] = {
                'day_of_week': day,
                'impressions': 0,
                'clicks': 0,
                'conversions': 0.0,
                'conversion_value': 0.0,
                'cost': 0.0
            }
        
        by_day[day]['impressions'] += row.get('metrics.impressions', 0)
        by_day[day]['clicks'] += row.get('metrics.clicks', 0)
        by_day[day]['conversions'] += row.get('metrics.conversions', 0.0)
        by_day[day]['conversion_value'] += row.get('metrics.conversions_value', 0.0)
        by_day[day]['cost'] += row.get('metrics.cost_micros', 0) / 1_000_000
        
        # By hour
        if hour not in by_hour:
            by_hour[hour] = {
                'hour': hour,
                'impressions': 0,
                'clicks': 0,
                'conversions': 0.0,
                'conversion_value': 0.0,
                'cost': 0.0
            }
        
        by_hour[hour]['impressions'] += row.get('metrics.impressions', 0)
        by_hour[hour]['clicks'] += row.get('metrics.clicks', 0)
        by_hour[hour]['conversions'] += row.get('metrics.conversions', 0.0)
        by_hour[hour]['conversion_value'] += row.get('metrics.conversions_value', 0.0)
        by_hour[hour]['cost'] += row.get('metrics.cost_micros', 0) / 1_000_000
    
    # Process days
    processed_days = []
    for key, data in by_day.items():
        ctr = round((data['clicks'] / data['impressions'] * 100) if data['impressions'] > 0 else 0, 2)
        conversion_rate = round((data['conversions'] / data['clicks'] * 100) if data['clicks'] > 0 else 0, 2)
        cost_per_conversion = round((data['cost'] / data['conversions']) if data['conversions'] > 0 else 0, 2)
        roas = round((data['conversion_value'] / data['cost']) if data['cost'] > 0 else 0, 2)
        
        processed_days.append({
            'day_of_week': data['day_of_week'],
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
    
    # Process hours
    processed_hours = []
    for key, data in by_hour.items():
        ctr = round((data['clicks'] / data['impressions'] * 100) if data['impressions'] > 0 else 0, 2)
        conversion_rate = round((data['conversions'] / data['clicks'] * 100) if data['clicks'] > 0 else 0, 2)
        cost_per_conversion = round((data['cost'] / data['conversions']) if data['conversions'] > 0 else 0, 2)
        roas = round((data['conversion_value'] / data['cost']) if data['cost'] > 0 else 0, 2)
        
        processed_hours.append({
            'hour': data['hour'],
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
    
    # Sort
    processed_days.sort(key=lambda x: x['conversions'], reverse=True)
    processed_hours.sort(key=lambda x: x['hour'])
    
    # Calculate summary stats
    total_impressions = sum(d['impressions'] for d in processed_days)
    total_clicks = sum(d['clicks'] for d in processed_days)
    total_conversions = sum(d['conversions'] for d in processed_days)
    total_cost = sum(d['cost'] for d in processed_days)
    total_value = sum(d['conversion_value'] for d in processed_days)
    avg_roas = (total_value / total_cost) if total_cost > 0 else 0
    avg_conv_rate = (total_conversions / total_clicks * 100) if total_clicks > 0 else 0
    
    # Add recommendations
    for day in processed_days:
        day['recommendation'] = generate_bid_adjustment_recommendation(
            day['roas'], day['conversion_rate'], avg_roas, avg_conv_rate
        )
    
    for hour in processed_hours:
        hour['recommendation'] = generate_bid_adjustment_recommendation(
            hour['roas'], hour['conversion_rate'], avg_roas, avg_conv_rate
        )
    
    output = {
        'metadata': {
            'generated_at': datetime.now().isoformat(),
            'customer_id': customer_id,
            'data_period': period_desc
        },
        'summary': {
            'total_impressions': total_impressions,
            'total_clicks': total_clicks,
            'total_conversions': round(total_conversions, 2),
            'total_cost': round(total_cost, 2),
            'total_conversion_value': round(total_value, 2),
            'overall_ctr': round((total_clicks / total_impressions * 100) if total_impressions > 0 else 0, 2),
            'overall_conversion_rate': round(avg_conv_rate, 2),
            'overall_roas': round(avg_roas, 2)
        },
        'by_day_of_week': processed_days,
        'by_hour': processed_hours
    }
    
    return output


def main():
    parser = argparse.ArgumentParser(description='Collect temporal performance intelligence from Google Ads')
    parser.add_argument('--customer-id', required=True, help='Google Ads customer ID')
    parser.add_argument('--days', type=int, help='Number of days to look back (omit for all-time)')
    parser.add_argument('--all-time', action='store_true', help='Collect all-time data')
    
    args = parser.parse_args()
    
    days = None if args.all_time else args.days
    
    print("=" * 70)
    print("TEMPORAL PERFORMANCE INTELLIGENCE COLLECTION")
    print("=" * 70)
    
    output = collect_temporal_data(args.customer_id, days)
    
    if not output:
        print("Failed to collect temporal data")
        sys.exit(1)
    
    # Save to file
    output_dir = Path(ROOT_DIR) / "ads_mcp" / "context" / "businesses" / "skidsteercabs" / "intelligence" / "phase-1-targeting"
    output_dir.mkdir(parents=True, exist_ok=True)
    output_file = output_dir / "temporal.yaml"
    
    with open(output_file, 'w') as f:
        yaml.dump(output, f, default_flow_style=False, sort_keys=False, allow_unicode=True)
    
    print(f"\n✅ Output saved to: {output_file}")
    print("\n" + "=" * 70)
    print("SUMMARY")
    print("=" * 70)
    print(f"Total Conversions: {output['summary']['total_conversions']}")
    print(f"Total Cost: ${output['summary']['total_cost']:,.2f}")
    print(f"Overall ROAS: {output['summary']['overall_roas']}x")
    print(f"\nTop Performing Days:")
    for day in output['by_day_of_week'][:5]:
        print(f"  {day['day_of_week']}: {day['conversions']} conv, {day['roas']}x ROAS - {day['recommendation']}")
    
    print("\n" + "=" * 70)
    print(f"✅ Complete! Data saved to {output_file}")
    print("=" * 70)


if __name__ == '__main__':
    main()
