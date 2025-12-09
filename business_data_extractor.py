"""
Business Data Extractor Module
Extracts name, phone, address, and website from Google Maps HTML content
"""

import re
import urllib.parse
from bs4 import BeautifulSoup


def extract_phone_from_rogA2c(html_content):
    """Extract phone number from rogA2c class div and its children"""
    phone = "N/A"
    
    try:
        soup = BeautifulSoup(html_content, 'html.parser')
        
        # Find div with class rogA2c
        rog_divs = soup.find_all('div', class_=re.compile(r'rogA2c', re.I))
        
        for rog_div in rog_divs:
            # Look for phone in child divs
            child_divs = rog_div.find_all('div', recursive=True)
            
            for child in child_divs:
                text = child.get_text(strip=True)
                # Check if it contains phone number pattern
                phone_match = re.search(r'(\d{10})', text)
                if phone_match:
                    phone = phone_match.group(1)
                    return phone
                
                # Also check data-item-id="phone"
                if child.get('data-item-id') == 'phone':
                    phone_text = child.get_text(strip=True)
                    phone_match = re.search(r'(\d{10})', phone_text)
                    if phone_match:
                        phone = phone_match.group(1)
                        return phone
        
        # Fallback: search for data-item-id="phone" anywhere
        phone_elements = soup.find_all(attrs={"data-item-id": "phone"})
        for elem in phone_elements:
            text = elem.get_text(strip=True)
            phone_match = re.search(r'(\d{10})', text)
            if phone_match:
                phone = phone_match.group(1)
                return phone
        
        # Fallback: search for tel: links
        tel_links = soup.find_all('a', href=re.compile(r'tel:'))
        for link in tel_links:
            href = link.get('href', '')
            phone_match = re.search(r'tel:([+\d\s\-\(\)]+)', href)
            if phone_match:
                phone = re.sub(r'[^\d+]', '', phone_match.group(1))
                if len(phone) >= 10:
                    return phone
        
    except Exception as e:
        print(f"Error extracting phone: {e}")
    
    # Final fallback: regex search in entire HTML
    phone_patterns = [
        r'\b(\d{10})\b',
        r'\b(\d{2}[\s\-]?\d{4}[\s\-]?\d{4,5})\b'
    ]
    for pattern in phone_patterns:
        matches = re.findall(pattern, html_content)
        if matches:
            phone = max(matches, key=len)
            phone = re.sub(r'[\s\-]', '', phone)
            if len(phone) >= 10:
                return phone
    
    return phone


def extract_address_from_rogA2c(html_content):
    """Extract address from rogA2c class div and its children"""
    address = "N/A"
    
    try:
        soup = BeautifulSoup(html_content, 'html.parser')
        
        # Find div with class rogA2c
        rog_divs = soup.find_all('div', class_=re.compile(r'rogA2c', re.I))
        
        for rog_div in rog_divs:
            # Look for address in child divs
            child_divs = rog_div.find_all('div', recursive=True)
            
            for child in child_divs:
                # Check data-item-id="address"
                if child.get('data-item-id') == 'address':
                    address_text = child.get_text(strip=True)
                    # Clean up
                    address_text = re.sub(r'\s+" data-item-id.*$', '', address_text)
                    if len(address_text) > 15:
                        address = address_text
                        return address
                
                # Check if text looks like an address (contains Ahmedabad/Gujarat)
                text = child.get_text(strip=True)
                if any(word in text for word in ['Ahmedabad', 'Gujarat', 'Street', 'Road', 'Marg']):
                    if len(text) > 20 and len(text) < 300:
                        address = text
                        return address
        
        # Fallback: search for data-item-id="address" anywhere
        address_elements = soup.find_all(attrs={"data-item-id": "address"})
        for elem in address_elements:
            address_text = elem.get_text(strip=True)
            # Clean up HTML artifacts
            address_text = re.sub(r'\s+" data-item-id.*$', '', address_text)
            address_text = re.sub(r'<[^>]+>', '', address_text)
            if len(address_text) > 15:
                address = address_text.strip()
                return address
        
    except Exception as e:
        print(f"Error extracting address: {e}")
    
    # Final fallback: regex search for address patterns
    address_patterns = [
        r'([A-Za-z0-9\s,]+(?:Ground Floor|First Floor|Second Floor)[^<]{10,100}(?:Ahmedabad|Gujarat)[^<]*)',
        r'([A-Za-z0-9\s,]+(?:Street|St|Avenue|Ave|Road|Rd|Lane|Ln|Drive|Dr|Boulevard|Blvd|Highway|Hwy|Marg)[^<]{10,150}(?:Ahmedabad|Gujarat|India)[^<]*)',
        r'([A-Za-z0-9\s,]+,\s*Ahmedabad[^<]{0,50})',
        r'([A-Za-z0-9\s,]+,\s*Gujarat[^<]{0,50})'
    ]
    
    for pattern in address_patterns:
        matches = re.findall(pattern, html_content, re.IGNORECASE)
        if matches:
            potential_addr = max(matches, key=len).strip()
            potential_addr = re.sub(r'\s+', ' ', potential_addr)
            potential_addr = re.sub(r'<[^>]+>', '', potential_addr)
            potential_addr = re.sub(r'\s*" data-item-id.*$', '', potential_addr)
            if len(potential_addr) > 15 and len(potential_addr) < 300:
                address = potential_addr
                break
    
    return address if address != "N/A" and len(address) > 10 else "N/A"


