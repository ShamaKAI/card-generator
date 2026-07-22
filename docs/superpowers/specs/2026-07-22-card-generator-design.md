# Card Generator Platform — Design Spec

**Date**: 2026-07-22
**Status**: Approved

---

## Overview

A web-based card generation platform for social media content publishing. Users input text, click a button, and get a beautifully styled 3:4 ratio card image. Cards are saved by date and can be browsed historically.

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Backend | Python 3.11+, FastAPI, Pillow |
| Frontend | Single-page HTML + vanilla CSS/JS |
| Storage | File-based: `data/YYYY-MM-DD/card_NNN.png` + `metadata.json` |
| Deployment | GitHub → Railway (Nixpacks) |

---

## Card Design (3:4 ratio, 600×800 pixels)

```
┌──────────────────────┐
│                      │
│  ────── ◉ ──────     │  ← top: decorative line + avatar (round square, centered)
│                      │
│                      │
│                      │
│  "User text here"     │  ← body: centered, supports headings (# Title) and blank-line paragraphs
│                      │
│                      │
│                      │
│  2026年7月22日         │  ← date: centered, font-size 20% smaller than body
│                      │
│                      │
│  ───── 三两步 ─────   │  ← bottom: decorative line + brand name (centered)
│                      │
└──────────────────────┘
```

- **Background**: Diagonal gradient (top-left to bottom-right), randomly selected from a palette of 6–8 color pairs. Different cards get different feels.
- **Avatar**: Circle-cropped from `cover.jpg`, ~80px, placed inline between decorative lines.
- **Text color**: White throughout, ensuring readability on gradient backgrounds.
- **Font**: System default sans-serif. Headings (`# Title`) render larger and bolder; body paragraphs render at normal size; date at 80% of body size.
- **Decorative lines**: Thin white horizontal lines with a small dot separator.

### Text Parsing Rules

- Lines starting with `# ` → rendered as heading (larger, bolder)
- Blank lines → paragraph break
- Everything else → body text, soft-wrapped to fit within padding margins

---

## Page Layout

```
┌──────────────────────────────────────────────────────┐
│  📅 [date picker]                                     │
│                                                       │
│  ┌──────────────────────────────────┬──────┐          │
│  │        Text input area            │ Generate │          │
│  │                                  │ Card    │          │
│  └──────────────────────────────────┴──────┘          │
│                                                       │
│          ┌─────────────────┐    ┌──────────┐         │
│          │                 │    │ Thumbnails │         │
│          │   Card preview  │    │ ┌──────┐  │         │
│          │   (3:4 ratio)   │    │ │ sm 1 │  │         │
│          │                 │    │ ├──────┤  │         │
│          │                 │    │ │ sm 2 │  │         │
│          │                 │    │ ├──────┤  │         │
│          │                 │    │ │ ...  │  │         │
│          └─────────────────┘    └──────────┘         │
└──────────────────────────────────────────────────────┘
```

- Date picker: top-left
- Text input + Generate button: horizontal row below date
- Card preview: centered, large area, shows the currently selected card
- Thumbnail list: right side, vertical scroll, shows all cards for the selected date

---

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/` | Serve the main HTML page |
| `POST` | `/api/generate` | Generate a card. Body: `{"text": "..."}`. Returns `{"id": "card_001", "date": "2026-07-22", "url": "/data/2026-07-22/card_001.png"}` |
| `GET` | `/api/cards?date=2026-07-22` | List all cards for a given date. Returns `{"cards": [{"id": "card_001", "text": "...", "url": "...", "time": "14:30"}, ...]}` |
| `GET` | `/api/dates` | List all dates that have cards. Returns `{"dates": ["2026-07-22", "2026-07-21", ...]}` |
| `GET` | `/api/status` | Health check (for Railway). Returns `{"status": "ok"}` |
| `GET` | `/data/{date}/{filename}` | Serve generated card images as static files |

---

## Data Storage

```
data/
├── 2026-07-22/
│   ├── card_001.png
│   ├── card_002.png
│   └── metadata.json       ← [{ "id": "card_001", "text": "...", "time": "14:30:01", "colors": ["#667eea", "#764ba2"] }, ...]
├── 2026-07-21/
│   └── ...
```

- `metadata.json` stores the text content, generation time, and color palette used for each card — enabling reconstruction or future features.

---

## Project File Structure

```
Git---Railway/
├── main.py                  ← Railway entry point (uvicorn target)
├── app/
│   ├── __init__.py
│   ├── card_generator.py    ← Pillow-based card rendering
│   ├── web/
│   │   ├── __init__.py
│   │   └── main.py          ← FastAPI app & routes
│   └── static/
│       └── index.html       ← Frontend page
├── Cover.jpg                ← Avatar image (existing)
├── data/                    ← Generated cards (gitignored)
├── requirements.txt
├── railway.json
└── .gitignore
```

---

## Deployment

- **railway.json**: Nixpacks builder, `uvicorn main:app --host 0.0.0.0 --port $PORT` start command, health check at `/api/status`.
- **requirements.txt**: `fastapi`, `uvicorn`, `pillow`, `python-multipart` (if file upload needed later).

---

## Color Palette (6 gradient pairs, randomly sampled)

| # | From | To | Vibe |
|---|------|----|------|
| 1 | `#667eea` | `#764ba2` | Blue-Purple |
| 2 | `#f093fb` | `#f5576c` | Pink-Red |
| 3 | `#4facfe` | `#00f2fe` | Blue-Cyan |
| 4 | `#43e97b` | `#38f9d7` | Green-Teal |
| 5 | `#fa709a` | `#fee140` | Pink-Yellow |
| 6 | `#a18cd1` | `#fbc2eb` | Purple-Pink |
| 7 | `#fccb90` | `#d57eeb` | Orange-Purple |
| 8 | `#ff9a9e` | `#fecfef` | Soft Pink |
