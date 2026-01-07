#!/usr/bin/env python3
"""
Advanced Lead Hunter - Multi-source lead generation system

Usage:
    python advanced_hunter.py --mode deep --input companies.txt
    python advanced_hunter.py --mode industry --region "Gävleborg" --industry "bygg"
    python advanced_hunter.py --mode urls --input urls.txt
"""

import argparse
import csv
import sys
from pathlib import Path
from lead_enricher import LeadEnricher
from allabolag_scraper import AllabolagScraper
from config_loader import get_config

class AdvancedHunter:
    """Main orchestrator for the advanced lead generation system."""
    
    def __init__(self):
        self.config = get_config()
        self.enricher = LeadEnricher()
        self.allabolag = AllabolagScraper()
        self.output_file = self.config.get('output', 'enriched_file', 'enriched_leads.csv')
    
    def mode_deep(self, input_file):
        """
        Deep research mode: Takes a list of company names/URLs and fully enriches them.
        """
        print("\n" + "="*70)
        print("🎯 DEEP RESEARCH MODE")
        print("="*70)
        print(f"Input: {input_file}")
        print(f"Output: {self.output_file}")
        print("="*70 + "\n")
        
        # Read input file
        companies = self._read_input_file(input_file)
        
        if not companies:
            print("❌ No companies found in input file")
            return
        
        print(f"📋 Found {len(companies)} companies to research\n")
        
        # Enrich all companies
        enriched_companies = self.enricher.enrich_batch(companies)
        
        # Save to CSV
        self._save_to_csv(enriched_companies)
        
        print("\n" + "="*70)
        print(f"✅ COMPLETE! Enriched data saved to: {self.output_file}")
        print("="*70)
    
    def mode_industry(self, industry, region=None, limit=50):
        """
        Industry search mode: Find companies in a specific industry and region.
        """
        print("\n" + "="*70)
        print("🏭 INDUSTRY SEARCH MODE")
        print("="*70)
        print(f"Industry: {industry}")
        print(f"Region: {region or 'All Sweden'}")
        print(f"Limit: {limit} companies")
        print(f"Output: {self.output_file}")
        print("="*70 + "\n")
        
        # Search Allabolag for companies
        print(f"🔍 Searching Allabolag for companies...")
        company_urls = self.allabolag.search_by_industry(industry, region, limit)
        
        if not company_urls:
            print("❌ No companies found")
            return
        
        print(f"✅ Found {len(company_urls)} companies\n")
        
        # Enrich each company
        enriched_companies = []
        for i, url in enumerate(company_urls):
            print(f"\n{'#'*70}")
            print(f"# Processing {i+1}/{len(company_urls)}: {url}")
            print(f"{'#'*70}")
            
            # Scrape company details from Allabolag
            company_data = self.allabolag.scrape_company(url)
            
            if not company_data:
                continue
            
            # Check filters
            if not self._passes_filters(company_data):
                print(f"   ⚠️ Skipped: Doesn't match filters")
                continue
            
            # Enrich with all sources
            enriched = self.enricher.enrich_company(
                company_data.get('website') or company_data.get('name'),
                region
            )
            
            # Merge Allabolag data
            enriched = self._merge_data(enriched, company_data)
            
            enriched_companies.append(enriched)
        
        # Save to CSV
        self._save_to_csv(enriched_companies)
        
        print("\n" + "="*70)
        print(f"✅ COMPLETE! Found {len(enriched_companies)} qualified leads")
        print(f"   Saved to: {self.output_file}")
        print("="*70)
    
    def mode_urls(self, input_file):
        """
        Simple URL mode: Just process a list of website URLs.
        """
        print("\n" + "="*70)
        print("🌐 URL PROCESSING MODE")
        print("="*70)
        print(f"Input: {input_file}")
        print(f"Output: {self.output_file}")
        print("="*70 + "\n")
        
        urls = self._read_input_file(input_file)
        
        if not urls:
            print("❌ No URLs found in input file")
            return
        
        print(f"📋 Found {len(urls)} URLs to process\n")
        
        # Enrich all URLs
        enriched_companies = self.enricher.enrich_batch(urls)
        
        # Save to CSV
        self._save_to_csv(enriched_companies)
        
        print("\n" + "="*70)
        print(f"✅ COMPLETE! Enriched data saved to: {self.output_file}")
        print("="*70)
    
    def _read_input_file(self, filepath):
        """Read companies/URLs from input file (one per line)."""
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                lines = [line.strip() for line in f if line.strip()]
                return lines
        except Exception as e:
            print(f"❌ Error reading file: {e}")
            return []
    
    def _passes_filters(self, company_data):
        """Check if company matches configured filters."""
        filters = self.config.filters_config
        
        # Employee count filter
        if company_data.get('employees'):
            min_emp = filters.get('min_employees', 0)
            max_emp = filters.get('max_employees', 999)
            
            if not (min_emp <= company_data['employees'] <= max_emp):
                return False
        
        # Industry filter
        if filters.get('industries') and company_data.get('industry'):
            industry_lower = company_data['industry'].lower()
            if not any(ind.lower() in industry_lower for ind in filters['industries']):
                return False
        
        return True
    
    def _merge_data(self, enriched, allabolag_data):
        """Merge Allabolag data with enriched data."""
        # Prefer Allabolag for official data
        if allabolag_data.get('name'):
            enriched['company_name'] = allabolag_data['name']
        if allabolag_data.get('org_number'):
            enriched['org_number'] = allabolag_data['org_number']
        if allabolag_data.get('employees') is not None:
            enriched['employees'] = allabolag_data['employees']
        if allabolag_data.get('revenue'):
            enriched['revenue'] = allabolag_data['revenue']
        
        return enriched
    
    def _save_to_csv(self, enriched_companies):
        """Save enriched companies to CSV with all contacts."""
        if not enriched_companies:
            print("⚠️ No data to save")
            return
        
        # Flatten data: one row per contact
        rows = []
        
        for company in enriched_companies:
            if company['contacts']:
                for contact in company['contacts']:
                    row = {
                        'Company': company['company_name'],
                        'Website': company['website'],
                        'Org Number': company['org_number'],
                        'Employees': company['employees'],
                        'Revenue': company['revenue'],
                        'Industry': company['industry'],
                        'Founded': company['founded'],
                        'CEO': company['ceo'],
                        'City': company['city'],
                        'Phone': company['phone'],
                        'Contact Name': contact.get('name', ''),
                        'Contact Title': contact.get('title', ''),
                        'Email': contact.get('email', ''),
                        'Email Valid': contact.get('email_valid', ''),
                        'Email Score': contact.get('email_score', ''),
                        'Is Personal': contact.get('is_personal', ''),
                        'LinkedIn URL': contact.get('linkedin_url', ''),
                        'AI Score': contact.get('ai_score', ''),
                        'Is Decision Maker': contact.get('is_decision_maker', ''),
                        'Response Likelihood': contact.get('response_likelihood', ''),
                        'AI Reasoning': contact.get('ai_reasoning', ''),
                        'Data Source': contact.get('source', ''),
                    }
                    rows.append(row)
            else:
                # Company with no contacts
                row = {
                    'Company': company['company_name'],
                    'Website': company['website'],
                    'Org Number': company['org_number'],
                    'Employees': company['employees'],
                    'Revenue': company['revenue'],
                    'Industry': company['industry'],
                    'Founded': company['founded'],
                    'CEO': company['ceo'],
                    'City': company['city'],
                    'Phone': company['phone'],
                    'Contact Name': '',
                    'Contact Title': '',
                    'Email': '',
                    'Email Valid': '',
                    'Email Score': '',
                    'Is Personal': '',
                    'LinkedIn URL': '',
                    'AI Score': '',
                    'Is Decision Maker': '',
                    'Response Likelihood': '',
                    'AI Reasoning': '',
                    'Data Source': '',
                }
                rows.append(row)
        
        # Write to CSV
        if rows:
            fieldnames = rows[0].keys()
            
            with open(self.output_file, 'w', newline='', encoding='utf-8') as f:
                writer = csv.DictWriter(f, fieldnames=fieldnames)
                writer.writeheader()
                writer.writerows(rows)
            
            print(f"\n💾 Saved {len(rows)} contacts to {self.output_file}")


