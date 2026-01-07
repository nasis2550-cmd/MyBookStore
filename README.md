# ร้านหนังสือนนทบุรี — Bookstore Recommendation Site

Interactive bookstore discovery site for Nonthaburi Province, Thailand. Recently redesigned with a parchment / bookstore aesthetic, advanced card layout, unified filtering, and global comment support.

## Features

- 🪵 **Bookstore Theme** — Parchment background, ink-like typography (`body.bookstore` class)
- 🗂️ **Unified Filter Bar** — Single horizontal bar grouping category and size filters
- 🧩 **Advanced Card Grid** — Dense CSS Grid with adaptive wide/tall/featured variations
- ✨ **Subtle Animations** — Intersection fade/slide, glass + neumorphism depth, optional shimmer
- 🔍 **Real-time Search & Filter** — Debounced search across name, books, location
- 🧑‍💼 **Admin Add/Edit Console** — Dedicated `add_bookstore.html` & `edit_bookstore.html` flows with location autofill, upload preview, and manager-key security.
- 🖼️ **Sharp Image Pipeline** — `/api/bookstores/upload` resizes every upload (lg/md/sm WebP) so cards always have responsive thumbnails.
- 🏷️ **Category & Size Filters** — Buttons toggle active state; summary auto-updates
- 💬 **Per‑Store & Global Comments** — Post comments tied to a store or mark as “ทั่วไป” (global)
- 🔐 **Unified SQLite Auth** — Users + sessions stored centrally in `website.db`
- 📝 **Login Auditing** — All login attempts recorded in `login_events` (admin viewable)
- �🗺️ **Google Maps Integration** — Shows store markers; nearby lookup
- 📍 **Nearby Search** — Geolocation radius query
- 🧭 **Image Alias Mapping** — Multiple branch names can share images
- ♻️ **Local Fallback Data** — Renders even if API unreachable
- 📱 **Responsive Layout** — Mobile-friendly adaptive grid

## Setup & Run (SQLite + Flask)

### 1. Install Dependencies

```powershell
cd "C:\Users\OS\OneDrive\เอกสาร\project"

# (Optional) Create a virtual environment
py -3 -m venv .venv
.venv\Scripts\Activate.ps1

# Install dependencies
pip install -r requirements.txt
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
├── app.py                 # Flask backend (serves pages & APIs; SQLite auth/comments)
├── website.db             # SQLite database (auto-created)
├── project/
│   ├── app.py             # Duplicate entry point kept in sync
│   └── schema.sql         # SQLite schema (users, comments, posts)
├── data/
│   ├── bookstores.json    # Store data (extended on client if needed)
│   └── comments.json      # Legacy comments file (auto-migrated to SQLite on first run)
├── images/                # Store images / shared aliases
├── requirements.txt       # Python dependencies
└── README.md              # Documentation
```

## API Endpoints (Node/Express SQLite)

The Node server (`server_sqlite.js`) now owns auth + comments; Flask portion remains for legacy page serving.

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/` | GET | Serve home.html |
| `/home` | GET | Serve home.html |
| `/api/bookstores` | GET | Get all bookstores (JSON array) |
| `/api/bookstores` | POST | Create a new bookstore (requires name + lat/lng; auto provisions session) |
| `/api/bookstores/:id` | PUT | Update a bookstore (requires admin session or `x-manager-key`) |
| `/api/bookstores/:id` | DELETE | Remove a bookstore (manager key) |
| `/api/comments` | GET | Get comments (JOIN users + shops). Params: `shop_id=<id>` or `store=<legacy name>` |
| `/api/comments` | POST | Create comment (requires login). Preferred body: `{shop_id, text}`. Legacy fallback: `{store, text}` |
| (Updated) `/api/comments` | POST | Now also accepts `{content, shop_id}` or `{content, store}`; server stores `store_name` if shop not resolved |
- Comments Table Extensions: Columns `store_name` (textual fallback) and `page_id` (optional context) added; frontend maps store name to `shop_id` when possible, else preserves original name.
| `/api/shops` | GET | Get all ingested shops (normalized) |
| `/api/shops/<id>` | GET | Get one shop + its comments |
| `/api/me` | GET | Current session user (401 if not logged in) |
| `/api/register` | POST | Register `{username, email, password}` (creates session) |
| `/api/login` | POST | Login `{username | email, password}` (audited; returns `email_verified`) |
| `/api/logout` | POST | Logout (clears session) |
| `/api/admin/login-events` | GET | Admin only: audit login attempts (`?username=&limit=`) |
| `/api/verify-email?token=` | GET | Verify email using token |
| `/api/resend-verification` | POST | Generate new token if not verified |
| `/api/admin/pending-verifications` | GET | Admin only: list unverified users + active tokens |
- Email Verification Flow: On register, server issues `verification_token` (24h). Call `/api/verify-email?token=...` to activate; `email_verified` then true. Resend via `/api/resend-verification`.
 - Email Verification Flow: On register, server issues `verification_token` (24h). Login while unverified will auto-create a token if missing. Verify via `/api/verify-email?token=...`; resend via `/api/resend-verification`; admins can list pending via `/api/admin/pending-verifications`.
 - Email Verification & Login Markers: Each successful login writes a "used" marker row into `email_verifications` (token prefixed with `login_`) so the table reflects activity. Unverified users still get a pending token (expires 24h) plus the marker row.
| `/api/bookstores/nearby` | GET | Find nearby stores; params: `lat`, `lng`, `radius` (km) |
| `/api/bookstores/upload` | POST | Upload image via `multipart/form-data` (`image` field). Returns original + lg/md/sm variants |
| `/api/bookstores/<name>/dominant-type` | GET | Get dominant book type for a store |

### Admin workflow & manager key

- `add_bookstore.html` — Use this page to register new shops. The form captures contact info, tags, precise coordinates, and pushes images through the upload endpoint. Location autofill uses `navigator.geolocation` and shows status inline.
- `edit_bookstore.html` — Select an existing shop, paste the manager key, tweak any field, optionally upload a new hero image, then submit. The manager key is stored in `sessionStorage` so you only paste it once per browser session.
- `MANAGER_KEY` env var — Set `MANAGER_KEY=my-secret` before launching `server_sqlite.js` to override the default `dev-manager`. Every `PUT`/`DELETE` must include this key via the header `x-manager-key` (the edit form sets it automatically).
- Image health — After upload the backend stores files in `images/uploads/` and creates `-lg`, `-md`, `-sm` WebP variants. Cards prefer `image_url` (medium) and fall back to the thumbnail if the main image fails.
- Quick DB sanity check — Open `sqlite_viewer.html`, point it at `website.db`, inspect the `shops` table to confirm new rows/columns. The schema is also documented in `schema_website.sql`.

### Example: Register + Login + Create Comment

```javascript
// Register (once)
await fetch('/api/register', {
  method: 'POST', headers: {'Content-Type':'application/json'},
  body: JSON.stringify({ username:'BookLover', email:'you@example.com', password:'secret123' })
});

