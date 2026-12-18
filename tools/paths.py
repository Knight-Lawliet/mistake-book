# -*- coding: utf-8 -*-
"""Repository paths and font settings shared by every builder script (no hard-coded absolute paths)."""
import os

TOOLS = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(TOOLS)
PAPERS = os.path.join(ROOT, "papers")          # generic paper JSON (any subject)
DIST = os.path.join(ROOT, "dist")
BUILD = os.path.join(ROOT, "build")

# Legacy guanzong preset data (still read by the old scripts)
LEGACY = os.path.join(ROOT, "legacy", "guanzong")
QUESTIONS = os.path.join(LEGACY, "questions")
ANSWERS = os.path.join(LEGACY, "answers")
INDEX = LEGACY

# Font folder: GZ_FONT_DIR overrides; defaults to the Windows fonts folder
FONT_DIR = os.environ.get("GZ_FONT_DIR") or "C:/Windows/Fonts"
FONT_DIR_URL = "file:///" + FONT_DIR.replace("\\", "/").rstrip("/") + "/"
RUN_FONT_SRC = os.path.join(FONT_DIR, "SourceHanSansCN-Normal.ttf")


def fix_fonts(html):
    """Rewrite the hard-coded C:/Windows/Fonts in HTML/CSS to the local font folder."""
    return html.replace("file:///C:/Windows/Fonts/", FONT_DIR_URL).replace(
        "C:/Windows/Fonts", FONT_DIR.replace("\\", "/")
    )


def chromium_kwargs():
    """GZ_CHROMIUM can point to an existing Chromium binary (default: the browser installed by playwright)."""
    exe = os.environ.get("GZ_CHROMIUM")
    return {"executable_path": exe} if exe else {}


def out_dir(name):
    """Return build/<name> (created on demand) for intermediate files."""
    d = os.path.join(BUILD, name)
    os.makedirs(d, exist_ok=True)
    return d


os.makedirs(DIST, exist_ok=True)
os.makedirs(BUILD, exist_ok=True)
os.makedirs(PAPERS, exist_ok=True)
