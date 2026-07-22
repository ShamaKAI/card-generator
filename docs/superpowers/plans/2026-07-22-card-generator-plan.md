# Card Generator Platform — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a web-based card generation platform that renders user text onto 3:4 gradient cards with avatar branding, saves them by date, and allows browsing past cards.

**Architecture:** FastAPI backend with Pillow card rendering; single-page HTML frontend with vanilla JS; file-based storage under `data/YYYY-MM-DD/`. Deployed to Railway via GitHub push.

**Tech Stack:** Python 3.11+, FastAPI, uvicorn, Pillow, vanilla HTML/CSS/JS

## Global Constraints

- All project files go under `D:\WEB_building\Git---Railway\`
- Card dimensions: 600×800 (3:4 ratio)
- Avatar: `Cover.jpg` (exists at project root, 1232×1233)
- Brand name: "三两步"
- 8 gradient color palettes, randomly selected per card
- Text parsing: `# ` prefix → heading; blank line → paragraph break; else → body
- Date in Chinese format: `YYYY年MM月DD日`, centered, font-size 80% of body
- Card layout: top avatar+decor-line row → body text centered → date centered → bottom brand+decor-line row
- Page layout: date picker top-left → textarea+button row → card preview (center-left) + thumbnail sidebar (right)
- Deployment: `railway.json` with Nixpacks, `uvicorn main:app`, health check `/api/status`
- `.gitignore` must exclude `data/`, `__pycache__/`, `.env`

---

### Task 1: Project Scaffolding

**Files:**
- Create: `requirements.txt`
- Create: `railway.json`
- Create: `.gitignore`
- Create: `main.py`
- Create: `app/__init__.py`
- Create: `app/web/__init__.py`

**Interfaces:**
- Consumes: nothing (greenfield)
- Produces: `main.py` exposes `app` (FastAPI instance) for uvicorn; `requirements.txt` lists all deps; `railway.json` configures Railway deployment

- [ ] **Step 1: Write requirements.txt**

```
fastapi>=0.100.0
uvicorn>=0.23.0
pillow>=10.0.0
```

- [ ] **Step 2: Write railway.json**

```json
{
  "build": {
    "builder": "NIXPACKS"
  },
  "deploy": {
    "startCommand": "uvicorn main:app --host 0.0.0.0 --port $PORT",
    "healthcheckPath": "/api/status",
    "restartPolicyType": "ON_FAILURE"
  }
}
```

- [ ] **Step 3: Write .gitignore**

```
__pycache__/
*.pyc
data/
.env
```

- [ ] **Step 4: Write main.py (Railway entry point)**

```python
"""Railway entry point — starts the FastAPI app."""
import sys
import os

print(f"[startup] Python {sys.version}  |  cwd={os.getcwd()}  |  PORT={os.getenv('PORT', 'unset')}", flush=True)

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

try:
    from app.web.main import app
    print(f"[startup] OK — {len(app.routes)} routes loaded", flush=True)
except Exception as e:
    print(f"[startup] FATAL: {e}", flush=True)
    import traceback
    traceback.print_exc()
    sys.exit(1)
```

- [ ] **Step 5: Write empty `app/__init__.py`**

```
(empty file)
```

- [ ] **Step 6: Write empty `app/web/__init__.py`**

```
(empty file)
```

- [ ] **Step 7: Install dependencies and verify**

Run: `pip install -r requirements.txt`
Expected: all packages install without error.

- [ ] **Step 8: Commit**

```bash
git add requirements.txt railway.json .gitignore main.py app/__init__.py app/web/__init__.py
git commit -m "chore: project scaffolding — FastAPI entry, Railway config, deps"
```

---

### Task 2: Card Generator Module

**Files:**
- Create: `app/card_generator.py`

**Interfaces:**
- Consumes: `Cover.jpg` (project root, existing avatar image)
- Produces: `generate_card(text: str, output_path: str, palette: tuple | None = None) -> dict[str, list[str]]`
  - `text`: user's text content with optional `# Title` and blank-line formatting
  - `output_path`: where to save the .png file
  - `palette`: optional `(from_hex, to_hex)` tuple; if None, random from PALETTES
  - Returns: `{"colors": ["#from", "#to"]}`

