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
    """Load a CJK-capable font, falling back to Pillow default.

    Uses Noto Serif CJK SC (serif/KaiTi-like for Chinese, serif Latin glyphs
    similar to Times New Roman for English).
    """
    # Bundled font — works on all platforms (including Railway Linux)
    bundled = os.path.join(BASE_DIR, "app", "static", "font.otf")

    paths = [bundled]

    if os.name == "nt":
        paths += [
            "C:/Windows/Fonts/msyh.ttc",
            "C:/Windows/Fonts/simhei.ttf",
            "C:/Windows/Fonts/simsun.ttc",
        ]
    else:
        paths += [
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
