"""The type slate ships with, so a page looks the same on every machine.

Three open fonts (SIL OFL 1.1, licences beside them):

  Newsreader Display display: headlines, italic for the word that matters
                     (Newsreader at its 72pt optical size, cut to static files)
  Inter              body: captions, notes, labels
  JetBrains Mono     code: commands, ids, hashes, eyebrows

Every renderer uses them the same way. SVG embeds a subset of each font it
uses. PNG goes through cairo, pointed at this folder by a fontconfig file.
draw.io names the Google Fonts family, so the editable file loads the same
type. Widths for wrapping come from the font files themselves.
"""
from __future__ import annotations

import base64
import io
import os
from functools import lru_cache
from pathlib import Path

HERE = Path(__file__).resolve().parent

# family -> {style: file}
FILES = {
    "Newsreader Display": {"normal": "NewsreaderDisplay-Regular.ttf", "italic": "NewsreaderDisplay-Italic.ttf"},
    "Inter": {"normal": "Inter.ttf"},
    "JetBrains Mono": {"normal": "JetBrainsMono.ttf"},
}
# draw.io loads these from Google Fonts by family name
GOOGLE = {"Newsreader Display": "Newsreader", "Inter": "Inter", "JetBrains Mono": "JetBrains Mono"}


def shipped(family: str) -> bool:
    return family in FILES


def _file(family: str, italic: bool) -> Path:
    styles = FILES[family]
    return HERE / styles["italic" if italic and "italic" in styles else "normal"]


@lru_cache(maxsize=8)
def _metrics(path: Path):
    from fontTools.ttLib import TTFont
    f = TTFont(path, lazy=True)
    cmap, hmtx = f.getBestCmap(), f["hmtx"]
    upm = f["head"].unitsPerEm
    space = hmtx[cmap[32]][0] if 32 in cmap else upm // 4
    widths = {cp: hmtx[name][0] for cp, name in cmap.items()}
    avg = sum(widths.get(ord(c), space) for c in "etaoinshrdlu") / 12
    return widths, upm, avg


def width(text: str, family: str, size: float, weight: int = 400, italic: bool = False, tracking: float = 0) -> float:
    """The advance width of a run of text, in px."""
    widths, upm, avg = _metrics(_file(family, italic))
    units = sum(widths.get(ord(c), avg) for c in text)
    # variable fonts measure at their default (regular); heavier weights run a little wider
    grow = 1 + max(0, weight - 400) / 300 * 0.045 if family == "Inter" else 1
    return units / upm * size * grow + tracking * len(text)


def font_face_css(used: dict[tuple[str, bool], set[str]]) -> str:
    """@font-face rules embedding only the glyphs a page uses."""
    from fontTools import subset
    rules = []
    for (family, italic), chars in sorted(used.items()):
        if family not in FILES or not chars:
            continue
        opts = subset.Options()
        opts.layout_features = ["*"]
        opts.notdef_outline = True
        font = subset.load_font(str(_file(family, italic)), opts)
        sub = subset.Subsetter(opts)
        sub.populate(text="".join(sorted(chars | {" "})))
        sub.subset(font)
        buf = io.BytesIO()
        font.save(buf)
        data = base64.b64encode(buf.getvalue()).decode()
        style = "italic" if italic else "normal"
        rules.append(f"@font-face{{font-family:'{family}';font-style:{style};font-weight:100 900;"
                     f"src:url(data:font/ttf;base64,{data}) format('truetype')}}")
    return "".join(rules)


def use_for_cairo() -> None:
    """Point fontconfig at the shipped fonts. Call before cairo draws text."""
    if os.environ.get("SLATE_FONTCONFIG_SET"):
        return
    cache = Path(os.environ.get("XDG_CACHE_HOME", Path.home() / ".cache")) / "slate" / "fontconfig"
    cache.mkdir(parents=True, exist_ok=True)
    conf = cache.parent / "fonts.conf"
    # keep the system's own fonts too: wherever this platform's fontconfig keeps its config
    base = [os.environ["FONTCONFIG_FILE"]] if os.environ.get("FONTCONFIG_FILE") else [
        "/etc/fonts/fonts.conf", "/opt/homebrew/etc/fonts/fonts.conf", "/usr/local/etc/fonts/fonts.conf"]
    includes = "".join(f'<include ignore_missing="yes">{p}</include>' for p in base)
    conf.write_text('<?xml version="1.0"?><!DOCTYPE fontconfig SYSTEM "fonts.dtd"><fontconfig>'
                    f'<dir>{HERE}</dir>{includes}<cachedir>{cache}</cachedir></fontconfig>')
    os.environ["FONTCONFIG_FILE"] = str(conf)
    os.environ["SLATE_FONTCONFIG_SET"] = "1"
