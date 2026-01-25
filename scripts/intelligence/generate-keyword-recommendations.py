#!/usr/bin/env python3
"""Generate keyword recommendations for each ad group.

This script:
1. Loads search term to product mappings
2. Analyzes performance of matched search terms
3. Generates keyword recommendations with match types
4. Suggests bid strategies based on historical performance
5. Creates campaign-ready keyword lists

Usage:
    python3 scripts/intelligence/generate-keyword-recommendations.py
"""

import yaml
from pathlib import Path
from typing import Dict, List, Any
from datetime import datetime

# Get project root (scripts/intelligence -> scripts -> root)
ROOT_DIR = Path(__file__).parent.parent.parent


def extract_model_numbers(title: str) -> List[str]:
    """Extract model numbers from product title.

    Examples:
        "BOBCAT M-SERIES MODELS" -> ["s550", "t570", "t770", "s650", "t650"]
        "CASE 1840-1845C MODELS" -> ["1840", "1845", "1845c"]
    """
    import re

    models = []
    title_upper = title.upper()

    # Model number patterns
    patterns = [
        r'\b([A-Z]\d{3,4}[A-Z]?)\b',  # S550, T770, 1845C, etc.
        r'\b(\d{3,4}[A-Z]?)\b',        # 753, 1845C, etc.
    ]

    for pattern in patterns:
        matches = re.findall(pattern, title_upper)
        models.extend(matches)

    # Known series model mappings (from product descriptions/variants)
    series_models = {
        "M-SERIES": ["S550", "T570", "T770", "S650", "T650"],
        "G-SERIES": ["S70", "S100", "S130", "S150", "S160", "S175", "S185", "S205"],
        "C/F-SERIES": ["753", "763", "773", "863", "873", "883"],
        "A/B-SERIES": ["216", "226", "236", "246", "252", "262", "272"],
        "D-SERIES": ["216D", "226D", "236D", "246D", "252D", "262D", "272D"],
        "40XT-95XT": ["40XT", "60XT", "70XT", "75XT", "85XT", "90XT", "95XT"],
        "SVL": ["SVL65", "SVL75", "SVL90", "SVL95"],
        "SSV": ["SSV65", "SSV75"],
    }

    for series_name, series_model_list in series_models.items():
        if series_name in title_upper:
            models.extend(series_model_list)

    # Deduplicate and lowercase
    return list(set(m.lower() for m in models))


def generate_keywords_for_product(product: Dict[str, Any], brand: str) -> List[Dict[str, Any]]:
    """Generate comprehensive keyword list for a product.

    Strategy:
    1. Model-specific keywords (highest priority)
    2. Brand + product type keywords
    3. Generic product type keywords
    4. Material/safety keywords
    """
    keywords = []

    # Extract model numbers from title
    models = extract_model_numbers(product["title"])

    # Product type variations (what people actually search for)
    product_types = [
        "door",
        "cab door",
        "enclosure",
        "cab enclosure",
        "cab",
        "cab kit",
        "enclosure kit",
        "doors",
        "windows",
        "door kit"
    ]

    # Material/safety keywords
    material_safety_keywords = [
        "polycarbonate door",
        "forestry door",
        "safety door",
        "lexan door",
        "poly door"
    ]

    # 1. MODEL-SPECIFIC KEYWORDS (Highest Priority)
    # These are gold - people searching for their exact machine
    if brand and models:
        for model in models:
            for product_type in ["door", "enclosure", "cab", "cab door", "cab enclosure"]:
                keywords.append({
                    "text": f"{brand.lower()} {model} {product_type}",
                    "match_type": "PHRASE",
                    "priority": "HIGH",
                    "source": "model_specific"
                })

    # 2. BRAND + PRODUCT TYPE KEYWORDS (High Priority)
    if brand:
        for product_type in product_types:
            keywords.append({
                "text": f"{brand.lower()} {product_type}",
                "match_type": "PHRASE",
                "priority": "HIGH",
                "source": "brand_product_type"
            })

            # Add "skid steer" variant
            keywords.append({
                "text": f"{brand.lower()} skid steer {product_type}",
                "match_type": "PHRASE",
                "priority": "MEDIUM",
                "source": "brand_product_type"
            })

    # 3. BRAND + MATERIAL/SAFETY KEYWORDS (Medium Priority)
    if brand:
        for material_kw in material_safety_keywords:
            keywords.append({
                "text": f"{brand.lower()} {material_kw}",
                "match_type": "PHRASE",
                "priority": "MEDIUM",
                "source": "brand_material_safety"
            })

    return keywords


