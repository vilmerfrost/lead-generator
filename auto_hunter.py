import time
import csv
import re
import random
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
from googlesearch import search

# --- CONFIGURATION ---
# We add "-site:..." to tell Google to IGNORE directory sites
SEARCH_QUERY = "Byggföretag Stockholm kontakt -site:hitta.se -site:eniro.se -site:allabolag.se -site:facebook.com -site:yelp.se"
GOAL_EMAILS = 10
OUTPUT_FILE = "leads.csv"

HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
}

def get_emails_from_url(url):
    try:
        # 1. Clean domain for Regex
        domain = urlparse(url).netloc.replace('www.', '')
        
        # Skip if we accidentally clicked a big tech link (Safety net)
        if any(x in domain for x in ['google', 'microsoft', 'chegg', 'wikipedia']):
            return []

        print(f"   --> Visiting {url}...")
        response = requests.get(url, headers=HEADERS, timeout=8)
        soup = BeautifulSoup(response.text, 'html.parser')
        
        # 2. Strict Regex: Only find emails @that_domain
        email_pattern = re.compile(r'[a-zA-Z0-9._%+-]+@' + re.escape(domain), re.IGNORECASE)
        
        found = set()
        
        # Search visible text
        for email in email_pattern.findall(soup.get_text()):
            found.add(email.lower())
            
        # Search mailto links
        for link in soup.select('a[href^=mailto]'):
            if link.has_attr('href'):
                addr = link['href'].replace('mailto:', '').split('?')[0]
                if domain in addr:
                    found.add(addr.lower())

        # Filter out generic info@ emails if you want only specific people
        # found = {e for e in found if not e.startswith(('info', 'kontakt', 'support', 'hello', 'admin'))}

        return list(found)

    except Exception as e:
        # Keep errors quiet so we don't clutter the screen
        return []

def main():
    print(f"🦅 Google Sniper activated. Target: {GOAL_EMAILS} emails.")
    print(f"🔎 Query: '{SEARCH_QUERY}'")
    print("------------------------------------------------")

    collected_emails = set()
    
    # Open CSV file to save results immediately
    with open(OUTPUT_FILE, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(["Website", "Email"]) # Header

        # Google Search Loop
        # advanced=True gets us the Title and URL
        try:
            results = search(SEARCH_QUERY, num_results=30, advanced=True)
            
            for result in results:
                if len(collected_emails) >= GOAL_EMAILS:
                    break
                    
                url = result.url
                title = result.title
                
                print(f"\n🏢 Checking: {title}")
                
                # HUNT!
                emails = get_emails_from_url(url)
                
                if emails:
                    print(f"   ✅ GOT 'EM: {emails}")
                    for email in emails:
                        if email not in collected_emails:
                            collected_emails.add(email)
                            writer.writerow([url, email])
                            print(f"   💾 Saved {email}")
                else:
                    print("   ⚠️ No specific emails found on page.")
                
                # Random sleep to look human (1 to 3 seconds)
                time.sleep(random.uniform(1, 3))
                
        except Exception as e:
            print(f"Google Search Error: {e}")
            print("Try waiting a few minutes if you hit a rate limit.")

    print(f"\n🎉 Mission Complete! Collected {len(collected_emails)} emails.")
    print(f"📂 Check '{OUTPUT_FILE}'")

if __name__ == "__main__":
    main()