- [ ] **Step 1: Write `app/card_generator.py`**

```python
"""Card generator — renders 3:4 gradient cards with user text and avatar."""

import os
import random
from datetime import datetime
from PIL import Image, ImageDraw, ImageFont

# ── Card dimensions ──
WIDTH = 600
HEIGHT = 800

# ── 8 gradient color palettes ──
PALETTES = [
    ("#667eea", "#764ba2"),  # Blue-Purple
    ("#f093fb", "#f5576c"),  # Pink-Red
    ("#4facfe", "#00f2fe"),  # Blue-Cyan
    ("#43e97b", "#38f9d7"),  # Green-Teal
    ("#fa709a", "#fee140"),  # Pink-Yellow
    ("#a18cd1", "#fbc2eb"),  # Purple-Pink
    ("#fccb90", "#d57eeb"),  # Orange-Purple
    ("#ff9a9e", "#fecfef"),  # Soft Pink
]

# ── Paths ──
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AVATAR_PATH = os.path.join(BASE_DIR, "Cover.jpg")

# ── Layout constants ──
AVATAR_SIZE = 80
SIDE_PADDING = 60
TOP_PADDING = 50
BOTTOM_PADDING = 70
SECTION_GAP = 30
LINE_SPACING_HEADING = 10
LINE_SPACING_BODY = 6
PARAGRAPH_BREAK = 22


def hex_to_rgb(h: str) -> tuple[int, int, int]:
    """Convert hex color string to RGB tuple."""
    h = h.lstrip("#")
    return tuple(int(h[i : i + 2], 16) for i in (0, 2, 4))


def interpolate(c1: tuple[int, int, int], c2: tuple[int, int, int], t: float) -> tuple[int, int, int]:
    """Linear interpolation between two RGB colors."""
    return tuple(int(c1[i] + (c2[i] - c1[i]) * t) for i in range(3))


def draw_gradient(draw: ImageDraw.Draw, w: int, h: int, c_from: str, c_to: str) -> None:
    """Draw a vertical gradient from top (c_from) to bottom (c_to)."""
    r1, g1, b1 = hex_to_rgb(c_from)
    r2, g2, b2 = hex_to_rgb(c_to)
    for y in range(h):
        t = y / h
        r = int(r1 + (r2 - r1) * t)
        g = int(g1 + (g2 - g1) * t)
        b = int(b1 + (b2 - b1) * t)
        draw.line([(0, y), (w, y)], fill=(r, g, b))


def load_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    """Load a CJK-capable font, falling back to Pillow default."""
    if os.name == "nt":
        paths = [
            "C:/Windows/Fonts/msyh.ttc",
            "C:/Windows/Fonts/simhei.ttf",
            "C:/Windows/Fonts/simsun.ttc",
        ]
    else:
        paths = [
            "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc",
            "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
            "/usr/share/fonts/truetype/droid/DroidSansFallbackFull.ttf",
            "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
        ]

    for p in paths:
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                continue

    return ImageFont.load_default()


def wrap_line(text: str, font: ImageFont.FreeTypeFont, max_w: int, draw: ImageDraw.Draw) -> list[str]:
    """Wrap a single line of CJK text to fit within max_w pixels."""
    if not text:
        return [""]
    lines = []
    current = ""
    for ch in text:
        test = current + ch
        if draw.textbbox((0, 0), test, font=font)[2] <= max_w:
            current = test
        else:
            if current:
                lines.append(current)
            current = ch
    if current:
        lines.append(current)
    return lines if lines else [""]


def parse_blocks(text: str) -> list[tuple[str, str]]:
    """Parse user text into styled blocks.

    Returns a list of (kind, content) tuples.
    kind is one of: 'heading', 'body', 'break'.
    """
    blocks = []
    for line in text.strip().split("\n"):
        s = line.strip()
        if not s:
            blocks.append(("break", ""))
        elif s.startswith("# "):
            blocks.append(("heading", s[2:]))
        else:
            blocks.append(("body", s))
    return blocks


def generate_card(text: str, output_path: str, palette: tuple[str, str] | None = None) -> dict:
    """Generate a 3:4 gradient card image and save as PNG.

    Args:
        text: User's text content. Supports ``# Title`` for headings
              and blank lines for paragraph breaks.
        output_path: Filesystem path to save the generated PNG.
        palette: Optional ``(from_hex, to_hex)`` gradient pair.
                 If None, a random palette is chosen.

    Returns:
        ``{"colors": ["#from_hex", "#to_hex"]}``
    """
    if palette is None:
        palette = random.choice(PALETTES)
    c_from, c_to = palette

    # ── Create RGBA image (for avatar compositing) ──
    img = Image.new("RGBA", (WIDTH, HEIGHT))
    draw = ImageDraw.Draw(img)

    # Background gradient
    draw_gradient(draw, WIDTH, HEIGHT, c_from, c_to)

    # Fonts
    font_heading = load_font(34)
    font_body = load_font(26)
    font_date = load_font(20)      # 80% of body (~21px, rounded to 20)
    font_decor = load_font(18)

    # ── Load avatar and make circular ──
    avatar = None
    if os.path.exists(AVATAR_PATH):
        av = Image.open(AVATAR_PATH).convert("RGBA")
        s = min(av.size)
        left = (av.size[0] - s) // 2
        top = (av.size[1] - s) // 2
        av = av.crop((left, top, left + s, top + s))
        av = av.resize((AVATAR_SIZE, AVATAR_SIZE), Image.LANCZOS)
        mask = Image.new("L", (AVATAR_SIZE, AVATAR_SIZE), 0)
        ImageDraw.Draw(mask).ellipse((0, 0, AVATAR_SIZE, AVATAR_SIZE), fill=255)
        avatar = av.copy()
        avatar.putalpha(mask)

    # ── Parse text into styled lines ──
    blocks = parse_blocks(text)
    content_w = WIDTH - 2 * SIDE_PADDING
    cx = WIDTH // 2

    text_lines: list[tuple[str, str, ImageFont.FreeTypeFont | None]] = []
    for kind, content in blocks:
        if kind == "break":
            text_lines.append(("break", "", None))
        else:
            font = font_heading if kind == "heading" else font_body
            for line in wrap_line(content, font, content_w, draw):
                text_lines.append((kind, line, font))

    # ── Measure text height ──
    text_h = 0
    for kind, line, font in text_lines:
        if kind == "break":
            text_h += PARAGRAPH_BREAK
        else:
            bbox = draw.textbbox((0, 0), line, font=font)
            text_h += (bbox[3] - bbox[1]) + (LINE_SPACING_HEADING if kind == "heading" else LINE_SPACING_BODY)

    # ── Calculate vertical zones ──
    avatar_section_h = AVATAR_SIZE + 15
    brand_section_h = 35
    date_section_h = 30

    text_area_h = (
        HEIGHT
        - TOP_PADDING
        - avatar_section_h
        - SECTION_GAP
        - SECTION_GAP
        - date_section_h
        - SECTION_GAP
        - brand_section_h
        - BOTTOM_PADDING
    )

    text_y = TOP_PADDING + avatar_section_h + SECTION_GAP
    if text_h < text_area_h:
        text_y += (text_area_h - text_h) // 2

    # ── Draw avatar row (top, centered) ──
    avatar_y = TOP_PADDING
    avatar_cy = avatar_y + AVATAR_SIZE // 2

    decor_text = "——" * 5
    decor_w = draw.textbbox((0, 0), decor_text, font=font_decor)[2]
    decor_th = draw.textbbox((0, 0), decor_text, font=font_decor)[3]
    gap = 15

    row_w = decor_w + gap + AVATAR_SIZE + gap + decor_w
    row_x = cx - row_w // 2

    white_alpha = (255, 255, 255, 180)

    draw.text(
        (row_x, avatar_cy - decor_th // 2),
        decor_text,
        fill=white_alpha,
        font=font_decor,
    )
    draw.text(
        (row_x + decor_w + gap + AVATAR_SIZE + gap, avatar_cy - decor_th // 2),
        decor_text,
        fill=white_alpha,
        font=font_decor,
    )

    # Paste circular avatar
    if avatar:
        img.paste(avatar, (row_x + decor_w + gap, avatar_y), avatar)

    # Re-fetch draw after RGBA paste
    draw = ImageDraw.Draw(img)

    # ── Draw text content ──
    y = text_y
    for kind, line, font in text_lines:
        if kind == "break":
            y += PARAGRAPH_BREAK
            continue
        bbox = draw.textbbox((0, 0), line, font=font)
        line_w = bbox[2] - bbox[0]
        x = cx - line_w // 2
        draw.text((x, y), line, fill=(255, 255, 255, 255), font=font)
        y += (bbox[3] - bbox[1]) + (LINE_SPACING_HEADING if kind == "heading" else LINE_SPACING_BODY)

    # ── Draw date (centered, below text) ──
    now = datetime.now()
    date_str = now.strftime("%Y年%m月%d日")
    date_w = draw.textbbox((0, 0), date_str, font=font_date)[2]
    date_y = HEIGHT - BOTTOM_PADDING - brand_section_h - SECTION_GAP - date_section_h
    draw.text((cx - date_w // 2, date_y), date_str, fill=(255, 255, 255, 220), font=font_date)

    # ── Draw brand row (bottom, centered) ──
    brand = "三两步"
    brand_w = draw.textbbox((0, 0), brand, font=font_decor)[2]
    brand_decor = "——" * 3
    bd_w = draw.textbbox((0, 0), brand_decor, font=font_decor)[2]

    brand_row_w = bd_w + 10 + brand_w + 10 + bd_w
    brand_x = cx - brand_row_w // 2
    brand_y = HEIGHT - BOTTOM_PADDING - 10

    draw.text((brand_x, brand_y), brand_decor, fill=white_alpha, font=font_decor)
    draw.text((brand_x + bd_w + 10, brand_y), brand, fill=(255, 255, 255, 255), font=font_decor)
    draw.text((brand_x + bd_w + 10 + brand_w + 10, brand_y), brand_decor, fill=white_alpha, font=font_decor)

    # ── Save ──
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    img.convert("RGB").save(output_path, "PNG")

    return {"colors": [c_from, c_to]}
```

