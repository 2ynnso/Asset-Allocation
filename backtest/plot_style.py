"""
Matplotlib plot style helpers.

Keep Korean font setup centralized so chart text does not silently fall back to
a Latin-only font when a script overrides the font family.
"""

from pathlib import Path
import os
import warnings


PROJECT_ROOT = Path(__file__).resolve().parents[1]
MPLCONFIGDIR = PROJECT_ROOT / ".matplotlib_cache"
MPLCONFIGDIR.mkdir(exist_ok=True)
os.environ.setdefault("MPLCONFIGDIR", str(MPLCONFIGDIR))

import matplotlib
matplotlib.use("Agg", force=True)
import matplotlib.font_manager as fm
from matplotlib.ft2font import FT2Font
from matplotlib.font_manager import FontProperties


KOREAN_FONT_CANDIDATES = [
    "Apple SD Gothic Neo",
    "AppleGothic",
    "NanumGothic",
    "NanumBarunGothic",
]


def _supports_korean(font_path: str) -> bool:
    try:
        return ord("한") in FT2Font(font_path).get_charmap()
    except RuntimeError:
        return False


def setup_korean_font(verbose: bool = False) -> FontProperties:
    """Configure Matplotlib to use a font with Korean glyphs."""
    fonts_by_name = {}
    for font in fm.fontManager.ttflist:
        fonts_by_name.setdefault(font.name, []).append(font)

    for name in KOREAN_FONT_CANDIDATES:
        for font in fonts_by_name.get(name, []):
            if _supports_korean(font.fname):
                matplotlib.rcParams["font.family"] = [font.name]
                matplotlib.rcParams["font.sans-serif"] = [font.name]
                matplotlib.rcParams["axes.unicode_minus"] = False
                if verbose:
                    print(f"폰트: {font.name}")
                return FontProperties(fname=font.fname)

    matplotlib.rcParams["axes.unicode_minus"] = False
    warnings.warn(
        "Korean font not found. Install Apple SD Gothic Neo, AppleGothic, "
        "NanumGothic, or NanumBarunGothic to prevent broken Korean text.",
        RuntimeWarning,
    )
    return FontProperties()
