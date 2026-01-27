#!/usr/bin/env python3
"""Extract all brands from Pro-Series product catalog."""

import yaml

with open('ads_mcp/context/businesses/skidsteercabs/intelligence/phase-1-search-behavior/product-catalog.yaml', 'r') as f:
    data = yaml.safe_load(f)

brands = set()

# Get brands from SSDNA products
for product in data['product_lines']['pro_series_ssdna']['ad_groups']:
    title = product['title']
    # Extract brand (first word)
    brand = title.split()[0].strip()
    if brand and not brand.startswith('REPLACEMENT') and not brand.startswith('Side'):
        brands.add(brand)

# Get brands from SSC products  
for product in data['product_lines']['pro_series_ssc']['ad_groups']:
    title = product['title']
    brand = title.split()[0].strip()
    if brand and not brand.startswith('REPLACEMENT') and not brand.startswith('Side'):
        brands.add(brand)

# Clean up brand names
clean_brands = set()
for brand in brands:
    if brand in ['ASV', 'BOBCAT', 'CASE', 'CATERPILLAR', 'GEHL', 'JOHN', 'KUBOTA', 'NEW', 'TAKEUCHI', 'TEREX']:
        if brand == 'JOHN':
            clean_brands.add('John Deere')
        elif brand == 'NEW':
            clean_brands.add('New Holland')
        elif brand == 'CATERPILLAR':
            clean_brands.add('Cat')
        else:
            clean_brands.add(brand.capitalize())

# Also check for Manitou and Mustang in titles
for product in data['product_lines']['pro_series_ssdna']['ad_groups']:
    if 'MANITOU' in product['title']:
        clean_brands.add('Manitou')
    if 'MUSTANG' in product['title']:
        clean_brands.add('Mustang')

for product in data['product_lines']['pro_series_ssc']['ad_groups']:
    if 'MANITOU' in product['title']:
        clean_brands.add('Manitou')
    if 'MUSTANG' in product['title']:
        clean_brands.add('Mustang')

print("All Pro-Series Brands:")
for brand in sorted(clean_brands):
    print(f"  {brand}")
print(f"\nTotal: {len(clean_brands)} brands")

