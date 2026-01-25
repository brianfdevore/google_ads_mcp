#!/usr/bin/env python3
"""
Analyze competitive gaps and opportunities from Google Ads data.

This script identifies:
- Search terms with high impressions but low clicks (opportunity to improve ads)
- Keywords with high CPC but low conversion rate (opportunity to optimize)
- Product lines with low impression share (opportunity to increase budget)
- Geographic regions with untapped potential

Output: ads_mcp/context/businesses/skidsteercabs/intelligence/phase-3-competitive/competitive-gaps.yaml
"""

import os
import sys
import yaml
from pathlib import Path
from datetime import datetime
from collections import defaultdict

# Add project root to path
ROOT_DIR = Path(__file__).parent.parent.parent
sys.path.insert(0, str(ROOT_DIR))


def analyze_competitive_gaps():
    """Analyze competitive gaps by combining data from Phase 1, 2, and 3."""
    
    print("=" * 70)
    print("COMPETITIVE GAPS & OPPORTUNITIES ANALYSIS")
    print("=" * 70)
    
    # Load existing intelligence data
    intelligence_dir = Path(ROOT_DIR) / "ads_mcp" / "context" / "businesses" / "skidsteercabs" / "intelligence"
    
    # Load Phase 1 data
    print("Loading Phase 1 data...")
    with open(intelligence_dir / "phase-1-search-behavior" / "search-terms.yaml") as f:
        search_terms_data = yaml.safe_load(f)
    
    with open(intelligence_dir / "phase-1-search-behavior" / "keywords.yaml") as f:
        keywords_data = yaml.safe_load(f)
    
    with open(intelligence_dir / "phase-1-targeting" / "geographic.yaml") as f:
        geographic_data = yaml.safe_load(f)
    
    # Load Phase 2 data
    print("Loading Phase 2 data...")
    with open(intelligence_dir / "phase-2-customer-value" / "lifetime-value.yaml") as f:
        clv_data = yaml.safe_load(f)
    
    # Load Phase 3 data (if available)
    print("Loading Phase 3 data...")
    try:
        with open(intelligence_dir / "phase-3-competitive" / "impression-share.yaml") as f:
            impression_share_data = yaml.safe_load(f)
    except FileNotFoundError:
        print("  Warning: impression-share.yaml not found, skipping")
        impression_share_data = None
    
    try:
        with open(intelligence_dir / "phase-3-competitive" / "search-competitiveness.yaml") as f:
            competitiveness_data = yaml.safe_load(f)
    except FileNotFoundError:
        print("  Warning: search-competitiveness.yaml not found, skipping")
        competitiveness_data = None
    
    print("\nAnalyzing gaps and opportunities...")
    
    # Gap 1: High impression search terms with low CTR (ad copy opportunity)
    ad_copy_opportunities = []
    for term_data in search_terms_data.get('search_terms', []):
        impressions = term_data.get('impressions', 0)
        ctr = term_data.get('ctr', 0)
        
        if impressions > 100 and ctr < 2.0:  # High impressions but low CTR
            ad_copy_opportunities.append({
                'search_term': term_data.get('term', ''),
                'product_line': term_data.get('product_line', 'Unknown'),
                'impressions': impressions,
                'ctr': ctr,
                'clicks': term_data.get('clicks', 0),
                'opportunity': 'Improve ad copy to increase CTR',
                'potential_additional_clicks': int(impressions * 0.03 - term_data.get('clicks', 0))  # If we got to 3% CTR
            })
    
    ad_copy_opportunities.sort(key=lambda x: x['potential_additional_clicks'], reverse=True)
    
    # Gap 2: Keywords with high cost but low conversion rate (optimization opportunity)
    optimization_opportunities = []
    for kw_data in keywords_data.get('keywords', []):
        cost = kw_data.get('cost', 0)
        conversions = kw_data.get('conversions', 0)
        clicks = kw_data.get('clicks', 0)
        
        conversion_rate = (conversions / clicks * 100) if clicks > 0 else 0
        
        if cost > 100 and conversion_rate < 2.0:  # High spend but low conversion rate
            optimization_opportunities.append({
                'keyword': kw_data.get('keyword', ''),
                'product_line': kw_data.get('product_line', 'Unknown'),
                'cost': cost,
                'clicks': clicks,
                'conversions': conversions,
                'conversion_rate': round(conversion_rate, 2),
                'opportunity': 'Optimize landing page or pause keyword',
                'wasted_spend_estimate': round(cost * 0.5, 2)  # Estimate 50% could be saved
            })
    
    optimization_opportunities.sort(key=lambda x: x['wasted_spend_estimate'], reverse=True)
    
    # Gap 3: Geographic regions with high impressions but low conversions
    geographic_opportunities = []
    for geo_data in geographic_data.get('by_region', []):
        impressions = geo_data.get('impressions', 0)
        conversions = geo_data.get('conversions', 0)
        clicks = geo_data.get('clicks', 0)
        
        conversion_rate = (conversions / clicks * 100) if clicks > 0 else 0
        
        if impressions > 500 and conversion_rate < 1.0:  # High impressions but very low conversion
            geographic_opportunities.append({
                'region': geo_data.get('region', 'Unknown'),
                'impressions': impressions,
                'clicks': clicks,
                'conversions': conversions,
                'conversion_rate': round(conversion_rate, 2),
                'opportunity': 'Consider excluding or reducing bids in this region'
            })
    
    geographic_opportunities.sort(key=lambda x: x['impressions'], reverse=True)
    
    # Gap 4: Product lines with low impression share (budget opportunity)
    budget_opportunities = []
    if impression_share_data:
        for pl_data in impression_share_data.get('by_product_line', []):
            impression_share = pl_data.get('search_impression_share')
            budget_lost = pl_data.get('budget_lost_impression_share')
            
            if impression_share and impression_share < 50 and budget_lost and budget_lost > 20:
                # Find CLV for this product line
                clv_pl_data = next((pl for pl in clv_data.get('by_product_line', []) if pl['product_line'] == pl_data['product_line']), None)
                max_cpa = clv_pl_data.get('max_cpa_recommendation', 0) if clv_pl_data else 0
                
                budget_opportunities.append({
                    'product_line': pl_data['product_line'],
                    'current_impression_share': impression_share,
                    'budget_lost_share': budget_lost,
                    'lost_impressions': pl_data.get('lost_impressions', 0),
                    'max_cpa': max_cpa,
                    'opportunity': f'Increase budget to capture {budget_lost}% more impressions',
                    'priority': 'High' if budget_lost > 30 else 'Medium'
                })
        
        budget_opportunities.sort(key=lambda x: x['budget_lost_share'], reverse=True)
    
    # Gap 5: Low quality score keywords (quality opportunity)
    quality_opportunities = []
    if competitiveness_data:
        for kw_data in competitiveness_data.get('improvement_opportunities', []):
            quality_opportunities.append({
                'keyword': kw_data.get('keyword', ''),
                'product_line': kw_data.get('product_line', 'Unknown'),
                'quality_score': kw_data.get('quality_score'),
                'cost': kw_data.get('cost', 0),
                'opportunity': 'Improve ad relevance and landing page experience',
                'potential_savings': round(kw_data.get('cost', 0) * 0.3, 2)  # 30% CPC reduction possible
            })
    
    # Build output
    output = {
        'metadata': {
            'generated_at': datetime.now().isoformat(),
            'analysis_type': 'Competitive Gaps & Opportunities'
        },
        'summary': {
            'total_opportunities': (
                len(ad_copy_opportunities) +
                len(optimization_opportunities) +
                len(geographic_opportunities) +
                len(budget_opportunities) +
                len(quality_opportunities)
            ),
            'ad_copy_opportunities': len(ad_copy_opportunities),
            'optimization_opportunities': len(optimization_opportunities),
            'geographic_opportunities': len(geographic_opportunities),
            'budget_opportunities': len(budget_opportunities),
            'quality_opportunities': len(quality_opportunities)
        },
        'opportunities': {
            'ad_copy_improvements': ad_copy_opportunities[:10],  # Top 10
            'keyword_optimizations': optimization_opportunities[:10],
            'geographic_exclusions': geographic_opportunities[:10],
            'budget_increases': budget_opportunities,
            'quality_score_improvements': quality_opportunities[:10]
        }
    }
    
    return output


