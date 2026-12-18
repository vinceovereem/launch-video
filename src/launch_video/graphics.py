"""Kinetic type: stable word-by-word layout, accent words, strikethrough."""

from __future__ import annotations

from dataclasses import dataclass

from PIL import Image, ImageDraw

from launch_video.fonts import load_font

TRACKING = -0.04
SHADOW = (0, 0, 0, 160)


@dataclass
class Glyph:
    text: str
    accent: bool = False
    strike: bool = False
    lead: bool = False


def display_token(word: str) -> str:
    """Lowercase spoken words. Keep short acronyms and trailing punctuation."""
    punct = ""
    core = word
    while core and core[-1] in ".,?…!;:":
        punct = core[-1] + punct
        core = core[:-1]
    letters = core.replace("'", "").replace("’", "")
    if letters.lower() == "ai":
        shown = "AI"
    elif letters.isupper() and 2 <= len(letters) <= 5:
        shown = letters
    else:
        shown = core.lower()
    return shown + punct


def glyph_from_word(word: dict, strike_extra: set[str] | None = None) -> Glyph:
    text = display_token(str(word.get("word") or ""))
    bare = text.strip(".,?…!;:").lower()
    strike = bool(word.get("strike")) or (strike_extra is not None and bare in strike_extra)
    accent = bool(word.get("key") or word.get("accent") or strike)
    return Glyph(text=text, accent=accent, strike=strike, lead=bool(word.get("lead")))


def _track_width(draw: ImageDraw.ImageDraw, text: str, font, tracking: float = TRACKING) -> float:
    if not text:
        return 0.0
    extra = tracking * font.size
    width = 0.0
    for i, ch in enumerate(text):
        width += draw.textlength(ch, font=font)
        if i < len(text) - 1:
            width += extra
    return width


