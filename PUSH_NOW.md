# Push to GitHub - Quick Instructions

## Step 1: Create Repository on GitHub

1. **Go to**: https://github.com/new
2. **Repository name**: `lead-generator`
3. **Description** (optional): "Advanced AI-powered lead generation system for Swedish construction companies"
4. **Visibility**: Choose Public or Private
5. **IMPORTANT**: Do NOT check "Add a README file" (we already have one)
6. **Click**: "Create repository"

## Step 2: Push Your Code

Once the repository is created, run:

```bash
git push -u origin main
```

Or use the helper script:

```bash
./push_to_github.sh https://github.com/YOUR_USERNAME/lead-generator.git
```

(Replace YOUR_USERNAME with your actual GitHub username)

## Step 3: Clone on Other Device

After pushing, you can clone it on your other device with:

```bash
git clone https://github.com/YOUR_USERNAME/lead-generator.git
cd lead-generator
pip install -r requirements.txt
cp config.example.yaml config.yaml
# Edit config.yaml with your API keys
```

---

**Current remote URL**: https://github.com/vilmerfrost/lead-generator.git

If your GitHub username is different, update it:
```bash
git remote set-url origin https://github.com/YOUR_USERNAME/lead-generator.git
```

