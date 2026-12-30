"""
Gemini 紫猫指针 v2 · 96px 大号版 — artwork builder

Source design: D:\\AI-Studio\\05-gemini-cat-cursors-v2 (read-only input).
This edition keeps every outline, gap, colour, frame order and timing of the
finished v2 set, and re-renders the whole 32-cell artwork on a native 96x96
canvas (3x nearest-neighbour: one original cell -> 3x3 screen pixels).

Outputs
  cursors/*.cur, *.ani      Windows native 96x96 files (single size)
  _src/preview_assets/...   96x96 PNG frames used by poster + preview builder
  _src/manifest.json        one machine-readable source of truth
"""

from __future__ import annotations

import json
import math
import os
import struct
from pathlib import Path
from typing import Dict, List, Tuple

from PIL import Image, ImageDraw, ImageFont


SRC_DIR = Path(__file__).resolve().parent
ROOT = SRC_DIR.parent
OUT_CURSORS = ROOT / "cursors"
OUT_PNG = SRC_DIR / "preview_assets"
FRAMES_JSON = SRC_DIR / "cat_frames.json"
MANIFEST = SRC_DIR / "manifest.json"

GRID = 32
SCALE = 3
NATIVE = GRID * SCALE
RGBA = Tuple[int, int, int, int]

def hex_rgba(h: str, a: int = 255) -> RGBA:
    h = h.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), a)

PAL: Dict[str, RGBA] = {
    ".": (0, 0, 0, 0),
    " ": (0, 0, 0, 0),
    "#": hex_rgba("#947fd6"),
    "s": hex_rgba("#735eb5"),
    "o": hex_rgba("#141413"),
    "q": hex_rgba("#b6a7e6"),
    "Q": hex_rgba("#d9cff6"),
    "W": hex_rgba("#ffffff"),
    "D": hex_rgba("#2b1c54"),
    "d": hex_rgba("#523d8a"),
    "R": hex_rgba("#e05561"),
    "r": hex_rgba("#9b2c38"),
}

with FRAMES_JSON.open("r", encoding="utf-8") as f:
    RAW_FRAMES = json.load(f)

def get_cat(name: str) -> List[str]:
    return RAW_FRAMES[name]

ARROW_CLEAN = [
    "D..........",
    "DD.........",
    "DWD........",
    "DWWD.......",
    "DWWWD......",
    "DWWWWD.....",
    "DWWWWWD....",
    "DWWWWWWD...",
    "DWWWWWWWD..",
    "DWWWWWWWWD.",
    "DWWWWWDDDDD",
    "DWWDDWD....",
    "DWWD.DWD...",
    "DWD..DWD...",
    "DD....DWD..",
    "D......DD..",
]

HAND_CLEAN = [
    "...DD.......",
    "..DWD.......",
    "..DWD.......",
    "..DWD.DD.DD.",
    "..DWWDDWDDWD",
    ".DDWWWDWWDWD",
    "DWWDWWWWWWWD",
    "DWWWWWWWWWWD",
    ".DWWWWWWWWWD",
    ".DWWWWWWWWWD",
    "..DWWWWWWWD.",
    "..D#######D.",
    "...DDDDDDD..",
]

def blank(w: int = GRID, h: int = GRID) -> List[List[str]]:
    return [["." for _ in range(w)] for _ in range(h)]

def blit(cv: List[List[str]], spr: List[str], x0: int, y0: int) -> None:
    H, W = len(cv), len(cv[0])
    for ry, row in enumerate(spr):
        for rx, ch in enumerate(row):
            if ch in (".", " "):
                continue
            x, y = x0 + rx, y0 + ry
            if 0 <= x < W and 0 <= y < H:
                cv[y][x] = ch

def plot(cv: List[List[str]], pts: List[Tuple[int, int, str]]) -> None:
    H, W = len(cv), len(cv[0])
    for x, y, ch in pts:
        if 0 <= x < W and 0 <= y < H:
            cv[y][x] = ch

WHITE_HALO = True


def add_halo(cv: List[List[str]], ch: str = "W") -> List[List[str]]:
    # 96px large edition: same crisp 1-cell white sticker rim as the 64px master,
    # around 3x pixel art.
    if not WHITE_HALO:
        return [r[:] for r in cv]
    H, W = len(cv), len(cv[0])
    out = [r[:] for r in cv]
    for y in range(H):
        for x in range(W):
            if cv[y][x] != ".":
                continue
            for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                nx, ny = x + dx, y + dy
                if 0 <= nx < W and 0 <= ny < H and cv[ny][nx] != ".":
                    out[y][x] = ch
                    break
    return out

def render_img(cv: List[List[str]], scale: int = 1) -> Image.Image:
    H, W = len(cv), len(cv[0])
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    px = im.load()
    for y in range(H):
        for x in range(W):
            c = cv[y][x]
            if c != ".":
                px[x, y] = PAL[c]
    return im.resize((W * scale, H * scale), Image.Resampling.NEAREST) if scale != 1 else im

CAT_BR_X, CAT_BR_Y = 13, 19

def place_cat_br(cv: List[List[str]], frame_name: str, dx: int = 0, dy: int = 0) -> None:
    blit(cv, get_cat(frame_name), CAT_BR_X + dx, CAT_BR_Y + dy)

