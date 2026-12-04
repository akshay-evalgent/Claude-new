"""Fonts for captions and titles. Both are under the SIL Open Font License and fetched on first use."""
from __future__ import annotations

import os
import urllib.request
from pathlib import Path

BASE = "https://raw.githubusercontent.com/google/fonts/main/ofl/"
FONTS = {
    "caption": ("Poppins ExtraBold", "poppins/Poppins-ExtraBold.ttf"),       # stands in for Futura Bold
    "title": ("DM Serif Display", "dmserifdisplay/DMSerifDisplay-Regular.ttf"),
}
FALLBACK = {"caption": "DejaVu Sans", "title": "DejaVu Serif"}


def cache_dir() -> Path:
    root = Path(os.environ.get("SHORTGEN_CACHE") or Path.home() / ".cache" / "shortgen")
    path = root / "fonts"
    path.mkdir(parents=True, exist_ok=True)
    return path


def ensure(log=print) -> tuple[Path, dict]:
    """Returns (folder holding the font files, {role: font family name for libass})."""
    folder, names = cache_dir(), {}
    for role, (family, rel) in FONTS.items():
        target = folder / Path(rel).name
        if not target.exists():
            try:
                with urllib.request.urlopen(BASE + rel, timeout=30) as resp:
                    data = resp.read()
                if len(data) < 10000:
                    raise OSError("download too small")
                target.write_bytes(data)
                log(f"  font {family} saved to {target}")
            except Exception as exc:  # network blocked: fall back to a system font, say so
                log(f"  font {family} not downloaded ({exc}); using {FALLBACK[role]}")
        names[role] = family if target.exists() else FALLBACK[role]
    return folder, names
