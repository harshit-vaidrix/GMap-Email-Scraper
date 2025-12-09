# # from playwright.sync_api import sync_playwright

# # url = "https://www.google.com/maps/search/coffee+shop/@23.0392571,72.4860928,14z"

# # with sync_playwright() as p:
# #     browser = p.chromium.launch(headless=True)
# #     page = browser.new_page()
# #     page.goto(url)

# #     # wait for JS to fully load the internal script nonce
# #     page.wait_for_timeout(8000)

# #     html = page.content()

# #     with open("maps_rendered.html", "w", encoding="utf-8") as f:
# #         f.write(html)

# #     browser.close()

# # print("Saved fully rendered HTML with script nonce!")   


# from playwright.sync_api import sync_playwright
# import time

# url = "https://www.google.com/maps/search/coffee+shop/@23.0392571,72.4860928,14z"

# with sync_playwright() as p:
#     browser = p.chromium.launch(headless=True)
#     page = browser.new_page()
#     page.goto(url)

#     # Wait for side panel
#     page.wait_for_selector("div[aria-label^='Results for']", timeout=20000)

#     # SCROLL to load ALL businesses
#     for _ in range(20):
#         page.locator("div[aria-label^='Results for']").evaluate(
#             "el => el.scrollBy(0, el.scrollHeight)"
#         )
#         time.sleep(1.5)

#     # CLICK each business to load FULL details
#     items = page.locator("a[href*='/place/']").all()

#     for i, item in enumerate(items):
#         try:
#             item.click()
#             time.sleep(2.5)  # wait for place page data to load
#         except:
#             pass

#     # After loading everything, extract full rendered HTML
#     html = page.content()

#     with open("maps_full_render.html", "w", encoding="utf-8") as f:
#         f.write(html)

#     browser.close()

# print("Saved FULL Google Maps HTML including address, phone, business details!")



# from playwright.sync_api import sync_playwright
# import time

# # url = "https://www.google.com/maps/search/coffee+shop/@23.0392571,72.4860928,14z"
# url = "https://www.google.com/maps/place/Theka+Coffee/@23.0435253,72.448682,14z/data=!4m11!1m3!2m2!1scoffee+shop!6e5!3m6!1s0x395e9b7afbe865bd:0x1c88e84b7710c41c!8m2!3d23.0431814!4d72.4833442!15sCgtjb2ZmZWUgc2hvcFoNIgtjb2ZmZWUgc2hvcJIBBGNhZmXgAQA!16s%2Fg%2F11hdvlv8tn?entry=ttu&g_ep=EgoyMDI1MTIwMS4wIKXMDSoASAFQAw%3D%3D"

# with sync_playwright() as p:
#     browser = p.chromium.launch(headless=True)
#     page = browser.new_page()
#     page.goto(url)

#     # Wait for left results panel
#     page.wait_for_selector("div[aria-label^='Results for']", timeout=20000)

#     # -------- LIMITED SCROLL (ONLY 3 TIMES) --------
#     results_panel = page.locator("div[aria-label^='Results for']")
#     for _ in range(3):
#         results_panel.evaluate("el => el.scrollBy(0, el.scrollHeight)")
#         time.sleep(1.5)

#     # -------- GET BUSINESS ITEMS --------
#     items = page.locator("a[href*='/place/']").all()

#     print(f"Found {len(items)} businesses after limited scroll")

#     # -------- CLICK EACH BUSINESS (LOAD DETAILS) --------
#     for i, item in enumerate(items):
#         try:
#             item.click()
#             time.sleep(2.5)  # Allow details to load
#             print(f"Loaded details for business #{i+1}")
#         except:
#             print(f"Skipping business #{i+1}")
#             continue

#     # -------- SAVE FULL HTML --------
#     html = page.content()
#     with open("maps_full_limited.html", "w", encoding="utf-8") as f:
#         f.write(html)

#     browser.close()

# print("Saved HTML with limited scroll and loaded business details!")


# ============================================================================
# NEW CODE: Search Google Maps with query and load 10 businesses
# ============================================================================

from playwright.sync_api import sync_playwright
import time
import re
from urllib.parse import quote_plus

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
    
    # Small scroll to trigger loading
    for _ in range(2):
        try:
            results_panel.evaluate("el => el.scrollBy(0, el.scrollHeight)")
            time.sleep(1.5)
        except:
            break

    # Wait a bit more for businesses to appear
    time.sleep(2)

    # Get business items (links to places)
    print("Collecting business items...")
    items = page.locator("a[href*='/place/']").all()
    
    # Limit to exactly 10 businesses
    business_count = min(10, len(items))
    items = items[:business_count]
    
    print(f"Found {len(items)} businesses (limiting to {business_count})\n")

    # Prepare output filename
    filename = f"maps_10_businesses_{search_query.replace(' ', '_')}.txt"
    
    if business_count == 0:
        print("No businesses found! Saving current HTML anyway...")
        html = page.content()
        with open(filename, "w", encoding="utf-8") as f:
            f.write(html)
    else:
        # Click each business one by one to load full details and save source code
        print("Clicking each business to load full details...\n")
        for i, item in enumerate(items, 1):
            try:
                print(f"[{i}/{business_count}] Clicking business #{i}...")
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
                
                # Append to text file
                with open(filename, "a", encoding="utf-8") as f:
                    f.write(f"\n{'='*80}\n")
                    f.write(f"BUSINESS #{i} - SOURCE CODE\n")
                    f.write(f"{'='*80}\n\n")
                    f.write(html)
                    f.write(f"\n\n{'='*80}\n")
                    f.write(f"END OF BUSINESS #{i}\n")
                    f.write(f"{'='*80}\n\n\n")
                
                print(f"  ✓ Loaded and saved source code for business #{i}\n")
            except Exception as e:
                print(f"  ✗ Error clicking business #{i}: {str(e)}\n")
                continue

    browser.close()

print(f"\n✓ Successfully saved HTML source code to: {filename}")
print(f"  Contains details for {business_count} businesses from search: '{search_query}'")
