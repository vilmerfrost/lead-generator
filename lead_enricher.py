from allabolag_scraper import AllabolagScraper
from enhanced_website_scraper import EnhancedWebsiteScraper
from linkedin_scraper import LinkedInScraper
from email_validator import EmailValidator
from ai_lead_validator import AILeadValidator
from config_loader import get_config
import time

class LeadEnricher:
    """
    Orchestrates data collection from multiple sources and enriches leads.
    Combines: Website scraping, Allabolag data, LinkedIn profiles, email validation, AI scoring.
    """
    
    def __init__(self):
        self.config = get_config()
        self.sources_config = self.config.sources_config
        
        # Initialize scrapers
        self.website_scraper = EnhancedWebsiteScraper()
        self.allabolag_scraper = AllabolagScraper() if self.sources_config.get('enable_allabolag') else None
        self.linkedin_scraper = LinkedInScraper() if self.sources_config.get('enable_linkedin') else None
        self.email_validator = EmailValidator()
        self.ai_validator = AILeadValidator()
        
        self.delay = self.config.get('scraping', 'delay_between_requests', 2)
    
    def enrich_company(self, company_identifier, region=None):
        """
        Enrich a company by gathering data from all available sources.
        
        Args:
            company_identifier: Company name, website URL, or org number
            region: Optional region/city filter
        
        Returns:
            dict with enriched company data and contacts
        """
        print(f"\n{'='*60}")
        print(f"🔍 ENRICHING: {company_identifier}")
        print(f"{'='*60}")
        
        enriched_data = {
            'search_query': company_identifier,
            'company_name': '',
            'website': '',
            'org_number': '',
            'employees': None,
            'revenue': None,
            'industry': '',
            'founded': '',
            'ceo': '',
            'address': '',
            'city': '',
            'phone': '',
            'contacts': [],
            'data_sources': []
        }
        
        # Determine if input is URL or company name
        is_url = company_identifier.startswith('http') or '.' in company_identifier
        
        # Step 1: Website Scraping (if URL provided)
        if is_url:
            print("\n📍 Step 1: Scraping Website...")
            website_data = self.website_scraper.scrape_website(company_identifier)
            
            if website_data:
                enriched_data['website'] = website_data['url']
                enriched_data['data_sources'].append('website')
                
                # Add contacts from website
                for contact in website_data['contacts']:
                    enriched_data['contacts'].append({
                        'email': contact['email'],
                        'name': contact['name'],
                        'title': '',
                        'source': 'website'
                    })
                
                if website_data['phones']:
                    enriched_data['phone'] = website_data['phones'][0]
                
                # Extract company name from domain
                if not enriched_data['company_name']:
                    domain = website_data['domain']
                    enriched_data['company_name'] = domain.split('.')[0].upper()
            
            time.sleep(self.delay)
        
        # Step 2: Allabolag Data
        if self.allabolag_scraper:
            print("\n📊 Step 2: Getting Allabolag Data...")
            
            search_name = enriched_data['company_name'] if enriched_data['company_name'] else company_identifier
            allabolag_data = self.allabolag_scraper.get_company_info(search_name, region)
            
            if allabolag_data:
                enriched_data['data_sources'].append('allabolag')
                
                # Update with Allabolag data (prefer this for official data)
                enriched_data['company_name'] = allabolag_data['name'] or enriched_data['company_name']
                enriched_data['org_number'] = allabolag_data['org_number']
                enriched_data['employees'] = allabolag_data['employees']
                enriched_data['revenue'] = allabolag_data['revenue']
                enriched_data['industry'] = allabolag_data['industry']
                enriched_data['founded'] = allabolag_data['founded']
                enriched_data['ceo'] = allabolag_data['ceo']
                enriched_data['city'] = allabolag_data['city'] or enriched_data['city']
                
                if allabolag_data['website'] and not enriched_data['website']:
                    enriched_data['website'] = allabolag_data['website']
                
                if allabolag_data['phone'] and not enriched_data['phone']:
                    enriched_data['phone'] = allabolag_data['phone']
                
                if allabolag_data['email']:
                    # Add as contact if not already present
                    emails_present = [c['email'] for c in enriched_data['contacts']]
                    if allabolag_data['email'] not in emails_present:
                        enriched_data['contacts'].append({
                            'email': allabolag_data['email'],
                            'name': '',
                            'title': '',
                            'source': 'allabolag'
                        })
            
            time.sleep(self.delay)
        
        # Step 3: LinkedIn Decision Makers
        if self.linkedin_scraper and enriched_data['company_name']:
            print("\n💼 Step 3: Finding LinkedIn Decision Makers...")
            
            linkedin_profiles = self.linkedin_scraper.search_decision_makers(
                enriched_data['company_name'],
                region
            )
            
            if linkedin_profiles:
                enriched_data['data_sources'].append('linkedin')
                
                # Add LinkedIn contacts
                website_domain = None
                if enriched_data['website']:
                    website_domain = self.website_scraper.get_domain(enriched_data['website'])
                
                for profile in linkedin_profiles:
                    # Try to guess email if we have domain
                    potential_emails = []
                    if website_domain and profile.get('name'):
                        potential_emails = self.linkedin_scraper.extract_email_from_profile(
                            profile, 
                            website_domain
                        )
                    
                    # Add contact with LinkedIn info
                    contact = {
                        'name': profile.get('name', ''),
                        'title': profile.get('title', ''),
                        'email': potential_emails[0] if potential_emails else '',
                        'linkedin_url': profile.get('linkedin_url', ''),
                        'source': 'linkedin',
                        'potential_emails': potential_emails
                    }
                    
                    enriched_data['contacts'].append(contact)
            
            time.sleep(self.delay)
        
        # Step 4: Validate Emails
        print("\n✉️ Step 4: Validating Emails...")
        
        valid_contacts = []
        for contact in enriched_data['contacts']:
            if contact.get('email'):
                validation = self.email_validator.validate_email(contact['email'])
                contact['email_valid'] = validation['valid']
                contact['email_score'] = validation['score']
                contact['is_personal'] = validation['is_personal']
                valid_contacts.append(contact)
            elif contact.get('potential_emails'):
                # For LinkedIn contacts without confirmed email, validate guesses
                best_guess = None
                best_score = 0
                
                for email in contact['potential_emails'][:3]:  # Check top 3 guesses
                    validation = self.email_validator.validate_email(email)
                    if validation['score'] > best_score:
                        best_score = validation['score']
                        best_guess = email
                
                if best_guess and best_score >= 50:
                    contact['email'] = best_guess
                    contact['email_valid'] = True
                    contact['email_score'] = best_score
                    contact['is_personal'] = True
                    valid_contacts.append(contact)
            else:
                # Keep contacts without email (might have other value)
                valid_contacts.append(contact)
        
        enriched_data['contacts'] = valid_contacts
        
        # Step 5: AI Validation (for each contact)
        if self.ai_validator.is_enabled():
            print("\n🤖 Step 5: AI Lead Validation...")
            
            scored_contacts = []
            for contact in enriched_data['contacts']:
                # Build lead data for AI
                lead_data = {
                    'name': contact.get('name', ''),
                    'title': contact.get('title', ''),
                    'company': enriched_data['company_name'],
                    'company_size': enriched_data['employees'],
                    'industry': enriched_data['industry'],
                    'revenue': enriched_data['revenue'],
                    'email': contact.get('email', ''),
                    'website': enriched_data['website']
                }
                
                validation = self.ai_validator.validate_lead(lead_data)
                
                # Add AI scores to contact
                contact['ai_score'] = validation['score']
                contact['ai_reasoning'] = validation['reasoning']
                contact['is_decision_maker'] = validation['is_decision_maker']
                contact['response_likelihood'] = validation['response_likelihood']
                
                scored_contacts.append(contact)
            
            # Sort contacts by AI score (best first)
            scored_contacts.sort(key=lambda x: x.get('ai_score', 0), reverse=True)
            enriched_data['contacts'] = scored_contacts
        
        # Summary
        print(f"\n{'='*60}")
        print(f"✅ ENRICHMENT COMPLETE")
        print(f"{'='*60}")
        print(f"   Company: {enriched_data['company_name']}")
        print(f"   Employees: {enriched_data['employees']}")
        print(f"   Industry: {enriched_data['industry']}")
        print(f"   Contacts Found: {len(enriched_data['contacts'])}")
        print(f"   Data Sources: {', '.join(enriched_data['data_sources'])}")
        
        if enriched_data['contacts']:
            print(f"\n   🎯 Top Contact:")
            top = enriched_data['contacts'][0]
            print(f"      Name: {top.get('name', 'Unknown')}")
            print(f"      Title: {top.get('title', 'Unknown')}")
            print(f"      Email: {top.get('email', 'Unknown')}")
            if top.get('ai_score'):
                print(f"      AI Score: {top['ai_score']}/100")
        
        return enriched_data
    
    def enrich_batch(self, companies, region=None):
        """
        Enrich multiple companies.
        
        Args:
            companies: List of company identifiers (names or URLs)
            region: Optional region filter
        
        Returns:
            List of enriched company data
        """
        enriched_companies = []
        
        for i, company in enumerate(companies):
            print(f"\n\n{'#'*60}")
            print(f"# Processing {i+1}/{len(companies)}")
            print(f"{'#'*60}")
            
            enriched = self.enrich_company(company, region)
            enriched_companies.append(enriched)
            
            # Polite delay between companies
            if i < len(companies) - 1:
                print(f"\n⏳ Waiting {self.delay*2} seconds before next company...")
                time.sleep(self.delay * 2)
        
        return enriched_companies


