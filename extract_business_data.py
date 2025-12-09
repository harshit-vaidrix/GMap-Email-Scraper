"""
Business Data Extractor - Standalone Utility
Processes existing HTML files saved from Google Maps scraper
"""

import json
import re
import os
from business_data_extractor import extract_business_data_from_html

def main():
    # HTML file path
    html_file = "maps_top10_plumber_shop_in_ahmedabad.txt"
    
    if not os.path.exists(html_file):
        print(f"Error: File '{html_file}' not found!")
        print("Please run the scraper first to generate the HTML file.")
        return
    
    print(f"Reading HTML file: {html_file}")
    
    # Read the file
    with open(html_file, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Split by business markers
    # Format: ========== BUSINESS #1 - SOURCE CODE ========== ... HTML ... ========== END OF BUSINESS #1 ==========
    
    business_markers = list(re.finditer(r'BUSINESS #(\d+)\s*-\s*SOURCE CODE', content))
    
    matches = []
    for i, start_match in enumerate(business_markers):
        business_num = start_match.group(1)
        start_pos = start_match.start()
        
        # Find the corresponding END marker
        end_pattern = rf'END OF BUSINESS #{business_num}'
        end_match = re.search(end_pattern, content[start_pos:], re.DOTALL)
        
        if end_match:
            # Extract HTML content between markers
            html_start = start_match.end()
            html_end = start_pos + end_match.start()
            
            html_content = content[html_start:html_end]
            # Remove leading separator line if present
            html_content = re.sub(r'^=+\s*\n', '', html_content, flags=re.MULTILINE)
            # Remove trailing separator line if present  
            html_content = re.sub(r'=+\s*$', '', html_content, flags=re.MULTILINE)
            
            matches.append((business_num, html_content.strip()))
    
    businesses = []
    
    # Process each business
    for business_num, html_content in matches:
        print(f"\nExtracting data for Business #{business_num}...")
        
        business_data = extract_business_data_from_html(html_content)
        business_data["id"] = int(business_num)
        
        businesses.append(business_data)
        
        print(f"  Name: {business_data['name']}")
        print(f"  Phone: {business_data['phone']}")
        print(f"  Address: {business_data['address'][:80]}..." if len(business_data['address']) > 80 else f"  Address: {business_data['address']}")
    
    # Save to JSON file
    output_file = "businesses_data.json"
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(businesses, f, indent=2, ensure_ascii=False)
    
    print(f"\n✓ Successfully extracted data for {len(businesses)} businesses")
    print(f"✓ Saved to: {output_file}")
    
    # Print summary
    print("\nSummary:")
    print(f"  Total businesses: {len(businesses)}")
    print(f"  With names: {sum(1 for b in businesses if b['name'] != 'N/A')}")
    print(f"  With phones: {sum(1 for b in businesses if b['phone'] != 'N/A')}")
    print(f"  With addresses: {sum(1 for b in businesses if b['address'] != 'N/A')}")

if __name__ == "__main__":
    main()