def main():
    output = analyze_competitive_gaps()
    
    if not output:
        print("Failed to analyze competitive gaps")
        sys.exit(1)
    
    # Save to file
    output_dir = Path(ROOT_DIR) / "ads_mcp" / "context" / "businesses" / "skidsteercabs" / "intelligence" / "phase-3-competitive"
    output_dir.mkdir(parents=True, exist_ok=True)
    output_file = output_dir / "competitive-gaps.yaml"
    
    with open(output_file, 'w') as f:
        yaml.dump(output, f, default_flow_style=False, sort_keys=False, allow_unicode=True)
    
    print(f"\n✅ Output saved to: {output_file}")
    print("\n" + "=" * 70)
    print("SUMMARY")
    print("=" * 70)
    print(f"Total Opportunities: {output['summary']['total_opportunities']}")
    print(f"  Ad Copy Improvements: {output['summary']['ad_copy_opportunities']}")
    print(f"  Keyword Optimizations: {output['summary']['optimization_opportunities']}")
    print(f"  Geographic Exclusions: {output['summary']['geographic_opportunities']}")
    print(f"  Budget Increases: {output['summary']['budget_opportunities']}")
    print(f"  Quality Score Improvements: {output['summary']['quality_opportunities']}")
    
    print("\n" + "=" * 70)
    print(f"✅ Complete! Data saved to {output_file}")
    print("=" * 70)


if __name__ == '__main__':
    main()

