# -*- coding: utf-8 -*-
"""仓库路径与字体配置：所有构建脚本共用，避免写死绝对路径。"""
import os

TOOLS = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(TOOLS)
PAPERS = os.path.join(ROOT, "papers")          # 通用试卷 JSON（任意科目）
DIST = os.path.join(ROOT, "dist")
BUILD = os.path.join(ROOT, "build")

# 管综精修版（legacy）的数据目录：旧脚本仍从这里读取
LEGACY = os.path.join(ROOT, "legacy", "guanzong")
QUESTIONS = os.path.join(LEGACY, "questions")
ANSWERS = os.path.join(LEGACY, "answers")
INDEX = LEGACY

# 字体目录：优先环境变量 GZ_FONT_DIR，默认 Windows 字体目录
FONT_DIR = os.environ.get("GZ_FONT_DIR") or "C:/Windows/Fonts"
FONT_DIR_URL = "file:///" + FONT_DIR.replace("\\", "/").rstrip("/") + "/"
RUN_FONT_SRC = os.path.join(FONT_DIR, "SourceHanSansCN-Normal.ttf")


def fix_fonts(html):
    """把 HTML/CSS 里写死的 C:/Windows/Fonts 换成本机字体目录。"""
    return html.replace("file:///C:/Windows/Fonts/", FONT_DIR_URL).replace(
        "C:/Windows/Fonts", FONT_DIR.replace("\\", "/")
    )


def chromium_kwargs():
    """可用环境变量 GZ_CHROMIUM 指定本机已有的 Chromium 可执行文件（默认走 playwright install 的浏览器）。"""
    exe = os.environ.get("GZ_CHROMIUM")
    return {"executable_path": exe} if exe else {}


def out_dir(name):
    """返回 build/<name> 中间产物目录（自动创建）。"""
    d = os.path.join(BUILD, name)
    os.makedirs(d, exist_ok=True)
    return d


os.makedirs(DIST, exist_ok=True)
os.makedirs(BUILD, exist_ok=True)
os.makedirs(PAPERS, exist_ok=True)
