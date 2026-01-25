#!/usr/bin/env python3
"""
Analyze impression share and competitive metrics from Google Ads.

This script collects impression share data to understand:
- How much of the available market you're capturing
- Where you're losing impressions (budget vs rank)
- Opportunities to increase market share

Output: ads_mcp/context/businesses/skidsteercabs/intelligence/phase-3-competitive/impression-share.yaml
"""

import os
import sys
import yaml
from pathlib import Path
from datetime import datetime, timedelta
from collections import defaultdict
from google.ads.googleads.client import GoogleAdsClient
from google.ads.googleads.errors import GoogleAdsException

# Add project root to path
ROOT_DIR = Path(__file__).parent.parent.parent
sys.path.insert(0, str(ROOT_DIR))

# Product line definitions with tags and TARGET MARGINS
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


def map_campaign_to_product_line(campaign_name: str) -> str:
    """Map campaign name to product line."""
    campaign_lower = campaign_name.lower()
    
    # Mapping logic based on campaign naming patterns
    if 'door' in campaign_lower or 'window' in campaign_lower:
        if 'ssc' in campaign_lower:
            return 'Replacement Doors & Windows (SSC)'
        elif 'shield' in campaign_lower:
            return 'Replacement Doors & Windows (Shields)'
        elif 'depco' in campaign_lower:
            return 'Replacement Doors & Windows (Depco)'
        else:
            return 'Replacement Doors & Windows (SSC)'  # Default
    elif 'pro-series' in campaign_lower or 'enclosure' in campaign_lower:
        if 'ssc' in campaign_lower:
            return 'Pro-Series Enclosure Kits (SSC)'
        elif 'ssdna' in campaign_lower or 'dna' in campaign_lower:
            return 'Pro-Series Enclosure Kits (SSDNA)'
        else:
            return 'Pro-Series Enclosure Kits (SSC)'  # Default
    elif 'accessor' in campaign_lower or 'heater' in campaign_lower or 'wiper' in campaign_lower:
        return 'Accessories'
    elif 'attachment' in campaign_lower:
        return 'Attachments'
    elif 'nylon' in campaign_lower:
        return 'Nylon Cab Enclosure Kits'
    elif 'part' in campaign_lower:
        return 'Heavy Equipment Parts'
    elif 'final drive' in campaign_lower:
        return 'Final Drives'
    elif 'breaker' in campaign_lower or 'hydraulic' in campaign_lower:
        return 'Hydraulic Breakers'
    else:
        return 'Uncategorized'


def get_nested_attr(obj, attr_path):
    """Get nested attribute from object using dot notation."""
    attrs = attr_path.split('.')
    for attr in attrs:
        obj = getattr(obj, attr, None)
        if obj is None:
            return None
    return obj


