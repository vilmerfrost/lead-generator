# Advanced Lead Generation System

A powerful, AI-enhanced lead generation and outreach system for finding and contacting decision makers at Swedish construction companies.

## 🚀 Features

### Multi-Source Data Collection
- **Website Scraping**: Extract emails, phones, and contacts from company websites
- **Allabolag Integration**: Get official company data (employees, revenue, org number)
- **LinkedIn Search**: Find decision makers and their profiles
- **Email Validation**: Verify emails with DNS checks and optional API validation
- **AI Scoring**: AI analyzes and scores each lead (0-100) - supports OpenAI, Google Gemini, or Groq

### Smart Filtering
- Filter by company size (employees)
- Filter by industry
- Filter by AI quality score
- Prioritize decision makers
- Prefer personal emails over generic info@

### Automated Outreach
- Personalized email sending
- Smart rate limiting
- Support for enriched lead data
- Dry-run mode for testing

## 📋 Requirements

- Python 3.8+
- AI API key (Google Gemini recommended - free tier available, or OpenAI/Groq)
- Gmail account with App Password (for sending emails)

## ⚙️ Setup

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure

Edit `config.yaml`:

```yaml
email:
  sender: your-email@gmail.com
  password: your-app-password  # Gmail App Password
  
api_keys:
  gemini: your-api-key  # Google Gemini (recommended - free tier)
  # openai: sk-...  # Optional: OpenAI API key
  # groq: your-key  # Optional: Groq API key (faster)

ai:
  provider: gemini  # Options: gemini, openai, groq
  model: gemini-pro
```

**Getting Gmail App Password:**
1. Go to Google Account settings
2. Security → 2-Step Verification
3. App passwords → Generate new
4. Use this password in config.yaml

**Getting Gemini API Key (Recommended - Free):**
1. Go to https://makersuite.google.com/app/apikey
2. Create API key (free tier: 60 requests/minute)
3. Add to config.yaml

**Alternative: OpenAI API Key:**
1. Go to platform.openai.com
2. API keys → Create new secret key
3. Add to config.yaml and set `provider: openai`

## 🎯 Usage

### Workflow 1: Find Companies by Industry

```bash
# Find construction companies in Gävleborg
python advanced_hunter.py --mode industry --industry "bygg" --region "Gävleborg"

# Output: enriched_leads.csv with all data
```

### Workflow 2: Deep Research on Known Companies

Create a file `companies.txt`:
```
hb-bygg.se
nbibygg.se
jkbygg.se
```

Run deep research:
```bash
python advanced_hunter.py --mode deep --input companies.txt
```

### Workflow 3: Process URLs Only

```bash
python advanced_hunter.py --mode urls --input websites.txt
```

### Filter Top Leads

```bash
# Get top 10 leads with AI score >= 70
python filter_leads.py --min-score 70 --max-leads 10

# Output: ready_to_send.csv
```

### Send Emails

```bash
# Send to filtered leads
python mail_blaster.py

# Or send to custom file with score filter
python mail_blaster.py --input enriched_leads.csv --min-score 80

# Dry run (test without sending)
python mail_blaster.py --dry-run
```

## 📁 File Structure

```
playground/
├── config.yaml                 # Configuration
├── requirements.txt            # Dependencies
├── README.md                   # This file
│
├── advanced_hunter.py          # Main lead generator (multi-mode)
├── lead_enricher.py            # Data enrichment orchestrator
├── filter_leads.py             # Filter and prioritize leads
├── mail_blaster.py             # Email sender
│
├── allabolag_scraper.py        # Allabolag.se scraper
├── enhanced_website_scraper.py # Website contact scraper
├── linkedin_scraper.py         # LinkedIn profile finder
├── email_validator.py          # Email validation
├── ai_lead_validator.py        # AI lead scoring
├── config_loader.py            # Config management
│
├── enriched_leads.csv          # Full enriched data (output)
└── ready_to_send.csv           # Filtered leads ready for email
```

## 📊 CSV Output Format

### enriched_leads.csv

Full data with all fields:

