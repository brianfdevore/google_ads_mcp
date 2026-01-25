#!/usr/bin/env python3
"""
Collect keyword performance intelligence from Google Ads.

This script analyzes keyword performance across all campaigns and organizes
data by product line and campaign for building new product line-aligned campaigns.

Usage:
    python3 collect-keywords.py --customer-id 1297582970 --all-time
    python3 collect-keywords.py --customer-id 1297582970 --days 90
"""

import argparse
import os
import sys
from datetime import datetime, timedelta
from pathlib import Path
import yaml

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from google.ads.googleads.client import GoogleAdsClient
from google.ads.googleads.errors import GoogleAdsException
from google.ads.googleads.util import get_nested_attr
from ads_mcp.utils import ROOT_DIR


def map_to_product_line(keyword_text: str) -> str:
    """Map keyword to product line based on text."""
    kw_lower = keyword_text.lower()
    
    # SSDNA
    if 'ssdna' in kw_lower:
        return 'Pro-Series SSDNA'
    
    # SSC / Skid Steer Cabs
    if any(x in kw_lower for x in ['ssc', 'skid steer cab', 'skidsteer cab', 'skid loader cab']):
        return 'Pro-Series SSC'
    
    # Accessories
    if any(x in kw_lower for x in ['heater', 'wiper', 'mirror', 'light', 'accessory', 'accessories']):
        return 'Accessories'
    
    # Doors & Windows
    if any(x in kw_lower for x in ['door', 'window', 'glass', 'polycarbonate', 'lexan']):
        return 'Doors & Windows'
    
    # Enclosures
    if any(x in kw_lower for x in ['enclosure', 'cab kit', 'cab enclosure']):
        return 'Enclosures'
    
    # Eterra
    if 'eterra' in kw_lower:
        return 'Eterra Attachments'
    
    # BMX
    if 'bmx' in kw_lower or 'mixer' in kw_lower:
        return 'BMX Mixers'
    
    # Excavator
    if any(x in kw_lower for x in ['excavator', 'final drive']):
        return 'Excavator Parts'
    
    # Kubota
    if 'kubota' in kw_lower:
        return 'Kubota Parts'
    
    # Takeuchi
    if 'takeuchi' in kw_lower:
        return 'Takeuchi Parts'
    
    return 'Uncategorized'


def generate_recommendation(data, ctr, conversion_rate, cost_per_conversion, roas):
    """Generate recommendation based on keyword performance."""
    
    # High performers
    if data['conversions'] >= 5 and roas >= 5:
        return "EXCELLENT - Increase bids and budget allocation"
    elif data['conversions'] >= 3 and roas >= 3:
        return "STRONG PERFORMER - Maintain or increase bids"
    elif data['conversions'] >= 1 and roas >= 2:
        return "GOOD PERFORMER - Monitor and optimize"
    
    # High spend but poor performance
    elif data['cost'] >= 100 and data['conversions'] == 0:
        return "PAUSE - High spend with no conversions"
    elif data['cost'] >= 50 and roas < 1:
        return "REVIEW - Poor ROAS, consider pausing or lowering bids"
    
    # Low CTR
    elif data['impressions'] >= 100 and ctr < 1:
        return "LOW CTR - Improve ad relevance or pause"
    
    # Moderate performers
    elif data['clicks'] >= 10:
        return "MONITOR - Needs more data or optimization"
    
    return "INSUFFICIENT DATA"


