import requests
from bs4 import BeautifulSoup
import re
from urllib.parse import urljoin, urlparse

def find_emails_debug(start_url):
    # 1. Add Headers (So we look like a real browser, not a bot)
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
    }
    
    # Ensure URL has schema
    if not start_url.startswith('http'):
        start_url = 'https://' + start_url
        
    print(f"🚀 Connecting to {start_url}...")
    
    try:
        response = requests.get(start_url, headers=headers, timeout=10)
        print(f"✅ Connection Success! Status Code: {response.status_code}")
    except Exception as e:
        print(f"❌ Connection Failed: {e}")
        return

    soup = BeautifulSoup(response.text, 'html.parser')
    
    # 2. Get clean domain for regex (e.g. byggbolaget.se)
    domain = urlparse(start_url).netloc.replace('www.', '')
    print(f"🎯 Hunting for emails ending in: @{domain}")

    # 3. Find 'Contact' and 'About' Pages
    links = soup.find_all('a', href=True)
    pages_to_check = [start_url]
    
    for link in links:
        href = link['href']
        text = link.text.lower()
        # Look for typical Swedish contact page keywords
        if any(x in href.lower() or x in text for x in ['kontakt', 'om-oss', 'medarbetare', 'personal', 'contact']):
            full_url = urljoin(start_url, href)
            # Only add if it's the same domain and not already added
            if full_url not in pages_to_check and domain in full_url:
                pages_to_check.append(full_url)

    # Remove duplicates
    pages_to_check = list(set(pages_to_check))
    print(f"🔎 Scanning {len(pages_to_check)} pages: {pages_to_check}")

    # 4. Regex that catches ANY email at this domain (We can filter later)
    # This finds 'vilmer@' AND 'vilmer.frost@'
    email_pattern = re.compile(r'[a-zA-Z0-9._%+-]+@' + re.escape(domain), re.IGNORECASE)
    
    found_emails = set()

    for page in pages_to_check:
        try:
            print(f"   Reading {page}...")
            r = requests.get(page, headers=headers, timeout=5)
            
            # Method A: Search in visible text
            emails = email_pattern.findall(r.text)
            
            # Method B: Search specifically in 'mailto:' links (Stronger)
            soup_page = BeautifulSoup(r.text, 'html.parser')
            mailtos = soup_page.select('a[href^=mailto]')
            for m in mailtos:
                address = m['href'].replace('mailto:', '').split('?')[0]
                if domain in address:
                    emails.append(address)

            for email in emails:
                # Filter out garbage like 'info@' if you only want people
                found_emails.add(email.lower())
                
        except Exception as e:
            print(f"   Error reading {page}: {e}")

    print("\n---------- RESULTS ----------")
    if found_emails:
        for email in found_emails:
            print(f"📧 Found: {email}")
    else:
        print("⚠️ No emails found. Possible reasons:")
        print("1. Emails are hidden behind JavaScript (need Selenium).")
        print("2. They use a generic Gmail/Hotmail address.")
        print("3. They only have a contact form.")

# Run it on your target
# You can change this to any company URL you want to test
find_emails_debug("byggbolaget.se")