- [ ] **Step 2: Test card generator locally**

Run: `python -c "from app.card_generator import generate_card; import os; r = generate_card('# 你好\n\n这是一个测试卡片', os.path.join(os.path.dirname(os.path.dirname(os.path.abspath('app'))), 'data', 'test_card.png')); print('OK', r)"`
Expected: prints `OK {'colors': ['#...', '#...']}` and `data/test_card.png` exists.

- [ ] **Step 3: Verify the generated card image**

Open `data/test_card.png` — it should be 600×800, have a gradient background, circular avatar at top between decorative lines, the text content centered, the date below, and "三两步" at the bottom between decorative lines. All text should be white.

- [ ] **Step 4: Commit**

```bash
git add app/card_generator.py
git commit -m "feat: card generator — Pillow-based 3:4 gradient card rendering"
```

---

### Task 3: FastAPI Web Application

**Files:**
- Create: `app/web/main.py`

**Interfaces:**
- Consumes: `app.card_generator.generate_card(text, output_path, palette) -> dict`
- Produces: `app` (FastAPI instance with routes: GET `/`, GET `/api/status`, POST `/api/generate`, GET `/api/cards`, GET `/api/dates`, GET `/data/{date_str}/{filename}`)

- [ ] **Step 1: Write `app/web/main.py`**

