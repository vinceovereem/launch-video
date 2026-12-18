import json
import subprocess
from pathlib import Path

from launch_video.cli import main
from launch_video.sample import build_sample


def _probe(path: Path) -> dict:
    out = subprocess.check_output([
        "ffprobe", "-v", "error", "-show_entries",
        "format=duration:stream=codec_name,width,height,codec_type",
        "-of", "json", str(path),
    ], text=True)
    return json.loads(out)


def test_short_film_renders_both_aspects_and_a_contact_sheet(tmp_path: Path):
    build_sample(tmp_path)
    assert main(["build", str(tmp_path), "--snap-to-beats"]) == 0
    landscape = tmp_path / "final-video" / "acme-desk-16x9.mp4"
    portrait = tmp_path / "final-video" / "acme-desk-9x16.mp4"
    sheet = tmp_path / "final-video" / "contact-sheet.png"
    assert landscape.is_file() and landscape.stat().st_size > 1000
    assert portrait.is_file() and portrait.stat().st_size > 1000
    assert sheet.is_file() and sheet.stat().st_size > 1000
    wide = _probe(landscape)
    tall = _probe(portrait)
    streams = {s["codec_type"]: s for s in wide["streams"]}
    assert streams["video"]["width"] == 1920
    assert streams["video"]["height"] == 1080
    assert streams["video"]["codec_name"] == "h264"
    assert streams["audio"]["codec_name"] == "aac"
    streams = {s["codec_type"]: s for s in tall["streams"]}
    assert streams["video"]["width"] == 1080
    assert streams["video"]["height"] == 1920
    assert float(wide["format"]["duration"]) > 2.5
    shots = json.loads((tmp_path / "shot-list.json").read_text())
    assert all("cut_beat" in shot for shot in shots)
    from PIL import Image
    with Image.open(sheet) as im:
        assert im.size[0] > 400 and im.size[1] > 400
