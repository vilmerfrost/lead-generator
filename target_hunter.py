import requests
from bs4 import BeautifulSoup
import re
from urllib.parse import urljoin, urlparse
import time

# --- 🎯 YOUR TARGET LIST ---
TARGET_URLS = [
    "http://www.byggfirmorna.se",
    "https://sentreprenadbygg.se",
    "https://www.boag.se",
    "https://hb-bygg.se",
    "https://www.nbibygg.se",
    "https://www.teamkjellstrom.com",
    "https://www.jkbygg.se/edsbyn"
]

HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
}

def hunt_emails(start_url):
    print(f"\n🏢 Infiltrating: {start_url}")
    
    # 1. Clean URL
    if not start_url.startswith('http'):
        start_url = 'https://' + start_url
    
    try:
        domain = urlparse(start_url).netloc.replace('www.', '')
    except:
        print("   ❌ Invalid URL format")
        return
    
    try:
        # 2. Get the Homepage
        response = requests.get(start_url, headers=HEADERS, timeout=10)
        soup = BeautifulSoup(response.text, 'html.parser')
        
        # 3. Find Internal Links (Contact, About, Team)
        links = soup.find_all('a', href=True)
        pages_to_scan = {start_url} # Use a set to avoid duplicates
        
        for link in links:
            href = link['href']
            # We only care about pages that might have emails
            keywords = ['kontakt', 'contact', 'om-oss', 'about', 'medarbetare', 'personal', 'team', 'ledning']
            
            if any(k in href.lower() or k in link.text.lower() for k in keywords):
                full_url = urljoin(start_url, href)
                # Ensure we stay on the same website
                if domain in full_url:
                    pages_to_scan.add(full_url)
        
        print(f"   🔎 Found {len(pages_to_scan)} interesting pages to scan...")

        # 4. The Extraction Loop
        found_emails = set()
        
        # Regex: Finds anything@domain.com
        email_pattern = re.compile(r'[a-zA-Z0-9._%+-]+@' + re.escape(domain), re.IGNORECASE)

        for page in list(pages_to_scan)[:5]: # Limit to top 5 pages per site to be fast
            try:
                r = requests.get(page, headers=HEADERS, timeout=5)
                
                # Search Text
                text_emails = email_pattern.findall(r.text)
                for e in text_emails: found_emails.add(e.lower())
                
                # Search Mailto Links (Very effective)
                soup_page = BeautifulSoup(r.text, 'html.parser')
                for a in soup_page.select('a[href^=mailto]'):
                    if a.has_attr('href'):
                        email = a['href'].replace('mailto:', '').split('?')[0]
                        if domain in email:
                            found_emails.add(email.lower())
                        
            except:
                pass # Skip page if it fails

        # 5. Filter Junk
        junk_words = ['support', 'noreply', 'bokning']
        # We keep 'info' for now because small firms often use it, 
        # but prioritize names if you see them.
        
        if found_emails:
            for email in found_emails:
                if not any(j in email for j in junk_words):
                    print(f"   ✅ FOUND: {email}")
        else:
            print(f"   ⚠️ No emails found on site.")

    except Exception as e:
        print(f"   ❌ Site Error: {e}")

def main():
    print(f"🚀 Sniper Script Started. Targets: {len(TARGET_URLS)}")
    
    for url in TARGET_URLS:
        hunt_emails(url)
        time.sleep(1) # Polite pause

if __name__ == "__main__":
    main()