```python
"""FastAPI application — card generation platform API."""

import json
import os
from datetime import datetime

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse

BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DATA_DIR = os.path.join(BASE_DIR, "data")

app = FastAPI(title="Card Generator — 三两步")


@app.get("/", response_class=HTMLResponse)
async def index():
    """Serve the main HTML page."""
    path = os.path.join(BASE_DIR, "app", "static", "index.html")
    with open(path, "r", encoding="utf-8") as f:
        return HTMLResponse(f.read())


@app.get("/api/status")
async def status():
    """Health check endpoint for Railway."""
    return {"status": "ok"}


@app.post("/api/generate")
async def generate(request: Request):
    """Generate a new card from user text.

    Request body: ``{"text": "..."}``
    Response: ``{"id": "card_001", "date": "2026-07-22", "url": "/data/2026-07-22/card_001.png"}``
    """
    from app.card_generator import generate_card

    body = await request.json()
    text = body.get("text", "").strip()

    if not text:
        return JSONResponse({"error": "Text is required"}, status_code=400)

    today = datetime.now().strftime("%Y-%m-%d")
    date_dir = os.path.join(DATA_DIR, today)
    os.makedirs(date_dir, exist_ok=True)

    # Determine next card number for today
    existing = [f for f in os.listdir(date_dir) if f.startswith("card_") and f.endswith(".png")]
    nums = []
    for f in existing:
        try:
            nums.append(int(f[5:8]))
        except ValueError:
            pass
    next_num = max(nums) + 1 if nums else 1
    card_id = f"card_{next_num:03d}"

    output_path = os.path.join(date_dir, f"{card_id}.png")
    result = generate_card(text, output_path)

    # Update metadata
    now = datetime.now()
    meta_path = os.path.join(date_dir, "metadata.json")
    metadata: list[dict] = []
    if os.path.exists(meta_path):
        with open(meta_path, "r", encoding="utf-8") as f:
            metadata = json.load(f)

    metadata.append({
        "id": card_id,
        "text": text,
        "time": now.strftime("%H:%M:%S"),
        "colors": result["colors"],
    })

    with open(meta_path, "w", encoding="utf-8") as f:
        json.dump(metadata, f, ensure_ascii=False, indent=2)

    return {
        "id": card_id,
        "date": today,
        "url": f"/data/{today}/{card_id}.png",
    }


@app.get("/api/cards")
async def list_cards(date: str | None = None):
    """List all cards for a given date (defaults to today).

    Query: ``?date=2026-07-22``
    Response: ``{"cards": [{"id": "card_001", "text": "...", "time": "14:30", "url": "..."}]}``
    """
    if date is None:
        date = datetime.now().strftime("%Y-%m-%d")

    date_dir = os.path.join(DATA_DIR, date)
    if not os.path.exists(date_dir):
        return {"cards": []}

    meta_path = os.path.join(date_dir, "metadata.json")
    if not os.path.exists(meta_path):
        return {"cards": []}

    with open(meta_path, "r", encoding="utf-8") as f:
        metadata = json.load(f)

    cards = []
    for m in metadata:
        cards.append({
            "id": m["id"],
            "text": m["text"],
            "time": m["time"],
            "url": f"/data/{date}/{m['id']}.png",
            "colors": m.get("colors", []),
        })

    return {"cards": cards}


@app.get("/api/dates")
async def list_dates():
    """List all dates that have cards, newest first.

    Response: ``{"dates": ["2026-07-22", "2026-07-21"]}``
    """
    if not os.path.exists(DATA_DIR):
        return {"dates": []}

    dates = []
    for d in sorted(os.listdir(DATA_DIR), reverse=True):
        dp = os.path.join(DATA_DIR, d)
        if os.path.isdir(dp):
            if any(f.endswith(".png") for f in os.listdir(dp)):
                dates.append(d)

    return {"dates": dates}


@app.get("/data/{date_str}/{filename}")
async def serve_card(date_str: str, filename: str):
    """Serve a generated card image file."""
    fp = os.path.join(DATA_DIR, date_str, filename)
    if not os.path.exists(fp):
        return JSONResponse({"error": "Not found"}, status_code=404)
    return FileResponse(fp)
```