// Or login (later)
await fetch('/api/login', {
  method: 'POST', headers: {'Content-Type':'application/json'},
  body: JSON.stringify({ user:'you@example.com', password:'secret123' })
});

// Create a comment (server session required) using shop_id
await fetch('/api/comments', {
  method: 'POST', headers: {'Content-Type':'application/json'},
  body: JSON.stringify({ shop_id: 1, text:'ร้านดีมาก มีหนังสือเยอะ!' })
});
```

Notes:
- Offline localStorage comment fallback removed – comments are server‑only now.
- Login attempts (success & failure) are written to `login_events` for security review.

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

### comments.json (Legacy)

Legacy JSON comments (if present) are migrated into SQLite automatically on first run.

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

## Database & Migration

- Primary file: `website.db`.
- Schema (`schema_website.sql`) includes: `users`, `shops`, `comments`, `login_events`.
- Migrations in `website_db.js` ensure columns/tables exist if schema lags.
- `login_events` captures: `user_id`, `username`, `success`, `ip`, `user_agent`, `created_at`.
- Legacy JSON (`data/comments.json`) may still import on first Python backend run (optional).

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

### Upload ผ่านแล้วแต่รูปไม่โชว์

**Solution**: ตรวจว่า server รันผ่าน `node server_sqlite.js` (จำเป็นสำหรับ `/api/bookstores/upload`), และหน้าแอดมินเรียกใช้ผ่าน `http://localhost:<port>/add_bookstore.html` ไม่ใช่ไฟล์ระบบ (`file:///`). หลังอัปโหลด ไฟล์ต้องอยู่ใน `images/uploads`. ถ้า URL ที่บันทึกขึ้นต้นด้วย `C:\` หรือ `./`, ให้ลบแล้วอัปโหลดใหม่เพื่อให้เหลือ path แบบ `images/uploads/...`.

### 403 "Manager key required"

**Solution**: ตั้งตัวแปรสภาพแวดล้อม `MANAGER_KEY` แล้วรีสตาร์ตเซิร์ฟเวอร์ (เริ่มต้นคือ `dev-manager`). ใน `edit_bookstore.html` กรอกคีย์ในช่อง Manager Key หน้าฟอร์มจะส่ง `x-manager-key` ให้โดยอัตโนมัติ. ถ้าเรียก API ผ่าน Postman/CLI ให้ใส่ header เดียวกันหรือส่ง `manager_key` ใน body/query.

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

## GitHub Desktop — How to Commit & Push

1. Open the project folder in GitHub Desktop.
2. Click “Changes” to see modified files (e.g., `app.py`, `project/schema.sql`, `README.md`).
3. Enter a commit message, e.g., `feat(auth): add SQLite users/comments with sessions`.
4. Click “Commit to main”.
5. Click “Push origin” to upload changes to GitHub.

## Test the System (Step-by-Step)

1. Start the server: `py -3 app.py`
2. Open `http://localhost:5000/login_red.html` and:
  - Sign up (client-side) OR call the server `/api/register` from DevTools to create a real account.
  - Login (the page first tries server `/api/login`; if not found, it falls back to local storage).
3. Go to `http://localhost:5000/Comment.html`:
  - Try posting a comment. If logged in (server), it stores in SQLite; otherwise the page will save offline and still display.
4. Verify via API:
  - `GET /api/comments` returns joined rows: `[{ id, store, text, user, ts }, ...]`.
5. Optional: Delete a comment from the list (UI calls `DELETE /api/comments/:id`).

Quality Gates Summary:
- Build: PASS (auth + audit integrated)
- Lint/Typecheck: N/A
- Tests: PENDING (recommend adding auth & comment route tests)

## Recent Changes

- Added bookstore parchment theme (`body.bookstore`).
- Introduced unified filter bar (category + size grouping).
- Removed localStorage comment fallback (strict server persistence)
- Added login audit table `login_events` + admin endpoint

## Next Ideas

- Accessibility audit (aria labels on buttons, focus outlines, contrast checks)
- Lazy-load images or add responsive `srcset`.
- Add unit tests (auth, shop ingestion, comment posting with `shop_id`).
- Deprecate legacy bookstore JSON once all templates consume `/api/shops`.
- Add edit/delete constraints for comments (owner or admin only).
