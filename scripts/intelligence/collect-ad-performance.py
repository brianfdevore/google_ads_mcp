#!/usr/bin/env python3
"""
Collect ad performance intelligence from Google Ads.

Analyzes responsive search ad performance to identify best performing headlines and descriptions.

Usage:
    python3 collect-ad-performance.py --customer-id 1297582970 --all-time
    python3 collect-ad-performance.py --customer-id 1297582970 --days 90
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


def map_to_product_line(campaign_name: str) -> str:
    """Map campaign name to product line."""
    campaign_lower = campaign_name.lower()
    
    if 'door' in campaign_lower or 'window' in campaign_lower or 'enclosure' in campaign_lower:
        if 'ssc' in campaign_lower or 'skid steer' in campaign_lower:
            return 'Pro-Series SSC'
        elif 'ssdna' in campaign_lower:
            return 'Pro-Series SSDNA'
        return 'Replacement Doors & Windows'
    elif 'attachment' in campaign_lower:
        return 'Attachments'
    elif 'final drive' in campaign_lower or 'swing drive' in campaign_lower:
        return 'Final Drives'
    elif 'breaker' in campaign_lower or 'hydraulic' in campaign_lower:
        return 'Hydraulic Breakers'
    elif 'accessory' in campaign_lower or 'accessories' in campaign_lower:
        return 'Accessories'
    elif 'part' in campaign_lower:
        return 'Heavy Equipment Parts'
    elif 'stump' in campaign_lower:
        return 'Attachments'
    elif 'mixer' in campaign_lower or 'bmx' in campaign_lower:
        return 'Attachments'
    elif 'eterra' in campaign_lower:
        return 'Attachments'
    
    return 'Uncategorized'


def collect_ad_performance_data(customer_id: str, days: int = None):
    """Collect ad performance data from Google Ads."""
    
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
            ad_group_ad.ad.id,
            ad_group_ad.ad.type,
            ad_group_ad.ad.responsive_search_ad.headlines,
            ad_group_ad.ad.responsive_search_ad.descriptions,
            ad_group_ad.status,
            campaign.id,
            campaign.name,
            ad_group.id,
            ad_group.name,
            metrics.impressions,
            metrics.clicks,
            metrics.conversions,
            metrics.conversions_value,
            metrics.cost_micros,
            metrics.ctr,
            metrics.average_cpc
        FROM ad_group_ad
        WHERE metrics.impressions > 0
        {date_filter}
        AND ad_group_ad.ad.type = 'RESPONSIVE_SEARCH_AD'
        ORDER BY metrics.conversions DESC, metrics.clicks DESC
    """
    
    print(f"Collecting ad performance data for customer {customer_id}...")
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
        
        print(f"  Retrieved {len(results)} ad records")
        
    except GoogleAdsException as ex:
        print(f"Google Ads API error: {ex}")
        return None
    
    # Process ads
    processed_ads = []
    all_headlines = {}
    all_descriptions = {}
    
    for row in results:
        campaign_name = row.get('campaign.name', 'Unknown')
        product_line = map_to_product_line(campaign_name)
        
        # Extract headlines
        headlines_data = row.get('ad_group_ad.ad.responsive_search_ad.headlines', [])
        headlines = []
        if headlines_data:
            for h in headlines_data:
                text = h.text if hasattr(h, 'text') else str(h)
                headlines.append(text)
                
                # Track headline performance
                if text not in all_headlines:
                    all_headlines[text] = {'impressions': 0, 'clicks': 0, 'conversions': 0.0, 'cost': 0.0, 'value': 0.0}
                all_headlines[text]['impressions'] += row.get('metrics.impressions', 0)
                all_headlines[text]['clicks'] += row.get('metrics.clicks', 0)
                all_headlines[text]['conversions'] += row.get('metrics.conversions', 0.0)
                all_headlines[text]['cost'] += row.get('metrics.cost_micros', 0) / 1_000_000
                all_headlines[text]['value'] += row.get('metrics.conversions_value', 0.0)
        
        # Extract descriptions
        descriptions_data = row.get('ad_group_ad.ad.responsive_search_ad.descriptions', [])
        descriptions = []
        if descriptions_data:
            for d in descriptions_data:
                text = d.text if hasattr(d, 'text') else str(d)
                descriptions.append(text)
                
                # Track description performance
                if text not in all_descriptions:
                    all_descriptions[text] = {'impressions': 0, 'clicks': 0, 'conversions': 0.0, 'cost': 0.0, 'value': 0.0}
                all_descriptions[text]['impressions'] += row.get('metrics.impressions', 0)
                all_descriptions[text]['clicks'] += row.get('metrics.clicks', 0)
                all_descriptions[text]['conversions'] += row.get('metrics.conversions', 0.0)
                all_descriptions[text]['cost'] += row.get('metrics.cost_micros', 0) / 1_000_000
                all_descriptions[text]['value'] += row.get('metrics.conversions_value', 0.0)

        cost = row.get('metrics.cost_micros', 0) / 1_000_000
        conversions = row.get('metrics.conversions', 0.0)
        conversion_value = row.get('metrics.conversions_value', 0.0)
        clicks = row.get('metrics.clicks', 0)
        impressions = row.get('metrics.impressions', 0)

        ctr = round((clicks / impressions * 100) if impressions > 0 else 0, 2)
        conversion_rate = round((conversions / clicks * 100) if clicks > 0 else 0, 2)
        cost_per_conversion = round((cost / conversions) if conversions > 0 else 0, 2)
        roas = round((conversion_value / cost) if cost > 0 else 0, 2)

        processed_ads.append({
            'ad_id': row.get('ad_group_ad.ad.id'),
            'campaign_name': campaign_name,
            'ad_group_name': row.get('ad_group.name', 'Unknown'),
            'product_line': product_line,
            'status': row.get('ad_group_ad.status', 'UNKNOWN'),
            'headlines': headlines,
            'descriptions': descriptions,
            'impressions': impressions,
            'clicks': clicks,
            'conversions': round(conversions, 2),
            'conversion_value': round(conversion_value, 2),
            'cost': round(cost, 2),
            'ctr': ctr,
            'conversion_rate': conversion_rate,
            'cost_per_conversion': cost_per_conversion,
            'roas': roas
        })

    # Process headline performance
    processed_headlines = []
    for text, stats in all_headlines.items():
        ctr = round((stats['clicks'] / stats['impressions'] * 100) if stats['impressions'] > 0 else 0, 2)
        conversion_rate = round((stats['conversions'] / stats['clicks'] * 100) if stats['clicks'] > 0 else 0, 2)
        roas = round((stats['value'] / stats['cost']) if stats['cost'] > 0 else 0, 2)

        processed_headlines.append({
            'text': text,
            'impressions': stats['impressions'],
            'clicks': stats['clicks'],
            'conversions': round(stats['conversions'], 2),
            'cost': round(stats['cost'], 2),
            'ctr': ctr,
            'conversion_rate': conversion_rate,
            'roas': roas
        })

    # Process description performance
    processed_descriptions = []
    for text, stats in all_descriptions.items():
        ctr = round((stats['clicks'] / stats['impressions'] * 100) if stats['impressions'] > 0 else 0, 2)
        conversion_rate = round((stats['conversions'] / stats['clicks'] * 100) if stats['clicks'] > 0 else 0, 2)
        roas = round((stats['value'] / stats['cost']) if stats['cost'] > 0 else 0, 2)

        processed_descriptions.append({
            'text': text,
            'impressions': stats['impressions'],
            'clicks': stats['clicks'],
            'conversions': round(stats['conversions'], 2),
            'cost': round(stats['cost'], 2),
            'ctr': ctr,
            'conversion_rate': conversion_rate,
            'roas': roas
        })

    # Sort
    processed_ads.sort(key=lambda x: (x['conversions'], x['clicks']), reverse=True)
    processed_headlines.sort(key=lambda x: (x['conversions'], x['clicks']), reverse=True)
    processed_descriptions.sort(key=lambda x: (x['conversions'], x['clicks']), reverse=True)

    # Group by product line
    by_product_line = {}
    for ad in processed_ads:
        pl = ad['product_line']
        if pl not in by_product_line:
            by_product_line[pl] = {
                'ads': [],
                'total_impressions': 0,
                'total_clicks': 0,
                'total_conversions': 0,
                'total_cost': 0,
                'total_conversion_value': 0
            }
        by_product_line[pl]['ads'].append(ad)
        by_product_line[pl]['total_impressions'] += ad['impressions']
        by_product_line[pl]['total_clicks'] += ad['clicks']
        by_product_line[pl]['total_conversions'] += ad['conversions']
        by_product_line[pl]['total_cost'] += ad['cost']
        by_product_line[pl]['total_conversion_value'] += ad['conversion_value']

    # Calculate metrics for each product line
    for pl, data in by_product_line.items():
        data['ad_count'] = len(data['ads'])
        data['converting_ads'] = len([a for a in data['ads'] if a['conversions'] > 0])
        data['ctr'] = round((data['total_clicks'] / data['total_impressions'] * 100) if data['total_impressions'] > 0 else 0, 2)
        data['conversion_rate'] = round((data['total_conversions'] / data['total_clicks'] * 100) if data['total_clicks'] > 0 else 0, 2)
        data['roas'] = round((data['total_conversion_value'] / data['total_cost']) if data['total_cost'] > 0 else 0, 2)
        data['ads'].sort(key=lambda x: (x['conversions'], x['clicks']), reverse=True)

    # Group by campaign
    by_campaign = {}
    for ad in processed_ads:
        campaign = ad['campaign_name']
        if campaign not in by_campaign:
            by_campaign[campaign] = []
        by_campaign[campaign].append(ad)

    # Calculate summary stats
    total_ads = len(processed_ads)
    converting_ads = len([a for a in processed_ads if a['conversions'] > 0])
    total_impressions = sum(a['impressions'] for a in processed_ads)
    total_clicks = sum(a['clicks'] for a in processed_ads)
    total_conversions = sum(a['conversions'] for a in processed_ads)
    total_cost = sum(a['cost'] for a in processed_ads)
    total_value = sum(a['conversion_value'] for a in processed_ads)

    output = {
        'metadata': {
            'generated_at': datetime.now().isoformat(),
            'customer_id': customer_id,
            'data_period': period_desc
        },
        'summary': {
            'total_ads': total_ads,
            'converting_ads': converting_ads,
            'total_impressions': total_impressions,
            'total_clicks': total_clicks,
            'total_conversions': round(total_conversions, 2),
            'total_cost': round(total_cost, 2),
            'total_conversion_value': round(total_value, 2),
            'overall_ctr': round((total_clicks / total_impressions * 100) if total_impressions > 0 else 0, 2),
            'overall_conversion_rate': round((total_conversions / total_clicks * 100) if total_clicks > 0 else 0, 2),
            'overall_roas': round((total_value / total_cost) if total_cost > 0 else 0, 2)
        },
        'by_product_line': by_product_line,
        'by_campaign': {campaign: ads for campaign, ads in by_campaign.items()},
        'all_ads': processed_ads,
        'top_headlines': processed_headlines[:50],
        'top_descriptions': processed_descriptions[:50]
    }

    return output


