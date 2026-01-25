#!/usr/bin/env python3
"""
Collect Search Term Intelligence

Extracts actual search queries that triggered ads from Google Ads.
Maps search terms to product lines and identifies opportunities.

Usage:
    python3 scripts/intelligence/collect-search-terms.py --customer-id 1297582970 --all-time
    python3 scripts/intelligence/collect-search-terms.py --customer-id 1297582970 --days 90
"""

import os
import sys
import argparse
import yaml
from datetime import datetime, timedelta
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from google.ads.googleads.client import GoogleAdsClient
from google.ads.googleads.errors import GoogleAdsException
from google.ads.googleads.util import get_nested_attr
from ads_mcp.utils import ROOT_DIR

# Product line tags for mapping
PRODUCT_LINE_TAGS = {
    'pro-series-kit-ssdna': 'Pro-Series SSDNA',
    'pro-series-kit-ssc': 'Pro-Series SSC',
    'replacement-doors-and-windows-depco': 'Replacement Doors (Depco)',
    'replacement-doors-and-windows-shields': 'Replacement Doors (Shields)',
    'replacement-doors-and-windows-ssc': 'Replacement Doors (SSC)',
    'accessories': 'Accessories',
    'nylon-cab-enclosure': 'Nylon Cab Enclosures',
    'attachments': 'Attachments',
    'heavy-equipment-parts': 'Heavy Equipment Parts',
    'final-drives': 'Final Drives',
    'hydraulic-breakers': 'Hydraulic Breakers'
}


