#!/usr/bin/env python3
"""
Filter Leads - Filter enriched leads by score and criteria

Usage:
    python filter_leads.py --input enriched_leads.csv --min-score 70 --max-leads 10
"""

import csv
import argparse

def filter_leads(input_file, output_file, min_score=60, max_leads=None, 
                prefer_decision_makers=True, prefer_personal_email=True):
    """
    Filter leads from enriched CSV by quality criteria.
    
    Args:
        input_file: Input CSV with enriched leads
        output_file: Output CSV with filtered leads
        min_score: Minimum AI score (0-100)
        max_leads: Maximum number of leads to output
        prefer_decision_makers: Prioritize decision makers
        prefer_personal_email: Prioritize personal emails over info@
    """
    print(f"📂 Reading: {input_file}")
    
    # Read all leads
    leads = []
    with open(input_file, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            # Only include leads with valid emails
            if row.get('Email') and '@' in row['Email']:
                leads.append(row)
    
    print(f"   Found {len(leads)} leads with emails")
    
    # Filter by minimum score
    if min_score > 0:
        filtered = []
        for lead in leads:
            ai_score = lead.get('AI Score', '')
            if ai_score:
                try:
                    score = float(ai_score)
                    if score >= min_score:
                        filtered.append(lead)
                except:
                    pass
            else:
                # Include leads without AI score if min_score is 0
                if min_score == 0:
                    filtered.append(lead)
        
        leads = filtered
        print(f"   {len(leads)} leads pass score threshold (>= {min_score})")
    
    # Sort by priority
    def priority_score(lead):
        """Calculate priority score for sorting."""
        score = 0
        
        # AI score (main factor)
        ai_score = lead.get('AI Score', '')
        if ai_score:
            try:
                score += float(ai_score) * 10  # Weight: 1000 max
            except:
                pass
        
        # Decision maker bonus
        if prefer_decision_makers:
            is_dm = str(lead.get('Is Decision Maker', '')).lower()
            if is_dm in ['true', '1', 'yes']:
                score += 200
        
        # Personal email bonus
        if prefer_personal_email:
            is_personal = str(lead.get('Is Personal', '')).lower()
            if is_personal in ['true', '1', 'yes']:
                score += 100
        
        # Email validation score
        email_score = lead.get('Email Score', '')
        if email_score:
            try:
                score += float(email_score)  # Weight: 100 max
            except:
                pass
        
        return score
    
    # Sort by priority (highest first)
    leads.sort(key=priority_score, reverse=True)
    
    # Limit number of leads
    if max_leads and len(leads) > max_leads:
        leads = leads[:max_leads]
        print(f"   Limited to top {max_leads} leads")
    
    # Write filtered leads
    if leads:
        with open(output_file, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=leads[0].keys())
            writer.writeheader()
            writer.writerows(leads)
        
        print(f"\n✅ Saved {len(leads)} filtered leads to: {output_file}")
        
        # Show top 3
        print(f"\n🎯 Top 3 Leads:")
        for i, lead in enumerate(leads[:3], 1):
            print(f"\n   {i}. {lead.get('Contact Name', 'Unknown')}")
            print(f"      Company: {lead.get('Company', 'Unknown')}")
            print(f"      Email: {lead.get('Email', 'Unknown')}")
            print(f"      AI Score: {lead.get('AI Score', 'N/A')}")
            print(f"      Decision Maker: {lead.get('Is Decision Maker', 'N/A')}")
    else:
        print(f"\n⚠️ No leads matched the criteria")


def main():
    parser = argparse.ArgumentParser(
        description='Filter enriched leads by quality criteria',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Get top 10 leads with score >= 70
  python filter_leads.py --min-score 70 --max-leads 10
  
  # Get all leads with score >= 60
  python filter_leads.py --min-score 60
  
  # Custom input/output files
  python filter_leads.py --input my_leads.csv --output selected.csv --min-score 80
        """
    )
    
    parser.add_argument(
        '--input',
        default='enriched_leads.csv',
        help='Input CSV file with enriched leads (default: enriched_leads.csv)'
    )
    
    parser.add_argument(
        '--output',
        default='ready_to_send.csv',
        help='Output CSV file with filtered leads (default: ready_to_send.csv)'
    )
    
    parser.add_argument(
        '--min-score',
        type=int,
        default=60,
        help='Minimum AI score (0-100, default: 60)'
    )
    
    parser.add_argument(
        '--max-leads',
        type=int,
        help='Maximum number of leads to output'
    )
    
    parser.add_argument(
        '--no-prefer-decision-makers',
        action='store_true',
        help='Don\'t prioritize decision makers'
    )
    
    parser.add_argument(
        '--no-prefer-personal',
        action='store_true',
        help='Don\'t prioritize personal emails'
    )
    
    args = parser.parse_args()
    
    try:
        filter_leads(
            args.input,
            args.output,
            min_score=args.min_score,
            max_leads=args.max_leads,
            prefer_decision_makers=not args.no_prefer_decision_makers,
            prefer_personal_email=not args.no_prefer_personal
        )
    except FileNotFoundError:
        print(f"❌ Error: File not found: {args.input}")
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()