def analyze_impression_share(customer_id: str = "1297582970", days: int = 90):
    """Analyze impression share data from Google Ads."""
    
    print("=" * 70)
    print("IMPRESSION SHARE ANALYSIS")
    print("=" * 70)
    
    # Build date filter (required by Google Ads API)
    start_date = (datetime.now() - timedelta(days=days)).strftime('%Y-%m-%d')
    end_date = datetime.now().strftime('%Y-%m-%d')
    date_filter = f"AND segments.date BETWEEN '{start_date}' AND '{end_date}'"
    period_desc = f"Last {days} days"
    
    # GAQL query for campaign-level impression share
    query = f"""
        SELECT
            campaign.id,
            campaign.name,
            campaign.status,
            metrics.impressions,
            metrics.clicks,
            metrics.conversions,
            metrics.cost_micros,
            metrics.search_impression_share,
            metrics.search_budget_lost_impression_share,
            metrics.search_rank_lost_impression_share,
            metrics.search_top_impression_share,
            metrics.search_absolute_top_impression_share
        FROM campaign
        WHERE metrics.impressions > 0
        {date_filter}
        ORDER BY metrics.impressions DESC
    """

    # Load Google Ads credentials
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
                    if hasattr(value, 'name'):
                        value = value.name
                    row_data[field] = value
                results.append(row_data)

        print(f"  Retrieved {len(results)} campaign records")

    except GoogleAdsException as ex:
        print(f"Google Ads API error: {ex}")
        return None

    # Process campaigns
    campaign_data = []
    product_line_stats = defaultdict(lambda: {
        'impressions': 0,
        'clicks': 0,
        'conversions': 0.0,
        'cost': 0.0,
        'impression_share': [],
        'budget_lost_share': [],
        'rank_lost_share': [],
        'top_impression_share': [],
        'absolute_top_share': [],
        'campaigns': []
    })

    for row in results:
        campaign_name = row.get('campaign.name', 'Unknown')
        product_line = map_campaign_to_product_line(campaign_name)

        impressions = row.get('metrics.impressions', 0)
        clicks = row.get('metrics.clicks', 0)
        conversions = row.get('metrics.conversions', 0.0)
        cost = row.get('metrics.cost_micros', 0) / 1_000_000

        # Impression share metrics (can be None)
        search_is = row.get('metrics.search_impression_share')
        budget_lost_is = row.get('metrics.search_budget_lost_impression_share')
        rank_lost_is = row.get('metrics.search_rank_lost_impression_share')
        top_is = row.get('metrics.search_top_impression_share')
        abs_top_is = row.get('metrics.search_absolute_top_impression_share')

        campaign_data.append({
            'campaign_id': row.get('campaign.id'),
            'campaign_name': campaign_name,
            'product_line': product_line,
            'status': row.get('campaign.status', 'UNKNOWN'),
            'impressions': impressions,
            'clicks': clicks,
            'conversions': round(conversions, 2),
            'cost': round(cost, 2),
            'search_impression_share': round(search_is * 100, 1) if search_is else None,
            'budget_lost_impression_share': round(budget_lost_is * 100, 1) if budget_lost_is else None,
            'rank_lost_impression_share': round(rank_lost_is * 100, 1) if rank_lost_is else None,
            'top_impression_share': round(top_is * 100, 1) if top_is else None,
            'absolute_top_impression_share': round(abs_top_is * 100, 1) if abs_top_is else None
        })

        # Aggregate by product line
        stats = product_line_stats[product_line]
        stats['impressions'] += impressions
        stats['clicks'] += clicks
        stats['conversions'] += conversions
        stats['cost'] += cost
        stats['campaigns'].append(campaign_name)

        if search_is is not None:
            stats['impression_share'].append(search_is)
        if budget_lost_is is not None:
            stats['budget_lost_share'].append(budget_lost_is)
        if rank_lost_is is not None:
            stats['rank_lost_share'].append(rank_lost_is)
        if top_is is not None:
            stats['top_impression_share'].append(top_is)
        if abs_top_is is not None:
            stats['absolute_top_share'].append(abs_top_is)

    # Process product line stats
    processed_product_lines = []
    for line_name, stats in product_line_stats.items():
        # Calculate averages
        avg_is = (sum(stats['impression_share']) / len(stats['impression_share']) * 100) if stats['impression_share'] else None
        avg_budget_lost = (sum(stats['budget_lost_share']) / len(stats['budget_lost_share']) * 100) if stats['budget_lost_share'] else None
        avg_rank_lost = (sum(stats['rank_lost_share']) / len(stats['rank_lost_share']) * 100) if stats['rank_lost_share'] else None
        avg_top_is = (sum(stats['top_impression_share']) / len(stats['top_impression_share']) * 100) if stats['top_impression_share'] else None
        avg_abs_top = (sum(stats['absolute_top_share']) / len(stats['absolute_top_share']) * 100) if stats['absolute_top_share'] else None

        # Calculate potential impressions if we had 100% impression share
        if avg_is and avg_is > 0:
            potential_impressions = int(stats['impressions'] / (avg_is / 100))
            lost_impressions = potential_impressions - stats['impressions']
        else:
            potential_impressions = None
            lost_impressions = None

        # Determine primary issue
        if avg_budget_lost and avg_rank_lost:
            if avg_budget_lost > avg_rank_lost:
                primary_issue = 'Budget'
                issue_severity = 'High' if avg_budget_lost > 20 else 'Medium' if avg_budget_lost > 10 else 'Low'
            else:
                primary_issue = 'Rank'
                issue_severity = 'High' if avg_rank_lost > 20 else 'Medium' if avg_rank_lost > 10 else 'Low'
        else:
            primary_issue = 'Unknown'
            issue_severity = 'Unknown'

        processed_product_lines.append({
            'product_line': line_name,
            'campaign_count': len(stats['campaigns']),
            'impressions': stats['impressions'],
            'clicks': stats['clicks'],
            'conversions': round(stats['conversions'], 2),
            'cost': round(stats['cost'], 2),
            'search_impression_share': round(avg_is, 1) if avg_is else None,
            'budget_lost_impression_share': round(avg_budget_lost, 1) if avg_budget_lost else None,
            'rank_lost_impression_share': round(avg_rank_lost, 1) if avg_rank_lost else None,
            'top_impression_share': round(avg_top_is, 1) if avg_top_is else None,
            'absolute_top_impression_share': round(avg_abs_top, 1) if avg_abs_top else None,
            'potential_impressions': potential_impressions,
            'lost_impressions': lost_impressions,
            'primary_issue': primary_issue,
            'issue_severity': issue_severity
        })

    # Sort by impressions
    processed_product_lines.sort(key=lambda x: x['impressions'], reverse=True)
    campaign_data.sort(key=lambda x: x['impressions'], reverse=True)

    # Build output
    output = {
        'metadata': {
            'generated_at': datetime.now().isoformat(),
            'analysis_period': period_desc,
            'total_campaigns_analyzed': len(campaign_data)
        },
        'summary': {
            'total_impressions': sum(pl['impressions'] for pl in processed_product_lines),
            'total_clicks': sum(pl['clicks'] for pl in processed_product_lines),
            'total_conversions': round(sum(pl['conversions'] for pl in processed_product_lines), 2),
            'total_cost': round(sum(pl['cost'] for pl in processed_product_lines), 2),
            'avg_impression_share': round(sum(pl['search_impression_share'] for pl in processed_product_lines if pl['search_impression_share']) / len([pl for pl in processed_product_lines if pl['search_impression_share']]), 1) if any(pl['search_impression_share'] for pl in processed_product_lines) else None
        },
        'by_product_line': processed_product_lines,
        'by_campaign': campaign_data
    }

    return output