- [ ] **Step 2: Start the server and test endpoints**

Run: `uvicorn main:app --reload --port 8000`

Test health check:
Run: `curl http://localhost:8000/api/status`
Expected: `{"status":"ok"}`

Test card generation:
Run: `curl -X POST http://localhost:8000/api/generate -H "Content-Type: application/json" -d '{"text":"# 今日热点\n\n这是一个测试卡片\n\n支持空行分段"}'`
Expected: `{"id":"card_001","date":"2026-07-22","url":"/data/2026-07-22/card_001.png"}`

Test list cards:
Run: `curl "http://localhost:8000/api/cards?date=2026-07-22"`
Expected: returns array with the card just generated.

Test list dates:
Run: `curl http://localhost:8000/api/dates`
Expected: `{"dates":["2026-07-22"]}`

Test image serving:
Run: `curl -I http://localhost:8000/data/2026-07-22/card_001.png`
Expected: `200 OK`, `content-type: image/png`

- [ ] **Step 3: Test POST with empty text**

Run: `curl -X POST http://localhost:8000/api/generate -H "Content-Type: application/json" -d '{"text":"  "}'`
Expected: `{"error":"Text is required"}` (status 400)

- [ ] **Step 4: Commit**

```bash
git add app/web/main.py
git commit -m "feat: FastAPI app — generate, list, serve card endpoints"
```