def draw_tiny_dots(cv: List[List[str]], x: int, y: int, phase: int) -> None:
    for i in range(3):
        lvl = (phase - i) % 3
        col = "s" if lvl == 0 else ("#" if lvl == 1 else "Q")
        plot(cv, [(x + i * 4, y - (1 if lvl == 0 else 0), col)])

def draw_mini_sparkle(cv: List[List[str]], cx: int, cy: int, col: str = "q", big: bool = False) -> None:
    if big:
        plot(cv, [(cx, cy, "W"), (cx - 1, cy, col), (cx + 1, cy, col), (cx, cy - 1, col), (cx, cy + 1, col)])
    else:
        plot(cv, [(cx, cy, col)])

def build_01_arrow_frames() -> List[List[List[str]]]:
    seq = [
        ("idle_up",       0), ("idle_up",       0), ("idle_sway",     0), ("idle_sway",     0),
        ("idle_twitchL",  0), ("idle_up",       0), ("idle_half",     0), ("idle_blink",    0),
        ("idle_half",     0), ("idle_up",       0), ("idle_upL",      0), ("idle_upL",      0),
        ("idle_upEyes",   0), ("idle_up",       0), ("idle_sway",     0), ("idle_curl",     0),
        ("idle_twitchR",  0), ("idle_nod",      0), ("idle_nodBlink", 0), ("idle_sway",     0),
    ]
    out = []
    for fname, dy in seq:
        c = blank()
        blit(c, ARROW_CLEAN, 1, 1)
        place_cat_br(c, fname, dy=dy)
        out.append(add_halo(c))
    return out

def build_01_arrow_static() -> List[List[str]]:
    c = blank()
    blit(c, ARROW_CLEAN, 1, 1)
    place_cat_br(c, "idle_up")
    return add_halo(c)

def build_02_help_frames() -> List[List[List[str]]]:
    q_glyph = [
        ".DDD.",
        "DQQQD",
        "DQ.QD",
        "..DQD",
        ".DQD.",
        ".DD..",
        ".DQ..",
        ".DD..",
    ]
    seq = [
        ("idle_upEyes", 0), ("idle_upL", 0), ("idle_upR", -1), ("idle_twitchL", -1),
        ("tilt_1", 0), ("tilt_1", 0), ("idle_half", 0), ("idle_blink", 0),
        ("idle_upEyes", -1), ("idle_upL", -1), ("idle_twitchR", 0), ("idle_sway", 0),
    ]
    out = []
    for fname, qy in seq:
        c = blank()
        blit(c, ARROW_CLEAN, 1, 1)
        blit(c, q_glyph, 16, 4 + qy)
        place_cat_br(c, fname)
        out.append(add_halo(c))
    return out

def build_03_working_frames() -> List[List[List[str]]]:
    seq = [
        ("walk_A",     0), ("walk_mid1",  1), ("walk_B",    2), ("walk_mid2", 0),
        ("walk_A",     1), ("walk_mid1",  2), ("walk_blink", 0), ("walk_mid2", 1),
        ("walk_A",     2), ("walk_mid1",  0), ("walk_B",    1), ("walk_mid2", 2),
    ]
    out = []
    for fname, dot_phase in seq:
        c = blank()
        blit(c, ARROW_CLEAN, 1, 1)
        place_cat_br(c, fname)
        draw_tiny_dots(c, 17, 15, dot_phase)
        out.append(add_halo(c))
    return out

def build_04_busy_frames() -> List[List[List[str]]]:
    seq = [
        ("loaf_open", 0, 0), ("loaf_open", 0, 0), ("loaf_sway", 0, 1), ("loaf_sway", 0, 1),
        ("loaf_shut", 0, 1), ("loaf_shut", 0, 2), ("loaf_curl", 0, 2), ("loaf_curl", 0, 3),
        ("loaf_shut", 0, 3), ("loaf_shut", 0, 2), ("loaf_curl", 0, 1), ("loaf_open", 0, 0),
        ("loaf_sway", 0, 0), ("loaf_open", 0, 1), ("loaf_shut", 0, 1), ("loaf_open", 0, 0),
    ]
    z_small = [
        "###",
        ".#.",
        "###",
    ]
    out = []
    for i, (fname, dy, ph) in enumerate(seq):
        c = blank()
        blit(c, get_cat(fname), 8, 11 + dy)
        draw_tiny_dots(c, 12, 9, i % 3)
        if ph in (1, 2):
            blit(c, z_small, 23, 8 - ph)
        out.append(add_halo(c))
    return out

def build_05_precision() -> List[List[str]]:
    c = blank()
    for d in range(4, 12):
        col = "D" if d == 11 else "#"
        c[16][16 - d] = col
        c[16][16 + d] = col
        c[16 - d][16] = col
        c[16 + d][16] = col
    for d in range(5, 11):
        c[15][16 - d] = "D"; c[17][16 - d] = "D"
        c[15][16 + d] = "D"; c[17][16 + d] = "D"
        c[16 - d][15] = "D"; c[16 - d][17] = "D"
        c[16 + d][15] = "D"; c[16 + d][17] = "D"
    c[16][16] = "s"
    return add_halo(c)