def calculate_recommended_bid(search_terms: List[Dict[str, Any]], target_cpa: float) -> float:
    """Calculate recommended starting bid based on historical performance.
    
    Args:
        search_terms: List of matched search terms with performance data
        target_cpa: Target cost per acquisition
        
    Returns:
        Recommended bid in dollars
    """
    if not search_terms:
        # Default starting bid if no data
        return 2.00
    
    # Calculate average CPC from converting terms
    total_cost = sum(st.get("cost", 0) for st in search_terms)
    total_clicks = sum(st.get("clicks", 0) for st in search_terms)
    
    if total_clicks == 0:
        return 2.00
    
    avg_cpc = total_cost / total_clicks
    
    # Start with 80% of historical CPC (conservative)
    recommended_bid = avg_cpc * 0.8
    
    # Ensure bid is reasonable (between $1 and $10)
    recommended_bid = max(1.00, min(10.00, recommended_bid))
    
    return round(recommended_bid, 2)


def extract_brand_from_title(title: str) -> str:
    """Extract brand name from product title."""
    title_upper = title.upper()
    
    brands = ["BOBCAT", "CASE", "CATERPILLAR", "CAT", "KUBOTA", "JOHN DEERE", 
              "NEW HOLLAND", "ASV", "TAKEUCHI", "TEREX", "GEHL", "MANITOU", "MUSTANG"]
    
    for brand in brands:
        if brand in title_upper:
            return brand.title()
    
    return ""


