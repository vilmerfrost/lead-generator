import requests
from bs4 import BeautifulSoup
import re
import time
from urllib.parse import quote_plus
from config_loader import get_config

class AllabolagScraper:
    """
    Scraper for Allabolag.se to get company information.
    Extracts: company name, org number, employees, revenue, address, phone, etc.
    """
    
    def __init__(self):
        self.config = get_config()
        self.base_url = "https://www.allabolag.se"
        self.headers = {
            'User-Agent': self.config.get('scraping', 'user_agent'),
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'sv-SE,sv;q=0.9,en;q=0.8',
        }
    
    def search_company(self, company_name, region=None):
        """
        Search for a company on Allabolag.
        Returns list of potential matches with URLs.
        """
        search_query = company_name
        if region:
            search_query = f"{company_name} {region}"
        
        search_url = f"{self.base_url}/search?query={quote_plus(search_query)}"
        
        try:
            response = requests.get(search_url, headers=self.headers, timeout=10)
            soup = BeautifulSoup(response.text, 'html.parser')
            
            results = []
            # Find company search results
            for result_div in soup.select('.search-result-item, .company-item, .searchResultItem'):
                company_link = result_div.find('a', href=re.compile(r'/\d{6}-\d{4}'))
                if company_link:
                    company_url = company_link.get('href')
                    if not company_url.startswith('http'):
                        company_url = self.base_url + company_url
                    
                    company_name_text = company_link.get_text(strip=True)
                    results.append({
                        'name': company_name_text,
                        'url': company_url
                    })
            
            return results[:5]  # Return top 5 matches
        
        except Exception as e:
            print(f"   ❌ Allabolag search error: {e}")
            return []
    
    def search_by_industry(self, industry, region=None, limit=50):
        """
        Search for companies by industry and region.
        Returns list of company URLs.
        """
        search_params = {
            'branscher': industry,
        }
        if region:
            search_params['lan'] = region
        
        # Build search URL
        query_string = '&'.join([f"{k}={quote_plus(v)}" for k, v in search_params.items()])
        search_url = f"{self.base_url}/sok?{query_string}"
        
        try:
            response = requests.get(search_url, headers=self.headers, timeout=10)
            soup = BeautifulSoup(response.text, 'html.parser')
            
            company_urls = []
            for link in soup.select('a[href*="/"]'):
                href = link.get('href', '')
                # Match org number pattern: XXXXXX-XXXX
                if re.search(r'/\d{6}-\d{4}', href):
                    full_url = href if href.startswith('http') else self.base_url + href
                    if full_url not in company_urls:
                        company_urls.append(full_url)
                        if len(company_urls) >= limit:
                            break
            
            return company_urls
        
        except Exception as e:
            print(f"   ❌ Allabolag industry search error: {e}")
            return []
    
    def scrape_company(self, company_url):
        """
        Scrape detailed information about a specific company.
        Returns dict with company data.
        """
        try:
            response = requests.get(company_url, headers=self.headers, timeout=10)
            soup = BeautifulSoup(response.text, 'html.parser')
            
            company_data = {
                'url': company_url,
                'name': '',
                'org_number': '',
                'employees': None,
                'revenue': None,
                'address': '',
                'postal_code': '',
                'city': '',
                'phone': '',
                'email': '',
                'website': '',
                'ceo': '',
                'industry': '',
                'founded': ''
            }
            
            # Extract organization number from URL
            org_match = re.search(r'/(\d{6}-\d{4})', company_url)
            if org_match:
                company_data['org_number'] = org_match.group(1)
            
            # Company name
            name_elem = soup.find('h1')
            if name_elem:
                company_data['name'] = name_elem.get_text(strip=True)
            
            # Key facts section
            facts = soup.find_all(['dt', 'dd'])
            for i in range(0, len(facts)-1, 2):
                if i+1 >= len(facts):
                    break
                label = facts[i].get_text(strip=True).lower()
                value = facts[i+1].get_text(strip=True)
                
                if 'anställda' in label or 'antal anställda' in label:
                    # Extract number from text like "5 anställda" or "10-20"
                    num_match = re.search(r'(\d+)', value)
                    if num_match:
                        company_data['employees'] = int(num_match.group(1))
                
                elif 'omsättning' in label:
                    # Extract revenue in thousands/millions
                    revenue_match = re.search(r'([\d\s]+)', value.replace('\xa0', ''))
                    if revenue_match:
                        company_data['revenue'] = revenue_match.group(1).strip()
                
                elif 'vd' in label or 'verkställande direktör' in label:
                    company_data['ceo'] = value
                
                elif 'bransch' in label:
                    company_data['industry'] = value
                
                elif 'registrerad' in label or 'bildad' in label:
                    year_match = re.search(r'(\d{4})', value)
                    if year_match:
                        company_data['founded'] = year_match.group(1)
            
            # Contact information
            contact_section = soup.find(['section', 'div'], class_=re.compile(r'contact|kontakt', re.I))
            if contact_section:
                # Address
                address_text = contact_section.get_text()
                postal_match = re.search(r'(\d{3}\s?\d{2})\s+([A-ZÅÄÖ][a-zåäö]+)', address_text)
                if postal_match:
                    company_data['postal_code'] = postal_match.group(1).replace(' ', '')
                    company_data['city'] = postal_match.group(2)
                
                # Phone
                phone_match = re.search(r'(\+?46[\s-]?\d{1,3}[\s-]?\d{3}[\s-]?\d{2}[\s-]?\d{2}|\d{2,4}[\s-]\d{5,})', contact_section.get_text())
                if phone_match:
                    company_data['phone'] = phone_match.group(1).strip()
                
                # Email
                email_match = re.search(r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}', contact_section.get_text())
                if email_match:
                    company_data['email'] = email_match.group(0)
            
            # Website
            website_link = soup.find('a', href=re.compile(r'^https?://(?!allabolag)'))
            if website_link:
                company_data['website'] = website_link.get('href')
            
            return company_data
        
        except Exception as e:
            print(f"   ❌ Error scraping {company_url}: {e}")
            return None
    
    def get_company_info(self, company_name, region=None):
        """
        High-level method: search for company and return its data.
        """
        print(f"   🔍 Searching Allabolag for: {company_name}")
        
        # Search for company
        matches = self.search_company(company_name, region)
        
        if not matches:
            print(f"   ⚠️ No matches found on Allabolag")
            return None
        
        # Scrape the first (best) match
        print(f"   📊 Found match: {matches[0]['name']}")
        time.sleep(self.config.get('scraping', 'delay_between_requests', 2))
        
        company_data = self.scrape_company(matches[0]['url'])
        
        if company_data:
            print(f"   ✅ Allabolag: {company_data.get('employees', '?')} employees, {company_data.get('revenue', '?')} revenue")
        
        return company_data


def test_scraper():
    """Test the Allabolag scraper."""
    scraper = AllabolagScraper()
    
    # Test with a known company
    test_company = "HB Bygg"
    result = scraper.get_company_info(test_company)
    
    if result:
        print("\n📋 Scraped Data:")
        for key, value in result.items():
            if value:
                print(f"   {key}: {value}")


if __name__ == "__main__":
    test_scraper()

