#!/bin/bash
# Script to push to GitHub
# Usage: ./push_to_github.sh <github-repo-url>
# Example: ./push_to_github.sh https://github.com/yourusername/lead-generator.git

if [ -z "$1" ]; then
    echo "❌ Error: Please provide GitHub repository URL"
    echo ""
    echo "Usage: ./push_to_github.sh <github-repo-url>"
    echo "Example: ./push_to_github.sh https://github.com/yourusername/lead-generator.git"
    echo ""
    echo "To create a new repo:"
    echo "1. Go to https://github.com/new"
    echo "2. Create repository (don't initialize with README)"
    echo "3. Copy the repository URL"
    echo "4. Run this script with the URL"
    exit 1
fi

REPO_URL=$1

echo "🚀 Pushing to GitHub..."
echo "Repository: $REPO_URL"
echo ""

# Add remote
echo "📡 Adding remote..."
git remote add origin "$REPO_URL" 2>/dev/null || git remote set-url origin "$REPO_URL"

# Push to GitHub
echo "⬆️  Pushing code..."
git push -u origin main

if [ $? -eq 0 ]; then
    echo ""
    echo "✅ Successfully pushed to GitHub!"
    echo "📦 You can now clone it on other devices with:"
    echo "   git clone $REPO_URL"
else
    echo ""
    echo "❌ Push failed. Common issues:"
    echo "   - Repository doesn't exist (create it first)"
    echo "   - Authentication required (use GitHub CLI or SSH keys)"
    echo "   - Wrong repository URL"
    echo ""
    echo "💡 Tip: If you need to authenticate, use:"
    echo "   gh auth login  (if GitHub CLI is installed)"
    echo "   Or set up SSH keys: https://docs.github.com/en/authentication"
fi

