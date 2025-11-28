# ร้านหนังสือนนทบุรี — Bookstore Recommendation Site

Interactive bookstore discovery site for Nonthaburi Province, Thailand. Recently redesigned with a parchment / bookstore aesthetic, advanced card layout, unified filtering, and global comment support.

## Features

- 🪵 **Bookstore Theme** — Parchment background, ink-like typography (`body.bookstore` class)
- 🗂️ **Unified Filter Bar** — Single horizontal bar grouping category and size filters
- 🧩 **Advanced Card Grid** — Dense CSS Grid with adaptive wide/tall/featured variations
- ✨ **Subtle Animations** — Intersection fade/slide, glass + neumorphism depth, optional shimmer
- 🔍 **Real-time Search & Filter** — Debounced search across name, books, location
- 🏷️ **Category & Size Filters** — Buttons toggle active state; summary auto-updates
- 💬 **Per‑Store & Global Comments** — Post comments tied to a store or mark as “ทั่วไป” (global)
- 🗺️ **Google Maps Integration** — Shows store markers; nearby lookup
- 📍 **Nearby Search** — Geolocation radius query
- 🧭 **Image Alias Mapping** — Multiple branch names can share images
- ♻️ **Local Fallback Data** — Renders even if API unreachable
- 📱 **Responsive Layout** — Mobile-friendly adaptive grid

## Setup & Run

### 1. Install Dependencies

```powershell
cd "C:\Users\OS\OneDrive\เอกสาร\project"
py -3 -m pip install --user -r requirements.txt
```

Or, if you have a virtual environment:

```powershell
py -3 -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### 2. Run the Server

```powershell
py -3 app.py
```

Or with python command if py launcher is not available:

```powershell
python app.py
```

The server will start on **http://localhost:5000**

### 3. Open in Browser

Navigate to:

```
http://localhost:5000/home
```

Or simply:

```
http://localhost:5000
```

## Project Structure

```
project/
├── home.html              # Main page (hero, filter bar, store grid)
├── Comment.html           # Comments UI (store + global mode)
├── style.css              # Theme styles (bookstore + legacy), grid, animations
├── main.js                # Rendering, filtering, variation logic, comments
├── app.py                 # Flask backend (serves pages & APIs)
├── data/
│   ├── bookstores.json    # Store data (extended on client if needed)
│   └── comments.json      # Persistent comments storage
├── images/                # Store images / shared aliases
├── requirements.txt       # Python dependencies
└── README.md              # Documentation
```

## API Endpoints

All endpoints are served from the Flask backend:

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/` | GET | Serve home.html |
| `/home` | GET | Serve home.html |
| `/api/bookstores` | GET | Get all bookstores (JSON array) |
| `/api/comments` | GET | Get comments; param `store=<name>` filters by store |
| `/api/comments` | POST | Post new comment; body: `{store, user, text, ts}` |
| `/api/bookstores/nearby` | GET | Find nearby stores; params: `lat`, `lng`, `radius` (km) |
| `/api/bookstores/<name>/dominant-type` | GET | Get dominant book type for a store |

### Example: POST a Comment

```javascript
fetch('/api/comments', {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({
    store: 'SE-ED Book Store - Central Westgate',
    user: 'สมชาย',
    text: 'ร้านดีมาก มีหนังสือเยอะ!',
    ts: new Date().toISOString()
  })
})
```

## Configuration

### Google Maps API Key

The site uses a test Google Maps API key. **For production, replace it with your own:**

1. Get a key from [Google Cloud Console](https://console.cloud.google.com/)
2. Open `home.html` and find the line:

```html
<script src="https://maps.googleapis.com/maps/api/js?key=AIzaSyBGf_fqp0K88MfZ51RNeGBrqFUWLJ5VJHM&libraries=places" defer></script>
```

3. Replace `AIzaSyBGf_fqp0K88MfZ51RNeGBrqFUWLJ5VJHM` with your own API key

**Better practice:** Store the key in an environment variable:

```powershell
# In PowerShell:
$env:GOOGLE_MAPS_API_KEY = "YOUR_KEY_HERE"
```

Then update `home.html` to load from the environment (requires a small backend change).

## Data Files

### bookstores.json

Contains store metadata:

```json
[
  {
    "name": "SE-ED Book Store - Central Westgate",
    "category": "ทั่วไป",
    "books": "นิยาย, การพัฒนา, ธุรกิจ",
    "location": "เซ็นทรัล เวสต์เกต",
    "address": "VCH6+476 ตำบล เสาธงหิน...",
    "lat": 13.875,
    "lng": 100.408,
    "type": "ร้านหนังสือขนาดใหญ่",
    "phone": "02 194 2776",
    "hours": "10:00-22:00",
    "rating": 4.8
  },
  ...
]
```

### comments.json

Stores user comments in an array:

```json
[
  {
    "store": "SE-ED Book Store - Central Westgate",
    "user": "สมชาย",
    "text": "ร้านดีมากๆ",
    "ts": "2025-11-15T10:30:00.000Z"
  }
]
```

## Customization

- **Switch Theme**: Ensure `<body class="bookstore">` for parchment style. Remove the class to fall back to legacy (Christmas) styling.
- **Colors / Accents**: Edit bookstore theme variables section in `style.css` (`--paper-bg`, `--ink`, `--accent-grad`).
- **Filter Bar**: Modify the unified `.filter-bar` button set in `home.html`.
- **Card Variations**: Logic in `main.js` may assign classes `card--wide`, `card--tall`, `card--featured` based on rating or rules.
- **Exclude Featured Shine**: Update the exclusion set in `main.js` if you re-enable shine effects.
- **Add Stores**: Extend `data/bookstores.json` and optionally augment client fallback array.
- **Global Comments**: Toggle checkbox on `Comment.html` to post to `comments_global` key.
- **Image Aliases**: Update alias map in `main.js` so multiple branch names reuse images.

## Troubleshooting

### "Google Maps JavaScript API error: This page didn't load Google Maps correctly"

**Solution**: Replace the placeholder API key with your own (see Configuration above).

### "ไม่สามารถจัดการคอมเม้นต์ได้"

**Solution**: Ensure `data/comments.json` exists and is readable. Run the server in the project directory.

### Port 5000 already in use

**Solution**: Change the port in `app.py`:

```python
app.run(host='0.0.0.0', port=8080, debug=True)  # Use 8080 instead
```

### Commands not recognized (e.g., "The term 'py' is not recognized")

**Solution**: Ensure Python is installed and in your PATH, or use the full path:

```powershell
C:\Users\<YourUsername>\AppData\Local\Programs\Python\Python311\python.exe app.py
```

## Browser Support

- Chrome/Edge: Full support
- Firefox: Full support
- Safari: Full support
- Mobile browsers: Responsive design; some features (geolocation) may require HTTPS

## License & Attribution

Free to use for educational and personal projects. Customize as needed!

---

**Built with:** Flask (Python), HTML5, CSS3, JavaScript  
**Theme:** Bookstore parchment (legacy Christmas theme still present)  
**Data:** Sample & extended bookstores in Nonthaburi Province, Thailand

## Recent Changes

- Added bookstore parchment theme (`body.bookstore`).
- Introduced unified filter bar (category + size grouping).
- Implemented global comment mode (checkbox toggle) with `comments_global` storage key.
- Added new bookstores and image alias sharing for branch names.
- Added variation classes and exclusion list for featured shine effects.

## Next Ideas

- Accessibility audit (aria labels on buttons, focus outlines, contrast checks)
- Lazy-load images or add responsive `srcset`.
- Add unit tests for filtering logic.
- Backend endpoint for global comments to unify persistence.
