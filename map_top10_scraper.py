# ============================================================================
# Google Maps Scraper - Top 10 Results Only
# ============================================================================

from playwright.sync_api import sync_playwright
import time
import re
import json
import requests
from urllib.parse import quote_plus
from business_data_extractor import extract_business_data_from_html

# Get search query from user (e.g., "coffee shop in ahmedabad")
search_query = input("Enter your search query (e.g., 'coffee shop in ahmedabad'): ").strip()

if not search_query:
    search_query = "coffee shop in ahmedabad"  # Default query
    print(f"Using default query: {search_query}")

# Construct Google Maps search URL
encoded_query = quote_plus(search_query)
url = f"https://www.google.com/maps/search/{encoded_query}"

print(f"\nSearching Google Maps for: {search_query}")
print(f"URL: {url}\n")

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page()
    page.goto(url)

    # Wait for results panel to load
    print("Waiting for Google Maps to load...")
    try:
        page.wait_for_selector("div[aria-label^='Results for']", timeout=20000)
        print("Results panel loaded successfully!")
    except:
        print("Results panel not found, trying alternative selector...")
        page.wait_for_timeout(5000)  # Wait a bit more

    # Scroll a bit to ensure businesses are loaded
    print("Loading businesses...")
    results_panel = page.locator("div[aria-label^='Results for']")
    
    # Small scroll to trigger loading (just enough to load first 10)
    for _ in range(2):
        try:
            results_panel.evaluate("el => el.scrollBy(0, el.scrollHeight)")
            time.sleep(1.5)
        except:
            break

    # Wait a bit more for businesses to appear
    time.sleep(2)

    # Get business items (links to places) - IMPORTANT: Get in order
    print("Collecting top 10 business items in order...")
    
    # Method 1: Get all place links and take first 10
    all_items = page.locator("a[href*='/place/']").all()
    
    # Filter to get only unique businesses (avoid duplicates)
    seen_urls = set()
    unique_items = []
    for item in all_items:
        try:
            href = item.get_attribute('href')
            if href and href not in seen_urls:
                seen_urls.add(href)
                unique_items.append(item)
                if len(unique_items) >= 10:
                    break
        except:
            continue
    
    # If we don't have 10, scroll a bit more
    if len(unique_items) < 10:
        print(f"Only found {len(unique_items)} businesses, scrolling more...")
        for _ in range(2):
            try:
                results_panel.evaluate("el => el.scrollBy(0, el.scrollHeight)")
                time.sleep(2)
            except:
                break
        
        # Get items again
        all_items = page.locator("a[href*='/place/']").all()
        seen_urls = set()
        unique_items = []
        for item in all_items:
            try:
                href = item.get_attribute('href')
                if href and href not in seen_urls:
                    seen_urls.add(href)
                    unique_items.append(item)
                    if len(unique_items) >= 10:
                        break
            except:
                continue
    
    # Limit to exactly top 10 businesses (first 10 in order)
    business_count = min(10, len(unique_items))
    items = unique_items[:business_count]
    
    print(f"Found {len(unique_items)} unique businesses")
    print(f"Selecting top {business_count} businesses in order\n")

    # Prepare output filename for JSON
    json_filename = f"businesses_data_{search_query.replace(' ', '_')}.json"
    businesses = []
    
    if business_count == 0:
        print("No businesses found!")
    else:
        # Click each business one by one to load full details and extract data
        print("Clicking each business to load full details and extract data...\n")
        for i, item in enumerate(items, 1):
            try:
                print(f"[{i}/{business_count}] Clicking business #{i} (Top {i} result)...")
                
                # Scroll item into view first to ensure it's clickable
                try:
                    item.scroll_into_view_if_needed()
                    time.sleep(0.5)
                except:
                    pass
                
                item.click()
                
                # Wait for business details panel to appear
                time.sleep(2)
                
                # Wait for business details to load - look for common business detail elements
                detail_selectors = [
                    "[data-value='Phone']",
                    "button[data-item-id='phone']",
                    "a[href^='tel:']",
                    "[role='main']",
                    "[data-section-id='phone']"
                ]
                
                detail_loaded = False
                for selector in detail_selectors:
                    try:
                        page.wait_for_selector(selector, timeout=5000)
                        detail_loaded = True
                        break
                    except:
                        pass
                
                if not detail_loaded:
                    print("  Waiting for details panel...")
                    time.sleep(3)
                
                # Wait for network to be idle (all AJAX requests complete)
                try:
                    page.wait_for_load_state("networkidle", timeout=15000)
                except:
                    pass
                
                # Wait for phone number to appear in DOM (check for numeric patterns)
                # Phone numbers in India typically have 10 digits
                max_wait_attempts = 10
                phone_found = False
                for attempt in range(max_wait_attempts):
                    try:
                        # Check if phone number appears in the page content
                        page_text = page.content()
                        # Look for patterns like phone numbers (10 digits, possibly with spaces/dashes)
                        phone_pattern = r'\b\d{2}[\s-]?\d{4}[\s-]?\d{4,5}\b|\b\d{10}\b'
                        if re.search(phone_pattern, page_text):
                            phone_found = True
                            print(f"  Phone number pattern found in DOM (attempt {attempt + 1})")
                            break
                    except:
                        pass
                    time.sleep(1)
                
                # Additional wait for dynamic content like phone numbers to fully render
                time.sleep(4)
                
                # Try to click phone button if it exists to reveal the number
                try:
                    phone_button = page.locator("button[data-item-id='phone'], [data-value='Phone'], button:has-text('phone'):has-text('Copy')").first
                    if phone_button.count() > 0:
                        phone_button.click()
                        time.sleep(2)
                        print("  Clicked phone button to reveal number")
                except:
                    pass
                
                # Try to scroll the details panel to trigger more data loading
                try:
                    details_panel = page.locator("[role='main'], [data-value='Phone']").first
                    if details_panel.count() > 0:
                        details_panel.evaluate("el => el.scrollBy(0, 500)")
                        time.sleep(3)
                except:
                    pass
                
                # Final wait to ensure all content is loaded
                time.sleep(3)
                
                # Extract phone numbers using JavaScript (they might be in data attributes)
                try:
                    phone_data = page.evaluate("""
                        () => {
                            const phoneElements = [];
                            // Look for phone numbers in various ways
                            const selectors = [
                                'a[href^="tel:"]',
                                'button[data-item-id="phone"]',
                                '[data-value="Phone"]',
                                '[aria-label*="phone" i]',
                                'button:has-text("Copy phone")',
                                '[jsaction*="phone"]'
                            ];
                            
                            selectors.forEach(selector => {
                                try {
                                    document.querySelectorAll(selector).forEach(el => {
                                        const text = el.textContent || el.innerText || '';
                                        const href = el.getAttribute('href') || '';
                                        const ariaLabel = el.getAttribute('aria-label') || '';
                                        const dataAttrs = {};
                                        Array.from(el.attributes).forEach(attr => {
                                            if (attr.name.startsWith('data-')) {
                                                dataAttrs[attr.name] = attr.value;
                                            }
                                        });
                                        
                                        if (text || href || ariaLabel || Object.keys(dataAttrs).length > 0) {
                                            phoneElements.push({
                                                selector: selector,
                                                text: text.trim(),
                                                href: href,
                                                ariaLabel: ariaLabel,
                                                dataAttributes: dataAttrs,
                                                outerHTML: el.outerHTML.substring(0, 500)
                                            });
                                        }
                                    });
                                } catch(e) {}
                            });
                            
                            return phoneElements;
                        }
                    """)
                    if phone_data:
                        print(f"  Found {len(phone_data)} phone-related elements")
                except Exception as e:
                    pass
                
                # Get HTML source code after visiting this business
                html = page.content()
                
                # Extract business data from HTML
                print(f"  Extracting data for business #{i}...")
                business_data = extract_business_data_from_html(html)
                business_data["id"] = i
                business_data["rank"] = i
                business_data["search_query"] = search_query
                
                businesses.append(business_data)
                
                print(f"  ✓ Name: {business_data['name']}")
                print(f"  ✓ Phone: {business_data['phone']}")
                print(f"  ✓ Address: {business_data['address'][:80]}..." if len(business_data['address']) > 80 else f"  ✓ Address: {business_data['address']}")
                print(f"  ✓ Website: {business_data['website']}")
                print(f"  ✓ Extracted and saved data for business #{i} (Top {i} result)\n")
            except Exception as e:
                print(f"  ✗ Error clicking business #{i}: {str(e)}\n")
                # Add empty business data for failed extraction
                businesses.append({
                    "id": i,
                    "rank": i,
                    "search_query": search_query,
                    "name": "N/A",
                    "phone": "N/A",
                    "address": "N/A",
                    "website": "N/A",
                    "error": str(e)
                })
                continue

    browser.close()

    # Save all extracted data to JSON file
    if businesses:
        with open(json_filename, 'w', encoding='utf-8') as f:
            json.dump(businesses, f, indent=2, ensure_ascii=False)
        
        print(f"\n✓ Successfully extracted and saved data for {len(businesses)} businesses")
        print(f"✓ Saved to: {json_filename}")
        print(f"  Results are in order: Top 1, Top 2, Top 3, ..., Top {business_count}")
        
        # Send data to webhook
        webhook_url = "https://n8n.vaidrix.com/webhook-test/f1dd5ab6-2a31-4b69-8b87-130fb235438a"
        try:
            print(f"\nSending data to webhook: {webhook_url}")
            resp = requests.post(webhook_url, json=businesses, timeout=20)
            print(f"  Webhook status: {resp.status_code}")
            # Print a short preview of response text for debugging
            preview = resp.text[:200].replace("\n", " ")
            print(f"  Webhook response (first 200 chars): {preview}")
        except Exception as e:
            print(f"  ✗ Failed to send data to webhook: {e}")
        
        # Print summary
        print("\nSummary:")
        print(f"  Total businesses: {len(businesses)}")
        print(f"  With names: {sum(1 for b in businesses if b.get('name') != 'N/A')}")
        print(f"  With phones: {sum(1 for b in businesses if b.get('phone') != 'N/A')}")
        print(f"  With addresses: {sum(1 for b in businesses if b.get('address') != 'N/A')}")
        print(f"  With websites: {sum(1 for b in businesses if b.get('website') != 'N/A')}")
    else:
        print("\n✗ No business data extracted!")

