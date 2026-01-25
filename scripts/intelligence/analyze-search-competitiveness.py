#!/usr/bin/env python3
"""
Analyze search term competitiveness and quality metrics from Google Ads.

This script analyzes:
- Quality scores by keyword/search term
- Average position and competition levels
- Cost efficiency and competitive positioning
- Opportunities to improve quality score

Output: ads_mcp/context/businesses/skidsteercabs/intelligence/phase-3-competitive/search-competitiveness.yaml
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

# Product line definitions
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
    
    if 'door' in campaign_lower or 'window' in campaign_lower:
        if 'ssc' in campaign_lower:
            return 'Replacement Doors & Windows (SSC)'
        elif 'shield' in campaign_lower:
            return 'Replacement Doors & Windows (Shields)'
        elif 'depco' in campaign_lower:
            return 'Replacement Doors & Windows (Depco)'
        else:
            return 'Replacement Doors & Windows (SSC)'
    elif 'pro-series' in campaign_lower or 'enclosure' in campaign_lower:
        if 'ssc' in campaign_lower:
            return 'Pro-Series Enclosure Kits (SSC)'
        elif 'ssdna' in campaign_lower or 'dna' in campaign_lower:
            return 'Pro-Series Enclosure Kits (SSDNA)'
        else:
            return 'Pro-Series Enclosure Kits (SSC)'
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


def analyze_search_competitiveness(customer_id: str = "1297582970", days: int = 90):
    """Analyze search term competitiveness from Google Ads."""
    
    print("=" * 70)
    print("SEARCH COMPETITIVENESS ANALYSIS")
    print("=" * 70)
    
    # Build date filter (required by Google Ads API)
    start_date = (datetime.now() - timedelta(days=days)).strftime('%Y-%m-%d')
    end_date = datetime.now().strftime('%Y-%m-%d')
    date_filter = f"AND segments.date BETWEEN '{start_date}' AND '{end_date}'"
    period_desc = f"Last {days} days"
    
    # GAQL query for keyword quality scores and competitive metrics
    query = f"""
        SELECT
            ad_group_criterion.keyword.text,
            ad_group_criterion.keyword.match_type,
            ad_group_criterion.quality_info.quality_score,
            ad_group_criterion.quality_info.creative_quality_score,
            ad_group_criterion.quality_info.post_click_quality_score,
            ad_group_criterion.quality_info.search_predicted_ctr,
            campaign.id,
            campaign.name,
            ad_group.id,
            ad_group.name,
            metrics.impressions,
            metrics.clicks,
            metrics.conversions,
            metrics.cost_micros,
            metrics.average_cpc,
            metrics.ctr
        FROM keyword_view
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

        print(f"  Retrieved {len(results)} keyword records")

    except GoogleAdsException as ex:
        print(f"Google Ads API error: {ex}")
        return None

    # Process keywords
    keyword_data = []
    product_line_stats = defaultdict(lambda: {
        'keywords': 0,
        'impressions': 0,
        'clicks': 0,
        'conversions': 0.0,
        'cost': 0.0,
        'quality_scores': [],
        'high_quality_keywords': 0,  # QS >= 7
        'medium_quality_keywords': 0,  # QS 4-6
        'low_quality_keywords': 0,  # QS <= 3
        'avg_cpc': []
    })

    quality_score_distribution = {
        '10': 0, '9': 0, '8': 0, '7': 0, '6': 0,
        '5': 0, '4': 0, '3': 0, '2': 0, '1': 0, 'None': 0
    }

    for row in results:
        campaign_name = row.get('campaign.name', 'Unknown')
        product_line = map_campaign_to_product_line(campaign_name)

        keyword_text = row.get('ad_group_criterion.keyword.text', '')
        match_type = row.get('ad_group_criterion.keyword.match_type', 'UNKNOWN')
        quality_score = row.get('ad_group_criterion.quality_info.quality_score')
        creative_quality = row.get('ad_group_criterion.quality_info.creative_quality_score', 'UNKNOWN')
        post_click_quality = row.get('ad_group_criterion.quality_info.post_click_quality_score', 'UNKNOWN')
        predicted_ctr = row.get('ad_group_criterion.quality_info.search_predicted_ctr', 'UNKNOWN')

        impressions = row.get('metrics.impressions', 0)
        clicks = row.get('metrics.clicks', 0)
        conversions = row.get('metrics.conversions', 0.0)
        cost = row.get('metrics.cost_micros', 0) / 1_000_000
        avg_cpc = row.get('metrics.average_cpc', 0) / 1_000_000
        ctr = row.get('metrics.ctr', 0.0)

        # Determine competitiveness level based on CPC and quality score
        if quality_score:
            if quality_score >= 7:
                competitiveness = 'Low Competition' if avg_cpc < 2.0 else 'Medium Competition'
                quality_category = 'High'
            elif quality_score >= 4:
                competitiveness = 'Medium Competition'
                quality_category = 'Medium'
            else:
                competitiveness = 'High Competition'
                quality_category = 'Low'
        else:
            competitiveness = 'Unknown'
            quality_category = 'Unknown'

        keyword_data.append({
            'keyword': keyword_text,
            'match_type': match_type,
            'product_line': product_line,
            'campaign_name': campaign_name,
            'quality_score': quality_score,
            'creative_quality': creative_quality,
            'post_click_quality': post_click_quality,
            'predicted_ctr': predicted_ctr,
            'quality_category': quality_category,
            'impressions': impressions,
            'clicks': clicks,
            'conversions': round(conversions, 2),
            'cost': round(cost, 2),
            'avg_cpc': round(avg_cpc, 2),
            'ctr': round(ctr * 100, 2),
            'competitiveness': competitiveness
        })

        # Aggregate by product line
        stats = product_line_stats[product_line]
        stats['keywords'] += 1
        stats['impressions'] += impressions
        stats['clicks'] += clicks
        stats['conversions'] += conversions
        stats['cost'] += cost
        stats['avg_cpc'].append(avg_cpc)

        if quality_score:
            stats['quality_scores'].append(quality_score)
            quality_score_distribution[str(quality_score)] += 1

            if quality_score >= 7:
                stats['high_quality_keywords'] += 1
            elif quality_score >= 4:
                stats['medium_quality_keywords'] += 1
            else:
                stats['low_quality_keywords'] += 1
        else:
            quality_score_distribution['None'] += 1

    # Process product line stats
    processed_product_lines = []
    for line_name, stats in product_line_stats.items():
        avg_quality_score = (sum(stats['quality_scores']) / len(stats['quality_scores'])) if stats['quality_scores'] else None
        avg_cpc = (sum(stats['avg_cpc']) / len(stats['avg_cpc'])) if stats['avg_cpc'] else 0

        # Calculate quality score health
        total_with_qs = stats['high_quality_keywords'] + stats['medium_quality_keywords'] + stats['low_quality_keywords']
        if total_with_qs > 0:
            high_quality_pct = (stats['high_quality_keywords'] / total_with_qs * 100)
            if high_quality_pct >= 70:
                quality_health = 'Excellent'
            elif high_quality_pct >= 50:
                quality_health = 'Good'
            elif high_quality_pct >= 30:
                quality_health = 'Fair'
            else:
                quality_health = 'Poor'
        else:
            quality_health = 'Unknown'

        processed_product_lines.append({
            'product_line': line_name,
            'total_keywords': stats['keywords'],
            'impressions': stats['impressions'],
            'clicks': stats['clicks'],
            'conversions': round(stats['conversions'], 2),
            'cost': round(stats['cost'], 2),
            'avg_quality_score': round(avg_quality_score, 1) if avg_quality_score else None,
            'avg_cpc': round(avg_cpc, 2),
            'high_quality_keywords': stats['high_quality_keywords'],
            'medium_quality_keywords': stats['medium_quality_keywords'],
            'low_quality_keywords': stats['low_quality_keywords'],
            'quality_health': quality_health
        })

    # Sort by impressions
    processed_product_lines.sort(key=lambda x: x['impressions'], reverse=True)

    # Find improvement opportunities (low quality score keywords with high spend)
    improvement_opportunities = [
        kw for kw in keyword_data
        if kw['quality_score'] and kw['quality_score'] < 7 and kw['cost'] > 50
    ]
    improvement_opportunities.sort(key=lambda x: x['cost'], reverse=True)

    # Build output
    output = {
        'metadata': {
            'generated_at': datetime.now().isoformat(),
            'analysis_period': period_desc,
            'total_keywords_analyzed': len(keyword_data)
        },
        'summary': {
            'total_keywords': len(keyword_data),
            'avg_quality_score': round(sum(kw['quality_score'] for kw in keyword_data if kw['quality_score']) / len([kw for kw in keyword_data if kw['quality_score']]), 1) if any(kw['quality_score'] for kw in keyword_data) else None,
            'quality_score_distribution': quality_score_distribution,
            'improvement_opportunities': len(improvement_opportunities)
        },
        'by_product_line': processed_product_lines,
        'improvement_opportunities': improvement_opportunities[:20],  # Top 20
        'top_keywords_by_quality': sorted([kw for kw in keyword_data if kw['quality_score']], key=lambda x: (x['quality_score'], x['impressions']), reverse=True)[:20]
    }

    return output


