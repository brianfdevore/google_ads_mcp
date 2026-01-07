#!/usr/bin/env python3
"""Test keyword research functionality."""

import sys
sys.path.insert(0, '/Users/brian/Source/bdc/tools/mcp-servers/google_ads_mcp')

from ads_mcp.tools.keyword_planning import _generate_keyword_ideas_impl, _find_keyword_opportunities_impl

print("Testing keyword research for Amplify Local...")
print("=" * 60)

try:
    # Test basic keyword ideas
    print("\n1. Testing generate_keyword_ideas...")
    result = _generate_keyword_ideas_impl(
        customer_id="4202174443",
        keywords=["website design", "local business marketing"],
        location_ids=["2840"],  # USA
        language_id="1000"
    )
    print(f"✓ Found {result['total_results']} keyword ideas")

    # Test keyword opportunities
    print("\n2. Testing find_keyword_opportunities...")
    opportunities = _find_keyword_opportunities_impl(
        customer_id="4202174443",
        keywords=["website design", "local business marketing", "lead generation"],
        page_url="https://www.getamplifylocal.com/lead-gen-system",
        location_ids=["2840"],
        min_monthly_searches=500,
        max_competition_index=60,
        limit=10
    )
    print(f"✓ Found {opportunities['total_opportunities']} opportunities")
    
    if opportunities['top_opportunity']:
        top = opportunities['top_opportunity']
        print(f"\nTop Opportunity:")
        print(f"  Keyword: {top['text']}")
        print(f"  Monthly Searches: {top['avg_monthly_searches']:,}")
        print(f"  Competition: {top['competition']} (Index: {top['competition_index']})")
        print(f"  Opportunity Score: {top['opportunity_score']}")
        print(f"  Avg CPC: ${top['avg_cpc']:.2f}")
    
    print("\n" + "=" * 60)
    print("✓ All tests passed!")
    
except Exception as e:
    print(f"\n✗ Error: {e}")
    import traceback
    traceback.print_exc()

