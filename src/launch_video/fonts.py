"""Bold grotesque font with bundled-path and system fallbacks."""

from __future__ import annotations

import subprocess
from functools import lru_cache
from pathlib import Path

from PIL import ImageFont

_CANDIDATES = (
    "Inter-Bold.ttf",
    "Inter-Bold.otf",
    "InterVariable.ttf",
    "Inter-SemiBold.ttf",
    "Inter-SemiBold.otf",
    "Inter.ttf",
    "DejaVuSans-Bold.ttf",
    "LiberationSans-Bold.ttf",
)


def _fc_match(query: str) -> str | None:
    try:
        out = subprocess.check_output(
            ["fc-match", "-f", "%{file}", query],
            text=True,
            stderr=subprocess.DEVNULL,
        ).strip()
    except (OSError, subprocess.CalledProcessError):
        return None
    if out and Path(out).is_file() and "LastResort" not in out:
        return out
    return None


@lru_cache(maxsize=16)
def find_font(preferred: str | None = None) -> str:
    """Return a path to a bold sans font.

    `preferred` may be a file path or a family name such as ``Inter``.
    """
    if preferred:
        as_path = Path(preferred)
        if as_path.is_file():
            return str(as_path)
        matched = _fc_match(f"{preferred}:weight=bold")
        if matched:
            return matched
    matched = _fc_match("Inter:weight=bold") or _fc_match("DejaVu Sans:weight=bold")
    if matched:
        return matched
    roots = [
        Path("/usr/share/fonts"),
        Path("/Library/Fonts"),
        Path.home() / "Library" / "Fonts",
        Path("/System/Library/Fonts"),
    ]
    for root in roots:
        if not root.exists():
            continue
        for name in _CANDIDATES:
            hits = list(root.rglob(name))
            if hits:
                return str(hits[0])
    raise RuntimeError(
        "No bold sans font found. Install Inter or DejaVu Sans, "
        "or set brand.font to a .ttf/.otf path."
    )


def load_font(size: int, preferred: str | None = None, weight: int = 700) -> ImageFont.FreeTypeFont:
    font = ImageFont.truetype(find_font(preferred), size)
    try:
        # Variable fonts: opsz, wght or wght, wdth. Static fonts raise.
        font.set_variation_by_axes([14, weight])
    except Exception:
        try:
            font.set_variation_by_axes([weight, 100])
        except Exception:
            pass
    return font
