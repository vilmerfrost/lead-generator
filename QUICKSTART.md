# Quick Start Guide

Get up and running in 5 minutes!

## 1. Install Dependencies

```bash
pip install -r requirements.txt
```

## 2. Configure

Copy the example config and edit it:

```bash
cp config.example.yaml config.yaml
```

Edit `config.yaml` and add:
- Your Gmail address and App Password
- Your Gemini API key (recommended - free tier available)

### Getting Gmail App Password
1. Enable 2-Step Verification: https://myaccount.google.com/security
2. Generate App Password: https://myaccount.google.com/apppasswords
3. Copy the 16-character password to config.yaml

### Getting Gemini API Key (Recommended - Free!)
1. Visit: https://makersuite.google.com/app/apikey
2. Create API key (free tier: 60 requests/minute)
3. Copy to config.yaml under `api_keys.gemini`

**Alternative: OpenAI or Groq**
- OpenAI: https://platform.openai.com/api-keys (set `provider: openai`)
- Groq: https://console.groq.com/keys (set `provider: groq`)

## 3. Run Your First Lead Search

### Option A: Search by Industry (Recommended for first time)

```bash
python advanced_hunter.py --mode industry --industry "bygg" --region "Gävleborg" --limit 5
```

This will:
- Find 5 construction companies in Gävleborg
- Scrape their websites for contacts
- Get company data from Allabolag
- Search LinkedIn for decision makers
- Validate emails
- Score each lead with AI
- Save to `enriched_leads.csv`

### Option B: Research Specific Companies

Create `companies.txt`:
```
hb-bygg.se
nbibygg.se
```

Run:
```bash
python advanced_hunter.py --mode deep --input companies.txt
```

## 4. Filter Top Leads

```bash
python filter_leads.py --min-score 70 --max-leads 5
```

This creates `ready_to_send.csv` with your top 5 leads.

## 5. Send Emails

First, do a dry run to test:
```bash
python mail_blaster.py --dry-run
```

When ready, send for real:
```bash
python mail_blaster.py
```

## 📊 Expected Output

After running the industry search, you'll get `enriched_leads.csv` with data like:

| Company | Employees | Contact Name | Email | AI Score | Is Decision Maker |
|---------|-----------|--------------|-------|----------|-------------------|
| HB Bygg | 15 | Annelie | annelie@hb-bygg.se | 87 | True |
| NBI Bygg | 8 | - | info@nbibygg.se | 65 | False |

## 💡 Pro Tips

1. **Start small**: Use `--limit 5` first to test
2. **Check AI scores**: 70+ = high quality, 60-69 = medium, <60 = low
3. **Personalize emails**: Edit the email template in `mail_blaster.py`
4. **Be patient**: Full enrichment takes ~30-60 seconds per company
5. **Respect rate limits**: Don't scrape too aggressively

## 🐛 Common Issues

**"No API key found"**
- Add Gemini key to `config.yaml` under `api_keys.gemini`
- Get free key: https://makersuite.google.com/app/apikey

**"Email sending failed"**
- Check Gmail App Password
- Ensure 2-Step Verification is enabled

**"No companies found"**
- Try different search terms
- Check your internet connection
- Allabolag might be temporarily unavailable

## 📚 Next Steps

- Read the full [README.md](README.md) for all features
- Customize email template in `mail_blaster.py`
- Adjust filters in `config.yaml`
- Explore other modes: `--mode urls` or `--mode deep`

## 🎯 Recommended First Workflow

```bash
# 1. Find 10 companies
python advanced_hunter.py --mode industry --industry "bygg" --region "Gävleborg" --limit 10

# 2. Filter to top 5 decision makers
python filter_leads.py --min-score 75 --max-leads 5

# 3. Review ready_to_send.csv manually

# 4. Test email sending (dry run)
python mail_blaster.py --dry-run

# 5. Send real emails
python mail_blaster.py
```

Good luck! 🚀

