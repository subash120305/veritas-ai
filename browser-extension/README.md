# 🛡️ VERITAS AI - Browser Extension

**Real-time fact-checking for AI responses**

A browser extension that monitors ChatGPT, Claude, Gemini, and other AI assistants, automatically verifying claims against Wikipedia and Wikidata.

<p align="center">
  <img src="icons/icon128.png" alt="Veritas AI" width="128">
</p>

## ✨ Features

- **🔍 Automatic Claim Detection** - Extracts dates, numbers, facts from AI responses
- **✅ Live Verification** - Checks claims against Wikipedia & Wikidata
- **🎨 Inline Highlights** - Color-coded highlights directly in AI responses
- **📊 Stats Dashboard** - Track verified vs false claims
- **🌙 Unique Dark Theme** - Not your typical AI blue/purple

## 🎨 Design

The extension uses a unique **"Neon Terminal"** color palette:

| Color | Hex | Usage |
|-------|-----|-------|
| Deep Charcoal | `#1a1a1a` | Background |
| Electric Coral | `#ff6b6b` | False claims, accents |
| Lime | `#c3f73a` | Verified claims |
| Gold | `#ffd93d` | Uncertain claims |
| Mint | `#4ecdc4` | Loading, totals |

## 🚀 Installation

### Developer Mode (Recommended for now)

1. **Download/Clone this folder**
   ```bash
   cd meta-cognitive-nesy-agent/browser-extension
   ```

2. **Open Chrome Extensions**
   - Navigate to `chrome://extensions/`
   - Enable "Developer mode" (toggle in top right)

3. **Load Unpacked**
   - Click "Load unpacked"
   - Select the `browser-extension` folder

4. **Pin the Extension**
   - Click the puzzle icon in Chrome toolbar
   - Pin "Veritas AI"

## 🌐 Supported Platforms

| Platform | URL | Status |
|----------|-----|--------|
| ChatGPT | chat.openai.com | ✅ Supported |
| Claude | claude.ai | ✅ Supported |
| Gemini | gemini.google.com | ✅ Supported |
| Perplexity | perplexity.ai | ✅ Supported |
| Copilot | copilot.microsoft.com | ✅ Supported |

## 🔧 How It Works

```
AI Response → Claim Extraction → Verification APIs → Inline Highlights
                    ↓
              Pattern Matching
              • Numbers & Stats
              • Dates & Years  
              • Named Entities
              • Relationships
                    ↓
              Wikipedia API
              Wikidata SPARQL
                    ↓
              ✓ Verified (lime)
              ✗ False (coral)  
              ? Uncertain (gold)
```

## 📁 File Structure

```
browser-extension/
├── manifest.json         # Extension configuration
├── icons/
│   ├── icon16.png
│   ├── icon32.png
│   ├── icon48.png
│   └── icon128.png
└── src/
    ├── content.js        # Injected into AI pages
    ├── background.js     # Service worker for APIs
    ├── popup.html        # Extension popup UI
    ├── popup.js          # Popup logic
    └── styles.css        # Unique Neon Terminal theme
```

## ⚙️ Settings

Access via the extension popup:

- **Inline Highlights** - Show/hide highlights in AI responses
- **Auto-Check** - Automatically verify new responses
- **Show Panel** - Display floating verification panel

## 🧪 Testing

1. Open ChatGPT, Claude, or Gemini
2. Ask a factual question: "What is the population of Tokyo?"
3. Watch Veritas analyze the response
4. Check the floating panel for claim analysis

## 🔒 Privacy

- **No data collection** - All processing happens locally
- **No account required** - Works immediately
- **Only public APIs** - Wikipedia & Wikidata

## 🛠️ Development

```bash
# Make changes to source files
# Reload extension in chrome://extensions/

# Test on a specific platform
open https://chat.openai.com
```

## 🎯 Claim Types Detected

| Type | Example | API Used |
|------|---------|----------|
| Statistics | "2.1 million people" | Wikidata |
| Years | "founded in 1998" | Wikidata |
| Named Entities | "Albert Einstein" | Wikipedia |
| Relationships | "capital of France" | Wikidata |
| Comparisons | "larger than Paris" | Wikidata |

## 📋 Roadmap

- [ ] Firefox support
- [ ] Custom fact databases
- [ ] Export verification reports
- [ ] Confidence threshold settings
- [ ] Dark/light theme toggle

## 📝 License

MIT License - See LICENSE file

---

**Built as part of the Meta-Cognitive Neuro-Symbolic Agent project**
