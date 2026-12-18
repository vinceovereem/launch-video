"""Project loading. Paths are relative to the project directory."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

ASPECTS = {
    "16x9": (1920, 1080),
    "9x16": (1080, 1920),
}

# Ducking gains on the music bed. Speech stays intelligible; music-only
# passages, especially the heavy struggle, stay audible. Changes are smoothed.
DUCK = {
    "intro": 0.55,
    "speech": 0.26,
    "heavy": 1.00,
    "calm": 0.70,
    "other_gap": 0.85,
    "endcard": 0.60,
}


def parse_color(value: str) -> tuple[int, int, int, int]:
    raw = value.strip().lstrip("#")
    if len(raw) == 3:
        raw = "".join(ch * 2 for ch in raw)
    if len(raw) != 6:
        raise ValueError(f"colour must be #RRGGBB, got {value!r}")
    return (
        int(raw[0:2], 16),
        int(raw[2:4], 16),
        int(raw[4:6], 16),
        255,
    )


def hex_ffmpeg(color: tuple[int, int, int, int] | str) -> str:
    if isinstance(color, str):
        color = parse_color(color)
    return f"0x{color[0]:02X}{color[1]:02X}{color[2]:02X}"


@dataclass
class Brand:
    name: str
    accent: tuple[int, int, int, int]
    text: tuple[int, int, int, int]
    dark: tuple[int, int, int, int]
    background: tuple[int, int, int, int]
    canvas: tuple[int, int, int, int]
    logo: Path | None
    font: str
    cta: str
    tagline: str
    url: str


@dataclass
class Project:
    root: Path
    data: dict
    name: str
    fps: int
    exports: list[str]
    brand: Brand
    raw_dir: Path
    references_dir: Path
    final_dir: Path
    shots_path: Path
    timings_path: Path
    vo_path: Path
    takes_path: Path
    music_path: Path
    edit_points_path: Path
    mix_path: Path
    bed_path: Path
    out_16: Path
    out_9: Path
    contact_path: Path
    encode: dict = field(default_factory=dict)
    footage_policy: str = "real-only"
    drop_at: float | None = None

    def resolve(self, rel: str | Path) -> Path:
        path = Path(rel)
        if path.is_absolute():
            return path
        return (self.root / path).resolve()

    def load_json(self, path: Path) -> dict | list:
        return json.loads(path.read_text(encoding="utf-8"))

    def duration_hint(self) -> float | None:
        value = (self.data.get("project") or {}).get("duration_s")
        return float(value) if value is not None else None


def _brand(root: Path, data: dict) -> Brand:
    block = data.get("brand") or {}
    colors = block.get("colors") or {}
    logo = block.get("logo")
    return Brand(
        name=block.get("name") or "Brand",
        accent=parse_color(colors.get("accent") or "#3D7A6A"),
        text=parse_color(colors.get("text") or "#EBEBEB"),
        dark=parse_color(colors.get("dark") or "#1B1B1B"),
        background=parse_color(colors.get("background") or "#0A0C0C"),
        canvas=parse_color(colors.get("canvas") or "#F3F1EC"),
        logo=(root / logo).resolve() if logo else None,
        font=block.get("font") or "Inter",
        cta=block.get("cta") or "",
        tagline=block.get("tagline") or "",
        url=block.get("url_on_end_card") or block.get("url") or "",
    )


def load_project(directory: str | Path) -> Project:
    root = Path(directory).resolve()
    path = root / "project.json"
    if not path.is_file():
        raise FileNotFoundError(f"No project.json in {root}. Run: launch-video init {root}")
    data = json.loads(path.read_text(encoding="utf-8"))
    proj = data.get("project") or {}
    paths = data.get("paths") or {}
    raw = root / paths.get("raw", "raw-videos")
    refs = root / paths.get("references", "references")
    final = root / paths.get("final", "final-video")
    voice = data.get("voiceover") or {}
    music = data.get("music") or {}
    outputs = data.get("outputs") or {}
    slug = (proj.get("name") or root.name or "launch").replace(" ", "-").lower()
    exports = list(proj.get("exports") or ["16x9", "9x16"])
    for aspect in exports:
        if aspect not in ASPECTS:
            raise ValueError(f"Unknown aspect {aspect!r}. Use 16x9 or 9x16.")
    fps = int(proj.get("fps") or 24)
    if fps < 1:
        raise ValueError("fps must be positive")
    return Project(
        root=root,
        data=data,
        name=proj.get("name") or slug,
        fps=fps,
        exports=exports,
        brand=_brand(root, data),
        raw_dir=raw,
        references_dir=refs,
        final_dir=final,
        shots_path=root / (data.get("shots") or "shot-list.json"),
        timings_path=root / (voice.get("timings") or "raw-videos/vo-timings.json"),
        vo_path=root / (voice.get("file") or "raw-videos/vo-clean.wav"),
        takes_path=root / (voice.get("takes") or "raw-videos/vo-takes.json"),
        music_path=root / (music.get("file") or "raw-videos/music.wav"),
        edit_points_path=root / (music.get("edit_points") or "music-edit-points.json"),
        mix_path=root / (music.get("mix") or outputs.get("mix") or "raw-videos/mix.wav"),
        bed_path=root / (music.get("bed") or "raw-videos/music-bed.wav"),
        out_16=root / (outputs.get("16x9") or f"final-video/{slug}-16x9.mp4"),
        out_9=root / (outputs.get("9x16") or f"final-video/{slug}-9x16.mp4"),
        contact_path=root / (outputs.get("contact_sheet") or "final-video/contact-sheet.png"),
        encode=dict(data.get("encode") or {}),
        footage_policy=(data.get("footage_policy") or "real-only"),
        drop_at=_maybe_float((voice.get("drop_at"))),
    )


def _maybe_float(value) -> float | None:
    if value is None or value == "":
        return None
    return float(value)


def load_shots(project: Project) -> list[dict]:
    if not project.shots_path.is_file():
        raise FileNotFoundError(f"Missing shot list: {project.shots_path}")
    raw = json.loads(project.shots_path.read_text(encoding="utf-8"))
    shots = raw["shots"] if isinstance(raw, dict) else raw
    if not isinstance(shots, list) or not shots:
        raise ValueError("shot-list.json must be a non-empty array of shots")
    cleaned = []
    for shot in shots:
        item = dict(shot)
        for key in ("src", "src9"):
            if item.get(key):
                item[key] = str((project.root / item[key]).resolve()) if not Path(item[key]).is_absolute() else item[key]
        item["t0"] = float(item["t0"])
        item["t1"] = float(item["t1"])
        if item["t1"] <= item["t0"]:
            raise ValueError(f"shot {item.get('id')} has t1 <= t0")
        cleaned.append(item)
    cleaned.sort(key=lambda s: s["t0"])
    return cleaned


def load_timings(project: Project) -> dict | None:
    if not project.timings_path.is_file():
        return None
    data = json.loads(project.timings_path.read_text(encoding="utf-8"))
    if project.drop_at is None:
        drop = data.get("drop_at")
        if drop is None:
            for take in data.get("takes") or []:
                if take.get("drop_at") is not None:
                    drop = take["drop_at"]
                    break
        if drop is not None:
            project.drop_at = float(drop)
    return data


def words_of(timings: dict | None) -> list[dict]:
    if not timings:
        return []
    words = []
    for take in timings.get("takes") or []:
        for word in take.get("words") or []:
            item = dict(word)
            item["take"] = take.get("id")
            words.append(item)
    if not words and timings.get("words"):
        words = list(timings["words"])
    words.sort(key=lambda w: float(w["start"]))
    return words


def save_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