def extract_name_from_html(html_content):
    """Extract business name from HTML"""
    name = "N/A"
    
    try:
        soup = BeautifulSoup(html_content, 'html.parser')
        
        # Method 1: Extract from title tag (most reliable for individual business pages)
        title_tag = soup.find('title')
        if title_tag:
            title_text = title_tag.get_text(strip=True)
            if ' - ' in title_text:
                name = title_text.split(' - ')[0].strip()
            elif ' | ' in title_text:
                name = title_text.split(' | ')[0].strip()
            # Remove Google Maps suffix
            if 'Google Maps' in name:
                name = name.replace('Google Maps', '').strip(' -|')
            if name and len(name) > 3:
                return name
        
        # Method 2: Extract from /place/ URLs (very reliable)
        place_url_pattern = r'/place/([^/?&]+)'
        matches = re.findall(place_url_pattern, html_content)
        if matches:
            potential_name = matches[0].replace('+', ' ').replace('%20', ' ').replace('-', ' ')
            # URL decode common patterns
            potential_name = potential_name.replace('%2B', '+').replace('%2F', '/')
            if len(potential_name) > 3 and len(potential_name) < 100:
                name = potential_name.strip()
                if name:
                    return name
        
        # Method 3: Look for fontHeadlineSmall class (but prioritize first meaningful one)
        headline_elements = soup.find_all(class_=re.compile(r'fontHeadlineSmall', re.I))
        for elem in headline_elements:
            text = elem.get_text(strip=True)
            # Skip common non-business names
            if text and len(text) > 3 and len(text) < 100:
                if text.lower() not in ['results', 'results for', 'directions', 'save', 'share', 'photos', 'reviews', 'overview']:
                    # Check if it's likely a business name
                    if any(word in text.lower() for word in ['coffee', 'cafe', 'shop', 'restaurant', 'bar', 'hotel', 'tea', 'post']):
                        name = text
                        break
                    # If it doesn't contain common UI words, it might be a name
                    elif not any(word in text.lower() for word in ['google', 'maps', 'search', 'view', 'show', 'click', 'button']):
                        name = text
                        break
        
        # Method 4: Look for h1 tags
        if name == "N/A" or name == "Results" or len(name) < 3:
            h1_tags = soup.find_all('h1')
            for h1 in h1_tags:
                text = h1.get_text(strip=True)
                if text and len(text) > 3 and len(text) < 100:
                    if text.lower() not in ['results', 'results for', 'google maps']:
                        name = text
                        break
        
        # Method 5: Look for data attributes with name
        if name == "N/A" or name == "Results" or len(name) < 3:
            name_elements = soup.find_all(attrs={"data-value": "Name"})
            if name_elements:
                name = name_elements[0].get_text(strip=True)
        
    except Exception as e:
        print(f"Error extracting name: {e}")
    
    # Filter out common non-business names
    if name and name.lower() in ['results', 'results for', 'directions', 'save', 'share', 'google maps', 'maps']:
        name = "N/A"
    
    return name if name != "N/A" and name and len(name) > 2 else "N/A"