---

### Task 4: Frontend HTML Page

**Files:**
- Create: `app/static/index.html`

**Interfaces:**
- Consumes: `GET /`, `POST /api/generate`, `GET /api/cards?date=`, `GET /data/{date}/{file}`
- Produces: Interactive single-page UI for card generation and browsing

- [ ] **Step 1: Write `app/static/index.html`**

```html
<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>三两步 — 卡片生成器</title>
<style>
* { margin: 0; padding: 0; box-sizing: border-box; }

body {
    font-family: "Microsoft YaHei", "PingFang SC", "Hiragino Sans GB", sans-serif;
    background: #f0f2f5;
    color: #333;
    min-height: 100vh;
}

.container {
    max-width: 1100px;
    margin: 0 auto;
    padding: 24px;
}

/* ── Date picker ── */
.date-bar {
    display: flex;
    align-items: center;
    gap: 10px;
    margin-bottom: 16px;
}
.date-bar label {
    font-size: 14px;
    color: #666;
    font-weight: 600;
}
.date-bar input[type="date"] {
    padding: 6px 12px;
    border: 1px solid #d0d5dd;
    border-radius: 8px;
    font-size: 14px;
    outline: none;
    font-family: inherit;
}
.date-bar input[type="date"]:focus {
    border-color: #667eea;
    box-shadow: 0 0 0 2px rgba(102,126,234,0.2);
}

/* ── Input row ── */
.input-row {
    display: flex;
    gap: 12px;
    margin-bottom: 24px;
    align-items: stretch;
}
.input-row textarea {
    flex: 1;
    min-height: 100px;
    padding: 14px 16px;
    border: 1px solid #d0d5dd;
    border-radius: 10px;
    font-size: 15px;
    line-height: 1.6;
    resize: vertical;
    font-family: inherit;
    outline: none;
}
.input-row textarea:focus {
    border-color: #667eea;
    box-shadow: 0 0 0 2px rgba(102,126,234,0.2);
}
#generateBtn {
    padding: 14px 28px;
    background: linear-gradient(135deg, #667eea, #764ba2);
    color: #fff;
    border: none;
    border-radius: 10px;
    font-size: 16px;
    font-weight: 600;
    cursor: pointer;
    white-space: nowrap;
    transition: transform 0.1s, box-shadow 0.2s, opacity 0.2s;
    font-family: inherit;
}
#generateBtn:hover {
    transform: translateY(-1px);
    box-shadow: 0 4px 14px rgba(102,126,234,0.4);
}
#generateBtn:active {
    transform: scale(0.98);
}
#generateBtn:disabled {
    opacity: 0.5;
    cursor: not-allowed;
    transform: none;
    box-shadow: none;
}

/* ── Main area ── */
.main-area {
    display: flex;
    gap: 24px;
    align-items: flex-start;
}

/* ── Card preview (left, centered) ── */
.preview-section {
    flex: 1;
    display: flex;
    justify-content: center;
    align-items: flex-start;
}
.preview-card {
    width: 100%;
    max-width: 420px;
    aspect-ratio: 3 / 4;
    background: #e8eaed;
    border-radius: 14px;
    overflow: hidden;
    box-shadow: 0 2px 16px rgba(0,0,0,0.08);
    display: flex;
    align-items: center;
    justify-content: center;
}
.preview-card img {
    width: 100%;
    height: 100%;
    object-fit: contain;
}
.preview-placeholder {
    color: #999;
    font-size: 15px;
    text-align: center;
    padding: 40px;
}

/* ── Thumbnail sidebar (right, vertical scroll) ── */
.thumb-sidebar {
    width: 140px;
    flex-shrink: 0;
}
.thumb-sidebar h3 {
    font-size: 13px;
    color: #888;
    margin-bottom: 10px;
    font-weight: 500;
}
.thumb-list {
    display: flex;
    flex-direction: column;
    gap: 8px;
    max-height: 600px;
    overflow-y: auto;
}
.thumb-item {
    width: 100%;
    aspect-ratio: 3 / 4;
    border-radius: 8px;
    overflow: hidden;
    cursor: pointer;
    border: 2px solid transparent;
    transition: border-color 0.2s;
    background: #e8eaed;
    flex-shrink: 0;
}
.thumb-item:hover {
    border-color: #667eea;
}
.thumb-item.active {
    border-color: #667eea;
    box-shadow: 0 0 0 3px rgba(102,126,234,0.25);
}
.thumb-item img {
    width: 100%;
    height: 100%;
    object-fit: cover;
}

/* ── Toast notification ── */
.toast {
    position: fixed;
    top: 20px;
    left: 50%;
    transform: translateX(-50%);
    background: #333;
    color: #fff;
    padding: 10px 24px;
    border-radius: 20px;
    font-size: 14px;
    z-index: 999;
    opacity: 0;
    transition: opacity 0.3s;
    pointer-events: none;
}
.toast.show { opacity: 1; }

/* ── Empty state ── */
.empty-hint {
    color: #999;
    font-size: 13px;
    text-align: center;
    padding: 20px 0;
}
</style>
</head>
<body>
<div class="container">
    <!-- Date picker — top left -->
    <div class="date-bar">
        <label for="datePicker">&#x1F4C5;</label>
        <input type="date" id="datePicker">
    </div>

    <!-- Input row — textarea + generate button -->
    <div class="input-row">
        <textarea id="textInput" placeholder="输入文本...&#10;&#10;支持 # 标题&#10;空行用于分段"></textarea>
        <button id="generateBtn" onclick="generateCard()">生成卡片</button>
    </div>

    <!-- Main area — preview + thumbnails -->
    <div class="main-area">
        <div class="preview-section">
            <div class="preview-card" id="previewCard">
                <div class="preview-placeholder">点击缩略图查看卡片</div>
            </div>
        </div>
        <div class="thumb-sidebar">
            <h3 id="thumbTitle">今日卡片</h3>
            <div class="thumb-list" id="thumbList">
                <div class="empty-hint">暂无卡片</div>
            </div>
        </div>
    </div>
</div>

<!-- Toast -->
<div class="toast" id="toast"></div>

<script>
const datePicker = document.getElementById('datePicker');
const textInput = document.getElementById('textInput');
const generateBtn = document.getElementById('generateBtn');
const previewCard = document.getElementById('previewCard');
const thumbList = document.getElementById('thumbList');
const thumbTitle = document.getElementById('thumbTitle');
const toast = document.getElementById('toast');

// ── Init ──
const today = new Date().toISOString().split('T')[0];
datePicker.value = today;
loadCards(today);

// ── Date picker change ──
datePicker.addEventListener('change', function () {
    loadCards(this.value);
});

// ── Toast helper ──
function showToast(msg) {
    toast.textContent = msg;
    toast.classList.add('show');
    setTimeout(function () { toast.classList.remove('show'); }, 2000);
}

// ── Generate card ──
async function generateCard() {
    var text = textInput.value.trim();
    if (!text) {
        showToast('请输入文本内容');
        return;
    }

    generateBtn.disabled = true;
    generateBtn.textContent = '生成中...';

    try {
        var resp = await fetch('/api/generate', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ text: text }),
        });

        if (!resp.ok) {
            var err = await resp.json();
            showToast(err.error || '生成失败');
            return;
        }

        var data = await resp.json();
        showToast('卡片已生成！');
        textInput.value = '';

        // Reset to today and reload
        datePicker.value = today;
        await loadCards(today);

        // Show the new card in preview
        showPreview(data.url);
    } catch (e) {
        showToast('网络错误，请重试');
    } finally {
        generateBtn.disabled = false;
        generateBtn.textContent = '生成卡片';
    }
}

// ── Load cards for a date ──
async function loadCards(date) {
    thumbTitle.textContent = date === today ? '今日卡片' : date + ' 卡片';

    try {
        var resp = await fetch('/api/cards?date=' + encodeURIComponent(date));
        var data = await resp.json();

        thumbList.innerHTML = '';

        if (data.cards.length === 0) {
            thumbList.innerHTML = '<div class="empty-hint">暂无卡片</div>';
            previewCard.innerHTML = '<div class="preview-placeholder">暂无卡片</div>';
            return;
        }

        data.cards.forEach(function (card, idx) {
            var div = document.createElement('div');
            div.className = 'thumb-item';
            div.innerHTML = '<img src="' + card.url + '" alt="' + card.id + '" loading="lazy">';
            div.onclick = function () {
                showPreview(card.url);
                var items = document.querySelectorAll('.thumb-item');
                items.forEach(function (el) { el.classList.remove('active'); });
                div.classList.add('active');
            };
            thumbList.appendChild(div);

            // Auto-select first card
            if (idx === 0) {
                div.classList.add('active');
                showPreview(card.url);
            }
        });
    } catch (e) {
        showToast('加载失败');
    }
}

// ── Show preview ──
function showPreview(url) {
    previewCard.innerHTML = '<img src="' + url + '" alt="卡片预览">';
}
</script>
</body>
</html>
```