def build_06_text_frames() -> List[List[List[str]]]:
    seq = [
        "idle_lookL", "idle_lookL", "idle_lookR", "idle_lookR",
        "idle_up",    "idle_half",  "idle_blink", "idle_half",
        "idle_lookL", "idle_nod",   "idle_lookR", "idle_sway",
    ]
    out = []
    for fname in seq:
        c = blank()
        for y in range(6, 24):
            c[y][5] = "D"; c[y][6] = "#"; c[y][7] = "D"
        for x in range(3, 10):
            c[5][x] = "D"
            c[6][x] = "q" if 4 <= x <= 8 else "D"
            c[24][x] = "D"
            c[23][x] = "q" if 4 <= x <= 8 else "D"
        c[6][6] = "W"; c[23][6] = "W"
        place_cat_br(c, fname)
        out.append(add_halo(c))
    return out

def build_07_handwriting_frames() -> List[List[List[str]]]:
    seq = [
        ("idle_lookL", 0), ("groom_1", 0), ("groom_2", 0), ("idle_lookL", 0),
        ("idle_nod", 0),   ("idle_half", 0), ("idle_blink", 0), ("idle_nod", 0),
        ("idle_sway", 0),  ("idle_upL", 0), ("idle_lookL", 0), ("idle_curl", 0),
    ]
    out = []
    for fname, _ in seq:
        c = blank()
        for i in range(11):
            x, y = 3 + i, 20 - i
            c[y][x] = "#" if i % 2 == 0 else "q"
            c[y - 1][x] = "D"
            c[y][x + 1] = "D"
        plot(c, [(1, 22, "D"), (2, 21, "D"), (2, 22, "D"), (3, 21, "W"), (1, 21, "D")])
        plot(c, [(14, 9, "s"), (15, 8, "s"), (14, 8, "D"), (15, 7, "D"), (16, 8, "D"), (16, 9, "D"), (15, 10, "D")])
        place_cat_br(c, fname)
        out.append(add_halo(c))
    return out

def build_08_unavailable_frames() -> List[List[List[str]]]:
    seq = [
        ("airplane_1",  0), ("airplane_2", -1), ("airplane_2",  1), ("airplane_3",  0),
        ("airplane_1",  0), ("airplane_2",  1), ("airplane_2", -1), ("airplane_1",  0),
        ("airplane_3",  0), ("airplane_1",  0),
    ]
    out = []
    for fname, dx in seq:
        c = blank()
        cx, cy = 8, 8
        for y in range(GRID):
            for x in range(GRID):
                dist = math.hypot(x - cx, y - cy)
                if 4.7 <= dist <= 6.4:
                    c[y][x] = "R"
                elif 3.9 <= dist < 4.7 or 6.4 < dist <= 7.2:
                    c[y][x] = "r"
        for t in range(-4, 5):
            c[cy + t][cx + t] = "R"
            if abs(t) < 4:
                c[cy + t][cx + t + 1] = "R"
        place_cat_br(c, fname, dx=min(dx, 0))
        out.append(add_halo(c))
    return out

def build_09_resize_ns() -> List[List[str]]:
    c = blank()
    for y in range(7, 25):
        c[y][14] = "D"; c[y][15] = "#"; c[y][16] = "q"; c[y][17] = "#"; c[y][18] = "D"
    for i in range(6):
        for x in range(16 - i, 17 + i):
            c[3 + i][x] = "D" if (x == 16 - i or x == 16 + i or (i == 5 and abs(x - 16) > 1)) else ("q" if x == 16 else "#")
            c[28 - i][x] = "D" if (x == 16 - i or x == 16 + i or (i == 5 and abs(x - 16) > 1)) else ("q" if x == 16 else "#")
    return add_halo(c)

def build_10_resize_we() -> List[List[str]]:
    ns = build_09_resize_ns()
    return [[ns[x][y] for x in range(GRID)] for y in range(GRID)]

def build_11_resize_nwse() -> List[List[str]]:
    c = blank()
    for i in range(7, 25):
        for x, y in ((i, i), (i - 1, i), (i, i - 1), (i + 1, i), (i, i + 1)):
            if 0 <= x < GRID and 0 <= y < GRID:
                c[y][x] = "q" if (x, y) == (i, i) else "#"
    head_tl = [
        "DDDDDDD",
        "D#####D",
        "D#qq#D.",
        "D#q#D..",
        "D##D...",
        "D#D....",
        "DD.....",
    ]
    head_br = [
        ".....DD",
        "....D#D",
        "...D##D",
        "..D#q#D",
        ".D#qq#D",
        "D#####D",
        "DDDDDDD",
    ]
    blit(c, head_tl, 5, 5)
    blit(c, head_br, 20, 20)
    pts = []
    for y in range(GRID):
        for x in range(GRID):
            if c[y][x] in ("#", "q"):
                for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                    nx, ny = x + dx, y + dy
                    if 0 <= nx < GRID and 0 <= ny < GRID and c[ny][nx] == ".":
                        pts.append((nx, ny))
    for x, y in pts:
        c[y][x] = "D"
    return add_halo(c)

def build_12_resize_nesw() -> List[List[str]]:
    return [row[::-1] for row in build_11_resize_nwse()]

