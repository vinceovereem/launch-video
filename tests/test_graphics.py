import numpy as np

from launch_video.fonts import load_font
from launch_video.graphics import Glyph, render_detection_box, render_end_card, render_phrase_stable


class Palette:
    accent = (220, 32, 32, 255)
    text = (235, 235, 235, 255)
    dark = (20, 20, 20, 255)
    background = (12, 12, 12, 255)
    canvas = (243, 241, 236, 255)
    font = "Inter"
    name = "Acme Desk"
    logo = None
    tagline = "a calmer desk."
    cta = "Start free"
    url = "acmedesk.example"


def test_word_card_is_stable_and_strikes_the_rejected_phrase():
    font = load_font(96, "Inter", 700)
    words = [
        Glyph("is", accent=False, strike=False, lead=True),
        Glyph("one", accent=True, strike=True),
        Glyph("more", accent=True, strike=True),
        Glyph("app.", accent=True, strike=True),
    ]
    first = render_phrase_stable((960, 540), words, [True, True, False, False], font, Palette, y_frac=0.5)
    second = render_phrase_stable((960, 540), words, [True, True, True, True], font, Palette, y_frac=0.5)
    a = np.asarray(first)
    b = np.asarray(second)
    # Pixels already painted stay put when later words appear.
    painted = a[:, :, 3] > 200
    assert np.array_equal(a[painted], b[painted])
    flat = b.reshape(-1, 4)
    reds = flat[(flat[:, 0] > 160) & (flat[:, 1] < 90) & (flat[:, 2] < 90) & (flat[:, 3] > 180)]
    whites = flat[(flat[:, 0] > 200) & (flat[:, 1] > 200) & (flat[:, 2] > 200) & (flat[:, 3] > 180)]
    assert len(reds) > 30
    assert len(whites) > 30
    # A strikethrough is a horizontal run of accent pixels, not a speck.
    width, height = second.size
    px = second.load()
    longest = 0
    for y in range(height):
        run = 0
        for x in range(width):
            r, g, b, alpha = px[x, y]
            if alpha > 180 and r > 160 and g < 90 and b < 90:
                run += 1
                longest = max(longest, run)
            else:
                run = 0
    assert longest > 20


def test_detection_box_and_end_card_use_the_brand():
    box = render_detection_box((640, 360), "invoice ready", (0.2, 0.3, 0.4, 0.25), Palette, "Inter")
    colours = list(np.asarray(box).reshape(-1, 4))
    assert any(p[0] > 160 and p[1] < 90 and p[3] > 180 for p in colours)
    card = render_end_card((640, 360), Palette, "Inter")
    assert card.size == (640, 360)
    light = [p for p in np.asarray(card).reshape(-1, 4) if p[0] > 180 and p[1] > 180 and p[2] > 180]
    assert len(light) > 40