| Field | Description |
|-------|-------------|
| Company | Company name |
| Website | Company website |
| Org Number | Swedish organization number |
| Employees | Number of employees |
| Revenue | Company revenue |
| Industry | Industry/sector |
| Contact Name | Contact person name |
| Contact Title | Job title |
| Email | Email address |
| Email Valid | Email validation result |
| Email Score | Email quality score (0-100) |
| AI Score | Lead quality score (0-100) |
| Is Decision Maker | Boolean |
| Response Likelihood | low/medium/high |
| AI Reasoning | Why this score was given |

### ready_to_send.csv

Same format but filtered to top leads only.

## 🔧 Configuration Options

### config.yaml

```yaml
scraping:
  max_pages_per_site: 5          # Pages to scan per website
  request_timeout: 10             # Request timeout in seconds
  delay_between_requests: 2       # Polite delay

sources:
  enable_allabolag: true          # Use Allabolag data
  enable_linkedin: true           # Search LinkedIn
  enable_google: true             # Use Google search
  enable_email_validation: false  # Use Hunter.io (requires API key)

ai:
  provider: gemini                # Options: gemini, openai, groq
  model: gemini-pro               # Model name (gemini-pro, gpt-4o-mini, mixtral-8x7b-32768)
  validation_enabled: true        # Use AI validation
  min_lead_score: 60              # Minimum score to consider

filters:
  min_employees: 3                # Minimum company size
  max_employees: 50               # Maximum company size
  industries:                     # Target industries
    - bygg
    - entreprenad
    - ROT
```

## 🧪 Testing Individual Components

Test each scraper independently:

```bash
# Test Allabolag scraper
python allabolag_scraper.py

# Test website scraper
python enhanced_website_scraper.py

# Test LinkedIn scraper
python linkedin_scraper.py

# Test email validator
python email_validator.py

# Test AI validator (requires API key - Gemini/OpenAI/Groq)
python ai_lead_validator.py

# Test full enrichment
python lead_enricher.py
```

## 💡 Tips

### Finding Quality Leads

1. **Start with industry search** to discover companies
2. **Filter by AI score** (70+ = high quality)
3. **Prioritize decision makers** (VD, CEO, chef titles)
4. **Prefer personal emails** over generic info@

### Email Deliverability

1. **Wait 2-5 minutes between emails** (default: 2 min)
2. **Don't send >50 emails/day** from one address
3. **Personalize the email template** in mail_blaster.py
4. **Use dry-run** first to test: `--dry-run`

### Cost Optimization

- **Gemini**: Free tier (60 requests/minute) - Recommended!
- **Groq**: Free tier (14,400 requests/day) - Fastest option
- **OpenAI**: ~$0.01 per lead (GPT-4o-mini)
- Hunter.io: 50 free requests/month, then paid
- All other scraping is free

## 🐛 Troubleshooting

### "No API key found" or "AI validation disabled"
- Add your Gemini API key to `config.yaml` under `api_keys.gemini`
- Get free key: https://makersuite.google.com/app/apikey
- Or use OpenAI/Groq and set `provider: openai` or `provider: groq` in config

### "Email sending failed"
- Check Gmail App Password in config.yaml
- Ensure 2-Step Verification is enabled on Google account
- Check SMTP settings are correct

### "No companies found"
- Try broader search terms
- Check if Allabolag is accessible
- Try different regions

### Rate limiting / blocked
- Increase `delay_between_requests` in config.yaml
- Use VPN if blocked
- Consider paid APIs for production use

## 🚦 Ethical Usage

- Respect robots.txt
- Use reasonable delays between requests
- Don't send spam
- Include unsubscribe option in emails
- Follow GDPR guidelines
- Only contact business emails, not personal

## 📈 Roadmap

Future improvements:
- [ ] Email template system
- [ ] Follow-up automation
- [ ] Response tracking
- [ ] CRM integration
- [ ] Web UI
- [ ] Ratsit integration
- [ ] Phone validation

## 📄 License

MIT License - feel free to use and modify

## 🙋 Support

For issues or questions, check the code comments or create an issue.

---

Built by Vilmer Frost for Frost Bygg

