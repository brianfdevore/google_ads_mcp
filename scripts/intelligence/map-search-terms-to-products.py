#!/usr/bin/env python3
"""Map search terms to products for keyword recommendations.

This script:
1. Loads product catalog from product-catalog.yaml
2. Loads search terms from Phase 1 intelligence
3. Matches search terms to products based on brand/model/series keywords
4. Generates keyword recommendations for each ad group
5. Prioritizes high-performing search terms

Strategy: Match search terms to products using brand/model extraction
- Extract brand names (Bobcat, Case, Cat, etc.) from search terms
- Extract model/series indicators (M-Series, G-Series, etc.)
- Match to product titles
- Prioritize converting search terms

Usage:
    python3 scripts/intelligence/map-search-terms-to-products.py
"""

import yaml
from pathlib import Path
from typing import Dict, List, Any, Set
from datetime import datetime
import re

# Get project root (scripts/intelligence -> scripts -> root)
ROOT_DIR = Path(__file__).parent.parent.parent

# Brand name mappings (search term variations -> canonical brand)
BRAND_MAPPINGS = {
    "bobcat": ["bobcat", "bob cat"],
    "case": ["case"],
    "cat": ["cat", "caterpillar", "caterpilar", "caterpiller"],
    "kubota": ["kubota"],
    "john deere": ["john deere", "deere", "jd"],
    "new holland": ["new holland", "newholland", "nh"],
    "asv": ["asv"],
    "takeuchi": ["takeuchi"],
    "terex": ["terex"],
    "gehl": ["gehl"],
    "manitou": ["manitou"],
    "mustang": ["mustang"]
}

# Series/model patterns to extract
SERIES_PATTERNS = [
    r"[a-z]-series",
    r"[a-z]/[a-z]-series",
    r"\d{3,4}[a-z]*",  # Model numbers like 753, 1845C, etc.
    r"[a-z]{2,3}\s*\d{2,4}",  # Like SVL75, RT50, etc.
]


def extract_brand(text: str) -> str:
    """Extract brand name from search term or product title."""
    text_lower = text.lower()
    
    for canonical_brand, variations in BRAND_MAPPINGS.items():
        for variation in variations:
            if variation in text_lower:
                return canonical_brand
    
    return ""


def extract_series_models(text: str) -> Set[str]:
    """Extract series/model identifiers from text."""
    text_lower = text.lower()
    matches = set()
    
    for pattern in SERIES_PATTERNS:
        found = re.findall(pattern, text_lower)
        matches.update(found)
    
    return matches


def calculate_match_score(search_term: str, product_title: str) -> float:
    """Calculate how well a search term matches a product.
    
    Returns score from 0.0 to 1.0
    """
    score = 0.0
    
    # Brand match (40% weight)
    search_brand = extract_brand(search_term)
    product_brand = extract_brand(product_title)
    
    if search_brand and product_brand and search_brand == product_brand:
        score += 0.4
    
    # Series/model match (40% weight)
    search_models = extract_series_models(search_term)
    product_models = extract_series_models(product_title)
    
    if search_models and product_models:
        # Check for any overlap
        overlap = search_models & product_models
        if overlap:
            score += 0.4
    
    # Generic term match (20% weight)
    # If search term contains "cab" or "enclosure" and no specific brand/model
    if not search_brand and not search_models:
        if any(word in search_term.lower() for word in ["cab", "enclosure", "door", "window"]):
            score += 0.2
    
    return score


def match_search_term_to_products(
    search_term_data: Dict[str, Any],
    products: List[Dict[str, Any]],
    min_score: float = 0.4
) -> List[Dict[str, Any]]:
    """Match a search term to relevant products.
    
    Returns list of products with match scores, sorted by score.
    """
    matches = []
    search_term = search_term_data["term"]
    
    for product in products:
        score = calculate_match_score(search_term, product["title"])
        
        if score >= min_score:
            matches.append({
                "product": product,
                "match_score": score
            })
    
    # Sort by match score (highest first)
    matches.sort(key=lambda x: x["match_score"], reverse=True)
    
    return matches