def build_13_move_frames() -> List[List[List[str]]]:
    arrows_4way = [
        ".......D.......",
        "......DWD......",
        ".....DWqWD.....",
        "....DWWqWWD....",
        "......DWD......",
        "...D..DWD..D...",
        "..DWDDDWDDDWD..",
        ".DWqWWWWWWWqWD.",
        "..DWDDDWDDDWD..",
        "...D..DWD..D...",
        "......DWD......",
        "....DWWqWWD....",
        ".....DWqWD.....",
        "......DWD......",
        ".......D.......",
    ]
    seq = ["dangle_1", "dangle_2", "dangle_1", "dangle_2", "happy_wide", "dangle_1", "dangle_2", "dangle_1"]
    out = []
    for i, fname in enumerate(seq):
        c = blank()
        blit(c, arrows_4way, 1, 1)
        place_cat_br(c, fname, dy=-1 if i % 2 == 1 else 0)
        out.append(add_halo(c))
    return out

def build_14_alternate_frames() -> List[List[List[str]]]:
    up_arr = [
        "....D....",
        "...DWD...",
        "..DWWWD..",
        ".DWWWWWD.",
        "DWWWWWWWD",
        "DDDWWWDDD",
        "..DWWWD..",
        "..DWWWD..",
        "..DWWWD..",
        "..DWWWD..",
        "..DWWWD..",
        "...DDD...",
    ]
    seq = [
        "idle_upEyes", "idle_upEyes", "idle_twitchL", "idle_upL", "idle_upR",
        "idle_upEyes", "idle_half",   "idle_blink",   "idle_upEyes", "idle_sway",
    ]
    out = []
    for fname in seq:
        c = blank()
        blit(c, up_arr, 3, 2)
        place_cat_br(c, fname)
        out.append(add_halo(c))
    return out

def build_15_link_frames() -> List[List[List[str]]]:
    seq = [
        ("idle_up",     0, 0),
        ("happy_1",     0, 0),
        ("happy_2",     0, 0),
        ("happy_cheer", 0, 1),
        ("happy_1",     0, 0),
        ("idle_upEyes", 0, 0),
        ("idle_sway",   1, 0),
        ("idle_half",   0, 0),
        ("idle_blink",  0, 0),
        ("idle_up",     0, 0),
    ]
    out = []
    for fname, hand_bob, sp in seq:
        c = blank()
        blit(c, HAND_CLEAN, 2, 2 + hand_bob)
        place_cat_br(c, fname)
        if sp:
            draw_mini_sparkle(c, 26, 15, "q", big=True)
        out.append(add_halo(c))
    return out

def build_16_pin_frames() -> List[List[List[str]]]:
    pin = [
        "..DDD..",
        ".D###D.",
        "D##W##D",
        "D#WWW#D",
        "D##W##D",
        ".D###D.",
        ".D###D.",
        "..D#D..",
        "..D#D..",
        "...D...",
    ]
    seq = ["idle_lookL", "idle_lookL", "idle_half", "idle_blink", "idle_lookL", "idle_sway", "idle_twitchR", "idle_up"]
    out = []
    for i, fname in enumerate(seq):
        c = blank()
        blit(c, pin, 4, 7 + (-1 if i in (2, 3) else 0))
        place_cat_br(c, fname)
        out.append(add_halo(c))
    return out

def build_17_person_frames() -> List[List[List[str]]]:
    seq = [
        "idle_up", "idle_up", "idle_sway", "idle_twitchL",
        "idle_half", "idle_blink", "idle_half", "idle_up",
        "groom_1", "groom_2", "groom_1", "groom_2",
        "happy_1", "idle_sway",
    ]
    out = []
    for fname in seq:
        c = blank()
        blit(c, get_cat(fname), 8, 11)
        out.append(add_halo(c))
    return out

