# 🛡️ VERITAS AI

<p align="center">
  <img src="browser-extension/icons/icon128.png" alt="Veritas AI" width="128">
</p>

<p align="center">
  <strong>Real-time fact-checking for AI responses</strong>
</p>

<p align="center">
  <a href="#-features">Features</a> •
  <a href="#-installation">Installation</a> •
  <a href="#-how-it-works">How It Works</a> •
  <a href="#-research">Research</a> •
  <a href="#-contributing">Contributing</a>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/License-MIT-yellow.svg" alt="License">
  <img src="https://img.shields.io/badge/Chrome-Extension-green.svg" alt="Chrome">
  <img src="https://img.shields.io/badge/Python-3.10+-blue.svg" alt="Python">
  <img src="https://img.shields.io/badge/No_Backend-Required-purple.svg" alt="Standalone">
</p>

---

## 🎯 What is Veritas AI?

**Veritas AI** is a browser extension that fact-checks AI responses in real-time. It detects claims in ChatGPT, Claude, Gemini, and other AI assistants, then verifies them against Wikipedia and Wikidata.

### The Problem
AI models confidently state incorrect information (hallucinations). This is dangerous because:
- Users trust AI responses
- Errors spread as misinformation
- No easy way to verify claims

### The Solution
Veritas AI highlights claims directly in AI responses:
- ✅ **Green** = Verified by Wikipedia/Wikidata
- ❌ **Red** = Incorrect (with correction on hover)
- ⚠️ **Yellow** = Unable to verify

---

## ✨ Features

| Feature | Description |
|---------|-------------|
| 🔍 **Live Verification** | Checks claims as AI responses appear |
| 🎨 **Inline Highlights** | Color-coded highlights in the response |
| 📊 **Stats Dashboard** | Track verified vs false claims |
| 🌐 **Multi-Platform** | Works on ChatGPT, Claude, Gemini, Perplexity, Copilot |
| 🔒 **Privacy First** | No data collection, all local processing |
| ⚡ **No Backend** | Works completely standalone |

---

## 📥 Installation

### Browser Extension (Recommended)

1. **Download the Extension**
   ```bash
   # Clone the repo
   git clone https://github.com/subash120305/veritas-ai.git
   
   # Or download ZIP from Releases
   ```

2. **Load in Chrome**
   - Go to `chrome://extensions/`
   - Enable "Developer mode" (toggle in top right)
   - Click "Load unpacked"
   - Select the `browser-extension` folder

3. **Start Using!**
   - Open ChatGPT, Claude, or Gemini
   - Watch Veritas highlight claims in real-time

### Research Project (Python)

```bash
# Clone the repo
git clone https://github.com/subash120305/veritas-ai.git
cd veritas-ai

# Create virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Run CLI
python main.py --demo

# Or run web interface
streamlit run webapp/app.py
```

---

## 🔧 How It Works

```
AI Response → Claim Extraction → Verification APIs → Inline Highlights
                    ↓
              Pattern Matching
              • Numbers & Stats (e.g., "2.1 million")
              • Dates & Years (e.g., "founded in 1998")
              • Named Entities (e.g., "Eiffel Tower")
              • Relationships (e.g., "capital of France")
                    ↓
              Wikipedia REST API
              Wikidata SPARQL Endpoint
              Wolfram Alpha (optional)
                    ↓
              ✓ Verified (green)
              ✗ False (red + correction)
              ? Uncertain (yellow)
```

---

## 🌐 Supported Platforms

| Platform | Status |
|----------|--------|
| ChatGPT | ✅ Fully Supported |
| Claude | ✅ Fully Supported |
| Gemini | ✅ Fully Supported |
| Perplexity | ✅ Fully Supported |
| Microsoft Copilot | ✅ Fully Supported |
| Poe | ✅ Fully Supported |

---

## 🔬 Research

This project is based on research in **Neuro-Symbolic AI** and **Meta-Cognition**:

- **Meta-Cognitive Neuro-Symbolic Agent** - A Python implementation combining LLM reasoning with symbolic verification and self-correction
- **Semantic Uncertainty** - Measuring LLM confidence
- **Knowledge Graphs** - Leveraging Wikipedia and Wikidata

See the `src/` folder for the full research implementation.

### Key Papers
- Garcez & Lamb (2020) - "Neurosymbolic AI: The 3rd Wave"
- Shinn et al. (2023) - "Reflexion: Language Agents with Verbal Reinforcement"
- Kuhn et al. (2023) - "Semantic Uncertainty for LLMs"

---

## 📁 Project Structure

```
veritas-ai/
├── browser-extension/    # Chrome extension (standalone)
│   ├── manifest.json
│   ├── src/
│   │   ├── content.js    # AI response detection
│   │   ├── background.js # API calls
│   │   ├── popup.html/js # Extension popup
│   │   └── styles.css    # Neon Terminal design
│   └── icons/
│
├── landing-page/         # Vercel-ready website
│   ├── index.html
│   ├── css/styles.css
│   └── js/main.js
│
├── src/                  # Python research project
│   ├── agent.py          # Main orchestrator
│   ├── neural/           # LLM interface
│   ├── symbolic/         # Logic engine
│   └── metacognitive/    # Self-correction
│
├── webapp/               # Streamlit web interface
├── tests/                # Comprehensive tests
└── main.py               # CLI entry point
```

---

## 🧪 Testing

```bash
# Run all tests
python -m pytest tests/ -v

# Expected: 24 passed ✅
```

---

## 🎨 Design: "Neon Terminal"

Unique color palette (NOT typical AI blue/purple):

| Color | Hex | Usage |
|-------|-----|-------|
| Deep Charcoal | `#1a1a1a` | Background |
| Electric Coral | `#ff6b6b` | False claims, primary accent |
| Lime | `#c3f73a` | Verified claims |
| Gold | `#ffd93d` | Uncertain claims |
| Mint | `#4ecdc4` | Loading states |

---

## 🚀 Deployment

### Landing Page (Vercel)

```bash
cd landing-page
npx vercel --prod
```

Or drag-and-drop the `landing-page` folder to [vercel.com](https://vercel.com).

### Extension Release

See [RELEASE.md](RELEASE.md) for creating Chrome Web Store releases.

---

## 🤝 Contributing

Contributions are welcome!

1. Fork the repository
2. Create a feature branch: `git checkout -b feature/amazing-feature`
3. Commit changes: `git commit -m 'Add amazing feature'`
4. Push: `git push origin feature/amazing-feature`
5. Open a Pull Request

---

## 📝 License

MIT License - see [LICENSE](LICENSE) for details.

---

## 🙏 Acknowledgments

- [Wikipedia](https://www.wikipedia.org/) for the knowledge base
- [Wikidata](https://www.wikidata.org/) for structured data
- [Ollama](https://ollama.ai/) for local LLM inference

---

<p align="center">
  Made with ❤️ by <a href="https://github.com/subash120305">Subash</a>
</p>

<p align="center">
  <a href="https://github.com/subash120305/veritas-ai">⭐ Star this repo if you find it useful!</a>
</p>
