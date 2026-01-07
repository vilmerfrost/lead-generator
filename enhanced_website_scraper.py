import requests
from bs4 import BeautifulSoup
import re
from urllib.parse import urljoin, urlparse
import time
from config_loader import get_config

class EnhancedWebsiteScraper:
    """
    Enhanced website scraper with better contact page detection,
    email extraction, and phone number finding.
    """
    
    def __init__(self):
        self.config = get_config()
        self.headers = {
            'User-Agent': self.config.get('scraping', 'user_agent'),
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'sv-SE,sv;q=0.9,en;q=0.8',
        }
        self.timeout = self.config.get('scraping', 'request_timeout', 10)
        self.delay = self.config.get('scraping', 'delay_between_requests', 2)
    
    def normalize_url(self, url):
        """Ensure URL has proper format."""
        if not url.startswith(('http://', 'https://')):
            url = 'https://' + url
        return url
    
    def get_domain(self, url):
        """Extract domain from URL."""
        try:
            return urlparse(url).netloc.replace('www.', '')
        except:
            return None
    
    def find_contact_pages(self, start_url):
        """
        Find all contact-related pages on a website.
        Returns list of URLs to scan for contacts.
        """
        start_url = self.normalize_url(start_url)
        domain = self.get_domain(start_url)
        
        if not domain:
            return [start_url]
        
        try:
            response = requests.get(start_url, headers=self.headers, timeout=self.timeout)
            soup = BeautifulSoup(response.text, 'html.parser')
            
            contact_pages = {start_url}  # Always include homepage
            
            # Keywords to identify contact pages (Swedish and English)
            contact_keywords = [
                'kontakt', 'contact', 'om-oss', 'om_oss', 'about',
                'medarbetare', 'personal', 'team', 'ledning',
                'hitta', 'find-us', 'besok', 'visit',
                'organisation', 'vem-ar-vi', 'who-we-are'
            ]
            
            # Find all links
            for link in soup.find_all('a', href=True):
                href = link.get('href', '').lower()
                link_text = link.get_text().lower()
                
                # Check if link or text contains contact keywords
                if any(keyword in href or keyword in link_text for keyword in contact_keywords):
                    full_url = urljoin(start_url, link['href'])
                    
                    # Only add if same domain
                    if domain in full_url:
                        contact_pages.add(full_url)
            
            # Also check footer and header sections specifically
            for section in soup.find_all(['footer', 'header', 'nav']):
                for link in section.find_all('a', href=True):
                    href = link.get('href', '')
                    if any(keyword in href.lower() for keyword in ['kontakt', 'contact', 'om-oss', 'about']):
                        full_url = urljoin(start_url, href)
                        if domain in full_url:
                            contact_pages.add(full_url)
            
            print(f"   🔎 Found {len(contact_pages)} contact pages to scan")
            return list(contact_pages)
        
        except Exception as e:
            print(f"   ⚠️ Error finding contact pages: {e}")
            return [start_url]
    
    def extract_emails(self, text, domain):
        """
        Extract emails from text, filtered by domain.
        Returns set of email addresses.
        """
        # Pattern for email addresses
        email_pattern = re.compile(r'\b[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}\b', re.IGNORECASE)
        
        found_emails = set()
        
        for email in email_pattern.findall(text):
            email = email.lower().strip()
            
            # Filter by domain if specified
            if domain and domain not in email:
                continue
            
            # Skip obvious junk
            junk_keywords = ['noreply', 'no-reply', 'donotreply', 'bokning', 'booking', 
                           'spam', 'abuse', 'postmaster', 'webmaster', 'mailer']
            if any(junk in email for junk in junk_keywords):
                continue
            
            found_emails.add(email)
        
        return found_emails
    
    def extract_phones(self, text):
        """
        Extract Swedish phone numbers from text.
        Returns set of phone numbers.
        """
        phone_patterns = [
            r'\+46[\s-]?\d{1,3}[\s-]?\d{3}[\s-]?\d{2}[\s-]?\d{2}',  # +46 format
            r'0\d{1,3}[\s-]?\d{3}[\s-]?\d{2}[\s-]?\d{2}',  # Swedish local format
            r'\d{2,4}[\s-]\d{5,8}',  # Generic format
        ]
        
        found_phones = set()
        
        for pattern in phone_patterns:
            for match in re.finditer(pattern, text):
                phone = match.group(0).strip()
                # Clean up formatting
                phone = re.sub(r'[\s-]+', ' ', phone)
                found_phones.add(phone)
        
        return found_phones
    
    def guess_name_from_email(self, email):
        """
        Extract potential name from email address.
        jonas@company.se -> Jonas
        per.andersson@company.se -> Per Andersson
        """
        prefix = email.split('@')[0]
        
        # Filter out generic/role addresses
        generic_roles = ['info', 'kontakt', 'admin', 'support', 'faktura', 
                        'offert', 'order', 'sales', 'hej', 'hello']
        if prefix.lower() in generic_roles:
            return ""
        
        # Handle firstname.lastname or firstname-lastname
        name_parts = re.split(r'[._-]', prefix)
        
        # Capitalize each part
        names = [part.capitalize() for part in name_parts if part and len(part) > 1]
        
        return ' '.join(names) if names else ""
    
    def extract_names_from_page(self, soup):
        """
        Try to extract person names from page structure.
        Looks for team member sections, staff listings, etc.
        """
        names = []
        
        # Look for common patterns
        # 1. Staff/team sections
        team_sections = soup.find_all(['div', 'section'], 
                                     class_=re.compile(r'team|staff|medarbetare|personal', re.I))
        
        for section in team_sections:
            # Find headings that might be names
            for heading in section.find_all(['h3', 'h4', 'h5', 'strong', 'b']):
                text = heading.get_text(strip=True)
                # Simple heuristic: 2-3 capitalized words, 4-20 chars each
                if re.match(r'^[A-ZÅÄÖ][a-zåäö]{2,19}(\s[A-ZÅÄÖ][a-zåäö]{2,19}){1,2}$', text):
                    names.append(text)
        
        return names
    
    def scrape_website(self, url, max_pages=None):
        """
        Main scraping method. Finds contact pages and extracts all contact info.
        Returns dict with emails, phones, and names.
        """
        url = self.normalize_url(url)
        domain = self.get_domain(url)
        
        print(f"   🌐 Scraping website: {url}")
        
        if max_pages is None:
            max_pages = self.config.get('scraping', 'max_pages_per_site', 5)
        
        # Find relevant pages
        pages_to_scan = self.find_contact_pages(url)[:max_pages]
        
        all_emails = set()
        all_phones = set()
        all_names = []
        
        # Scan each page
        for page_url in pages_to_scan:
            try:
                response = requests.get(page_url, headers=self.headers, timeout=self.timeout)
                soup = BeautifulSoup(response.text, 'html.parser')
                page_text = response.text
                
                # Extract emails
                emails = self.extract_emails(page_text, domain)
                all_emails.update(emails)
                
                # Look for mailto links (more reliable)
                for a in soup.select('a[href^=mailto]'):
                    email = a.get('href', '').replace('mailto:', '').split('?')[0].strip().lower()
                    if email and '@' in email:
                        if not domain or domain in email:
                            all_emails.add(email)
                
                # Extract phone numbers
                phones = self.extract_phones(page_text)
                all_phones.update(phones)
                
                # Look for tel: links
                for a in soup.select('a[href^=tel]'):
                    phone = a.get('href', '').replace('tel:', '').strip()
                    if phone:
                        all_phones.add(phone)
                
                # Extract names
                names = self.extract_names_from_page(soup)
                all_names.extend(names)
                
                # Be polite
                time.sleep(self.delay)
                
            except Exception as e:
                print(f"   ⚠️ Error scraping {page_url}: {e}")
                continue
        
        # Build contacts list with guessed names
        contacts = []
        
        for email in sorted(all_emails):
            name = self.guess_name_from_email(email)
            contacts.append({
                'email': email,
                'name': name,
                'source': 'website'
            })
        
        result = {
            'url': url,
            'domain': domain,
            'contacts': contacts,
            'phones': list(all_phones),
            'team_members': list(set(all_names))  # Remove duplicates
        }
        
        print(f"   ✅ Found {len(contacts)} emails, {len(all_phones)} phones, {len(result['team_members'])} names")
        
        return result


def test_scraper():
    """Test the enhanced website scraper."""
    scraper = EnhancedWebsiteScraper()
    
    # Test with a real website
    test_url = "https://hb-bygg.se"
    result = scraper.scrape_website(test_url)
    
    print("\n📋 Scraping Results:")
    print(f"Domain: {result['domain']}")
    print(f"\n📧 Contacts ({len(result['contacts'])}):")
    for contact in result['contacts']:
        print(f"   {contact['email']} - {contact['name'] if contact['name'] else 'No name'}")
    
    print(f"\n📞 Phones ({len(result['phones'])}):")
    for phone in result['phones']:
        print(f"   {phone}")
    
    print(f"\n👥 Team Members ({len(result['team_members'])}):")
    for name in result['team_members']:
        print(f"   {name}")


if __name__ == "__main__":
    test_scraper()

