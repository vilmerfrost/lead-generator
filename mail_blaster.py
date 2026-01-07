import smtplib
import csv
import time
import argparse
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from config_loader import get_config

def send_email(target_email, target_name, company_name, company_url, config):
    """
    Send personalized email to a lead.
    
    Args:
        target_email: Recipient email
        target_name: Contact name
        company_name: Company name
        company_url: Company website
        config: Config object
    """
    # Get email config
    my_email = config.get('email', 'sender')
    my_password = config.get('email', 'password')
    smtp_server = config.get('email', 'smtp_server')
    smtp_port = config.get('email', 'smtp_port')
    
    # Clean company name for subject
    company_display = company_name or company_url.replace('https://', '').replace('www.', '').split('/')[0]
    
    # 1. Subject Line
    subject = f"Automatisk ROT-ansökan för {company_display}?"

    # 2. Smart Greeting
    if target_name:
        greeting = f"Hej {target_name},"
    else:
        greeting = "Hej,"

    # 3. The Pitch (ROT Focused)
    body = f"""
{greeting}


Jag heter Vilmer, är 16 år och kodar AI-lösningar för byggbolag.

Jag vet hur mycket tid som försvinner på admin: tidrapportering, ROT-ansökningar, fakturor och uppföljning.
Därför har jag byggt Frost Bygg – ett system som samlar allt i ett och automatiserar det som annars görs manuellt.

Med Frost Bygg kan du:
– skicka fakturor och få ROT-ansökan skapad automatiskt till Skatteverket
– rapportera tid enkelt (även utan täckning)
– få bättre koll på projekt, timmar och ekonomi

Jag lanserar den 1 februari och söker 3 testpiloter.
Testet är gratis och målet är att spara minst 2 timmar admin per vecka.

Värt ett 5 minuters samtal?

Mvh  
Vilmer  
Frost Bygg  
0765622692  

Svara "nej" om du inte vill höra från mig igen.
"""

    # 4. Technical Send
    msg = MIMEMultipart()
    msg['From'] = my_email
    msg['To'] = target_email
    msg['Subject'] = subject
    msg.attach(MIMEText(body, 'plain'))

    try:
        server = smtplib.SMTP(smtp_server, smtp_port)
        server.starttls()
        server.login(my_email, my_password)
        text = msg.as_string()
        server.sendmail(my_email, target_email, text)
        server.quit()
        print(f"   ✅ SENT to {target_name or 'Unknown'} at {company_display} ({target_email})")
        return True
    except Exception as e:
        print(f"   ❌ FAILED {target_email}: {e}")
        return False

def main():
    """Main function with CLI arguments."""
    parser = argparse.ArgumentParser(
        description='Mail Blaster - Send personalized emails to leads',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Send to ready_to_send.csv (default)
  python mail_blaster.py
  
  # Send to custom file
  python mail_blaster.py --input enriched_leads.csv
  
  # Filter by minimum AI score
  python mail_blaster.py --min-score 70
  
  # Dry run (don't actually send)
  python mail_blaster.py --dry-run
        """
    )
    
    parser.add_argument(
        '--input',
        default='ready_to_send.csv',
        help='Input CSV file with leads (default: ready_to_send.csv)'
    )
    
    parser.add_argument(
        '--min-score',
        type=int,
        default=0,
        help='Minimum AI score to send to (0-100, default: 0 = send to all)'
    )
    
    parser.add_argument(
        '--max-emails',
        type=int,
        help='Maximum number of emails to send'
    )
    
    parser.add_argument(
        '--delay',
        type=int,
        default=120,
        help='Delay between emails in seconds (default: 120)'
    )
    
    parser.add_argument(
        '--dry-run',
        action='store_true',
        help='Dry run: show what would be sent without actually sending'
    )
    
    args = parser.parse_args()
    
    # Load config
    config = get_config()
    
    print("="*70)
    print("🚀 MAIL BLASTER")
    print("="*70)
    print(f"Input file: {args.input}")
    print(f"Min AI score: {args.min_score}")
    print(f"Delay: {args.delay}s between emails")
    if args.dry_run:
        print("⚠️ DRY RUN MODE - No emails will be sent")
    print("="*70 + "\n")
    
    try:
        with open(args.input, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            
            count = 0
            skipped = 0
            
            for row in reader:
                # Extract data (handle both old and new CSV formats)
                email = row.get('Email') or row.get('email', '')
                name = row.get('Contact Name') or row.get('name', '')
                company = row.get('Company') or row.get('company', '')
                website = row.get('Website') or row.get('website', '')
                ai_score = row.get('AI Score', '')
                title = row.get('Contact Title', '')
                is_decision_maker = row.get('Is Decision Maker', '')
                
                # Safety Check
                if not email or '@' not in email:
                    continue
                
                # AI score filter
                if ai_score and args.min_score > 0:
                    try:
                        score = float(ai_score)
                        if score < args.min_score:
                            skipped += 1
                            print(f"   ⏭️ SKIPPED: {email} (score: {score} < {args.min_score})")
                            continue
                    except:
                        pass
                
                # Show lead info
                print(f"\n📧 Lead #{count + 1}:")
                print(f"   Name: {name or 'Unknown'}")
                print(f"   Title: {title or 'Unknown'}")
                print(f"   Email: {email}")
                print(f"   Company: {company or 'Unknown'}")
                if ai_score:
                    print(f"   AI Score: {ai_score}/100")
                if is_decision_maker:
                    print(f"   Decision Maker: {is_decision_maker}")
                
                # Max emails check
                if args.max_emails and count >= args.max_emails:
                    print(f"\n⚠️ Reached max emails limit ({args.max_emails})")
                    break
                
                # Send or dry run
                if args.dry_run:
                    print(f"   [DRY RUN] Would send to {email}")
                    count += 1
                else:
                    success = send_email(email, name, company, website, config)
                    
                    if success:
                        count += 1
                        # Wait between emails to avoid spam filters
                        if count < (args.max_emails or float('inf')):
                            print(f"   ⏳ Cooling down for {args.delay} seconds...")
                            time.sleep(args.delay)
            
            print("\n" + "="*70)
            print(f"✅ COMPLETE!")
            print(f"   Sent: {count} emails")
            if skipped:
                print(f"   Skipped: {skipped} (below score threshold)")
            print("="*70)
    
    except FileNotFoundError:
        print(f"❌ Error: File not found: {args.input}")
    except KeyboardInterrupt:
        print("\n\n⚠️ Interrupted by user")
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()