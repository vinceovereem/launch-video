#!/usr/bin/env python3
"""Build the Acme Desk fixture (synthetic media for tests, not a real film)."""

from pathlib import Path

from launch_video.sample import build_sample

if __name__ == "__main__":
    root = build_sample(Path(__file__).resolve().parent)
    print(root)