def main():
    """Main entry point with CLI argument parsing."""
    parser = argparse.ArgumentParser(
        description='Advanced Lead Hunter - Multi-source lead generation',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Deep research on a list of companies
  python advanced_hunter.py --mode deep --input companies.txt
  
  # Find companies by industry and region
  python advanced_hunter.py --mode industry --industry "bygg" --region "Gävleborg"
  
  # Process a list of URLs
  python advanced_hunter.py --mode urls --input websites.txt
        """
    )
    
    parser.add_argument(
        '--mode',
        choices=['deep', 'industry', 'urls'],
        required=True,
        help='Operating mode: deep (full research), industry (search by sector), urls (process URLs)'
    )
    
    parser.add_argument(
        '--input',
        help='Input file with company names or URLs (one per line)'
    )
    
    parser.add_argument(
        '--industry',
        help='Industry to search (e.g., "bygg", "entreprenad")'
    )
    
    parser.add_argument(
        '--region',
        help='Region/county to filter by (e.g., "Gävleborg", "Stockholm")'
    )
    
    parser.add_argument(
        '--limit',
        type=int,
        default=50,
        help='Maximum number of companies to process (default: 50)'
    )
    
    parser.add_argument(
        '--output',
        help='Output CSV file (default: from config.yaml)'
    )
    
    args = parser.parse_args()
    
    # Initialize hunter
    hunter = AdvancedHunter()
    
    # Override output file if specified
    if args.output:
        hunter.output_file = args.output
    
    # Run appropriate mode
    try:
        if args.mode == 'deep':
            if not args.input:
                print("❌ Error: --input required for deep mode")
                sys.exit(1)
            hunter.mode_deep(args.input)
        
        elif args.mode == 'industry':
            if not args.industry:
                print("❌ Error: --industry required for industry mode")
                sys.exit(1)
            hunter.mode_industry(args.industry, args.region, args.limit)
        
        elif args.mode == 'urls':
            if not args.input:
                print("❌ Error: --input required for urls mode")
                sys.exit(1)
            hunter.mode_urls(args.input)
    
    except KeyboardInterrupt:
        print("\n\n⚠️ Interrupted by user")
        sys.exit(0)
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()

