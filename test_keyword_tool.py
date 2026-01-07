#!/usr/bin/env python3
"""Quick test of the keyword planning tool."""

from ads_mcp.tools.keyword_planning import generate_keyword_ideas

# Test with Amplify Local account
result = generate_keyword_ideas(
    customer_id="4202174443",
    keywords=["local business marketing", "digital marketing"],
    location_ids=["2840"],  # United States
    language_id="1000"  # English
)

print(f"Total keyword ideas: {result['total_results']}")
print("\nTop 10 keyword ideas:")
for i, idea in enumerate(result['keyword_ideas'][:10], 1):
    print(f"\n{i}. {idea['text']}")
    print(f"   Avg Monthly Searches: {idea['avg_monthly_searches']:,}")
    print(f"   Competition: {idea['competition']} (Index: {idea['competition_index']})")
    if idea['low_top_of_page_bid_micros'] > 0:
        low_bid = idea['low_top_of_page_bid_micros'] / 1_000_000
        high_bid = idea['high_top_of_page_bid_micros'] / 1_000_000
        print(f"   Suggested Bid Range: ${low_bid:.2f} - ${high_bid:.2f}")