def main():
    parser = argparse.ArgumentParser(description='Collect ad performance intelligence from Google Ads')
    parser.add_argument('--customer-id', required=True, help='Google Ads customer ID')
    parser.add_argument('--days', type=int, help='Number of days to look back (omit for all-time)')
    parser.add_argument('--all-time', action='store_true', help='Collect all-time data')

    args = parser.parse_args()

    days = None if args.all_time else args.days

    print("=" * 70)
    print("AD PERFORMANCE INTELLIGENCE COLLECTION")
    print("=" * 70)

    output = collect_ad_performance_data(args.customer_id, days)

    if not output:
        print("Failed to collect ad performance data")
        sys.exit(1)

    # Save to file
    output_dir = Path(ROOT_DIR) / "ads_mcp" / "context" / "businesses" / "skidsteercabs" / "intelligence" / "phase-1-creative"
    output_dir.mkdir(parents=True, exist_ok=True)
    output_file = output_dir / "ad-performance.yaml"

    with open(output_file, 'w') as f:
        yaml.dump(output, f, default_flow_style=False, sort_keys=False, allow_unicode=True)

    print(f"\n✅ Output saved to: {output_file}")
    print("\n" + "=" * 70)
    print("SUMMARY")
    print("=" * 70)
    print(f"Total Ads: {output['summary']['total_ads']}")
    print(f"Converting Ads: {output['summary']['converting_ads']}")
    print(f"Total Conversions: {output['summary']['total_conversions']}")
    print(f"Total Cost: ${output['summary']['total_cost']:,.2f}")
    print(f"Overall ROAS: {output['summary']['overall_roas']}x")

    print(f"\nTop 5 Performing Headlines:")
    for i, headline in enumerate(output['top_headlines'][:5], 1):
        print(f"  {i}. \"{headline['text']}\" - {headline['conversions']} conv, {headline['roas']}x ROAS")

    print(f"\nTop 5 Performing Descriptions:")
    for i, desc in enumerate(output['top_descriptions'][:5], 1):
        print(f"  {i}. \"{desc['text']}\" - {desc['conversions']} conv, {desc['roas']}x ROAS")

    print("\n" + "=" * 70)
    print(f"✅ Complete! Data saved to {output_file}")
    print("=" * 70)


if __name__ == '__main__':
    main()

