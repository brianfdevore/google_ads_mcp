#!/usr/bin/env python3
"""
Generate responsive search ad copy for all 28 ad groups.
Each ad will have 15 headlines and 4 descriptions.
"""

import json
import yaml
from pathlib import Path

# Load keyword recommendations to get product details
keyword_file = Path('ads_mcp/context/businesses/skidsteercabs/intelligence/phase-1-search-behavior/keyword-recommendations.yaml')
with open(keyword_file) as f:
    data = yaml.safe_load(f)

# Ad group IDs (in order from keyword_batches.json)
ad_group_ids = [
    "192651299696",  # 1. ASV CAB ENCLOSURE - RC/PT Models
    "191456392719",  # 2. ASV CAB ENCLOSURE - RT 40/50 Models
    "195251771747",  # 3. ASV CAB ENCLOSURE - SR 70/80 Models
    "187381844330",  # 4. BOBCAT CAB ENCLOSURE - C/F-SERIES MODELS
    "192651309096",  # 5. BOBCAT CAB ENCLOSURE - G-SERIES MODELS
    "192651309296",  # 6. CASE CAB ENCLOSURE - SR-SV-TR-TV MODELS
    "191456396879",  # 7. CASE CAB ENCLOSURE - 1840-1845C MODELS
    "197840366328",  # 8. CASE CAB ENCLOSURE - 410-450 MODELS
    "191853745109",  # 9. CATERPILLAR CAB ENCLOSURE - D-SERIES MODELS
    "192941450620",  # 10. GEHL R/RT| MANITOU - MUSTANG ENCLOSURE - PRO-SERIES
    "192941451260",  # 11. JOHN DEERE CAB ENCLOSURE - 200–300 SERIES
    "195065070231",  # 12. JOHN DEERE CAB ENCLOSURE - D-SERIES MODELS
    "190913750063",  # 13. JOHN DEERE CAB ENCLOSURE - E-SERIES MODELS
    "191854128709",  # 14. JOHN DEERE CAB ENCLOSURE - G-SERIES MODELS
    "189422356022",  # 15. NEW HOLLAND CAB ENCLOSURE - ALPHA MAX SERIES MODELS
    "195915749407",  # 16. NEW HOLLAND CAB ENCLOSURE - ALPHA SERIES MODELS
    "192396713019",  # 17. NEW HOLLAND CAB ENCLOSURE - L-SERIES MODELS WITH VERTICAL LIGHTS
    "195915887967",  # 18. TAKEUCHI CAB ENCLOSURE - TL R2/V2 MODELS
    "195274511274",  # 19. TAKEUCHI CAB ENCLOSURE - TL6R MODEL
    "195274511434",  # 20. TEREX CAB ENCLOSURE - PT 70/80 MODELS
    "190911656526",  # 21. TEREX CAB ENCLOSURE - TSR 50/60/80 MODELS
    "193196182498",  # 22. BOBCAT CAB ENCLOSURE - M-SERIES MODELS
    "192651774656",  # 23. CASE CAB ENCLOSURE - 40XT-95XT MODELS
    "195274543354",  # 24. CATERPILLAR CAB ENCLOSURE - A/B-SERIES MODELS
    "194707743280",  # 25. KUBOTA DOOR FRAME - SVL MODELS
    "192651776816",  # 26. KUBOTA SSV SKID STEER CAB ENCLOSURE - PRO-SERIES
    "195274590434",  # 27. KUBOTA SVL SKID STEER CAB ENCLOSURE - PRO-SERIES
    "197840701168",  # 28. NEW HOLLAND CAB ENCLOSURE - D-SERIES MODELS
]

# Collect all ad groups
all_ad_groups = []
for product_line_key, product_line_data in data['product_lines'].items():
    for ag in product_line_data['ad_groups']:
        all_ad_groups.append(ag)

# Generate ad copy for each ad group
ads = []
for i, ag in enumerate(all_ad_groups):
    product = ag['product']
    ad_group_name = ag['ad_group_name']
    ad_group_id = ad_group_ids[i]
    
    # Extract brand and model from ad group name
    parts = ad_group_name.split(' - ')
    brand_model = parts[0].replace(' CAB ENCLOSURE', '').replace(' DOOR FRAME', '').strip()
    model_info = parts[1] if len(parts) > 1 else ''
    
    brand = brand_model.split()[0]
    
    # Create 15 headlines (max 30 chars each)
    headlines = [
        f"{brand} Cab Enclosure",  # Brand + product type
        f"{brand} Door Kit",
        "Pro-Series Enclosure",
        "Complete Cab Kit",
        "Polycarbonate Doors",
        "Weather Protection",
        "Easy Installation",
        "Made in USA",
        "Lifetime Warranty",
        "Free Shipping",
        f"{brand} Cab Doors",
        "Safety & Comfort",
        "All-Season Protection",
        "Premium Quality",
        "Shop Now & Save",
    ]
    
    # Create 4 descriptions (max 90 chars each)
    descriptions = [
        f"Complete {brand} cab enclosure kit. Polycarbonate doors, easy install. Made in USA.",
        "Pro-Series quality with lifetime warranty. All-season protection for your machine.",
        "Premium cab enclosure with doors, windows & hardware. Free shipping available.",
        "Protect your investment. Easy DIY installation. Order today for fast delivery.",
    ]
    
    ads.append({
        "ad_group_id": ad_group_id,
        "ad_group_name": ad_group_name,
        "headlines": headlines,
        "descriptions": descriptions,
        "final_url": product['url']
    })

# Save to JSON
output_file = Path('/tmp/ad_copy.json')
with open(output_file, 'w') as f:
    json.dump(ads, f, indent=2)

print(f"Generated ad copy for {len(ads)} ad groups")
print(f"Saved to {output_file}")