def test_enricher():
    """Test the lead enricher."""
    enricher = LeadEnricher()
    
    print("🧪 Testing Lead Enricher\n")
    
    # Test with a single company
    test_company = "https://hb-bygg.se"
    
    enriched = enricher.enrich_company(test_company)
    
    print("\n\n" + "="*60)
    print("📋 FINAL ENRICHED DATA")
    print("="*60)
    print(f"\nCompany: {enriched['company_name']}")
    print(f"Website: {enriched['website']}")
    print(f"Org Number: {enriched['org_number']}")
    print(f"Employees: {enriched['employees']}")
    print(f"Revenue: {enriched['revenue']}")
    print(f"Industry: {enriched['industry']}")
    print(f"CEO: {enriched['ceo']}")
    print(f"Phone: {enriched['phone']}")
    
    print(f"\n📧 Contacts ({len(enriched['contacts'])}):")
    for i, contact in enumerate(enriched['contacts'][:5], 1):  # Show top 5
        print(f"\n   {i}. {contact.get('name', 'Unknown')}")
        print(f"      Email: {contact.get('email', 'N/A')}")
        print(f"      Title: {contact.get('title', 'N/A')}")
        print(f"      Source: {contact.get('source', 'N/A')}")
        if contact.get('email_score'):
            print(f"      Email Score: {contact['email_score']}/100")
        if contact.get('ai_score'):
            print(f"      AI Score: {contact['ai_score']}/100")
            print(f"      Decision Maker: {'✅' if contact.get('is_decision_maker') else '❌'}")


if __name__ == "__main__":
    test_enricher()

