"""Drawn objects: things a page can show instead of a box with a word in it.

Each glyph draws in a 100 x 100 box with three colours: C for its strokes, F for
its inside, A for one small lit detail. They're line drawings at one stroke
weight, so any set of them sits together on a page.

  agent person server database envelope anchor lock key file terminal window
  chat cloud shield clock check cross frame bolt branch package phone house
"""
from __future__ import annotations

W = 5  # stroke weight in the 100-unit box


def _g(body: str, C: str, F: str, A: str) -> str:
    return (f'<g fill="none" stroke="{C}" stroke-width="{W}" stroke-linecap="round" stroke-linejoin="round">'
            + body.replace("{C}", C).replace("{F}", F).replace("{A}", A) + "</g>")


GLYPHS: dict[str, str] = {
    "agent": '<circle cx="50" cy="50" r="42" fill="{F}"/><circle cx="35" cy="45" r="5" fill="{C}" stroke="none"/>'
             '<circle cx="65" cy="45" r="5" fill="{C}" stroke="none"/><path d="M34 64 Q50 76 66 64"/>'
             '<path d="M50 8 L50 2" stroke="{A}"/><circle cx="50" cy="2" r="3" fill="{A}" stroke="none"/>',
    "person": '<circle cx="50" cy="32" r="20" fill="{F}"/><path d="M12 94 Q14 60 50 60 Q86 60 88 94 Z" fill="{F}"/>',
    "server": '<rect x="10" y="12" width="80" height="22" rx="6" fill="{F}"/><rect x="10" y="39" width="80" height="22" rx="6" fill="{F}"/>'
              '<rect x="10" y="66" width="80" height="22" rx="6" fill="{F}"/>'
              '<circle cx="24" cy="23" r="4" fill="{A}" stroke="none"/><circle cx="24" cy="50" r="4" fill="{A}" stroke="none"/>'
              '<circle cx="24" cy="77" r="4" fill="{A}" stroke="none"/>',
    "database": '<path d="M14 22 L14 78 Q14 92 50 92 Q86 92 86 78 L86 22" fill="{F}"/><ellipse cx="50" cy="22" rx="36" ry="13" fill="{F}"/>'
                '<path d="M14 50 Q14 64 50 64 Q86 64 86 50"/><circle cx="72" cy="78" r="4" fill="{A}" stroke="none"/>',
    "envelope": '<rect x="6" y="20" width="88" height="62" rx="7" fill="{F}"/><path d="M10 25 L50 56 L90 25"/>',
    "anchor": '<circle cx="50" cy="16" r="9"/><path d="M50 25 L50 90"/><path d="M32 40 L68 40"/>'
              '<path d="M16 62 Q20 90 50 90 Q80 90 84 62"/><path d="M8 70 L16 60 L26 68"/><path d="M92 70 L84 60 L74 68"/>',
    "lock": '<path d="M30 44 L30 30 Q30 10 50 10 Q70 10 70 30 L70 44"/><rect x="18" y="44" width="64" height="48" rx="9" fill="{F}"/>'
            '<circle cx="50" cy="64" r="6" fill="{A}" stroke="none"/><path d="M50 68 L50 78" stroke="{A}"/>',
    "key": '<circle cx="30" cy="50" r="18" fill="{F}"/><circle cx="30" cy="50" r="5" fill="{A}" stroke="none"/>'
           '<path d="M48 50 L92 50 M78 50 L78 64 M88 50 L88 60"/>',
    "file": '<path d="M20 6 L62 6 L82 26 L82 94 L20 94 Z" fill="{F}"/><path d="M62 6 L62 26 L82 26"/>'
            '<path d="M32 46 L70 46 M32 60 L70 60 M32 74 L56 74"/>',
    "terminal": '<rect x="6" y="14" width="88" height="72" rx="8" fill="{F}"/><path d="M6 30 L94 30"/>'
                '<path d="M22 46 L36 57 L22 68" stroke="{A}"/><path d="M44 70 L62 70" stroke="{A}"/>',
    "window": '<rect x="6" y="14" width="88" height="72" rx="8" fill="{F}"/><path d="M6 32 L94 32"/>'
              '<circle cx="18" cy="23" r="3" fill="{A}" stroke="none"/><circle cx="28" cy="23" r="3" fill="{C}" stroke="none"/>'
              '<circle cx="38" cy="23" r="3" fill="{C}" stroke="none"/>',
    "chat": '<path d="M10 18 Q10 10 18 10 L82 10 Q90 10 90 18 L90 62 Q90 70 82 70 L40 70 L22 88 L24 70 L18 70 Q10 70 10 62 Z" fill="{F}"/>'
            '<circle cx="34" cy="40" r="4" fill="{C}" stroke="none"/><circle cx="50" cy="40" r="4" fill="{C}" stroke="none"/>'
            '<circle cx="66" cy="40" r="4" fill="{A}" stroke="none"/>',
    "cloud": '<path d="M28 78 Q8 78 8 60 Q8 44 26 42 Q28 20 50 20 Q70 20 74 40 Q92 40 92 60 Q92 78 74 78 Z" fill="{F}"/>',
    "shield": '<path d="M50 6 L86 20 L86 46 Q86 76 50 94 Q14 76 14 46 L14 20 Z" fill="{F}"/><path d="M34 50 L46 62 L68 38" stroke="{A}"/>',
    "clock": '<circle cx="50" cy="50" r="42" fill="{F}"/><path d="M50 22 L50 50 L68 62"/><circle cx="50" cy="50" r="4" fill="{A}" stroke="none"/>',
    "check": '<circle cx="50" cy="50" r="42" fill="{F}"/><path d="M30 52 L44 66 L72 36"/>',
    "cross": '<circle cx="50" cy="50" r="42" fill="{F}"/><path d="M34 34 L66 66 M66 34 L34 66"/>',
    "frame": '<rect x="6" y="6" width="88" height="88" rx="10" fill="{F}" stroke-dasharray="10 8"/>',
    "bolt": '<path d="M58 4 L20 56 L48 56 L40 96 L80 40 L52 40 Z" fill="{F}"/>',
    "branch": '<circle cx="28" cy="18" r="10" fill="{F}"/><circle cx="28" cy="82" r="10" fill="{F}"/><circle cx="74" cy="34" r="10" fill="{A}" stroke="{A}"/>'
              '<path d="M28 28 L28 72 M74 44 Q74 62 28 66"/>',
    "package": '<path d="M50 6 L90 26 L90 74 L50 94 L10 74 L10 26 Z" fill="{F}"/><path d="M10 26 L50 46 L90 26 M50 46 L50 94"/>'
               '<path d="M30 16 L70 36" stroke="{A}"/>',
    "phone": '<rect x="26" y="4" width="48" height="92" rx="9" fill="{F}"/><path d="M42 14 L58 14"/><circle cx="50" cy="84" r="4" fill="{A}" stroke="none"/>',
    "house": '<path d="M10 48 L50 12 L90 48" /><path d="M20 40 L20 90 L80 90 L80 40" fill="{F}"/><rect x="42" y="62" width="16" height="28" fill="{A}" stroke="none"/>',
}


def draw(name: str, C: str, F: str = "none", A: str | None = None) -> str:
    """The glyph's SVG in its 100-unit box."""
    if name not in GLYPHS:
        raise KeyError(f"no glyph '{name}'; glyphs: {', '.join(sorted(GLYPHS))}")
    return _g(GLYPHS[name], C, F, A or C)


def standalone(name: str, size: float, C: str, F: str = "none", A: str | None = None) -> str:
    """A self-contained SVG document, for draw.io image cells."""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{size:.0f}" height="{size:.0f}" viewBox="-4 -4 108 108">'
            f'{draw(name, C, F, A)}</svg>')
