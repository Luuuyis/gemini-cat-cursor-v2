#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build the self-contained interactive preview (preview.html) for the 48px edition.

All copy counts, filenames, hotspots, frame counts, delays and artwork are read
from _src/manifest.json + _src/preview_assets.  Every image is embedded as a PNG
data URI, so the page works offline from file:// with no network requests.
"""
from __future__ import annotations

import base64
import io
import json
import re
from pathlib import Path

from PIL import Image

SRC = Path(__file__).resolve().parent
ROOT = SRC.parent
ASSETS = SRC / "preview_assets"
TEMPLATE = SRC / "preview_template.html"
CSS = SRC / "preview.css"
JS = SRC / "preview.js"
MANIFEST = SRC / "manifest.json"
OUT = ROOT / "preview.html"

NATIVE = 48
PREVIEW_PX = 192
SPOT_PX = 320

FALLBACK = {
    "arrow": "default", "help": "help", "working": "progress", "busy": "wait",
    "precision": "crosshair", "text": "text", "handwriting": "text",
    "unavailable": "not-allowed", "resize_ns": "ns-resize", "resize_we": "ew-resize",
    "resize_nwse": "nwse-resize", "resize_nesw": "nesw-resize", "move": "move",
    "alternate": "default", "link": "pointer", "pin": "default", "person": "default",
    "arrow_static": "default",
}

# Frame-by-frame reading of 01_arrow.ani.  Index == frame number.
ARROW_HINTS = [
    ("猫猫坐好", "idle", "IDLE", "待机", "猫猫坐好，尾巴轻轻摆在右边。"),
    ("猫猫坐好", "idle", "IDLE", "待机", "箭头守着左上，紫猫在右下安静地看着你。"),
    ("摇尾巴", "tail", "TAIL", "摇尾", "尾巴向左摆一摆，像在跟你打招呼。"),
    ("摇尾巴", "tail", "TAIL", "摇尾", "尾巴摆到最高点，轻快得像一颗小钟摆。"),
    ("抖抖左耳", "ear", "EAR", "抖耳", "左耳轻轻抖了一下，机灵地听声。"),
    ("回正", "idle", "IDLE", "待机", "脑袋回正，继续看着你。"),
    ("半眯眼", "blink", "BLINK", "眨眼", "眼睛慢慢眯起来，准备眨一下。"),
    ("眨眼！", "blink", "BLINK", "眨眼", "咔哒——眨了一下眼，尾巴还翘着。"),
    ("睁眼", "blink", "BLINK", "眨眼", "慢慢把眼睛睁开，回到半睁眼。"),
    ("回正", "idle", "IDLE", "待机", "坐好，尾巴又轻轻摆起来。"),
    ("抬头看", "look", "LOOK", "抬头", "小脑袋往左上偏一偏，好奇地看。"),
    ("抬头看", "look", "LOOK", "抬头", "眼睛亮亮的，继续往左上张望。"),
    ("睁大眼睛", "look", "LOOK", "抬头", "睁大眼——像是发现了什么新鲜事。"),
    ("回正", "idle", "IDLE", "待机", "脑袋回正，坐得更精神了。"),
    ("摇尾巴", "tail", "TAIL", "摇尾", "尾巴又向左摆一下，满格好心情。"),
    ("卷尾巴", "tail", "TAIL", "摇尾", "尾巴卷成一个小钩子，得意地翘起来。"),
    ("抖抖右耳", "ear", "EAR", "抖耳", "右耳轻轻抖一下，软乎乎的。"),
    ("点点头", "nod", "NOD", "点头", "脑袋轻轻点了一下，像在说「好呀」。"),
    ("点头 + 眨眼", "nod", "NOD", "点头", "点头的同时眨一下眼，可爱加倍。"),
    ("摇尾巴", "tail", "TAIL", "摇尾", "尾巴再摆一摆，准备回到开头。"),
]


def b64_png(im: Image.Image) -> str:
    buf = io.BytesIO()
    im.save(buf, "PNG", optimize=True)
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("ascii")


def raw_uri(path: Path) -> str:
    return "data:image/png;base64," + base64.b64encode(path.read_bytes()).decode("ascii")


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


def fmt_ms(v: float) -> str:
    s = f"{v:.2f}".rstrip("0").rstrip(".")
    return s or "0"


def main() -> None:
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    items = manifest["cursors"]
    by_key = {it["key"]: it for it in items}
    arrow = by_key["arrow"]

    def load_raws(item: dict, field: str = "preview_files") -> list[Image.Image]:
        out = []
        for rel in item[field]:
            with Image.open(SRC / rel) as im:
                out.append(im.convert("RGBA"))
        return out

    cursor_data: dict[str, dict] = {}
    for item in items:
        key = item["key"]
        raws = load_raws(item, "preview_files")         # Windows display capture at 48px (CSS cursors, samples)
        masters = load_raws(item, "master_files")       # crisp 64x64 original frames (large showcase images)
        if any(im.size != (NATIVE, NATIVE) for im in raws):
            raise SystemExit(f"{key}: 48px display capture is not {NATIVE}x{NATIVE}")
        if any(im.size != (64, 64) for im in masters):
            raise SystemExit(f"{key}: master frame is not 64x64")
        if len(raws) != len(masters):
            raise SystemExit(f"{key}: display/master frame count mismatch")
        animated = bool(item["animated"])
        delay = float(item["delay_ms"])
        jiffies = int(item["jiffies"])
        n = int(item["frames"])
        duration = float(item["duration_ms"])
        if animated:
            dur_short = f"{n} 帧 · 一轮 {duration / 1000:.2f} s"
            rate_label = f"{fmt_ms(delay)} ms/帧（{jiffies} jiffies）"
        else:
            dur_short = "静态 · 不循环"
            rate_label = "—"
        fx, fy = item["hotspot"]
        roles = list(item.get("roles", []))
        role_label = item.get("role_label") or (" / ".join(roles) if roles else "—")
        tags = list(item.get("tags", []))
        cursor_data[key] = {
            "key": key,
            "index": item["index"],
            "title": item["title"],
            "short": item["short"],
            "subtitle": item["subtitle"],
            "rolesLabel": " / ".join(roles) if roles else "—",
            "roleLabel": role_label,
            "kind": item["kind"],
            "animated": animated,
            "extra": bool(item.get("extra")),
            "frameCount": n,
            "delay": delay,
            "jiffies": jiffies,
            "durationMs": duration,
            "durShort": dur_short,
            "lenLabel": dur_short,
            "rateLabel": rate_label,
            "filename": item["filename"],
            "tag": item["tag"],
            "fmt": item["fmt"],
            "sizesLabel": item.get("sizes_label") or f"{NATIVE} × {NATIVE} px · 48 档显示",
            "hotLabel": f"({fx}, {fy}) px",
            "hotAllLabel": f"{NATIVE}px · ({fx}, {fy})",
            "hotspot": [fx, fy],
            "fallback": FALLBACK[key],
            "tip": item["tip"],
            "motion": item.get("motion", ""),
            "motionShort": " · ".join(tags) if tags else "极简静态",
            "note": item["note"],
            "badge": item["badge"],
            "tags": tags,
            "poster": int(item.get("poster_frame", 0)),
            "cursorFrames": [raw_uri(SRC / rel) for rel in item["preview_files"]],
            "previewFrames": [b64_png(im.resize((PREVIEW_PX, PREVIEW_PX), Image.Resampling.NEAREST)) for im in masters],
        }
        if key == "arrow":
            cursor_data[key]["spotFrames"] = [b64_png(im.resize((SPOT_PX, SPOT_PX), Image.Resampling.NEAREST)) for im in masters]

    if len(ARROW_HINTS) != cursor_data["arrow"]["frameCount"]:
        raise SystemExit("ARROW_HINTS length does not match arrow frame count")

    hints = [
        {"label": label, "mood": mood, "moodEn": en, "tag": tag, "status": status}
        for label, mood, en, tag, status in ARROW_HINTS
    ]

    kit = {
        "version": manifest["version"],
        "native": NATIVE,
        "counts": manifest["counts"],
        "order": [it["key"] for it in items],
        "animatedOrder": [it["key"] for it in items if it["animated"]],
        "arrowHints": hints,
        "cursors": cursor_data,
    }

    # Small UI art: brand arrow, two UI stars, samples from the main pointer.
    with Image.open(SRC / arrow["preview_files"][0]) as im:
        arrow0 = im.convert("RGBA")            # 48px Windows display capture
    with Image.open(SRC / arrow["master_files"][0]) as im:
        arrow_master0 = im.convert("RGBA")     # crisp 64px master frame
    brand = arrow_master0.resize((32, 32), Image.Resampling.NEAREST)
    sample_native = arrow0
    sample_2x = arrow0.resize((96, 96), Image.Resampling.NEAREST)
    star30 = ui_star(30)
    star60 = ui_star(60)
    favicon = b64_png(star30)

    tokens = {
        "__VERSION__": manifest["version"],
        "__VERSION_MINOR__": ".".join(manifest["version"].split(".")[:2]),
        "__N_FILES__": str(manifest["counts"]["files"]),
        "__N_DESIGNS__": str(manifest["counts"]["files"]),
        "__N_ROLES__": str(manifest["counts"]["roles"]),
        "__N_ANIMATED__": str(manifest["counts"]["animated"]),
        "__N_STATIC__": str(manifest["counts"]["static"]),
        "__N_FRAMES__": str(manifest["counts"]["frames"]),
        "__NATIVE__": str(NATIVE),
        "__ARROW_FILE__": arrow["filename"],
        "__ARROW_HERO0__": cursor_data["arrow"]["spotFrames"][0],
        "__ARROW_INFO0__": cursor_data["arrow"]["previewFrames"][0],
        "__ARROW_SAMPLE_NATIVE__": b64_png(sample_native),
        "__ARROW_SAMPLE_2X__": b64_png(sample_2x),
        "__BRAND__": b64_png(brand),
        "__STAR30__": b64_png(star30),
        "__STAR60__": b64_png(star60),
        "__FAVICON__": favicon,
    }

    html = TEMPLATE.read_text(encoding="utf-8")
    for token, value in tokens.items():
        html = html.replace(token, value)
    html = html.replace("__CSS__", CSS.read_text(encoding="utf-8"))
    html = html.replace("__APP_JS__", JS.read_text(encoding="utf-8"))
    html = html.replace("__KIT_DATA__", json.dumps(kit, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/"))

    leftovers = sorted(set(re.findall(r"__[A-Z][A-Z0-9_]+__", html)) - {"__KIT__"})
    if leftovers:
        raise SystemExit(f"unresolved template tokens: {leftovers[:20]}")
    OUT.write_text(html, encoding="utf-8")
    print(f"Preview: {OUT} ({OUT.stat().st_size:,} bytes, {len(items)} cursors, {sum(len(v['cursorFrames']) for v in cursor_data.values())} 48px display frames embedded)")


if __name__ == "__main__":
    main()
