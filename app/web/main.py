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