def collect_search_terms(customer_id: str, days: int = None, all_time: bool = False):
    """Collect search term performance data from Google Ads."""

    print(f"Collecting search term data for customer {customer_id}...")

    # Build date filter
    if all_time:
        date_filter = ""
        period_desc = "All-time"
        print("  Using ALL-TIME data for maximum intelligence")
    elif days:
        date_filter = f"AND segments.date DURING LAST_{days}_DAYS"
        period_desc = f"Last {days} days"
        print(f"  Using last {days} days of data")
    else:
        date_filter = "AND segments.date DURING LAST_90_DAYS"
        period_desc = "Last 90 days"
        print("  Using last 90 days of data (default)")

    # GAQL query to get search term performance
    query = f"""
        SELECT
            search_term_view.search_term,
            search_term_view.status,
            campaign.id,
            campaign.name,
            ad_group.id,
            ad_group.name,
            segments.keyword.info.text,
            segments.keyword.info.match_type,
            metrics.impressions,
            metrics.clicks,
            metrics.conversions,
            metrics.conversions_value,
            metrics.cost_micros,
            metrics.ctr,
            metrics.average_cpc
        FROM search_term_view
        WHERE metrics.impressions > 0
        {date_filter}
        ORDER BY metrics.conversions DESC, metrics.clicks DESC
    """

    print("  Executing GAQL query...")

    # Load Google Ads client
    default_path = os.path.expanduser("~/Desktop/GoogleAdsMCP/google-ads.yaml")
    credentials_path = os.environ.get("GOOGLE_ADS_CREDENTIALS", default_path)

    if not os.path.exists(credentials_path):
        # Try ROOT_DIR as fallback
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
                    # Convert proto enums to strings
                    if hasattr(value, 'name'):
                        value = value.name
                    row_data[field] = value
                results.append(row_data)

        print(f"  Retrieved {len(results)} search term records")

    except GoogleAdsException as e:
        print(f"  ERROR: {e}")
        raise
    
    # Process and aggregate search terms
    search_terms = {}

    for row in results:
        term = str(row.get('search_term_view.search_term', '')).lower()
        if not term:
            continue

        if term not in search_terms:
            search_terms[term] = {
                'term': term,
                'status': str(row.get('search_term_view.status', 'UNKNOWN')),
                'impressions': 0,
                'clicks': 0,
                'conversions': 0.0,
                'conversion_value': 0.0,
                'cost': 0.0,
                'campaigns': set(),
                'ad_groups': set(),
                'keywords_triggered': set(),
                'match_types_triggered': set()
            }

        st = search_terms[term]
        st['impressions'] += int(row.get('metrics.impressions', 0) or 0)
        st['clicks'] += int(row.get('metrics.clicks', 0) or 0)
        st['conversions'] += float(row.get('metrics.conversions', 0) or 0)
        st['conversion_value'] += float(row.get('metrics.conversions_value', 0) or 0)
        cost_micros = row.get('metrics.cost_micros', 0) or 0
        st['cost'] += float(cost_micros) / 1_000_000

        campaign_name = row.get('campaign.name', '')
        if campaign_name:
            st['campaigns'].add(str(campaign_name))

        ad_group_name = row.get('ad_group.name', '')
        if ad_group_name:
            st['ad_groups'].add(str(ad_group_name))

        keyword = row.get('segments.keyword.info.text', '')
        if keyword:
            st['keywords_triggered'].add(str(keyword))

        match_type = row.get('segments.keyword.info.match_type', '')
        if match_type:
            st['match_types_triggered'].add(str(match_type))
    
    # Calculate metrics and map to product lines
    processed_terms = []
    
    for term, data in search_terms.items():
        # Calculate derived metrics
        ctr = (data['clicks'] / data['impressions'] * 100) if data['impressions'] > 0 else 0
        conversion_rate = (data['conversions'] / data['clicks'] * 100) if data['clicks'] > 0 else 0
        cost_per_conversion = (data['cost'] / data['conversions']) if data['conversions'] > 0 else 0
        roas = (data['conversion_value'] / data['cost']) if data['cost'] > 0 else 0
        
        # Map to product line (simple keyword matching for now)
        product_line = map_to_product_line(term)
        
        # Determine recommendation
        recommendation = generate_recommendation(data, ctr, conversion_rate, cost_per_conversion, roas)
        
        processed_terms.append({
            'term': term,
            'status': data['status'],
            'impressions': data['impressions'],
            'clicks': data['clicks'],
            'conversions': round(data['conversions'], 2),
            'conversion_value': round(data['conversion_value'], 2),
            'cost': round(data['cost'], 2),
            'ctr': round(ctr, 2),
            'conversion_rate': round(conversion_rate, 2),
            'cost_per_conversion': round(cost_per_conversion, 2) if cost_per_conversion > 0 else 0,
            'roas': round(roas, 2),
            'product_line': product_line,
            'campaigns': sorted(list(data['campaigns'])),
            'keywords_triggered': sorted(list(data['keywords_triggered'])),
            'match_types_triggered': sorted(list(data['match_types_triggered'])),
            'recommendation': recommendation
        })
    
    # Sort by conversions desc, then clicks desc
    processed_terms.sort(key=lambda x: (x['conversions'], x['clicks']), reverse=True)

    # Calculate summary stats
    total_impressions = sum(t['impressions'] for t in processed_terms)
    total_clicks = sum(t['clicks'] for t in processed_terms)
    total_conversions = sum(t['conversions'] for t in processed_terms)
    total_cost = sum(t['cost'] for t in processed_terms)
    total_value = sum(t['conversion_value'] for t in processed_terms)
    converting_terms = len([t for t in processed_terms if t['conversions'] > 0])

    # Group by campaign
    by_campaign = {}
    for term in processed_terms:
        for campaign in term['campaigns']:
            if campaign not in by_campaign:
                by_campaign[campaign] = []
            by_campaign[campaign].append(term)

    # Group by product line
    by_product_line = {}
    for term in processed_terms:
        pl = term['product_line']
        if pl not in by_product_line:
            by_product_line[pl] = {
                'terms': [],
                'total_impressions': 0,
                'total_clicks': 0,
                'total_conversions': 0,
                'total_cost': 0,
                'total_conversion_value': 0
            }
        by_product_line[pl]['terms'].append(term)
        by_product_line[pl]['total_impressions'] += term['impressions']
        by_product_line[pl]['total_clicks'] += term['clicks']
        by_product_line[pl]['total_conversions'] += term['conversions']
        by_product_line[pl]['total_cost'] += term['cost']
        by_product_line[pl]['total_conversion_value'] += term['conversion_value']

    # Calculate metrics for each product line
    for pl, data in by_product_line.items():
        data['term_count'] = len(data['terms'])
        data['converting_terms'] = len([t for t in data['terms'] if t['conversions'] > 0])
        data['ctr'] = round((data['total_clicks'] / data['total_impressions'] * 100) if data['total_impressions'] > 0 else 0, 2)
        data['conversion_rate'] = round((data['total_conversions'] / data['total_clicks'] * 100) if data['total_clicks'] > 0 else 0, 2)
        data['roas'] = round((data['total_conversion_value'] / data['total_cost']) if data['total_cost'] > 0 else 0, 2)
        data['total_conversions'] = round(data['total_conversions'], 2)
        data['total_cost'] = round(data['total_cost'], 2)
        data['total_conversion_value'] = round(data['total_conversion_value'], 2)
        # Sort terms by conversions
        data['terms'].sort(key=lambda x: (x['conversions'], x['clicks']), reverse=True)

    output = {
        'metadata': {
            'generated_at': datetime.now().isoformat(),
            'customer_id': customer_id,
            'data_period': period_desc,
            'total_search_terms': len(processed_terms),
            'total_campaigns': len(by_campaign),
            'total_product_lines': len(by_product_line)
        },
        'summary': {
            'total_search_terms': len(processed_terms),
            'converting_terms': converting_terms,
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
        'by_campaign': {campaign: [{'term': t['term'], 'conversions': t['conversions'], 'clicks': t['clicks'], 'cost': t['cost'], 'roas': t['roas'], 'product_line': t['product_line']} for t in terms] for campaign, terms in by_campaign.items()},
        'all_search_terms': processed_terms
    }

    return output


def map_to_product_line(search_term: str) -> str:
    """Map search term to product line based on keywords."""
    term_lower = search_term.lower()

    # SSDNA
    if 'ssdna' in term_lower:
        return 'Pro-Series SSDNA'

    # SSC / Skid Steer Cabs
    if any(x in term_lower for x in ['ssc', 'skid steer cab', 'skidsteer cab']):
        return 'Pro-Series SSC'

    # Accessories
    if any(x in term_lower for x in ['heater', 'wiper', 'mirror', 'light', 'accessory']):
        return 'Accessories'

    # Replacement doors/windows
    if any(x in term_lower for x in ['door', 'window', 'glass', 'plexiglass']):
        if 'depco' in term_lower:
            return 'Replacement Doors (Depco)'
        elif 'shields' in term_lower:
            return 'Replacement Doors (Shields)'
        else:
            return 'Replacement Doors (Generic)'

    # Nylon enclosures
    if 'nylon' in term_lower or 'vinyl' in term_lower:
        return 'Nylon Cab Enclosures'

    # Attachments
    if any(x in term_lower for x in ['attachment', 'bucket', 'grapple']):
        return 'Attachments'

    # Final drives
    if 'final drive' in term_lower:
        return 'Final Drives'

    # Hydraulic breakers
    if 'breaker' in term_lower or 'hammer' in term_lower:
        return 'Hydraulic Breakers'

    # Generic enclosure/cab
    if any(x in term_lower for x in ['enclosure', 'cab', 'canopy']):
        return 'Generic Enclosures'

    return 'Uncategorized'


def generate_recommendation(data, ctr, conversion_rate, cost_per_conversion, roas):
    """Generate recommendation based on performance metrics."""

    # High performers
    if data['conversions'] >= 5 and roas >= 5:
        return "HIGH PRIORITY - Add as exact match keyword, increase bids"
    elif data['conversions'] >= 3 and roas >= 3:
        return "STRONG PERFORMER - Add as phrase match keyword"
    elif data['conversions'] >= 1 and roas >= 2:
        return "GOOD PERFORMER - Consider adding as keyword"

    # High clicks but no conversions
    elif data['clicks'] >= 20 and data['conversions'] == 0:
        return "INVESTIGATE - High clicks but no conversions, check landing page"

    # Low CTR
    elif data['impressions'] >= 100 and ctr < 1:
        return "LOW CTR - Consider as negative keyword or improve ad relevance"

    # Expensive non-converters
    elif data['cost'] >= 50 and data['conversions'] == 0:
        return "WASTE - Add as negative keyword"

    # Moderate performers
    elif data['clicks'] >= 5:
        return "MONITOR - Needs more data"

    return "INSUFFICIENT DATA"


def save_output(output, business_name='skidsteercabs'):
    """Save output to YAML file."""
    output_dir = Path(__file__).parent.parent.parent / 'ads_mcp' / 'context' / 'businesses' / business_name / 'intelligence' / 'phase-1-search-behavior'
    output_dir.mkdir(parents=True, exist_ok=True)

    output_file = output_dir / 'search-terms.yaml'

    with open(output_file, 'w') as f:
        yaml.dump(output, f, default_flow_style=False, sort_keys=False, allow_unicode=True)

    print(f"\n✅ Output saved to: {output_file}")
    return output_file


def main():
    parser = argparse.ArgumentParser(description='Collect search term intelligence from Google Ads')
    parser.add_argument('--customer-id', required=True, help='Google Ads customer ID')
    parser.add_argument('--days', type=int, help='Number of days to analyze (default: 90)')
    parser.add_argument('--all-time', action='store_true', help='Analyze all-time data (recommended for best intelligence)')
    parser.add_argument('--business', default='skidsteercabs', help='Business name (default: skidsteercabs)')

    args = parser.parse_args()

    print("=" * 70)
    print("SEARCH TERM INTELLIGENCE COLLECTION")
    print("=" * 70)

    # Collect data
    output = collect_search_terms(
        customer_id=args.customer_id,
        days=args.days,
        all_time=args.all_time
    )

    # Save to file
    output_file = save_output(output, args.business)

    # Print summary
    print("\n" + "=" * 70)
    print("SUMMARY")
    print("=" * 70)
    print(f"Total Search Terms: {output['summary']['total_search_terms']}")
    print(f"Converting Terms: {output['summary']['converting_terms']}")
    print(f"Total Conversions: {output['summary']['total_conversions']}")
    print(f"Total Cost: ${output['summary']['total_cost']:,.2f}")
    print(f"Overall ROAS: {output['summary']['overall_roas']}x")
    print(f"\nTop 10 Converting Search Terms:")
    for i, term in enumerate(output['all_search_terms'][:10], 1):
        if term['conversions'] > 0:
            print(f"  {i}. \"{term['term']}\" - {term['conversions']} conv, ${term['cost']:.2f}, {term['roas']}x ROAS")

    print("\n" + "=" * 70)
    print(f"✅ Complete! Data saved to {output_file}")
    print("=" * 70)


if __name__ == '__main__':
    main()