def draw_tracked(im: Image.Image, xy, text, font, fill, tracking: float = TRACKING, shadow: bool = True) -> float:
    draw = ImageDraw.Draw(im)
    x, y = xy
    extra = tracking * font.size
    if shadow:
        cx = x + max(2, font.size // 40)
        sy = y + max(3, font.size // 28)
        for ch in text:
            draw.text((cx, sy), ch, font=font, fill=SHADOW)
            cx += draw.textlength(ch, font=font) + extra
    cx = x
    for ch in text:
        draw.text((cx, y), ch, font=font, fill=fill)
        cx += draw.textlength(ch, font=font) + extra
    return cx - x


def _line_height(font) -> int:
    bbox = font.getbbox("Áyg")
    return max(1, bbox[3] - bbox[1])


def _wrap(words: list[tuple[int, Glyph]], font, max_w: float, tracking: float) -> list[list[tuple[int, Glyph]]]:
    dummy = Image.new("RGBA", (8, 8))
    draw = ImageDraw.Draw(dummy)
    space = font.size * 0.32
    lines: list[list[tuple[int, Glyph]]] = []
    cur: list[tuple[int, Glyph]] = []
    cur_w = 0.0
    for item in words:
        tw = _track_width(draw, item[1].text, font, tracking)
        add = tw if not cur else tw + space
        if cur and cur_w + add > max_w:
            lines.append(cur)
            cur = [item]
            cur_w = tw
        else:
            cur.append(item)
            cur_w += add
    if cur:
        lines.append(cur)
    return lines


def _draw_lines(im, lines, font, palette, visible, y, tracking, plate=None):
    """Draw wrapped lines. `plate` (an RGBA tuple) puts a tight rounded box
    behind the words that are visible on each line, so type stays readable on
    light footage without a full-width band."""
    draw = ImageDraw.Draw(im)
    space = int(font.size * 0.32)
    lh = _line_height(font)
    for line in lines:
        widths = [_track_width(draw, g.text, font, tracking) for _, g in line]
        gaps = space * (len(line) - 1)
        line_w = sum(widths) + gaps
        x = (im.width - line_w) / 2
        xs = []
        for tw in widths:
            xs.append(x)
            x += tw + space
        if plate:
            shown = [k for k, (idx, _) in enumerate(line) if visible[idx]]
            if shown:
                px, py = int(font.size * 0.32), int(font.size * 0.16)
                top = y + font.getbbox("Áyg")[1]
                draw.rounded_rectangle(
                    [xs[shown[0]] - px, top - py, xs[shown[-1]] + widths[shown[-1]] + px, top + lh + py],
                    radius=int(font.size * 0.22),
                    fill=tuple(plate),
                )
        for (idx, glyph), tw, x in zip(line, widths, xs):
            if visible[idx]:
                fill = palette.accent if glyph.accent else palette.text
                draw_tracked(im, (x, y), glyph.text, font, fill, tracking, shadow=not plate)
                if glyph.strike:
                    strike_y = y + int(lh * 0.62)
                    thickness = max(3, font.size // 12)
                    ImageDraw.Draw(im).line(
                        [(x, strike_y), (x + tw, strike_y)],
                        fill=palette.accent,
                        width=thickness,
                    )
        y += lh + int(lh * 0.28)
    return y


def render_phrase_stable(
    size: tuple[int, int],
    words: list[Glyph],
    visible: list[bool],
    font,
    palette,
    y_frac: float = 0.5,
    pad: int = 80,
    tracking: float = TRACKING,
    plate=None,
) -> Image.Image:
    """Draw only `visible` words. Every word keeps the position of the full line."""
    width, height = size
    im = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    if not words:
        return im
    if len(visible) != len(words):
        raise ValueError("visible mask must match words")
    indexed = list(enumerate(words))
    leads = [(i, g) for i, g in indexed if g.lead]
    body = [(i, g) for i, g in indexed if not g.lead]
    if not body:
        body = leads
        leads = []
    max_w = width - 2 * pad
    body_lines = _wrap(body, font, max_w, tracking)
    lh = _line_height(font)
    body_h = len(body_lines) * lh + max(0, len(body_lines) - 1) * int(lh * 0.28)
    lead_font = None
    lead_lines: list = []
    lead_h = 0
    if leads:
        lead_font = load_font(max(18, int(font.size * 0.42)), None)
        # load_font(preferred=None) uses the cache of the default family.
        # Callers that need the project font pass a font already sized; the
        # lead line uses the same file as `font` when it exposes path.
        path = getattr(font, "path", None)
        if path:
            lead_font = load_font(max(18, int(font.size * 0.42)), path)
        lead_lines = _wrap(leads, lead_font, max_w, tracking)
        llh = _line_height(lead_font)
        lead_h = len(lead_lines) * llh + max(0, len(lead_lines) - 1) * int(llh * 0.28)
    gap = int(font.size * 0.18) if leads else 0
    total = body_h + lead_h + gap
    y = int(height * y_frac - total / 2)
    if leads and lead_font is not None:
        y = _draw_lines(im, lead_lines, lead_font, palette, visible, y, tracking, plate)
        y += gap
    _draw_lines(im, body_lines, font, palette, visible, y, tracking, plate)
    return im


def type_layout(aspect: str, typography: str, n_words: int) -> tuple[int, float, int]:
    """Font size, vertical centre, and side pad for a word card.

    9:16 keeps the line out of the top 14% and bottom 20% platform bands.
    """
    typ = typography or "normal"
    if aspect == "16x9":
        size = 140 if n_words <= 3 else 88 if n_words <= 6 else 72
        y_frac, pad = 0.50, 90
        if typ == "top":
            y_frac, size = 0.13, 64 if n_words > 6 else 72
        elif typ == "low":
            y_frac, size = 0.78, 64
        elif typ == "card":
            y_frac, size = 0.50, 150 if n_words <= 2 else 110
    else:
        size = 96 if n_words <= 3 else 68 if n_words <= 6 else 58
        y_frac, pad = 0.58, 72
        if typ == "top":
            y_frac, size = 0.22, 54 if n_words > 6 else 60
        elif typ == "low":
            y_frac, size = 0.70, 56
        elif typ == "card":
            y_frac, size = 0.48, 110 if n_words <= 2 else 84
    return size, y_frac, pad


def render_detection_box(
    size: tuple[int, int],
    label: str,
    box: tuple[float, float, float, float],
    palette,
    font_family: str | None,
    style: str = "accent",
) -> Image.Image:
    """Corner-bracket box. `box` is fractional x, y, w, h. Never for faces."""
    width, height = size
    im = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(im)
    col = palette.text if style == "bw" else palette.accent
    x = int(box[0] * width)
    y = int(box[1] * height)
    bw = int(box[2] * width)
    bh = int(box[3] * height)
    tick = max(12, int(min(width, height) * 0.012))
    arm = max(2, int(min(width, height) * 0.0025))
    corners = [
        [(x, y + tick), (x, y), (x + tick, y)],
        [(x + bw - tick, y), (x + bw, y), (x + bw, y + tick)],
        [(x, y + bh - tick), (x, y + bh), (x + tick, y + bh)],
        [(x + bw - tick, y + bh), (x + bw, y + bh), (x + bw, y + bh - tick)],
    ]
    for pts in corners:
        draw.line(pts, fill=col, width=arm, joint="curve")
    font = load_font(max(16, int(height * 0.02)), font_family, 650)
    text_w = draw.textlength(label, font=font)
    pad_x = 8
    label_h = int(font.size * 1.35)
    top = max(0, y - label_h - 4)
    draw.rectangle([x, top, x + text_w + pad_x * 2, top + label_h], fill=(0, 0, 0, 210))
    draw.text((x + pad_x, top + 2), label, font=font, fill=col)
    return im


def render_end_card(size: tuple[int, int], brand, font_family: str | None) -> Image.Image:
    """Logo, promise, call to action, and URL on the brand background."""
    width, height = size
    im = Image.new("RGBA", (width, height), brand.background)
    draw = ImageDraw.Draw(im)
    short = min(width, height)
    cy = int(height * 0.40)
    mark = int(short * 0.16)
    if brand.logo and brand.logo.is_file():
        logo = Image.open(brand.logo).convert("RGBA")
        logo.thumbnail((mark * 2, mark * 2), Image.Resampling.LANCZOS)
        im.alpha_composite(logo, ((width - logo.width) // 2, cy - logo.height // 2))
        text_top = cy + logo.height // 2 + int(short * 0.04)
    else:
        draw.ellipse(
            [width // 2 - mark // 2, cy - mark // 2, width // 2 + mark // 2, cy + mark // 2],
            fill=brand.accent,
        )
        letter = (brand.name[:1] or "A").upper()
        lf = load_font(int(mark * 0.48), font_family, 700)
        bb = draw.textbbox((0, 0), letter, font=lf)
        draw.text(
            (width // 2 - (bb[2] - bb[0]) / 2, cy - (bb[3] - bb[1]) / 2 - mark * 0.06),
            letter,
            font=lf,
            fill=brand.background,
        )
        text_top = cy + mark // 2 + int(short * 0.05)
    name_f = load_font(max(36, int(short * 0.07)), font_family, 700)
    sub_f = load_font(max(22, int(short * 0.032)), font_family, 500)
    url_f = load_font(max(18, int(short * 0.026)), font_family, 500)
    draw.text((width / 2, text_top), brand.name.lower(), font=name_f, fill=brand.text, anchor="ma")
    y = text_top + int(name_f.size * 1.25)
    if brand.tagline:
        draw.text((width / 2, y), brand.tagline, font=sub_f, fill=brand.accent, anchor="ma")
        y += int(sub_f.size * 1.6)
    if brand.cta:
        draw.text((width / 2, y), brand.cta, font=sub_f, fill=brand.text, anchor="ma")
        y += int(sub_f.size * 1.5)
    if brand.url:
        draw.text((width / 2, y), brand.url, font=url_f, fill=brand.text, anchor="ma")
    return im