def collect_keyword_data(customer_id: str, days: int = None):
    """Collect keyword performance data from Google Ads."""
    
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
            ad_group_criterion.keyword.text,
            ad_group_criterion.keyword.match_type,
            ad_group_criterion.criterion_id,
            ad_group_criterion.status,
            ad_group_criterion.quality_info.quality_score,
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
        FROM keyword_view
        WHERE metrics.impressions > 0
        {date_filter}
        ORDER BY metrics.conversions DESC, metrics.clicks DESC
    """
    
    print(f"Collecting keyword data for customer {customer_id}...")
    print(f"  Using {period_desc} data for maximum intelligence")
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

        print(f"  Retrieved {len(results)} keyword records")

    except GoogleAdsException as ex:
        print(f"Google Ads API error: {ex}")
        return None

    # Aggregate by keyword text + match type + campaign
    aggregated = {}
    for row in results:
        keyword_text = row.get('ad_group_criterion.keyword.text', '')
        match_type = row.get('ad_group_criterion.keyword.match_type', '')
        campaign_name = row.get('campaign.name', '')
        campaign_id = row.get('campaign.id', '')
        ad_group_name = row.get('ad_group.name', '')
        criterion_id = row.get('ad_group_criterion.criterion_id', '')
        status = row.get('ad_group_criterion.status', '')
        quality_score = row.get('ad_group_criterion.quality_info.quality_score')

        key = (keyword_text, match_type, campaign_name)

        if key not in aggregated:
            aggregated[key] = {
                'keyword': keyword_text,
                'match_type': match_type,
                'campaign': campaign_name,
                'campaign_id': str(campaign_id),
                'ad_group': ad_group_name,
                'criterion_id': str(criterion_id),
                'status': status,
                'quality_score': quality_score if quality_score else 0,
                'impressions': 0,
                'clicks': 0,
                'conversions': 0.0,
                'conversion_value': 0.0,
                'cost': 0.0
            }

        aggregated[key]['impressions'] += row.get('metrics.impressions', 0)
        aggregated[key]['clicks'] += row.get('metrics.clicks', 0)
        aggregated[key]['conversions'] += row.get('metrics.conversions', 0.0)
        aggregated[key]['conversion_value'] += row.get('metrics.conversions_value', 0.0)
        aggregated[key]['cost'] += row.get('metrics.cost_micros', 0) / 1_000_000

    # Process into final format
    processed_keywords = []
    for key, data in aggregated.items():
        # Calculate metrics
        ctr = round((data['clicks'] / data['impressions'] * 100) if data['impressions'] > 0 else 0, 2)
        conversion_rate = round((data['conversions'] / data['clicks'] * 100) if data['clicks'] > 0 else 0, 2)
        cost_per_conversion = round((data['cost'] / data['conversions']) if data['conversions'] > 0 else 0, 2)
        roas = round((data['conversion_value'] / data['cost']) if data['cost'] > 0 else 0, 2)

        # Map to product line
        product_line = map_to_product_line(data['keyword'])

        # Generate recommendation
        recommendation = generate_recommendation(data, ctr, conversion_rate, cost_per_conversion, roas)

        processed_keywords.append({
            'keyword': data['keyword'],
            'match_type': data['match_type'],
            'status': data['status'],
            'quality_score': data['quality_score'],
            'campaign': data['campaign'],
            'campaign_id': data['campaign_id'],
            'ad_group': data['ad_group'],
            'criterion_id': data['criterion_id'],
            'impressions': data['impressions'],
            'clicks': data['clicks'],
            'conversions': round(data['conversions'], 2),
            'conversion_value': round(data['conversion_value'], 2),
            'cost': round(data['cost'], 2),
            'ctr': ctr,
            'conversion_rate': conversion_rate,
            'cost_per_conversion': cost_per_conversion,
            'roas': roas,
            'product_line': product_line,
            'recommendation': recommendation
        })

    # Sort by conversions desc, then clicks desc
    processed_keywords.sort(key=lambda x: (x['conversions'], x['clicks']), reverse=True)

    # Calculate summary stats
    total_impressions = sum(k['impressions'] for k in processed_keywords)
    total_clicks = sum(k['clicks'] for k in processed_keywords)
    total_conversions = sum(k['conversions'] for k in processed_keywords)
    total_cost = sum(k['cost'] for k in processed_keywords)
    total_value = sum(k['conversion_value'] for k in processed_keywords)
    converting_keywords = len([k for k in processed_keywords if k['conversions'] > 0])

    # Group by campaign
    by_campaign = {}
    for kw in processed_keywords:
        campaign = kw['campaign']
        if campaign not in by_campaign:
            by_campaign[campaign] = []
        by_campaign[campaign].append(kw)

    # Group by product line
    by_product_line = {}
    for kw in processed_keywords:
        pl = kw['product_line']
        if pl not in by_product_line:
            by_product_line[pl] = {
                'keywords': [],
                'total_impressions': 0,
                'total_clicks': 0,
                'total_conversions': 0,
                'total_cost': 0,
                'total_conversion_value': 0
            }
        by_product_line[pl]['keywords'].append(kw)
        by_product_line[pl]['total_impressions'] += kw['impressions']
        by_product_line[pl]['total_clicks'] += kw['clicks']
        by_product_line[pl]['total_conversions'] += kw['conversions']
        by_product_line[pl]['total_cost'] += kw['cost']
        by_product_line[pl]['total_conversion_value'] += kw['conversion_value']

    # Calculate metrics for each product line
    for pl, data in by_product_line.items():
        data['keyword_count'] = len(data['keywords'])
        data['converting_keywords'] = len([k for k in data['keywords'] if k['conversions'] > 0])
        data['ctr'] = round((data['total_clicks'] / data['total_impressions'] * 100) if data['total_impressions'] > 0 else 0, 2)
        data['conversion_rate'] = round((data['total_conversions'] / data['total_clicks'] * 100) if data['total_clicks'] > 0 else 0, 2)
        data['roas'] = round((data['total_conversion_value'] / data['total_cost']) if data['total_cost'] > 0 else 0, 2)
        data['total_conversions'] = round(data['total_conversions'], 2)
        data['total_cost'] = round(data['total_cost'], 2)
        data['total_conversion_value'] = round(data['total_conversion_value'], 2)
        # Sort keywords by conversions
        data['keywords'].sort(key=lambda x: (x['conversions'], x['clicks']), reverse=True)

    output = {
        'metadata': {
            'generated_at': datetime.now().isoformat(),
            'customer_id': customer_id,
            'data_period': period_desc,
            'total_keywords': len(processed_keywords),
            'total_campaigns': len(by_campaign),
            'total_product_lines': len(by_product_line)
        },
        'summary': {
            'total_keywords': len(processed_keywords),
            'converting_keywords': converting_keywords,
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
        'by_campaign': {campaign: [{'keyword': k['keyword'], 'match_type': k['match_type'], 'conversions': k['conversions'], 'clicks': k['clicks'], 'cost': k['cost'], 'roas': k['roas'], 'product_line': k['product_line']} for k in keywords] for campaign, keywords in by_campaign.items()},
        'all_keywords': processed_keywords
    }

    return output


def main():
    parser = argparse.ArgumentParser(description='Collect keyword performance intelligence from Google Ads')
    parser.add_argument('--customer-id', required=True, help='Google Ads customer ID')
    parser.add_argument('--days', type=int, help='Number of days to look back (omit for all-time)')
    parser.add_argument('--all-time', action='store_true', help='Collect all-time data')

    args = parser.parse_args()

    days = None if args.all_time else args.days

    print("=" * 70)
    print("KEYWORD PERFORMANCE INTELLIGENCE COLLECTION")
    print("=" * 70)

    output = collect_keyword_data(args.customer_id, days)

    if not output:
        print("Failed to collect keyword data")
        sys.exit(1)

    # Save to file
    output_dir = Path(ROOT_DIR) / "ads_mcp" / "context" / "businesses" / "skidsteercabs" / "intelligence" / "phase-1-search-behavior"
    output_dir.mkdir(parents=True, exist_ok=True)
    output_file = output_dir / "keywords.yaml"

    with open(output_file, 'w') as f:
        yaml.dump(output, f, default_flow_style=False, sort_keys=False, allow_unicode=True)

    print(f"\n✅ Output saved to: {output_file}")
    print("\n" + "=" * 70)
    print("SUMMARY")
    print("=" * 70)
    print(f"Total Keywords: {output['summary']['total_keywords']}")
    print(f"Converting Keywords: {output['summary']['converting_keywords']}")
    print(f"Total Conversions: {output['summary']['total_conversions']}")
    print(f"Total Cost: ${output['summary']['total_cost']:,.2f}")
    print(f"Overall ROAS: {output['summary']['overall_roas']}x")
    print(f"\nTop 10 Converting Keywords:")
    for i, kw in enumerate(output['all_keywords'][:10], 1):
        if kw['conversions'] > 0:
            print(f"  {i}. \"{kw['keyword']}\" [{kw['match_type']}] - {kw['conversions']} conv, ${kw['cost']:.2f}, {kw['roas']}x ROAS")

    print("\n" + "=" * 70)
    print(f"✅ Complete! Data saved to {output_file}")
    print("=" * 70)


if __name__ == '__main__':
    main()


