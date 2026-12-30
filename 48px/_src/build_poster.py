#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build preview.png (1600px overview poster) from manifest + preview_assets.

Renders a static, offline poster template in headless Edge, then writes the
PNG to the package root.  Requires Microsoft Edge or Chrome on Windows.
"""
from __future__ import annotations

import base64
import html
import io
import json
import os
import shutil
import subprocess
import time
from pathlib import Path

from PIL import Image

SRC = Path(__file__).resolve().parent
ROOT = SRC.parent
TEMPLATE = SRC / "poster_template.html"
CSS = SRC / "poster.css"
MANIFEST = SRC / "manifest.json"
OUT = ROOT / "preview.png"
BUILD_HTML = SRC / "_poster_build.html"

EDGE_CANDIDATES = [
    Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
    Path(r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"),
    Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
]

POSTER_W, POSTER_H = 1600, 1800


def b64_png(im: Image.Image) -> str:
    buf = io.BytesIO()
    im.save(buf, "PNG", optimize=True)
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("ascii")


def upscale(path: Path, px: int) -> Image.Image:
    with Image.open(path) as im:
        return im.convert("RGBA").resize((px, px), Image.Resampling.NEAREST)


def ui_star(size: int) -> Image.Image:
    rows = ["..G..", ".GLG.", "GLCCG", ".GLG.", "..G.."]
    pal = {"G": (224, 162, 60, 255), "L": (217, 207, 246, 255), "C": (255, 241, 220, 255)}
    cell = size // 5
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    px = im.load()
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch in pal:
                for yy in range(y * cell, (y + 1) * cell):
                    for xx in range(x * cell, (x + 1) * cell):
                        px[xx, yy] = pal[ch]
    return im


def main() -> None:
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    items = manifest["cursors"]
    by_key = {it["key"]: it for it in items}
    arrow = by_key["arrow"]

    cards = []
    for it in items:
        raw = SRC / it["master_files"][0]   # crisp 64px master art for the large gallery icons
        img = b64_png(upscale(raw, 144))
        tag = f".ani · {it['frames']} 帧" if it["animated"] else (".cur · 可选" if it["extra"] else ".cur · 静态")
        tags = " · ".join(it.get("tags", []))
        hs = it["hotspot"]
        cards.append(
            f'<div class="card{" ani" if it["animated"] else ""}">'
            f'<div class="ctop"><span class="num">{it["index"]:02d}</span><span class="ctag">{html.escape(tag)}</span></div>'
            f'<div class="cimg"><img src="{img}" width="144" height="144" alt="{html.escape(it["title"])}"></div>'
            f'<div class="ctitle">{html.escape(it["title"])}</div>'
            f'<div class="csub">{html.escape(tags or it["subtitle"])}</div>'
            f'<div class="cfoot"><span class="role">{html.escape(it["role_label"])}</span><span class="hot">热点 {hs[0]}, {hs[1]}</span></div>'
            f'</div>'
        )

    arrow_master = SRC / arrow["master_files"][0]
    arrow48_raw = SRC / arrow["preview_files"][0]
    strip_frames = [0, 2, 4, 7, 10, 12, 16, 18]
    strip_html = []
    for fi in strip_frames:
        im = upscale(SRC / arrow["master_files"][fi], 96)
        strip_html.append(f'<div class="aframe"><img src="{b64_png(im)}" width="96" height="96" alt="01_arrow.ani f{fi:02d}"><span>f{fi:02d}</span></div>')
    star = ui_star(90)
    tokens = {
        "__POSTER_CSS__": CSS.read_text(encoding="utf-8"),
        "__N_FILES__": str(manifest["counts"]["files"]),
        "__N_ROLES__": str(manifest["counts"]["roles"]),
        "__N_ANIMATED__": str(manifest["counts"]["animated"]),
        "__N_STATIC__": str(manifest["counts"]["static"]),
        "__STAR__": b64_png(star),
        "__HERO_IMG__": b64_png(upscale(arrow_master, 448)),
        "__ARROW48__": b64_png(upscale(arrow48_raw, 48)),
        "__ARROW96__": b64_png(upscale(arrow48_raw, 96)),
        "__ARROW_STRIP__": "".join(strip_html),
        "__CARDS__": "\n".join(cards),
    }
    page = TEMPLATE.read_text(encoding="utf-8")
    for k, v in tokens.items():
        page = page.replace(k, v)
    BUILD_HTML.write_text(page, encoding="utf-8")

    browser = next((p for p in EDGE_CANDIDATES if p.is_file()), None)
    if browser is None:
        raise SystemExit("No Edge/Chrome found; cannot render poster")
    profile = SRC / "_poster_edge_profile"
    if profile.exists():
        shutil.rmtree(profile, ignore_errors=True)
    url = BUILD_HTML.as_uri()
    args = [
        str(browser), "--headless=new", "--disable-gpu", "--hide-scrollbars", "--no-first-run",
        "--no-default-browser-check", "--allow-file-access-from-files", "--force-device-scale-factor=1",
        f"--user-data-dir={profile}", f"--window-size={POSTER_W},{POSTER_H}",
        f"--screenshot={OUT}", url,
    ]
    run = subprocess.run(args, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=90)
    deadline = time.time() + 20
    while time.time() < deadline and (not OUT.exists() or OUT.stat().st_size < 50000):
        time.sleep(0.25)
    if not OUT.exists() or OUT.stat().st_size < 50000:
        raise SystemExit(f"poster screenshot failed: {run.stderr[-800:]}")
    with Image.open(OUT) as im:
        if im.size != (POSTER_W, POSTER_H):
            print(f"WARN poster size {im.size} != {(POSTER_W, POSTER_H)}")
        else:
            print(f"Poster: {OUT} ({OUT.stat().st_size:,} bytes, {im.size[0]}x{im.size[1]})")
    # Keep the source folder clean; the temp HTML is kept only during build.
    try:
        BUILD_HTML.unlink()
    except OSError:
        pass
    shutil.rmtree(profile, ignore_errors=True)


if __name__ == "__main__":
    main()
