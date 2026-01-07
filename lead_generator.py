import requests
from bs4 import BeautifulSoup
import re
from urllib.parse import urljoin, urlparse
import time
import csv

# --- 🎯 YOUR TARGET LIST ---
# Keep adding promising URLs here
TARGET_URLS = [
    "http://www.byggfirmorna.se",
    "https://sentreprenadbygg.se",
    "https://www.boag.se",
    "https://hb-bygg.se",
    "https://www.nbibygg.se",
    "https://www.teamkjellstrom.com",
    "https://www.jkbygg.se/edsbyn"
]

OUTPUT_FILE = "frost_leads.csv"

HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
}

def guess_name_from_email(email):
    """
    Tries to extract a name from email.
    jonas@hb-bygg.se -> Jonas
    per.andersson@company.se -> Per
    info@company.se -> (Empty)
    """
    prefix = email.split('@')[0]
    
    # Filter out generic roles
    if prefix.lower() in ['info', 'kontakt', 'admin', 'support', 'faktura', 'jobb', 'offert']:
        return ""
    
    # Handle firstname.lastname
    if '.' in prefix:
        name = prefix.split('.')[0]
    else:
        name = prefix
        
    return name.capitalize()

def hunt_emails(start_url, csv_writer):
    print(f"\n🏢 Infiltrating: {start_url}")
    
    if not start_url.startswith('http'):
        start_url = 'https://' + start_url
    
    try:
        domain = urlparse(start_url).netloc.replace('www.', '')
    except:
        return

    try:
        response = requests.get(start_url, headers=HEADERS, timeout=10)
        soup = BeautifulSoup(response.text, 'html.parser')
        
        # Find internal links
        links = soup.find_all('a', href=True)
        pages_to_scan = {start_url}
        
        for link in links:
            href = link['href']
            keywords = ['kontakt', 'contact', 'om-oss', 'about', 'medarbetare', 'personal', 'team', 'ledning']
            if any(k in href.lower() or k in link.text.lower() for k in keywords):
                full_url = urljoin(start_url, href)
                if domain in full_url:
                    pages_to_scan.add(full_url)
        
        print(f"   🔎 Found {len(pages_to_scan)} interesting pages...")

        found_emails = set()
        email_pattern = re.compile(r'[a-zA-Z0-9._%+-]+@' + re.escape(domain), re.IGNORECASE)

        # Scan pages
        for page in list(pages_to_scan)[:5]:
            try:
                r = requests.get(page, headers=HEADERS, timeout=5)
                
                # Text search
                for e in email_pattern.findall(r.text): 
                    found_emails.add(e.lower())
                
                # Mailto search
                soup_page = BeautifulSoup(r.text, 'html.parser')
                for a in soup_page.select('a[href^=mailto]'):
                    if a.has_attr('href'):
                        email = a['href'].replace('mailto:', '').split('?')[0]
                        if domain in email:
                            found_emails.add(email.lower())
            except:
                pass

        # Write to CSV
        if found_emails:
            count = 0
            for email in found_emails:
                # Filter strict junk
                if 'noreply' in email or 'bokning' in email:
                    continue
                    
                name = guess_name_from_email(email)
                
                # Write row: [Company Domain, Website, Name, Email]
                csv_writer.writerow([domain, start_url, name, email])
                print(f"   ✅ SAVED: {email} ({name if name else 'No Name'})")
                count += 1
        else:
            print(f"   ⚠️ No emails found.")

    except Exception as e:
        print(f"   ❌ Error: {e}")

def main():
    print(f"🚀 Lead Generator Started. Saving to {OUTPUT_FILE}...")
    
    # Open CSV file once
    with open(OUTPUT_FILE, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        # Write Header
        writer.writerow(["Company", "Website", "Contact Name", "Email"])
        
        for url in TARGET_URLS:
            hunt_emails(url, writer)
            time.sleep(1)

    print(f"\n🎉 Done! Open '{OUTPUT_FILE}' in Excel/Numbers to see your leads.")

if __name__ == "__main__":
    main()