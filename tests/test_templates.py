import numpy as np

from launch_video.templates import render_chat_frame, render_features_frame


class Palette:
    accent = (61, 122, 106, 255)
    text = (235, 235, 235, 255)
    dark = (28, 36, 34, 255)
    background = (16, 18, 17, 255)
    canvas = (243, 241, 236, 255)


def test_chat_bubbles_arrive_over_time():
    messages = [
        {"side": "in", "text": "what if the pile was one list?", "appear": 0.0},
        {"side": "out", "text": "on it.", "appear": 0.35, "voice": True},
    ]
    early = render_chat_frame((960, 540), messages, 0.05, Palette, "Inter")
    later = render_chat_frame((960, 540), messages, 0.7, Palette, "Inter")
    assert early.size == (960, 540)
    diff = np.abs(np.asarray(early, dtype=np.int16) - np.asarray(later, dtype=np.int16)).mean()
    assert diff > 0.4
    # Outgoing tint carries some of the accent green.
    arr = np.asarray(later)
    assert (arr[:, :, 1] > arr[:, :, 0] + 5).sum() > 50


def test_feature_cards_pop_in():
    cards = [
        {"title": "type it.", "kind": "text", "body": "one line", "appear": 0.0},
        {"title": "snap it.", "kind": "photo", "appear": 0.0},
        {"title": "say it.", "kind": "voice", "appear": 0.45},
    ]
    early = render_features_frame((960, 540), cards, 0.05, Palette, "Inter")
    later = render_features_frame((960, 540), cards, 0.8, Palette, "Inter")
    diff = np.abs(np.asarray(early, dtype=np.int16) - np.asarray(later, dtype=np.int16)).mean()
    assert diff > 0.3
    assert early.getbbox() is not None
