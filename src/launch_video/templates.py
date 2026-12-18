"""Code-drawn motion graphics: chat bubbles, feature cards, a paper calendar.

These are typography and layout, not generated photographs. Photos inside a
bubble or card are only used when the project points at a real image file.
"""

from __future__ import annotations

import math
from pathlib import Path

from PIL import Image, ImageDraw

from launch_video.fonts import load_font


def _tint(accent, amount: float = 0.82) -> tuple[int, int, int, int]:
    return tuple(int(255 * amount + accent[i] * (1 - amount)) for i in range(3)) + (255,)


def _round_rect(draw, box, radius, fill, outline=None, width=1):
    draw.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=width)


def _wrap_text(draw, text, font, max_w):
    words = text.split()
    lines, cur = [], ""
    for word in words:
        trial = word if not cur else cur + " " + word
        if draw.textlength(trial, font=font) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines or [""]


def draw_bubble(
    text: str,
    side: str = "in",
    palette=None,
    font_family: str | None = None,
    scale: float = 1.0,
    max_width: int = 460,
    voice: bool = False,
    photo: Image.Image | None = None,
) -> Image.Image:
    """A generic message bubble. Outgoing uses a tint of the brand accent."""
    fill = (255, 255, 255, 255) if side == "in" else _tint(palette.accent, 0.78)
    ink = palette.dark
    font = load_font(max(18, int(28 * scale)), font_family, 500)
    small = load_font(max(12, int(16 * scale)), font_family, 500)
    pad_x = int(22 * scale)
    pad_y = int(16 * scale)
    dummy = Image.new("RGBA", (8, 8))
    draw = ImageDraw.Draw(dummy)
    lines = _wrap_text(draw, text, font, max_width) if text else []
    line_h = int(font.size * 1.25)
    text_h = line_h * len(lines)
    text_w = max((draw.textlength(line, font=font) for line in lines), default=0)
    photo_h = 0
    photo_w = 0
    photo_im = None
    if photo is not None:
        photo_w = int(min(max_width, 320 * scale))
        ratio = photo.height / max(1, photo.width)
        photo_h = int(photo_w * min(ratio, 1.15))
        photo_im = photo.convert("RGBA").resize((photo_w, photo_h), Image.Resampling.LANCZOS)
        text_w = max(text_w, photo_w)
    voice_h = int(46 * scale) if voice else 0
    voice_w = int(220 * scale) if voice else 0
    text_w = max(text_w, voice_w)
    body_w = int(text_w + pad_x * 2)
    body_h = int(pad_y + photo_h + (8 * scale if photo_h and lines else 0) + text_h + voice_h + pad_y)
    shadow = 14
    tail = int(16 * scale)
    width = body_w + shadow * 2 + tail
    height = body_h + shadow * 2
    im = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    layer = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    x0 = shadow + (0 if side == "in" else tail)
    y0 = shadow // 2
    _round_rect(ld, [x0, y0, x0 + body_w, y0 + body_h], int(18 * scale), fill)
    # A short tail, not a copy of any commercial messenger.
    if side == "in":
        ld.polygon([(x0 + 10, y0 + body_h - 22), (x0 - tail + 4, y0 + body_h - 4), (x0 + 28, y0 + body_h - 6)], fill=fill)
    else:
        x1 = x0 + body_w
        ld.polygon([(x1 - 10, y0 + body_h - 22), (x1 + tail - 4, y0 + body_h - 4), (x1 - 28, y0 + body_h - 6)], fill=fill)
    blurred = layer.copy()
    im.alpha_composite(blurred)
    d = ImageDraw.Draw(im)
    cursor_y = y0 + pad_y
    if photo_im is not None:
        im.alpha_composite(photo_im, (x0 + (body_w - photo_w) // 2, cursor_y))
        cursor_y += photo_h + int(8 * scale)
    for line in lines:
        d.text((x0 + pad_x, cursor_y), line, font=font, fill=ink)
        cursor_y += line_h
    if voice:
        bar_y = cursor_y + int(8 * scale)
        tri = [
            (x0 + pad_x, bar_y),
            (x0 + pad_x, bar_y + int(22 * scale)),
            (x0 + pad_x + int(16 * scale), bar_y + int(11 * scale)),
        ]
        d.polygon(tri, fill=palette.accent)
        for i in range(12):
            bh = int((8 + 14 * abs(math.sin(i * 0.9))) * scale)
            bx = x0 + pad_x + int(28 * scale) + i * int(14 * scale)
            d.rounded_rectangle(
                [bx, bar_y + int(22 * scale) - bh, bx + int(6 * scale), bar_y + int(22 * scale)],
                radius=3,
                fill=palette.accent,
            )
    return im


def _pop(t: float, appear: float, dur: float = 0.28) -> tuple[float, float]:
    if t < appear:
        return 0.0, 0.0
    u = min(1.0, (t - appear) / dur)
    scale = 0.92 + 0.08 * (1 - (1 - u) ** 2)
    alpha = min(1.0, u * 1.35)
    return scale, alpha


def render_chat_frame(size, messages, t, palette, font_family, anchor=0.78) -> Image.Image:
    width, height = size
    im = Image.new("RGBA", (width, height), palette.canvas)
    scale = 1.15 if width >= height else 0.92
    max_w = int(width * (0.42 if width >= height else 0.72))
    rendered = []
    for msg in messages:
        photo = None
        if msg.get("photo"):
            photo_path = Path(msg["photo"])
            if photo_path.is_file():
                photo = Image.open(photo_path)
        bubble = draw_bubble(
            msg.get("text") or "",
            side=msg.get("side") or "in",
            palette=palette,
            font_family=font_family,
            scale=scale,
            max_width=max_w,
            voice=bool(msg.get("voice")),
            photo=photo,
        )
        rendered.append(bubble)
    y = int(height * anchor)
    gap = int(12 * scale)
    margin = int(width * (0.08 if width >= height else 0.06))
    for msg, bubble in zip(reversed(messages), reversed(rendered)):
        pop_s, alpha = _pop(t, float(msg.get("appear") or 0.0), float(msg.get("pop") or 0.28))
        if alpha <= 0:
            continue
        bw, bh = bubble.size
        nw, nh = max(1, int(bw * pop_s)), max(1, int(bh * pop_s))
        sim = bubble.resize((nw, nh), Image.Resampling.LANCZOS)
        if alpha < 1:
            band = sim.split()[-1].point(lambda p, a=alpha: int(p * a))
            sim.putalpha(band)
        side = msg.get("side") or "in"
        x = margin if side == "in" else width - margin - nw
        y -= nh
        im.alpha_composite(sim, (int(x), int(y)))
        y -= gap
    return im


def _card_face(card, palette, font_family, box) -> Image.Image:
    w, h = box
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    _round_rect(d, [0, 0, w - 1, h - 1], 28, (255, 255, 255, 255))
    d.rectangle([0, 0, w, 8], fill=palette.accent)
    title_f = load_font(max(22, int(h * 0.12)), font_family, 700)
    body_f = load_font(max(16, int(h * 0.07)), font_family, 500)
    d.text((int(w * 0.08), int(h * 0.12)), card.get("title") or "", font=title_f, fill=palette.dark)
    kind = card.get("kind") or "text"
    top = int(h * 0.38)
    left = int(w * 0.08)
    inner_w = int(w * 0.84)
    inner_h = int(h * 0.48)
    if kind == "photo":
        photo = card.get("photo")
        if photo and Path(photo).is_file():
            pic = Image.open(photo).convert("RGB")
            pic = pic.resize((inner_w, inner_h), Image.Resampling.LANCZOS)
            im.paste(pic, (left, top))
        else:
            _round_rect(d, [left, top, left + inner_w, top + inner_h], 16, (232, 228, 220, 255))
            d.polygon(
                [
                    (left + int(inner_w * 0.15), top + inner_h - 16),
                    (left + int(inner_w * 0.4), top + int(inner_h * 0.45)),
                    (left + int(inner_w * 0.62), top + inner_h - 16),
                ],
                fill=palette.accent,
            )
    elif kind == "calendar":
        _round_rect(d, [left, top, left + inner_w, top + inner_h], 12, (244, 242, 236, 255))
        cols, rows = 7, 5
        cw, rh = inner_w / cols, inner_h / rows
        for r in range(rows):
            for c in range(cols):
                x0 = left + c * cw
                y0 = top + r * rh
                if r == 2 and c == 3:
                    d.ellipse([x0 + 4, y0 + 4, x0 + cw - 4, y0 + rh - 4], fill=palette.accent)
    elif kind == "voice":
        for i in range(16):
            bh = int(inner_h * (0.25 + 0.7 * abs(math.sin(i * 0.7))))
            bx = left + i * (inner_w / 16)
            d.rounded_rectangle(
                [bx, top + inner_h - bh, bx + inner_w / 22, top + inner_h],
                radius=4,
                fill=palette.accent,
            )
    else:
        sample = card.get("body") or "a short line"
        d.text((left, top), sample, font=body_f, fill=palette.dark)
    return im


def render_features_frame(size, cards, t, palette, font_family) -> Image.Image:
    width, height = size
    im = Image.new("RGBA", (width, height), palette.canvas)
    n = max(1, len(cards))
    if width >= height:
        cols = min(n, 4)
        rows = math.ceil(n / cols)
    else:
        cols = 2 if n > 1 else 1
        rows = math.ceil(n / cols)
    margin_x = int(width * 0.06)
    margin_y = int(height * (0.16 if width >= height else 0.14))
    gap = int(min(width, height) * 0.03)
    cell_w = (width - margin_x * 2 - gap * (cols - 1)) // cols
    cell_h = (height - margin_y * 2 - gap * (rows - 1)) // rows
    for i, card in enumerate(cards):
        r, c = divmod(i, cols)
        appear = float(card.get("appear") if card.get("appear") is not None else i * 0.16)
        pop_s, alpha = _pop(t, appear, 0.30)
        if alpha <= 0:
            continue
        face = _card_face(card, palette, font_family, (cell_w, cell_h))
        nw, nh = max(1, int(cell_w * pop_s)), max(1, int(cell_h * pop_s))
        sim = face.resize((nw, nh), Image.Resampling.LANCZOS)
        if alpha < 1:
            band = sim.split()[-1].point(lambda p, a=alpha: int(p * a))
            sim.putalpha(band)
        x = margin_x + c * (cell_w + gap) + (cell_w - nw) // 2
        y = margin_y + r * (cell_h + gap) + (cell_h - nh) // 2
        im.alpha_composite(sim, (int(x), int(y)))
    return im


def render_calendar_frame(size, t, palette, font_family, title: str = "due this week") -> Image.Image:
    """A paper calendar plate for the black-and-white struggle. Not a photograph."""
    width, height = size
    im = Image.new("RGBA", (width, height), (236, 234, 228, 255))
    d = ImageDraw.Draw(im)
    drift = int(math.sin(t * 1.4) * height * 0.008)
    left = int(width * 0.14)
    top = int(height * 0.16) + drift
    right = int(width * 0.86)
    bottom = int(height * 0.86) + drift
    d.rounded_rectangle([left, top, right, bottom], radius=24, fill=(248, 247, 244, 255), outline=(40, 40, 40, 255), width=3)
    title_f = load_font(max(28, int(min(width, height) * 0.045)), font_family, 700)
    label_f = load_font(max(14, int(min(width, height) * 0.02)), font_family, 500)
    d.text(((left + right) / 2, top + int(height * 0.05)), title, font=title_f, fill=palette.dark, anchor="ma")
    days = ["mo", "tu", "we", "th", "fr", "sa", "su"]
    grid_top = top + int(height * 0.16)
    grid_left = left + int(width * 0.05)
    grid_w = (right - left) - int(width * 0.10)
    grid_h = (bottom - grid_top) - int(height * 0.06)
    d.text((grid_left, grid_top - int(height * 0.01)), "  ".join(days), font=label_f, fill=(80, 80, 80, 255))
    cols, rows = 7, 5
    cw, rh = grid_w / cols, grid_h / rows
    n = 1
    for r in range(rows):
        for c in range(cols):
            x0 = grid_left + c * cw
            y0 = grid_top + r * rh
            label = str(n)
            n += 1
            if n > 32:
                break
            if r == 1 and c == 4:
                d.ellipse([x0 + cw * 0.12, y0 + rh * 0.08, x0 + cw * 0.88, y0 + rh * 0.78], outline=palette.accent, width=max(3, int(min(width, height) * 0.006)))
            d.text((x0 + cw * 0.18, y0 + rh * 0.15), label, font=label_f, fill=palette.dark)
    return im