def main():
    """Main execution."""
    print("="*80)
    print("KEYWORD RECOMMENDATIONS GENERATOR")
    print("="*80)
    
    # Load search term mappings
    print("\nLoading search term to product mappings...")
    mapping_path = ROOT_DIR / "ads_mcp" / "context" / "businesses" / "skidsteercabs" / "intelligence" / "phase-1-search-behavior" / "search-term-product-mapping.yaml"
    
    with open(mapping_path, 'r') as f:
        mappings = yaml.safe_load(f)
    
    # Process each product line
    results = {}
    
    for product_line_key in ["pro_series_ssdna", "pro_series_ssc"]:
        product_line_data = mappings["product_lines"][product_line_key]
        
        print(f"\n{'='*80}")
        print(f"Processing: {product_line_data['product_line']}")
        print(f"{'='*80}")
        
        # Target CPA based on margin
        target_margin_pct = product_line_data["target_margin_pct"]
        # Assume average order value of $1500 for SSDNA, $2500 for SSC
        avg_order_value = 1500 if product_line_key == "pro_series_ssdna" else 2500
        target_margin = avg_order_value * (target_margin_pct / 100)
        # Target CPA = 50% of margin (conservative)
        target_cpa = target_margin * 0.5
        
        print(f"Target Margin: ${target_margin:.2f} ({target_margin_pct}%)")
        print(f"Target CPA: ${target_cpa:.2f}")
        
        ad_group_recommendations = []
        
        for product_mapping in product_line_data["product_mappings"]:
            product = product_mapping["product"]
            matched_terms = product_mapping["matched_search_terms"]
            
            print(f"\n  {product['ad_group_name']}")
            print(f"    Matched search terms: {len(matched_terms)}")
            
            # Extract brand from product title
            brand = extract_brand_from_title(product["title"])

            # Generate comprehensive keyword list
            keywords = []

            # 1. Add converting search terms from history (if any)
            for term_data in matched_terms[:10]:  # Top 10 converting terms
                term = term_data["term"]

                # Skip unwanted keywords
                skip_keywords = [
                    "parts", "equipment",  # Too generic
                    "dealer", "of ", " co", " texas", " nc", " tn",  # Dealer locations
                    "albuquerque", "chattanooga", "regina", "tyler", "lenoir", "cerritos"  # Cities
                ]

                if any(word in term.lower() for word in skip_keywords):
                    continue

                keywords.append({
                    "text": term,
                    "match_type": "EXACT",
                    "priority": "HIGH",
                    "source": "converting_search_term",
                    "historical_conversions": term_data.get("conversions", 0),
                    "historical_cpa": term_data.get("cost_per_conversion", 0)
                })

                keywords.append({
                    "text": term,
                    "match_type": "PHRASE",
                    "priority": "HIGH",
                    "source": "converting_search_term",
                    "historical_conversions": term_data.get("conversions", 0),
                    "historical_cpa": term_data.get("cost_per_conversion", 0)
                })

            # 2. Generate product-specific keywords (model numbers, brand, etc.)
            generated_keywords = generate_keywords_for_product(product, brand)

            # Add generated keywords, avoiding duplicates
            for kw in generated_keywords:
                # Skip unwanted keywords
                skip_keywords = [
                    "parts", "equipment",  # Too generic
                    "dealer", "of ", " co", " texas", " nc", " tn",  # Dealer locations
                    "albuquerque", "chattanooga", "regina", "tyler", "lenoir", "cerritos"  # Cities
                ]

                if any(word in kw["text"].lower() for word in skip_keywords):
                    continue

                # Check if already exists
                if not any(k["text"].lower() == kw["text"].lower() and k["match_type"] == kw["match_type"] for k in keywords):
                    keywords.append(kw)

            # Calculate recommended bid
            recommended_bid = calculate_recommended_bid(matched_terms, target_cpa)

            # Remove duplicates (keep highest priority)
            unique_keywords = {}
            for kw in keywords:
                key = (kw["text"].lower(), kw["match_type"])
                if key not in unique_keywords or kw["priority"] == "HIGH":
                    unique_keywords[key] = kw

            final_keywords = list(unique_keywords.values())

            print(f"    Keywords generated: {len(final_keywords)}")
            print(f"    Recommended starting bid: ${recommended_bid:.2f}")

            ad_group_recommendations.append({
                "ad_group_name": product["ad_group_name"],
                "product": product,
                "keywords": final_keywords,
                "recommended_bid_micros": int(recommended_bid * 1_000_000),
                "recommended_bid_dollars": recommended_bid,
                "target_cpa_dollars": target_cpa,
                "matched_search_terms_count": len(matched_terms),
                "total_historical_conversions": product_mapping["total_matched_conversions"],
                "total_historical_clicks": product_mapping["total_matched_clicks"]
            })

        results[product_line_key] = {
            "product_line": product_line_data["product_line"],
            "product_line_key": product_line_key,
            "shopify_tag": product_line_data["shopify_tag"],
            "target_margin_pct": target_margin_pct,
            "target_cpa_dollars": target_cpa,
            "ad_groups": ad_group_recommendations
        }

    # Save results
    output_dir = ROOT_DIR / "ads_mcp" / "context" / "businesses" / "skidsteercabs" / "intelligence" / "phase-1-search-behavior"
    output_file = output_dir / "keyword-recommendations.yaml"

    output_data = {
        "generated_at": datetime.now().isoformat(),
        "product_lines": results
    }

    with open(output_file, 'w') as f:
        yaml.dump(output_data, f, default_flow_style=False, sort_keys=False)

    print(f"\n✅ Results saved to: {output_file}")

    # Print summary
    print(f"\n{'='*80}")
    print("KEYWORD RECOMMENDATIONS SUMMARY")
    print(f"{'='*80}")

    for pl_key, data in results.items():
        print(f"\n{data['product_line']}:")
        print(f"  Target CPA: ${data['target_cpa_dollars']:.2f}")
        print(f"  Ad Groups: {len(data['ad_groups'])}")

        total_keywords = sum(len(ag["keywords"]) for ag in data["ad_groups"])
        avg_keywords_per_ag = total_keywords / len(data["ad_groups"]) if data["ad_groups"] else 0

        print(f"  Total Keywords: {total_keywords}")
        print(f"  Avg Keywords per Ad Group: {avg_keywords_per_ag:.1f}")

        # Show top 3 ad groups by historical conversions
        top_ad_groups = sorted(data["ad_groups"], key=lambda x: x["total_historical_conversions"], reverse=True)[:3]
        print(f"\n  Top 3 Ad Groups by Historical Conversions:")
        for i, ag in enumerate(top_ad_groups, 1):
            if ag["total_historical_conversions"] > 0:
                print(f"    {i}. {ag['ad_group_name']}")
                print(f"       Conversions: {ag['total_historical_conversions']:.1f}, Keywords: {len(ag['keywords'])}, Bid: ${ag['recommended_bid_dollars']:.2f}")


if __name__ == "__main__":
    main()

