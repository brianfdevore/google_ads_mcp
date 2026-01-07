# Copyright 2025 Google LLC
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""Keyword planning and research tools for Google Ads."""

from typing import Any

from ads_mcp.coordinator import mcp_server as mcp
from ads_mcp.tools.api import get_ads_client


def _generate_keyword_ideas_impl(
    customer_id: str,
    keywords: list[str] | None = None,
    page_url: str | None = None,
    location_ids: list[str] | None = None,
    language_id: str = "1000",  # English
    include_adult_keywords: bool = False,
    login_customer_id: str | None = None,
) -> dict[str, Any]:
    """Generate keyword ideas using Google Ads Keyword Planner.

    This tool helps you discover new keywords for your campaigns by providing:
    - Keyword suggestions based on seed keywords and/or URLs
    - Historical search volume data
    - Competition levels
    - Suggested bid ranges

    Args:
        customer_id: The Google Ads customer ID (digits only).
        keywords: Optional list of seed keywords to generate ideas from.
        page_url: Optional URL of a webpage related to your business.
        location_ids: Optional list of location IDs to target (e.g., ["1023191"] for New York).
                     See: https://developers.google.com/google-ads/api/reference/data/geotargets
        language_id: Language ID (default: "1000" for English).
                    See: https://developers.google.com/google-ads/api/reference/data/codes-formats#languages
        include_adult_keywords: Whether to include adult keywords in results.
        login_customer_id: Optional MCC account ID if using a manager account.

    Returns:
        Dictionary containing:
        - keyword_ideas: List of keyword suggestions with metrics
        - total_results: Total number of keyword ideas returned

    Example:
        generate_keyword_ideas(
            customer_id="1234567890",
            keywords=["skid steer doors", "cab enclosures"],
            location_ids=["1023191"],  # New York
            language_id="1000"  # English
        )
    """
    ads_client = get_ads_client()
    if login_customer_id:
        ads_client.login_customer_id = login_customer_id

    # Validate that at least keywords or page_url is provided
    if not keywords and not page_url:
        raise ValueError("At least one of 'keywords' or 'page_url' must be provided")

    # Get services
    keyword_plan_idea_service = ads_client.get_service("KeywordPlanIdeaService")
    google_ads_service = ads_client.get_service("GoogleAdsService")

    # Build the request
    request = ads_client.get_type("GenerateKeywordIdeasRequest")
    request.customer_id = customer_id
    request.language = google_ads_service.language_constant_path(language_id)
    request.include_adult_keywords = include_adult_keywords
    request.keyword_plan_network = (
        ads_client.enums.KeywordPlanNetworkEnum.GOOGLE_SEARCH_AND_PARTNERS
    )

    # Add location targeting if provided
    if location_ids:
        for location_id in location_ids:
            request.geo_target_constants.append(
                google_ads_service.geo_target_constant_path(location_id)
            )

    # Set the seed based on what was provided
    if keywords and not page_url:
        # Only keywords provided
        request.keyword_seed.keywords.extend(keywords)
    elif page_url and not keywords:
        # Only URL provided
        request.url_seed.url = page_url
    else:
        # Both keywords and URL provided
        request.keyword_and_url_seed.url = page_url
        request.keyword_and_url_seed.keywords.extend(keywords)

    # Generate keyword ideas
    response = keyword_plan_idea_service.generate_keyword_ideas(request=request)

    # Process results
    keyword_ideas = []
    for idea in response:
        metrics = idea.keyword_idea_metrics
        keyword_ideas.append({
            "text": idea.text,
            "avg_monthly_searches": metrics.avg_monthly_searches if metrics else 0,
            "competition": metrics.competition.name if metrics else "UNSPECIFIED",
            "competition_index": metrics.competition_index if metrics else 0,
            "low_top_of_page_bid_micros": metrics.low_top_of_page_bid_micros if metrics else 0,
            "high_top_of_page_bid_micros": metrics.high_top_of_page_bid_micros if metrics else 0,
        })

    return {
        "keyword_ideas": keyword_ideas,
        "total_results": len(keyword_ideas),
        "search_parameters": {
            "keywords": keywords,
            "page_url": page_url,
            "location_ids": location_ids,
            "language_id": language_id,
        }
    }


@mcp.tool()
def generate_keyword_ideas(
    customer_id: str,
    keywords: list[str] | None = None,
    page_url: str | None = None,
    location_ids: list[str] | None = None,
    language_id: str = "1000",
    include_adult_keywords: bool = False,
    login_customer_id: str | None = None,
) -> dict[str, Any]:
    """Generate keyword ideas using Google Ads Keyword Planner.

    This tool helps you discover new keywords for your campaigns by providing:
    - Keyword suggestions based on seed keywords and/or URLs
    - Historical search volume data
    - Competition levels
    - Suggested bid ranges

    Args:
        customer_id: The Google Ads customer ID (digits only).
        keywords: Optional list of seed keywords to generate ideas from.
        page_url: Optional URL of a webpage related to your business.
        location_ids: Optional list of location IDs to target (e.g., ["1023191"] for New York).
                     See: https://developers.google.com/google-ads/api/reference/data/geotargets
        language_id: Language ID (default: "1000" for English).
                    See: https://developers.google.com/google-ads/api/reference/data/codes-formats#languages
        include_adult_keywords: Whether to include adult keywords in results.
        login_customer_id: Optional MCC account ID if using a manager account.

    Returns:
        Dictionary containing:
        - keyword_ideas: List of keyword suggestions with metrics
        - total_results: Total number of keyword ideas returned

    Example:
        generate_keyword_ideas(
            customer_id="1234567890",
            keywords=["skid steer doors", "cab enclosures"],
            location_ids=["1023191"],  # New York
            language_id="1000"  # English
        )
    """
    return _generate_keyword_ideas_impl(
        customer_id=customer_id,
        keywords=keywords,
        page_url=page_url,
        location_ids=location_ids,
        language_id=language_id,
        include_adult_keywords=include_adult_keywords,
        login_customer_id=login_customer_id,
    )


def _find_keyword_opportunities_impl(
    customer_id: str,
    keywords: list[str] | None = None,
    page_url: str | None = None,
    location_ids: list[str] | None = None,
    language_id: str = "1000",
    min_monthly_searches: int = 100,
    max_competition_index: int = 70,
    min_competition_index: int = 0,
    sort_by: str = "opportunity_score",
    limit: int = 50,
    login_customer_id: str | None = None,
) -> dict[str, Any]:
    """Find high-value keyword opportunities with filtering and scoring.

    This tool helps identify the BEST keywords for your campaigns by:
    - Filtering for minimum search volume (demand)
    - Filtering for competition level (difficulty)
    - Calculating an opportunity score (high volume + low competition = high score)
    - Sorting results to show best opportunities first

    Perfect for finding keywords that have:
    - High commercial value (people searching with intent)
    - Sufficient search volume (enough potential traffic)
    - Low to medium competition (easier to win auctions)

    Args:
        customer_id: The Google Ads customer ID (digits only).
        keywords: Optional list of seed keywords related to your business.
        page_url: Optional URL of your landing page or website.
        location_ids: Optional list of location IDs to target (e.g., ["2840"] for USA).
        language_id: Language ID (default: "1000" for English).
        min_monthly_searches: Minimum average monthly searches (default: 100).
        max_competition_index: Maximum competition index 0-100 (default: 70 = medium-high).
        min_competition_index: Minimum competition index 0-100 (default: 0).
        sort_by: How to sort results. Options:
            - "opportunity_score" (default): Best balance of volume vs competition
            - "monthly_searches": Highest search volume first
            - "competition_index": Lowest competition first
            - "avg_cpc": Lowest cost per click first
        limit: Maximum number of results to return (default: 50).
        login_customer_id: Optional MCC account ID.

    Returns:
        Dictionary containing:
        - opportunities: List of filtered and scored keyword opportunities
        - total_opportunities: Number of opportunities found
        - filters_applied: Summary of filters used
        - top_opportunity: The single best keyword opportunity

    Example:
        find_keyword_opportunities(
            customer_id="4202174443",
            keywords=["website design", "local marketing"],
            page_url="https://getamplify.com/",
            location_ids=["2840"],  # USA
            min_monthly_searches=500,
            max_competition_index=60,
            limit=25
        )
    """
    # Get raw keyword ideas
    raw_results = _generate_keyword_ideas_impl(
        customer_id=customer_id,
        keywords=keywords,
        page_url=page_url,
        location_ids=location_ids,
        language_id=language_id,
        login_customer_id=login_customer_id,
    )

    # Filter and score keywords
    opportunities = []
    for idea in raw_results["keyword_ideas"]:
        # Apply filters
        if idea["avg_monthly_searches"] < min_monthly_searches:
            continue
        if idea["competition_index"] > max_competition_index:
            continue
        if idea["competition_index"] < min_competition_index:
            continue

        # Calculate opportunity score (higher is better)
        # Formula: (search_volume / 1000) * (100 - competition_index)
        # This favors high volume AND low competition
        volume_score = idea["avg_monthly_searches"] / 1000
        competition_score = 100 - idea["competition_index"]
        opportunity_score = volume_score * competition_score

        # Calculate average CPC
        avg_cpc_micros = 0
        if idea["low_top_of_page_bid_micros"] > 0 and idea["high_top_of_page_bid_micros"] > 0:
            avg_cpc_micros = (idea["low_top_of_page_bid_micros"] + idea["high_top_of_page_bid_micros"]) / 2

        opportunities.append({
            **idea,
            "opportunity_score": round(opportunity_score, 2),
            "avg_cpc_micros": int(avg_cpc_micros),
            "avg_cpc": round(avg_cpc_micros / 1_000_000, 2) if avg_cpc_micros > 0 else 0,
        })

    # Sort results
    if sort_by == "opportunity_score":
        opportunities.sort(key=lambda x: x["opportunity_score"], reverse=True)
    elif sort_by == "monthly_searches":
        opportunities.sort(key=lambda x: x["avg_monthly_searches"], reverse=True)
    elif sort_by == "competition_index":
        opportunities.sort(key=lambda x: x["competition_index"])
    elif sort_by == "avg_cpc":
        opportunities.sort(key=lambda x: x["avg_cpc"])

    # Limit results
    opportunities = opportunities[:limit]

    return {
        "opportunities": opportunities,
        "total_opportunities": len(opportunities),
        "filters_applied": {
            "min_monthly_searches": min_monthly_searches,
            "max_competition_index": max_competition_index,
            "min_competition_index": min_competition_index,
            "sort_by": sort_by,
            "limit": limit,
        },
        "top_opportunity": opportunities[0] if opportunities else None,
        "search_parameters": raw_results["search_parameters"],
    }


@mcp.tool()
def find_keyword_opportunities(
    customer_id: str,
    keywords: list[str] | None = None,
    page_url: str | None = None,
    location_ids: list[str] | None = None,
    language_id: str = "1000",
    min_monthly_searches: int = 100,
    max_competition_index: int = 70,
    min_competition_index: int = 0,
    sort_by: str = "opportunity_score",
    limit: int = 50,
    login_customer_id: str | None = None,
) -> dict[str, Any]:
    """Find high-value keyword opportunities with filtering and scoring.

    This tool helps identify the BEST keywords for your campaigns by:
    - Filtering for minimum search volume (demand)
    - Filtering for competition level (difficulty)
    - Calculating an opportunity score (high volume + low competition = high score)
    - Sorting results to show best opportunities first

    Perfect for finding keywords that have:
    - High commercial value (people searching with intent)
    - Sufficient search volume (enough potential traffic)
    - Low to medium competition (easier to win auctions)

    Args:
        customer_id: The Google Ads customer ID (digits only).
        keywords: Optional list of seed keywords related to your business.
        page_url: Optional URL of your landing page or website.
        location_ids: Optional list of location IDs to target (e.g., ["2840"] for USA).
        language_id: Language ID (default: "1000" for English).
        min_monthly_searches: Minimum average monthly searches (default: 100).
        max_competition_index: Maximum competition index 0-100 (default: 70 = medium-high).
        min_competition_index: Minimum competition index 0-100 (default: 0).
        sort_by: How to sort results. Options:
            - "opportunity_score" (default): Best balance of volume vs competition
            - "monthly_searches": Highest search volume first
            - "competition_index": Lowest competition first
            - "avg_cpc": Lowest cost per click first
        limit: Maximum number of results to return (default: 50).
        login_customer_id: Optional MCC account ID.

    Returns:
        Dictionary containing:
        - opportunities: List of filtered and scored keyword opportunities
        - total_opportunities: Number of opportunities found
        - filters_applied: Summary of filters used
        - top_opportunity: The single best keyword opportunity

    Example:
        find_keyword_opportunities(
            customer_id="4202174443",
            keywords=["website design", "local marketing"],
            page_url="https://getamplify.com/",
            location_ids=["2840"],  # USA
            min_monthly_searches=500,
            max_competition_index=60,
            limit=25
        )
    """
    return _find_keyword_opportunities_impl(
        customer_id=customer_id,
        keywords=keywords,
        page_url=page_url,
        location_ids=location_ids,
        language_id=language_id,
        min_monthly_searches=min_monthly_searches,
        max_competition_index=max_competition_index,
        min_competition_index=min_competition_index,
        sort_by=sort_by,
        limit=limit,
        login_customer_id=login_customer_id,
    )
