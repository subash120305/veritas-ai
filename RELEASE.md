# 📦 Release Guide

This guide covers how to create releases for the Veritas AI browser extension.

## 🏷️ Version Numbering

We use [Semantic Versioning](https://semver.org/):
- **MAJOR.MINOR.PATCH** (e.g., 1.0.0)
- **MAJOR**: Breaking changes
- **MINOR**: New features (backward compatible)
- **PATCH**: Bug fixes

## 📋 Pre-Release Checklist

- [ ] All tests passing (`python -m pytest tests/ -v`)
- [ ] Update version in `browser-extension/manifest.json`
- [ ] Update version in `landing-page/index.html` footer
- [ ] Update CHANGELOG.md
- [ ] Test extension manually on all platforms

## 🚀 Creating a Release

### 1. Update Version Numbers

```bash
# In browser-extension/manifest.json
{
  "version": "1.0.1",  # Update this
  ...
}
```

### 2. Create Extension ZIP

```bash
cd browser-extension

# Create ZIP (excluding unnecessary files)
zip -r ../veritas-ai-extension-v1.0.1.zip . \
  -x "*.DS_Store" \
  -x "*.git*"

# Verify contents
unzip -l ../veritas-ai-extension-v1.0.1.zip
```

### 3. Git Tag and Push

```bash
# Commit changes
git add .
git commit -m "Release v1.0.1"

# Create annotated tag
git tag -a v1.0.1 -m "Release v1.0.1 - Bug fixes"

# Push with tags
git push origin main --tags
```

### 4. GitHub Release

1. Go to **Releases** → **Create a new release**
2. Choose tag: `v1.0.1`
3. Title: `Veritas AI v1.0.1`
4. Description: Copy from CHANGELOG
5. Attach: `veritas-ai-extension-v1.0.1.zip`
6. Publish release

## 🛒 Chrome Web Store (Future)

### Prepare for Submission

1. **Create Screenshots** (1280x800 recommended)
   - Extension popup
   - Inline highlights on ChatGPT
   - Verification panel

2. **Create Promotional Images**
   - Small tile: 440x280
   - Large tile: 920x680
   - Marquee: 1400x560

3. **Write Store Listing**
   ```
   Title: Veritas AI - Fact-Check AI Responses
   Short Description (132 chars max):
   Real-time fact-checking for ChatGPT, Claude & Gemini. 
   Highlights verified and false claims using Wikipedia.
   ```

4. **Privacy Policy URL**
   - Host on your landing page or GitHub
   - Link: `https://your-vercel-url.vercel.app/privacy`

### Submit to Chrome Web Store

1. Go to [Chrome Developer Dashboard](https://chrome.google.com/webstore/devconsole)
2. Pay one-time $5 developer fee
3. Upload ZIP
4. Fill in store listing
5. Submit for review (takes 1-3 days)

## 📝 CHANGELOG Template

```markdown
# Changelog

## [1.0.1] - 2024-12-31

### Fixed
- Fixed claim extraction regex for dates
- Improved tooltip positioning

### Changed
- Updated Wikipedia API error handling

## [1.0.0] - 2024-12-31

### Added
- Initial release
- Support for ChatGPT, Claude, Gemini, Perplexity, Copilot
- Wikipedia and Wikidata verification
- Inline highlights
- Stats dashboard
```

## 🔄 Automated Releases (Optional)

Add this GitHub Action (`.github/workflows/release.yml`):

```yaml
name: Release Extension

on:
  push:
    tags:
      - 'v*'

jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      
      - name: Create Extension ZIP
        run: |
          cd browser-extension
          zip -r ../veritas-ai-extension-${{ github.ref_name }}.zip . -x "*.DS_Store"
      
      - name: Create Release
        uses: softprops/action-gh-release@v1
        with:
          files: veritas-ai-extension-${{ github.ref_name }}.zip
        env:
          GITHUB_TOKEN: ${{ secrets.GITHUB_TOKEN }}
```

## 📞 Support

For issues:
- Open a [GitHub Issue](https://github.com/subash120305/veritas-ai/issues)
- Tag with `bug`, `feature`, or `question`
