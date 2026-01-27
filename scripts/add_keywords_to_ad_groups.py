#!/usr/bin/env python3
"""Add keywords to all Pro-Series ad groups using MCP tools."""

import yaml
import json
from pathlib import Path

# Load keyword recommendations
keyword_file = Path("ads_mcp/context/businesses/skidsteercabs/intelligence/phase-1-search-behavior/keyword-recommendations.yaml")
with open(keyword_file) as f:
    data = yaml.safe_load(f)

# Ad group name to ID mapping (from GAQL query)
ad_group_mapping = {
    # SSDNA Campaign (23498903165)
    "ASV CAB ENCLOSURE - RC/PT Models": "192651299696",  # DONE - 25 keywords
    "ASV CAB ENCLOSURE - RT 40/50 Models": "191456392719",
    "ASV CAB ENCLOSURE - SR 70/80 Models": "195251771747",
    "BOBCAT CAB ENCLOSURE - C/F-SERIES MODELS": "187381844330",
    "BOBCAT CAB ENCLOSURE - G-SERIES MODELS": "192651309096",
    "CASE CAB ENCLOSURE -  SR-SV-TR-TV MODELS": "192651309296",
    "CASE CAB ENCLOSURE - 1840-1845C MODELS": "191456396879",
    "CASE CAB ENCLOSURE - 410-450 MODELS": "197840366328",
    "CATERPILLAR CAB ENCLOSURE - D-SERIES MODELS": "191853745109",
    "GEHL R/RT| MANITOU - MUSTANG ENCLOSURE - PRO-SERIES": "192941450620",
    "JOHN DEERE CAB ENCLOSURE - 200–300 SERIES": "192941451260",
    "JOHN DEERE CAB ENCLOSURE - D-SERIES MODELS": "195065070231",
    "JOHN DEERE CAB ENCLOSURE - E-SERIES MODELS": "190913750063",
    "JOHN DEERE CAB ENCLOSURE - G-SERIES MODELS": "191854128709",
    "NEW HOLLAND CAB ENCLOSURE - ALPHA MAX SERIES MODELS": "189422356022",
    "NEW HOLLAND CAB ENCLOSURE - ALPHA SERIES MODELS": "195915749407",
    "NEW HOLLAND CAB ENCLOSURE - L-SERIES MODELS WITH VERTICAL LIGHTS": "192396713019",
    "TAKEUCHI CAB ENCLOSURE - TL R2/V2 MODELS": "195915887967",
    "TAKEUCHI CAB ENCLOSURE - TL6R MODEL": "195274511274",
    "TEREX CAB ENCLOSURE - PT 70/80 MODELS": "195274511434",
    "TEREX CAB ENCLOSURE - TSR 50/60/80 MODELS": "190911656526",
    # SSC Campaign (23493862053)
    "BOBCAT CAB ENCLOSURE - M-SERIES MODELS": "193196182498",
    "CASE CAB ENCLOSURE - 40XT-95XT MODELS": "192651774656",
    "CATERPILLAR CAB ENCLOSURE - A/B-SERIES MODELS": "195274543354",
    "KUBOTA DOOR FRAME - SVL MODELS": "194707743280",
    "KUBOTA SSV SKID STEER CAB ENCLOSURE - PRO-SERIES": "192651776816",
    "KUBOTA SVL SKID STEER CAB ENCLOSURE - PRO-SERIES": "195274590434",
    "NEW HOLLAND CAB ENCLOSURE - D-SERIES MODELS": "197840701168",
}

# Get all ad groups
ssdna_ad_groups = data['product_lines']['pro_series_ssdna']['ad_groups']
ssc_ad_groups = data['product_lines']['pro_series_ssc']['ad_groups']
all_ad_groups = ssdna_ad_groups + ssc_ad_groups

# Output JSON array of ad groups with keywords for batch processing
output = []
for ag in all_ad_groups:
    ag_name = ag['ad_group_name']
    ag_id = ad_group_mapping.get(ag_name)

    if not ag_id:
        print(f"ERROR: No ID found for '{ag_name}'", file=sys.stderr)
        continue

    # Skip first one (already done)
    if ag_id == "192651299696":
        continue

    # Format keywords for MCP tool
    keywords = [{"text": kw['text'], "match_type": kw['match_type']} for kw in ag['keywords']]

    output.append({
        "ad_group_name": ag_name,
        "ad_group_id": ag_id,
        "keywords": keywords,
        "keyword_count": len(keywords)
    })

print(json.dumps(output, indent=2))