def main():
    """Main execution."""
    print("="*80)
    print("SEARCH TERM TO PRODUCT MAPPING")
    print("="*80)

    # Load product catalog
    print("\nLoading product catalog...")
    catalog_path = ROOT_DIR / "ads_mcp" / "context" / "businesses" / "skidsteercabs" / "intelligence" / "phase-1-search-behavior" / "product-catalog.yaml"

    with open(catalog_path, 'r') as f:
        catalog = yaml.safe_load(f)

    # Load search terms
    print("Loading search terms...")
    search_terms_path = ROOT_DIR / "ads_mcp" / "context" / "businesses" / "skidsteercabs" / "intelligence" / "phase-1-search-behavior" / "search-terms.yaml"

    with open(search_terms_path, 'r') as f:
        search_terms_data = yaml.safe_load(f)

    # Map product line keys to search term product line names
    search_term_product_line_mapping = {
        "pro_series_ssdna": "Pro-Series SSDNA",  # May not exist in search terms
        "pro_series_ssc": "Pro-Series SSC"
    }

    # Get all search terms (we'll match across all since SSDNA might not be separated)
    all_search_terms = []
    for pl_name, pl_data in search_terms_data.get("by_product_line", {}).items():
        terms = pl_data.get("terms", [])
        for term in terms:
            term["source_product_line"] = pl_name
        all_search_terms.extend(terms)

    print(f"\nTotal search terms loaded: {len(all_search_terms)}")
    converting_all = [st for st in all_search_terms if st.get("conversions", 0) > 0]
    print(f"Converting search terms: {len(converting_all)}")

    # Process each product line
    results = {}

    for product_line_key in ["pro_series_ssdna", "pro_series_ssc"]:
        product_line_data = catalog["product_lines"][product_line_key]
        products = product_line_data["ad_groups"]

        print(f"\n{'='*80}")
        print(f"Processing: {product_line_data['product_line']}")
        print(f"{'='*80}")
        print(f"Products: {len(products)}")

        # Map each product to its relevant search terms (use all converting terms)
        product_mappings = []

        for product in products:
            print(f"\n  Analyzing: {product['ad_group_name']}")

            # Find matching search terms
            matched_terms = []

            for search_term_data in converting_all:
                matches = match_search_term_to_products(search_term_data, [product])

                if matches:
                    matched_terms.append({
                        "term": search_term_data["term"],
                        "match_score": matches[0]["match_score"],
                        "conversions": search_term_data.get("conversions", 0),
                        "clicks": search_term_data.get("clicks", 0),
                        "cost": search_term_data.get("cost", 0),
                        "conversion_rate": search_term_data.get("conversion_rate", 0),
                        "cost_per_conversion": search_term_data.get("cost_per_conversion", 0),
                        "roas": search_term_data.get("roas", 0)
                    })

            # Sort by conversions (highest first), then by match score
            matched_terms.sort(key=lambda x: (x["conversions"], x["match_score"]), reverse=True)

            print(f"    Matched search terms: {len(matched_terms)}")
            if matched_terms:
                print(f"    Top term: '{matched_terms[0]['term']}' ({matched_terms[0]['conversions']} conversions)")

            product_mappings.append({
                "product": product,
                "matched_search_terms": matched_terms,
                "total_matched_conversions": sum(t["conversions"] for t in matched_terms),
                "total_matched_clicks": sum(t["clicks"] for t in matched_terms)
            })

        results[product_line_key] = {
            "product_line": product_line_data["product_line"],
            "product_line_key": product_line_key,
            "shopify_tag": product_line_data["shopify_tag"],
            "target_margin_pct": product_line_data["target_margin_pct"],
            "total_products": len(products),
            "product_mappings": product_mappings
        }

    # Save results
    output_dir = ROOT_DIR / "ads_mcp" / "context" / "businesses" / "skidsteercabs" / "intelligence" / "phase-1-search-behavior"
    output_file = output_dir / "search-term-product-mapping.yaml"

    output_data = {
        "generated_at": datetime.now().isoformat(),
        "product_lines": results
    }

    with open(output_file, 'w') as f:
        yaml.dump(output_data, f, default_flow_style=False, sort_keys=False)

    print(f"\n✅ Results saved to: {output_file}")

    # Print summary
    print(f"\n{'='*80}")
    print("MAPPING SUMMARY")
    print(f"{'='*80}")

    for pl_key, data in results.items():
        print(f"\n{data['product_line']}:")

        total_products_with_matches = sum(1 for pm in data["product_mappings"] if pm["matched_search_terms"])
        total_matched_conversions = sum(pm["total_matched_conversions"] for pm in data["product_mappings"])

        print(f"  Products with matched search terms: {total_products_with_matches}/{data['total_products']}")
        print(f"  Total matched conversions: {total_matched_conversions:.1f}")

        # Show top 3 products by matched conversions
        top_products = sorted(data["product_mappings"], key=lambda x: x["total_matched_conversions"], reverse=True)[:3]
        print(f"\n  Top 3 products by matched conversions:")
        for i, pm in enumerate(top_products, 1):
            if pm["total_matched_conversions"] > 0:
                print(f"    {i}. {pm['product']['ad_group_name']}: {pm['total_matched_conversions']:.1f} conversions")


if __name__ == "__main__":
    main()