def main():
    output = analyze_impression_share()

    if not output:
        print("Failed to analyze impression share")
        sys.exit(1)

    # Save to file
    output_dir = Path(ROOT_DIR) / "ads_mcp" / "context" / "businesses" / "skidsteercabs" / "intelligence" / "phase-3-competitive"
    output_dir.mkdir(parents=True, exist_ok=True)
    output_file = output_dir / "impression-share.yaml"

    with open(output_file, 'w') as f:
        yaml.dump(output, f, default_flow_style=False, sort_keys=False, allow_unicode=True)

    print(f"\n✅ Output saved to: {output_file}")
    print("\n" + "=" * 70)
    print("SUMMARY")
    print("=" * 70)
    print(f"Total Campaigns: {output['metadata']['total_campaigns_analyzed']}")
    print(f"Total Impressions: {output['summary']['total_impressions']:,}")
    if output['summary']['avg_impression_share']:
        print(f"Avg Impression Share: {output['summary']['avg_impression_share']}%")

    print(f"\nTop 5 Product Lines by Impressions:")
    for i, pl in enumerate(output['by_product_line'][:5], 1):
        print(f"  {i}. {pl['product_line']}")
        if pl['search_impression_share']:
            print(f"     Impression Share: {pl['search_impression_share']}%")
            if pl['budget_lost_impression_share']:
                print(f"     Lost to Budget: {pl['budget_lost_impression_share']}%")
            if pl['rank_lost_impression_share']:
                print(f"     Lost to Rank: {pl['rank_lost_impression_share']}%")
            print(f"     Primary Issue: {pl['primary_issue']} ({pl['issue_severity']} severity)")
        else:
            print(f"     Impression Share: No data available")

    print("\n" + "=" * 70)
    print(f"✅ Complete! Data saved to {output_file}")
    print("=" * 70)


if __name__ == '__main__':
    main()