def extract_website_from_html(html_content):
    """Extract website URL from HTML - focuses on rogA2c div (business details section)"""
    website = "N/A"
    
    try:
        soup = BeautifulSoup(html_content, 'html.parser')
        
        # CRITICAL: Focus ONLY on business details section (rogA2c div) to avoid shared/navigation links
        # This is the same container used for phone and address extraction
        rog_divs = soup.find_all('div', class_=re.compile(r'rogA2c', re.I))
        
        # Method 1: Look for website as PLAIN TEXT within rogA2c div (most common case)
        # Website appears as text in divs with classes like "Io6YTe fontBodyMedium" or similar
        for rog_div in rog_divs:
            # Look for divs with fontBodyMedium class (common for website text)
            text_divs = rog_div.find_all('div', class_=re.compile(r'fontBodyMedium|Io6YTe', re.I))
            for text_div in text_divs:
                text = text_div.get_text(strip=True)
                if text:
                    # Check if text looks like a website URL (domain.com, www.domain.com, etc.)
                    # Pattern: domain with TLD (e.g., example.com, www.example.com, subdomain.example.com)
                    website_pattern = r'(?:https?://)?(?:www\.)?([a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?(?:\.[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?)*\.[a-zA-Z]{2,})'
                    match = re.search(website_pattern, text)
                    if match:
                        potential_website = match.group(0)
                        # Skip Google Maps domains
                        if 'google.com' not in potential_website.lower() and 'maps.google' not in potential_website.lower():
                            # Add http:// if not present
                            if not potential_website.startswith('http'):
                                potential_website = 'http://' + potential_website
                            return potential_website
            
            # Also check all child divs for website-like text
            all_divs = rog_div.find_all('div', recursive=True)
            for div in all_divs:
                text = div.get_text(strip=True)
                if text and len(text) > 5 and len(text) < 100:
                    # Check if it's a valid domain pattern
                    if re.match(r'^(?:https?://)?(?:www\.)?[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?(?:\.[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?)*\.[a-zA-Z]{2,}$', text):
                        if 'google.com' not in text.lower() and 'maps.google' not in text.lower():
                            if not text.startswith('http'):
                                text = 'http://' + text
                            return text
        
        # Method 2: Look for data-item-id="website" WITHIN business details section
        for rog_div in rog_divs:
            website_elements = rog_div.find_all(attrs={"data-item-id": "website"})
            if not website_elements:
                website_elements = rog_div.find_all(attrs={"data-item-id": re.compile(r'website', re.I)})
            
            for elem in website_elements:
                # Check if element itself is a link
                href = elem.get('href', '')
                if not href:
                    # Look for link inside the element
                    link = elem.find('a', href=True)
                    if link:
                        href = link.get('href', '')
                    # Also check text content if no link
                    else:
                        text = elem.get_text(strip=True)
                        if text:
                            website_pattern = r'(?:https?://)?(?:www\.)?([a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?(?:\.[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?)*\.[a-zA-Z]{2,})'
                            match = re.search(website_pattern, text)
                            if match:
                                potential_website = match.group(0)
                                if 'google.com' not in potential_website.lower():
                                    if not potential_website.startswith('http'):
                                        potential_website = 'http://' + potential_website
                                    return potential_website
                
                if href:
                    # Handle Google redirect URLs (url?q=...)
                    if 'url?q=' in href:
                        parsed = urllib.parse.urlparse(href)
                        query_params = urllib.parse.parse_qs(parsed.query)
                        if 'q' in query_params:
                            website = urllib.parse.unquote(query_params['q'][0])
                            if website.startswith('http'):
                                if 'google.com' not in website.lower():
                                    return website
                    # Direct website links
                    elif href.startswith('http://') or href.startswith('https://'):
                        if 'google.com' not in href.lower() and 'maps.google' not in href.lower():
                            return href
        
        # Method 3: Look for website links WITHIN business details section only
        for rog_div in rog_divs:
            links = rog_div.find_all('a', href=True)
            for link in links:
                href = link.get('href', '')
                text = link.get_text(strip=True).lower()
                aria_label = link.get('aria-label', '').lower()
                
                if href and ('http://' in href or 'https://' in href or 'url?q=' in href):
                    if 'google.com' in href.lower() or 'maps.google' in href.lower():
                        continue
                    
                    # Check if link text or aria-label suggests it's a website
                    if any(word in text for word in ['website', 'site', 'web', 'visit', 'www']) or \
                       any(word in aria_label for word in ['website', 'site', 'web', 'visit']):
                        if 'url?q=' in href:
                            parsed = urllib.parse.urlparse(href)
                            query_params = urllib.parse.parse_qs(parsed.query)
                            if 'q' in query_params:
                                website = urllib.parse.unquote(query_params['q'][0])
                                if website.startswith('http') and 'google.com' not in website.lower():
                                    return website
                        elif href.startswith('http'):
                            return href
        
        # Method 4: Look for buttons with website data WITHIN business details section
        for rog_div in rog_divs:
            website_buttons = rog_div.find_all(['button', 'div'], attrs={"data-value": re.compile(r'website|site', re.I)})
            for button in website_buttons:
                link = button.find('a', href=True)
                if link:
                    href = link.get('href', '')
                    if href and ('http://' in href or 'https://' in href or 'url?q=' in href):
                        if 'google.com' not in href.lower():
                            if 'url?q=' in href:
                                parsed = urllib.parse.urlparse(href)
                                query_params = urllib.parse.parse_qs(parsed.query)
                                if 'q' in query_params:
                                    website = urllib.parse.unquote(query_params['q'][0])
                                    if website.startswith('http'):
                                        return website
                            elif href.startswith('http'):
                                return href
        
    except Exception as e:
        print(f"Error extracting website: {e}")
    
    return website if website != "N/A" and len(website) > 10 else "N/A"


def extract_business_data_from_html(html_content):
    """Extract all business data from HTML content"""
    business_data = {
        "name": extract_name_from_html(html_content),
        "phone": extract_phone_from_rogA2c(html_content),
        "address": extract_address_from_rogA2c(html_content),
        "website": extract_website_from_html(html_content)
    }
    return business_data