def encode_dib(img: Image.Image) -> bytes:
    img = img.convert("RGBA")
    w, h = img.size
    header = struct.pack("<IIIHHIIIIII", 40, w, h * 2, 1, 32, 0, w * h * 4, 0, 0, 0, 0)
    px = img.load()
    xor_rows = bytearray()
    for y in range(h - 1, -1, -1):
        for x in range(w):
            r, g, b, a = px[x, y]
            xor_rows.extend((b, g, r, a))
    stride = ((w + 31) // 32) * 4
    and_rows = bytearray()
    for y in range(h - 1, -1, -1):
        row = bytearray(stride)
        for x in range(w):
            if px[x, y][3] < 128:
                row[x // 8] |= 1 << (7 - (x % 8))
        and_rows.extend(row)
    return header + bytes(xor_rows) + bytes(and_rows)

def encode_cur(entries: List[Tuple[Image.Image, Tuple[int, int]]]) -> bytes:
    blobs = [encode_dib(im) for im, _ in entries]
    off = 6 + 16 * len(entries)
    out = bytearray(struct.pack("<HHH", 0, 2, len(entries)))
    for (im, (hx, hy)), blob in zip(entries, blobs):
        w, h = im.size
        out.extend(struct.pack("<BBBBHHII", 0 if w >= 256 else w, 0 if h >= 256 else h, 0, 0, hx, hy, len(blob), off))
        off += len(blob)
    for blob in blobs:
        out.extend(blob)
    return bytes(out)

def riff_chunk(tag: bytes, data: bytes) -> bytes:
    pad = b"\x00" if len(data) % 2 else b""
    return tag + struct.pack("<I", len(data)) + data + pad

def encode_ani(cur_blobs: List[bytes], jiffies: int) -> bytes:
    n = len(cur_blobs)
    # cbSize, nFrames, nSteps, iWidth, iHeight, iBitCount, nPlanes, iSpeed, dwFlags
    anih = struct.pack("<IIIIIIIII", 36, n, n, NATIVE, NATIVE, 32, 1, jiffies, 0x0001)
    rate = struct.pack(f"<{n}I", *([jiffies] * n))
    seq = struct.pack(f"<{n}I", *range(n))
    fram = b"fram" + b"".join(riff_chunk(b"icon", b) for b in cur_blobs)
    return riff_chunk(b"RIFF", b"ACON" + riff_chunk(b"anih", anih) + riff_chunk(b"rate", rate) + riff_chunk(b"seq ", seq) + riff_chunk(b"LIST", fram))

def save_cur(fname: str, cv: List[List[str]], hs: Tuple[int, int]) -> Image.Image:
    """Write one native 96x96 .cur (single entry) and return its 96px image."""
    im = render_img(cv, SCALE)
    native_hs = (hs[0] * SCALE, hs[1] * SCALE)
    (OUT_CURSORS / fname).write_bytes(encode_cur([(im, native_hs)]))
    return im

def save_ani(fname: str, cvs: List[List[List[str]]], hs: Tuple[int, int], jiffies: int) -> List[Image.Image]:
    """Write one native 96x96 .ani (all frames 96x96) and return the frame images."""
    imgs = [render_img(cv, SCALE) for cv in cvs]
    native_hs = (hs[0] * SCALE, hs[1] * SCALE)
    blobs = [encode_cur([(im, native_hs)]) for im in imgs]
    (OUT_CURSORS / fname).write_bytes(encode_ani(blobs, jiffies))
    return imgs


# --------------------------------------------------------------------------- #
# Catalogue copy + build
# --------------------------------------------------------------------------- #
# The drawings above are kept 1:1 with the finished v2 set.  The catalogue below
# adds descriptive names, Windows roles and preview copy for the 96px edition.
ITEMS = [
    dict(key="arrow", filename="01_arrow.ani", builder=build_01_arrow_frames, kind="ani",
         title="紫猫随行 · 正常选择", short="紫猫随行", subtitle="Arrow · 主指针", roles=["Arrow"],
         native_hotspot=(2, 2), logical_hotspot=(1, 1), jiffies=9,
         note="经典白描边像素箭头守着左上，原比例紫猫跟在右下；横向留 9px、纵向留 6px 呼吸空隙。20 帧里它会眨眼、抖耳、抬头、摇尾巴。",
         motion="箭头稳稳停在左上；右下的紫猫眨眼、抖耳、抬头，尾巴轻轻摇。20 帧一轮 3.0 秒。",
         tip="舞台背景的默认指针：箭头在左上，紫猫在右下，横向隔 9px、纵向隔 6px；虚线环的位置就是热点（3, 3）。",
         tags=["眨眼", "抖耳", "点头", "摇尾", "抬头"]),
    dict(key="help", filename="02_help.ani", builder=build_02_help_frames, kind="ani",
         title="歪头问号 · 帮助选择", short="歪头问号", subtitle="Help · 帮助", roles=["Help"],
         native_hotspot=(2, 2), logical_hotspot=(1, 1), jiffies=9,
         note="歪头好奇地看过来，淡紫色小问号在右上轻轻浮动；紫猫配合地眨眼、抖耳。",
         motion="小问号上下轻浮，紫猫歪着头卖萌，偶尔抖一下耳朵、慢慢眨眼。12 帧一轮 1.8 秒。",
         tip="把鼠标移到舞台右上角的「?」上：小问号在飘，歪头猫在下面看着你。",
         tags=["歪头", "问号轻浮", "眨眼"]),
    dict(key="working", filename="03_working.ani", builder=build_03_working_frames, kind="ani",
         title="小步巡游 · 后台运行", short="小步巡游", subtitle="AppStarting · 后台运行", roles=["AppStarting"],
         native_hotspot=(2, 2), logical_hotspot=(1, 1), jiffies=7,
         note="箭头停在左上，右下紫猫迈着小短腿巡游；右上三点加载灯轮流亮起，像在后台悄悄忙。",
         motion="紫猫的小短腿一左一右地换步，三点加载灯一亮一灭；轻快、不打扰。12 帧一轮约 1.40 秒。",
         tip="后台运行的 AppStarting：小步走起来，三点加载灯闪呀闪。",
         tags=["小步快走", "三点加载"]),
    dict(key="busy", filename="04_busy.ani", builder=build_04_busy_frames, kind="ani",
         title="猫饼小憩 · 系统忙", short="猫饼小憩", subtitle="Wait · 系统忙", roles=["Wait"],
         native_hotspot=(32, 32), logical_hotspot=(16, 16), jiffies=9,
         note="紫猫缩成一张圆滚滚的猫饼，慢悠悠地呼吸；头顶飘起小 Z 和三点微光，等得一点也不焦躁。",
         motion="猫饼一鼓一鼓地呼吸，三颗小点轮流亮；Z 字从右上轻轻飘起、落下。16 帧一轮 2.4 秒。",
         tip="点「开始打盹」，让猫饼接管整块舞台 2.4 秒：它会呼吸、冒 Z，再慢慢醒过来。",
         tags=["猫饼呼吸", "轻飘 Z"]),
    dict(key="precision", filename="05_precision.cur", builder=build_05_precision, kind="cur",
         title="极简准星 · 精确选择", short="极简准星", subtitle="Crosshair · 精确选择", roles=["Crosshair"],
         native_hotspot=(32, 32), logical_hotspot=(16, 16), jiffies=0,
         note="由淡紫与深紫方块拼成的极简十字准星，中心一颗深紫菱形；干净、对称、指哪打哪。",
         motion="", tip="把鼠标移到舞台的「瞄准」圆靶上：极简准星帮你稳稳对准。", tags=["十字准星"]),
    dict(key="text", filename="06_text.ani", builder=build_06_text_frames, kind="ani",
         title="猫耳工字 · 文本选择", short="猫耳工字", subtitle="IBeam · 文本选择", roles=["IBeam"],
         native_hotspot=(12, 30), logical_hotspot=(6, 15), jiffies=10,
         note="上下两横带着淡紫高光，像猫耳又像猫爪；紫猫在右边左右阅读、慢眨眼、轻轻点头。",
         motion="工字的上下两横亮着淡紫高光；紫猫左右张望、读得认真，时不时慢眨一下眼。12 帧一轮 2.0 秒。",
         tip="把鼠标移进舞台便签，或直接点进文本框：上下两横会变成猫耳工字。",
         tags=["左右阅读", "慢眨眼"]),
    dict(key="handwriting", filename="07_handwriting.ani", builder=build_07_handwriting_frames, kind="ani",
         title="执笔猫 · 手写笔迹", short="执笔猫", subtitle="NWPen · 手写笔迹", roles=["NWPen"],
         native_hotspot=(2, 44), logical_hotspot=(1, 22), jiffies=9,
         note="一支斜斜的淡紫细笔从右上落到左下，笔尖停在热点；旁边紫猫低头舔毛、点头陪写。",
         motion="细笔保持斜线，紫猫舔毛、点头、抖耳；像在认真陪你写字。12 帧一轮 1.8 秒。",
         tip="把鼠标移到舞台的签名处：细笔陪你写，紫猫在角落舔毛陪写。",
         tags=["细笔", "舔毛陪写"]),
    dict(key="unavailable", filename="08_unavailable.ani", builder=build_08_unavailable_frames, kind="ani",
         title="禁止猫 · 不可用", short="禁止猫", subtitle="No · 不可用", roles=["No"],
         native_hotspot=(16, 16), logical_hotspot=(8, 8), jiffies=8,
         note="左边是红圈斜杠的禁止牌，右边紫猫压着飞机耳、轻轻发抖，一副「不行哦」的认真样子。",
         motion="红色禁止牌轻轻晃动；紫猫压着飞机耳，身体和尾巴小幅发抖。10 帧一轮约 1.33 秒。",
         tip="「已打烊」按钮不可点，但鼠标移上去能看清这枚禁止猫：红圈在晃，猫在抖飞机耳。",
         tags=["红禁止符", "飞机耳"]),
    dict(key="resize_ns", filename="09_resize_ns.cur", builder=build_09_resize_ns, kind="cur",
         title="双头晶箭 · 垂直调整", short="上下晶箭", subtitle="SizeNS · 垂直缩放", roles=["SizeNS"],
         native_hotspot=(32, 32), logical_hotspot=(16, 16), jiffies=0,
         note="淡紫双头晶箭，上下指向；深紫描边、浅紫切面、中央一点高光，干净对称。",
         motion="", tip="拖上下边框时用的那枚：淡紫双头晶箭，中央就是热点。", tags=["上下双头"]),
    dict(key="resize_we", filename="10_resize_we.cur", builder=build_10_resize_we, kind="cur",
         title="双头晶箭 · 水平调整", short="左右晶箭", subtitle="SizeWE · 水平缩放", roles=["SizeWE"],
         native_hotspot=(32, 32), logical_hotspot=(16, 16), jiffies=0,
         note="左右指向的淡紫双头晶箭，与上下版同粗、同高光，横竖一套。",
         motion="", tip="拖左右边框时用的那枚：与上下版本同粗、同色。", tags=["左右双头"]),
    dict(key="resize_nwse", filename="11_resize_nwse.cur", builder=build_11_resize_nwse, kind="cur",
         title="双头晶箭 · 对角 ↖↘", short="↖↘ 晶箭", subtitle="SizeNWSE · 左上↘右下", roles=["SizeNWSE"],
         native_hotspot=(32, 32), logical_hotspot=(16, 16), jiffies=0,
         note="左上—右下走向的淡紫双头晶箭，箭头和杆身都带着浅色高光。",
         motion="", tip="抓住舞台便签的右下角把手拖一拖，就轮到这枚 ↖↘ 双头晶箭。", tags=["左上↘右下"]),
    dict(key="resize_nesw", filename="12_resize_nesw.cur", builder=build_12_resize_nesw, kind="cur",
         title="双头晶箭 · 对角 ↗↙", short="↗↙ 晶箭", subtitle="SizeNESW · 右上↙左下", roles=["SizeNESW"],
         native_hotspot=(32, 32), logical_hotspot=(16, 16), jiffies=0,
         note="右上—左下走向的淡紫双头晶箭，和 NWSE 成对，把四个斜角都照顾到。",
         motion="", tip="↗↙ 对角线的另一半，和 NWSE 成对。", tags=["右上↙左下"]),
    dict(key="move", filename="13_move.ani", builder=build_13_move_frames, kind="ani",
         title="四向星标 · 移动元素", short="四向星标", subtitle="SizeAll · 移动元素", roles=["SizeAll"],
         native_hotspot=(16, 16), logical_hotspot=(8, 8), jiffies=9,
         note="四支淡紫箭头围成十字；紫猫被拎起前爪，两条腿在下面晃晃悠悠，偶尔开心地张开爪子。",
         motion="四向箭头稳稳张开；紫猫被拎起来一荡一荡，偶尔开心地张爪。8 帧一轮 1.2 秒。",
         tip="按住舞台里那颗「拖我」小星拖一拖：四向星标跟着你走。",
         tags=["四向箭头", "拎起垂腿"]),
    dict(key="alternate", filename="14_alternate.ani", builder=build_14_alternate_frames, kind="ani",
         title="仰头期待 · 候选选择", short="仰头期待", subtitle="UpArrow · 候选选择", roles=["UpArrow"],
         native_hotspot=(14, 4), logical_hotspot=(7, 2), jiffies=10,
         note="左上是一支胖胖的向上箭头，右下紫猫仰起头、睁大眼，尾巴轻轻摆动，像在等你的选择。",
         motion="向上箭头亭亭玉立；紫猫期待地仰头、抖耳、慢慢眨眼。10 帧一轮约 1.67 秒。",
         tip="候选列表里用的 UpArrow：向上箭头和仰头张望的紫猫一起等你选择。",
         tags=["向上箭头", "仰头盯"]),
    dict(key="link", filename="15_link.ani", builder=build_15_link_frames, kind="ani",
         title="指尖轻点 · 链接选择", short="指尖轻点", subtitle="Hand · 链接选择", roles=["Hand"],
         native_hotspot=(12, 4), logical_hotspot=(6, 2), jiffies=8,
         note="左上是白色像素小手，右下紫猫开心地摇着尾巴；灵感来的时候，右上还会弹出一颗大星。",
         motion="小手上下轻点，紫猫开心地晃尾巴、眨眼；偶尔弹出一颗大星。10 帧一轮约 1.33 秒。",
         tip="鼠标移到导航、按钮和「摸摸小猫」上：小手轻点，紫猫晃尾巴，一颗大星会亮起来。",
         tags=["手势轻点", "开心弹跳"]),
    dict(key="pin", filename="16_pin.ani", builder=build_16_pin_frames, kind="ani",
         title="细图钉 · 位置选择", short="细图钉", subtitle="Pin · 位置选择", roles=["Pin"],
         native_hotspot=(14, 34), logical_hotspot=(7, 17), jiffies=10,
         note="一枚淡紫细图钉，针尖稳稳指向下方；右下紫猫跟着轻轻一蹦、眨眨眼。",
         motion="图钉轻轻上下一跳，紫猫跟着蹦一下、眨眼、抖耳。8 帧一轮约 1.33 秒。",
         tip="位置选择 Pin：图钉轻轻一蹦，紫猫跟着点头。",
         tags=["细图钉", "轻跳眨眼"]),
    dict(key="person", filename="17_person.ani", builder=build_17_person_frames, kind="ani",
         title="紫猫全身 · 联系人", short="紫猫全身", subtitle="Person · 联系人", roles=["Person"],
         native_hotspot=(32, 32), logical_hotspot=(16, 16), jiffies=10,
         note="只有紫猫自己：紫猫全身坐姿，先歪头、舔毛，再开心地眯眼，安安静静陪着你。",
         motion="紫猫独自坐在中央：眨眼、抖耳、舔毛、轻轻摇摆，最后开心眯眼。14 帧一轮约 2.33 秒。",
         tip="联系人 Person：让紫猫单独陪你，舔舔毛、歪歪头。",
         tags=["紫猫全身", "舔毛摇尾"]),
    dict(key="arrow_static", filename="01_arrow_static.cur", builder=build_01_arrow_static, kind="cur",
         title="静态主指针 · 可选", short="静态主指针", subtitle="Arrow · 无动画可选", roles=[], extra=True,
         role_label="Arrow · 可选静态替换",
         native_hotspot=(2, 2), logical_hotspot=(1, 1), jiffies=0,
         note="和主指针同样的构图与位置，只是停在首帧：箭头在左上，紫猫安静地蹲在右下。喜欢安静就选它。",
         motion="", tip="可选的无动画主指针：箭头在左上，紫猫安静地蹲在右下，热点同样是 (3, 3)。",
         tags=["可选无动画版"]),
]


def _slug_files(key: str, imgs: List[Image.Image]) -> List[str]:
    folder = OUT_PNG / key
    folder.mkdir(parents=True, exist_ok=True)
    rels: List[str] = []
    if len(imgs) == 1:
        p = folder / f"{key}.png"
        imgs[0].save(p, "PNG", optimize=True)
        rels.append(p.relative_to(SRC_DIR).as_posix())
    else:
        for i, im in enumerate(imgs):
            p = folder / f"{key}_{i:02d}.png"
            im.save(p, "PNG", optimize=True)
            rels.append(p.relative_to(SRC_DIR).as_posix())
    return rels


def main() -> None:
    OUT_CURSORS.mkdir(parents=True, exist_ok=True)
    OUT_PNG.mkdir(parents=True, exist_ok=True)

    # Clean previous build output only inside this edition's own folders.
    for old in list(OUT_CURSORS.glob("*.cur")) + list(OUT_CURSORS.glob("*.ani")):
        old.unlink()
    for d in OUT_PNG.iterdir():
        if d.is_dir():
            for f in d.iterdir():
                if f.is_file() and f.suffix.lower() == ".png":
                    f.unlink()
            try:
                d.rmdir()
            except OSError:
                pass

    manifest_items: List[dict] = []
    total_frames = 0
    for index, spec in enumerate(ITEMS, start=1):
        spec = dict(spec)
        extra = bool(spec.get("extra", False))
        key = spec["key"]
        filename = spec["filename"]
        base_hs = tuple(spec["logical_hotspot"])
        # 96px hotspot = original logical hotspot x3 (top-left of the 3x3 block).
        native_hs = (int(base_hs[0] * SCALE), int(base_hs[1] * SCALE))
        builder = spec["builder"]
        if spec["kind"] == "ani":
            cvs = builder()
            imgs = save_ani(filename, cvs, base_hs, int(spec["jiffies"]))
            frames = len(imgs)
            total_frames += frames
            if frames != len(cvs):
                raise SystemExit(f"{key}: frame count changed")
        else:
            cv = builder()
            im = save_cur(filename, cv, base_hs)
            imgs = [im]
            frames = 1
        if imgs[0].size != (NATIVE, NATIVE):
            raise SystemExit(f"{key}: expected {NATIVE}x{NATIVE}, got {imgs[0].size}")
        rels = _slug_files(key, imgs)
        jiffies = int(spec.get("jiffies", 0))
        delay_exact = jiffies * 1000.0 / 60.0 if jiffies else 0.0
        duration_exact = frames * delay_exact if frames > 1 else 0.0
        is_ani = spec["kind"] == "ani"
        roles = list(spec.get("roles", []))
        manifest_items.append({
            "key": key,
            "index": index,
            "filename": filename,
            "title": spec["title"],
            "short": spec["short"],
            "subtitle": spec["subtitle"],
            "roles": roles,
            "role_label": spec.get("role_label") or " / ".join(roles),
            "kind": "ani" if is_ani else "cur",
            "animated": is_ani,
            "extra": extra,
            "frames": frames,
            "jiffies": jiffies,
            "delay_ms": round(delay_exact, 3),
            "duration_ms": round(duration_exact, 1),
            "logical_size": GRID,
            "native_size": NATIVE,
            "scale": SCALE,
            "logical_hotspot": list(base_hs),
            "hotspot": list(native_hs),
            "note": spec["note"],
            "motion": spec.get("motion", ""),
            "tip": spec["tip"],
            "tags": list(spec.get("tags", [])),
            "preview_files": rels,
            "poster_frame": 0,
            "badge": (f"{frames} 帧 · 动态" if is_ani else ("可选静态" if extra else "极简静态")),
            "tag": (f".ani · {frames} 帧" if is_ani else (".cur · 可选静态" if extra else ".cur · 静态")),
            "fmt": (f".ani · {frames} 帧 · {round(delay_exact, 1):g} ms/帧" if is_ani else f".cur · {NATIVE}px · 静态"),
        })

    manifest = {
        "name": "Gemini 紫猫指针 v2 · 96px 大号版",
        "version": "2.0.0",
        "edition": "96px 大号版",
        "native_size": NATIVE,
        "logical_size": GRID,
        "scale": SCALE,
        "source": "D:\\AI-Studio\\05-gemini-cat-cursors-v2",
        "source_note": "原稿只读；本版由 64px 档等比例 1.5× 放大为原生 96×96（32 格原稿 3×3 实心像素）。",
        "counts": {
            "files": len(manifest_items),
            "roles": sum(len(i["roles"]) for i in manifest_items),
            "animated": sum(1 for i in manifest_items if i["animated"]),
            "static": sum(1 for i in manifest_items if not i["animated"]),
            "extra": sum(1 for i in manifest_items if i["extra"]),
            "frames": total_frames,
        },
        "cursors": manifest_items,
    }
    MANIFEST.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    c = manifest["counts"]
    print(f"Built {c['files']} native {NATIVE}px cursors: {c['animated']} ani ({c['frames']} frames) + {c['static']} cur; {c['roles']} Windows roles.")
    print(f"Manifest: {MANIFEST}")


if __name__ == "__main__":
    main()