- [ ] **Step 2: Load the page in browser**

With `uvicorn main:app --reload --port 8000` running, open `http://localhost:8000`.
Expected: the page renders with date picker, text area, generate button, empty preview area, and empty thumbnail sidebar.

- [ ] **Step 3: Test full flow in browser**

1. Type text into the textarea (include `# Heading` and some body text)
2. Click "生成卡片"
3. Expected: toast says "卡片已生成!", textarea clears, thumbnail appears on the right, preview shows the card

- [ ] **Step 4: Test date browsing**

1. Pick a different date via date picker
2. Expected: thumbnails update (showing "暂无卡片" if no cards for that date)
3. Pick back today's date
4. Expected: all previously generated cards show up

- [ ] **Step 5: Test thumbnail click**

Click different thumbnails — the preview area should update to show the selected card. The active thumbnail should have a highlighted border.

- [ ] **Step 6: Commit**

```bash
git add app/static/index.html
git commit -m "feat: frontend — single-page card generator with date browsing"
```

---

### Task 5: Final Verification and Cleanup

**Files:**
- No new files

**Interfaces:**
- Consumes: all prior tasks

- [ ] **Step 1: Full smoke test**

Run the server: `uvicorn main:app --port 8000`

Test all endpoints:
```bash
# Health
curl http://localhost:8000/api/status

# Generate a few cards
curl -X POST http://localhost:8000/api/generate -H "Content-Type: application/json" -d '{"text":"# 早安\n\n今天天气真好\n\n适合出门走走"}'

curl -X POST http://localhost:8000/api/generate -H "Content-Type: application/json" -d '{"text":"# 午间分享\n\nAI 技术正在改变世界"}'

curl -X POST http://localhost:8000/api/generate -H "Content-Type: application/json" -d '{"text":"第三条卡片\n\n没有标题的纯文本"}'

# List cards
curl http://localhost:8000/api/cards

# List dates
curl http://localhost:8000/api/dates

# Verify images are served
curl -I http://localhost:8000/data/2026-07-22/card_001.png
```

- [ ] **Step 2: Verify data storage**

Check `data/2026-07-22/` — should contain `card_001.png`, `card_002.png`, `card_003.png`, and `metadata.json`.

- [ ] **Step 3: Verify storage layout**

```bash
ls -la data/2026-07-22/
```

Expected output shows `.png` files and `metadata.json`.

- [ ] **Step 4: Clean up test data**

```bash
rm -rf data/
```

- [ ] **Step 5: Final commit**

```bash
git add -A
git status
git commit -m "chore: finalize card generator platform"
```

- [ ] **Step 6: Review git log**

```bash
git log --oneline
```

Expected output shows 5 commits in order: scaffolding → card generator → FastAPI app → frontend → finalize.

---
