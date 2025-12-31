# VERITAS AI - Landing Page

A stunning landing page for the Veritas AI browser extension.

## 🚀 Deploy to Vercel

### Option 1: One-Click Deploy

[![Deploy with Vercel](https://vercel.com/button)](https://vercel.com/new/clone?repository-url=https://github.com/your-username/veritas-ai)

### Option 2: Manual Deploy

1. **Install Vercel CLI**
   ```bash
   npm install -g vercel
   ```

2. **Navigate to landing page folder**
   ```bash
   cd landing-page
   ```

3. **Deploy**
   ```bash
   vercel
   ```

4. **Production Deploy**
   ```bash
   vercel --prod
   ```

## 📁 Structure

```
landing-page/
├── index.html       # Main page
├── vercel.json      # Vercel config
├── css/
│   └── styles.css   # Neon Terminal design
├── js/
│   └── main.js      # Animations & effects
└── assets/
    └── favicon.svg  # Site icon
```

## 🎨 Customization

### Update Links

1. Open `index.html`
2. Replace `your-username` with your GitHub username
3. Update download link to your release URL

### Colors

All colors are defined in `css/styles.css` under `:root`:

```css
--coral: #ff6b6b;     /* Primary accent */
--lime: #c3f73a;      /* Success/Verified */
--gold: #ffd93d;      /* Warning/Uncertain */
--mint: #4ecdc4;      /* Info/Loading */
```

## 🔧 Local Development

Just open `index.html` in a browser - no build step required!

Or use a local server:
```bash
python -m http.server 8000
# Or
npx serve
```

## 📱 Responsive

The page is fully responsive:
- Desktop (1200px+)
- Tablet (768px - 1024px)
- Mobile (< 768px)
