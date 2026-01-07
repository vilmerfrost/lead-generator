import requests
from bs4 import BeautifulSoup
import re
import time
from urllib.parse import quote_plus, urljoin
from config_loader import get_config

class LinkedInScraper:
    """
    LinkedIn scraper to find decision makers and company profiles.
    
    Note: LinkedIn has strict anti-scraping measures. This scraper:
    1. Uses Google search to find LinkedIn profiles (more reliable)
    2. Extracts basic info from public profiles
    3. Respects rate limits
    
    For production use, consider LinkedIn API or paid tools like Hunter.io
    """
    
    def __init__(self):
        self.config = get_config()
        self.headers = {
            'User-Agent': self.config.get('scraping', 'user_agent'),
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'sv-SE,sv;q=0.9,en;q=0.8',
        }
        self.delay = self.config.get('scraping', 'delay_between_requests', 2)
    
    def google_search_linkedin(self, query, num_results=10):
        """
        Use Google to search for LinkedIn profiles.
        More reliable than scraping LinkedIn directly.
        """
        search_query = f"site:linkedin.com/in {query}"
        google_url = f"https://www.google.com/search?q={quote_plus(search_query)}&num={num_results}"
        
        try:
            response = requests.get(google_url, headers=self.headers, timeout=10)
            soup = BeautifulSoup(response.text, 'html.parser')
            
            linkedin_urls = []
            
            # Extract LinkedIn profile URLs from search results
            for link in soup.find_all('a', href=True):
                href = link.get('href', '')
                
                # Google wraps URLs in /url?q=... format
                if '/url?q=' in href:
                    match = re.search(r'/url\?q=(https://[^&]+)', href)
                    if match:
                        url = match.group(1)
                        if 'linkedin.com/in/' in url:
                            # Clean up URL
                            url = url.split('&')[0]
                            if url not in linkedin_urls:
                                linkedin_urls.append(url)
            
            return linkedin_urls
        
        except Exception as e:
            print(f"   ⚠️ Google search error: {e}")
            return []
    
    def search_decision_makers(self, company_name, region=None):
        """
        Search for decision makers at a specific company.
        Looks for VD, CEO, ekonomichef, platschef, etc.
        """
        print(f"   🔍 Searching LinkedIn for decision makers at {company_name}")
        
        # Decision maker titles in Swedish and English
        titles = [
            'VD', 'CEO', 'verkställande direktör',
            'ekonomichef', 'CFO', 'ekonomiansvarig',
            'platschef', 'site manager', 'projektchef'
        ]
        
        profiles = []
        
        for title in titles[:3]:  # Limit to avoid too many requests
            query = f"{title} {company_name}"
            if region:
                query += f" {region}"
            
            urls = self.google_search_linkedin(query, num_results=5)
            
            for url in urls:
                profile = self.extract_profile_info(url, company_name)
                if profile:
                    profiles.append(profile)
                    time.sleep(self.delay)
                
                if len(profiles) >= 5:  # Max 5 profiles per company
                    break
            
            if profiles:
                break  # If we found profiles, stop searching
            
            time.sleep(self.delay)
        
        print(f"   ✅ Found {len(profiles)} LinkedIn profiles")
        return profiles
    
    def extract_profile_info(self, linkedin_url, company_filter=None):
        """
        Extract basic information from a LinkedIn profile URL.
        Note: This extracts limited public info due to LinkedIn's restrictions.
        """
        try:
            response = requests.get(linkedin_url, headers=self.headers, timeout=10)
            
            # LinkedIn often returns a login page for scrapers
            # We'll extract what we can from the URL and any public data
            
            soup = BeautifulSoup(response.text, 'html.parser')
            
            profile = {
                'linkedin_url': linkedin_url,
                'name': '',
                'title': '',
                'company': '',
                'location': '',
                'source': 'linkedin'
            }
            
            # Try to extract name from URL (format: linkedin.com/in/firstname-lastname-...)
            url_match = re.search(r'linkedin\.com/in/([^/?]+)', linkedin_url)
            if url_match:
                slug = url_match.group(1)
                # Convert firstname-lastname to Firstname Lastname
                name_parts = slug.split('-')[:2]  # Take first two parts
                profile['name'] = ' '.join([p.capitalize() for p in name_parts if p])
            
            # Try to extract from page meta tags (works if page is public)
            og_title = soup.find('meta', property='og:title')
            if og_title:
                title_text = og_title.get('content', '')
                # Format: "Name - Title at Company | LinkedIn"
                if ' - ' in title_text:
                    parts = title_text.split(' - ')
                    profile['name'] = parts[0].strip()
                    if len(parts) > 1:
                        title_company = parts[1].split('|')[0].strip()
                        if ' at ' in title_company:
                            title, company = title_company.split(' at ', 1)
                            profile['title'] = title.strip()
                            profile['company'] = company.strip()
                        else:
                            profile['title'] = title_company
            
            og_description = soup.find('meta', property='og:description')
            if og_description and not profile['title']:
                desc = og_description.get('content', '')
                profile['title'] = desc[:100]  # First 100 chars usually has title
            
            # Filter by company if specified
            if company_filter and profile['company']:
                if company_filter.lower() not in profile['company'].lower():
                    return None
            
            # Only return if we got meaningful data
            if profile['name'] or profile['title']:
                return profile
            
            return None
        
        except Exception as e:
            print(f"   ⚠️ Error extracting profile from {linkedin_url}: {e}")
            return None
    
    def find_company_employees(self, company_name, job_titles=None, limit=10):
        """
        Find employees at a company with specific job titles.
        Uses Google search for better results.
        """
        if job_titles is None:
            job_titles = ['VD', 'CEO', 'chef', 'manager', 'ansvarig']
        
        all_profiles = []
        
        for title in job_titles:
            query = f"{title} {company_name}"
            urls = self.google_search_linkedin(query, num_results=5)
            
            for url in urls:
                if len(all_profiles) >= limit:
                    break
                
                profile = self.extract_profile_info(url, company_name)
                if profile and profile not in all_profiles:
                    all_profiles.append(profile)
                
                time.sleep(self.delay)
            
            if len(all_profiles) >= limit:
                break
        
        return all_profiles
    
    def extract_email_from_profile(self, profile_data, company_domain):
        """
        Try to guess email address based on profile info and company domain.
        Common patterns:
        - firstname@company.se
        - firstname.lastname@company.se
        - f.lastname@company.se
        """
        if not profile_data.get('name') or not company_domain:
            return []
        
        name = profile_data['name'].strip().lower()
        name_parts = name.split()
        
        if len(name_parts) < 2:
            return []
        
        firstname = name_parts[0]
        lastname = name_parts[-1]
        
        # Generate possible email patterns
        possible_emails = [
            f"{firstname}@{company_domain}",
            f"{firstname}.{lastname}@{company_domain}",
            f"{firstname[0]}.{lastname}@{company_domain}",
            f"{firstname}{lastname}@{company_domain}",
            f"{firstname[0]}{lastname}@{company_domain}",
        ]
        
        return possible_emails


def test_scraper():
    """Test the LinkedIn scraper."""
    scraper = LinkedInScraper()
    
    print("🧪 Testing LinkedIn Scraper\n")
    
    # Test 1: Search for decision makers
    company = "HB Bygg"
    profiles = scraper.search_decision_makers(company)
    
    if profiles:
        print(f"\n📋 Found {len(profiles)} profiles:")
        for profile in profiles:
            print(f"\n   Name: {profile.get('name', 'Unknown')}")
            print(f"   Title: {profile.get('title', 'Unknown')}")
            print(f"   Company: {profile.get('company', 'Unknown')}")
            print(f"   URL: {profile.get('linkedin_url', '')}")
            
            # Test email guessing
            if profile.get('name'):
                emails = scraper.extract_email_from_profile(profile, 'hb-bygg.se')
                print(f"   Possible emails: {', '.join(emails[:2])}")


if __name__ == "__main__":
    test_scraper()