def main():
    output = analyze_search_competitiveness()

    if not output:
        print("Failed to analyze search competitiveness")
        sys.exit(1)

    # Save to file
    output_dir = Path(ROOT_DIR) / "ads_mcp" / "context" / "businesses" / "skidsteercabs" / "intelligence" / "phase-3-competitive"
    output_dir.mkdir(parents=True, exist_ok=True)
    output_file = output_dir / "search-competitiveness.yaml"

    with open(output_file, 'w') as f:
        yaml.dump(output, f, default_flow_style=False, sort_keys=False, allow_unicode=True)

    print(f"\n✅ Output saved to: {output_file}")
    print("\n" + "=" * 70)
    print("SUMMARY")
    print("=" * 70)
    print(f"Total Keywords: {output['summary']['total_keywords']}")
    if output['summary']['avg_quality_score']:
        print(f"Avg Quality Score: {output['summary']['avg_quality_score']}/10")
    print(f"Improvement Opportunities: {output['summary']['improvement_opportunities']}")

    print(f"\nQuality Score Distribution:")
    for score, count in sorted(output['summary']['quality_score_distribution'].items(), reverse=True):
        if count > 0:
            print(f"  Score {score}: {count} keywords")

    print(f"\nTop 5 Product Lines by Impressions:")
    for i, pl in enumerate(output['by_product_line'][:5], 1):
        print(f"  {i}. {pl['product_line']}")
        if pl['avg_quality_score']:
            print(f"     Avg Quality Score: {pl['avg_quality_score']}/10 ({pl['quality_health']})")
            print(f"     High Quality Keywords: {pl['high_quality_keywords']} | Medium: {pl['medium_quality_keywords']} | Low: {pl['low_quality_keywords']}")
        print(f"     Avg CPC: ${pl['avg_cpc']}")

    print("\n" + "=" * 70)
    print(f"✅ Complete! Data saved to {output_file}")
    print("=" * 70)


if __name__ == '__main__':
    main()


