"""
Gemini 紫猫指针 v2 · 48px 小号版 (v2, original v2 files, 48px display) — display builder.

This edition does NOT redraw or resample the artwork.  It uses the 18 original
v2 cursor files verbatim:
  12 x .ani  : 64x64 frames (the same frames as the 64px edition)
   6 x .cur  : dual-size 32x32 + 64x64
The installer sets CursorBaseSize=48, so Windows displays those original files
at 48px and performs the 64 -> 48 scaling itself (smooth, anti-aliased).

For the preview/poster only, this script captures what Windows actually draws
at 48px: every frame is loaded with LoadImageW(48,48), drawn with DrawIconEx
onto a black and a white background, and the straight-alpha RGBA is recovered
from the two composites.  Those 48x48 frames are written to preview_assets/
and listed in manifest.json.  Nothing here touches cursors/.
"""

from __future__ import annotations

import ctypes
import ctypes.wintypes as wt
import json
import shutil
import struct
import winreg
from pathlib import Path

from PIL import Image

SRC_DIR = Path(__file__).resolve().parent
ROOT = SRC_DIR.parent
CURSORS = ROOT / "cursors"
OUT_PNG = SRC_DIR / "preview_assets"
OUT_MASTER = SRC_DIR / "master_assets"
MANIFEST = SRC_DIR / "manifest.json"
CATALOG = SRC_DIR / "catalog.json"
SNAPSHOT = SRC_DIR / "source_snapshot.json"
TMP = SRC_DIR / "_tmp_frames"

DISPLAY = 48
MASTER = 64
LOGICAL = 32

# --------------------------------------------------------------------------- #
# Win32: load the real cursor at 48px, read hotspot, draw on black + white
# --------------------------------------------------------------------------- #
u = ctypes.WinDLL("user32", use_last_error=True)
g = ctypes.WinDLL("gdi32", use_last_error=True)


class ICONINFO(ctypes.Structure):
    _fields_ = [("fIcon", wt.BOOL), ("xHotspot", wt.DWORD), ("yHotspot", wt.DWORD),
                ("hbmMask", wt.HBITMAP), ("hbmColor", wt.HBITMAP)]


class BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [("biSize", wt.DWORD), ("biWidth", wt.LONG), ("biHeight", wt.LONG),
                ("biPlanes", wt.WORD), ("biBitCount", wt.WORD), ("biCompression", wt.DWORD),
                ("biSizeImage", wt.DWORD), ("biXPelsPerMeter", wt.LONG), ("biYPelsPerMeter", wt.LONG),
                ("biClrUsed", wt.DWORD), ("biClrImportant", wt.DWORD)]


class BITMAPINFO(ctypes.Structure):
    _fields_ = [("bmiHeader", BITMAPINFOHEADER), ("bmiColors", wt.DWORD * 3)]


u.LoadImageW.argtypes = [wt.HINSTANCE, wt.LPCWSTR, wt.UINT, ctypes.c_int, ctypes.c_int, wt.UINT]
u.LoadImageW.restype = wt.HANDLE
u.GetIconInfo.argtypes = [wt.HICON, ctypes.POINTER(ICONINFO)]
u.GetIconInfo.restype = wt.BOOL
u.DestroyCursor.argtypes = [wt.HANDLE]
u.DrawIconEx.argtypes = [wt.HDC, ctypes.c_int, ctypes.c_int, wt.HICON, ctypes.c_int, ctypes.c_int,
                         wt.UINT, wt.HBRUSH, wt.UINT]
u.DrawIconEx.restype = wt.BOOL
g.CreateCompatibleDC.argtypes = [wt.HDC]
g.CreateCompatibleDC.restype = wt.HDC
g.CreateDIBSection.argtypes = [wt.HDC, ctypes.POINTER(BITMAPINFO), wt.UINT,
                               ctypes.POINTER(ctypes.c_void_p), wt.HANDLE, wt.DWORD]
g.CreateDIBSection.restype = wt.HBITMAP
g.SelectObject.argtypes = [wt.HGDIOBJ, wt.HGDIOBJ]
g.SelectObject.restype = wt.HGDIOBJ
g.DeleteObject.argtypes = [wt.HGDIOBJ]
g.DeleteDC.argtypes = [wt.HDC]


def _draw_on(hcursor, size: int, rgb: tuple[int, int, int]) -> Image.Image:
    hdc = g.CreateCompatibleDC(None)
    bi = BITMAPINFO()
    bh = bi.bmiHeader
    bh.biSize = ctypes.sizeof(BITMAPINFOHEADER)
    bh.biWidth = size
    bh.biHeight = -size
    bh.biPlanes = 1
    bh.biBitCount = 32
    bh.biCompression = 0
    bits = ctypes.c_void_p()
    hbmp = g.CreateDIBSection(hdc, ctypes.byref(bi), 0, ctypes.byref(bits), None, 0)
    old = g.SelectObject(hdc, hbmp)
    buf = (ctypes.c_ubyte * (size * size * 4)).from_address(bits.value)
    b, gr, r = rgb[2], rgb[1], rgb[0]
    for i in range(size * size):
        buf[i * 4] = b
        buf[i * 4 + 1] = gr
        buf[i * 4 + 2] = r
        buf[i * 4 + 3] = 255
    ok = u.DrawIconEx(hdc, 0, 0, hcursor, size, size, 0, None, 3)  # DI_NORMAL
    raw = bytes(buf)
    g.SelectObject(hdc, old)
    g.DeleteObject(hbmp)
    g.DeleteDC(hdc)
    if not ok:
        raise RuntimeError("DrawIconEx failed")
    return Image.frombuffer("RGB", (size, size), raw, "raw", "BGRX", 0, 1).copy()


def render_at_48(path: Path) -> tuple[Image.Image, tuple[int, int]]:
    """Return the straight-alpha 48px image Windows draws + the 48px hotspot."""
    h = u.LoadImageW(None, str(path), 2, DISPLAY, DISPLAY, 0x10)
    if not h:
        raise RuntimeError(f"LoadImageW(48) failed for {path} (error {ctypes.get_last_error()})")
    try:
        ii = ICONINFO()
        if not u.GetIconInfo(h, ctypes.byref(ii)):
            raise RuntimeError("GetIconInfo failed")
        hot = (int(ii.xHotspot), int(ii.yHotspot))
        if ii.hbmMask:
            g.DeleteObject(ii.hbmMask)
        if ii.hbmColor:
            g.DeleteObject(ii.hbmColor)
        black = _draw_on(h, DISPLAY, (0, 0, 0))
        white = _draw_on(h, DISPLAY, (255, 255, 255))
        bp, wp = black.load(), white.load()
        out = Image.new("RGBA", (DISPLAY, DISPLAY))
        op = out.load()
        for y in range(DISPLAY):
            for x in range(DISPLAY):
                br, bg_, bb = bp[x, y]
                wr, wg, wb = wp[x, y]
                a = ((255 - (wr - br)) + (255 - (wg - bg_)) + (255 - (wb - bb))) / 3.0
                a = max(0, min(255, round(a)))
                if a == 0:
                    op[x, y] = (0, 0, 0, 0)
                else:
                    op[x, y] = (
                        max(0, min(255, round(br * 255.0 / a))),
                        max(0, min(255, round(bg_ * 255.0 / a))),
                        max(0, min(255, round(bb * 255.0 / a))),
                        a,
                    )
        return out, hot
    finally:
        u.DestroyCursor(h)


# --------------------------------------------------------------------------- #
# RIFF / CUR parsing (read only)
# --------------------------------------------------------------------------- #
def _iter_chunks(data: bytes, start: int, end: int):
    pos = start
    while pos + 8 <= end:
        fourcc = data[pos:pos + 4]
        size = struct.unpack_from("<I", data, pos + 4)[0]
        ps = pos + 8
        pe = min(ps + size, end)
        yield fourcc, ps, pe
        pos = ps + size + (size & 1)


def parse_ani(data: bytes) -> tuple[list[bytes], int]:
    frames: list[bytes] = []
    jiffies = 0
    for fourcc, ps, pe in _iter_chunks(data, 12, len(data)):
        if fourcc == b"anih":
            cb, nf, ns, iw, ih, bc, planes, speed, flags = struct.unpack("<IIIIIIIII", data[ps:pe])
            jiffies = speed
        elif fourcc == b"LIST":
            for sub, sps, spe in _iter_chunks(data, ps + 4, pe):
                if sub == b"icon":
                    frames.append(data[sps:spe])
    return frames, jiffies


def riff_chunk(tag: bytes, data: bytes) -> bytes:
    pad = b"\x00" if len(data) % 2 else b""
    return tag + struct.pack("<I", len(data)) + data + pad


def rotate_ani(data: bytes, index: int) -> bytes:
    """Rebuild the RIFF/ANI with frame `index` first, keeping header/rate/seq.

    Windows renders an .ani at 48px slightly differently from a standalone
    frame .cur (both image and hotspot).  Rotating the frame list lets us load
    every frame through the real .ani path at 48px, so the preview shows
    exactly what Windows draws for that frame of the installed .ani.
    """
    anih = rate = seq = None
    frames: list[bytes] = []
    for fourcc, ps, pe in _iter_chunks(data, 12, len(data)):
        if fourcc == b"anih":
            anih = data[ps:pe]
        elif fourcc == b"rate":
            rate = data[ps:pe]
        elif fourcc == b"seq ":
            seq = data[ps:pe]
        elif fourcc == b"LIST" and data[ps:ps + 4] == b"fram":
            for sub, sps, spe in _iter_chunks(data, ps + 4, pe):
                if sub == b"icon":
                    frames.append(data[sps:spe])
    if anih is None or rate is None or seq is None or not frames:
        raise RuntimeError("cannot rotate malformed ANI")
    rot = frames[index:] + frames[:index]
    fram = b"fram" + b"".join(riff_chunk(b"icon", blob) for blob in rot)
    return riff_chunk(
        b"RIFF",
        b"ACON"
        + riff_chunk(b"anih", anih)
        + riff_chunk(b"rate", rate)
        + riff_chunk(b"seq ", seq)
        + riff_chunk(b"LIST", fram),
    )


def ani_display_frames(data: bytes, key: str, tmpdir: Path) -> tuple[list[Image.Image], tuple[int, int]]:
    """Return every frame as Windows draws the .ani at 48px + the 48px hotspot."""
    blobs, _jiffies = parse_ani(data)
    imgs: list[Image.Image] = []
    hots: list[tuple[int, int]] = []
    for fi in range(len(blobs)):
        tp = tmpdir / f"{key}_{fi:02d}.ani"
        tp.write_bytes(rotate_ani(data, fi))
        im, hot = render_at_48(tp)
        imgs.append(im)
        hots.append(hot)
    if len(set(hots)) != 1:
        raise RuntimeError(f"{key}: inconsistent 48px hotspots across frames: {set(hots)}")
    return imgs, hots[0]


def parse_cur_entries(data: bytes) -> list[tuple[int, int, tuple[int, int]]]:
    """Return [(width, height, (hotx, hoty)), ...] for a .cur file."""
    out = []
    count = struct.unpack_from("<H", data, 4)[0]
    for i in range(count):
        w, h, _c, _r, hx, hy, _size, _off = struct.unpack_from("<BBBBHHII", data, 6 + i * 16)
        out.append((w or 256, h or 256, (hx, hy)))
    return out


def current_cursor_settings() -> tuple[int | None, int | None]:
    """Read current HKCU cursor size setting (only used to guard/record the capture)."""
    base = acc = None
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Control Panel\Cursors") as k:
            base = int(winreg.QueryValueEx(k, "CursorBaseSize")[0])
    except OSError:
        pass
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Accessibility") as k:
            acc = int(winreg.QueryValueEx(k, "CursorSize")[0])
    except OSError:
        pass
    return base, acc


def first_icon_hotspot(blob: bytes) -> tuple[int, int]:
    _w, _h, _c, _r, hx, hy, _size, _off = struct.unpack_from("<BBBBHHII", blob, 6)
    return (hx, hy)


def dib_image(d: bytes) -> Image.Image:
    """Decode a 32bpp cursor DIB (bottom-up, height = 2x image height) to RGBA."""
    bi_size, bw, bh = struct.unpack_from("<Iii", d, 0)
    bpp = struct.unpack_from("<H", d, 14)[0]
    if bi_size != 40 or bpp != 32:
        raise RuntimeError(f"unexpected DIB header: size={bi_size} bpp={bpp}")
    h = abs(bh) // 2
    px = d[40:40 + bw * h * 4]
    im = Image.frombuffer("RGBA", (bw, h), px, "raw", "BGRA", 0, 1).copy()
    if bh > 0:  # positive height = bottom-up rows
        im = im.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
    return im


def cur_entry_image(data: bytes, index: int) -> Image.Image:
    _w, _h, _c, _r, _hx, _hy, size, off = struct.unpack_from("<BBBBHHII", data, 6 + index * 16)
    return dib_image(data[off:off + size])


def cur_blob_image(blob: bytes) -> Image.Image:
    _w, _h, _c, _r, _hx, _hy, size, off = struct.unpack_from("<BBBBHHII", blob, 6)
    return dib_image(blob[off:off + size])


def master_images(path: Path) -> list[Image.Image]:
    """64x64 master frames of an original .ani (all frames) or .cur (the 64px entry)."""
    data = path.read_bytes()
    if path.suffix.lower() == ".ani":
        blobs, _jiffies = parse_ani(data)
        return [cur_blob_image(b) for b in blobs]
    count = struct.unpack_from("<H", data, 4)[0]
    for i in range(count):
        w, h, _c, _r, _hx, _hy, _size, _off = struct.unpack_from("<BBBBHHII", data, 6 + i * 16)
        if (w or 256, h or 256) == (64, 64):
            return [cur_entry_image(data, i)]
    raise RuntimeError(f"{path}: no 64x64 entry")


# --------------------------------------------------------------------------- #
# Build
# --------------------------------------------------------------------------- #
def main() -> None:
    base_size, acc_size = current_cursor_settings()
    if base_size != DISPLAY:
        raise SystemExit(
            f"当前系统 CursorBaseSize={base_size}，不是 48。48 档的预览帧与 48 档热点必须在系统激活 48 档时"
            "用 Win32 采集（Windows 的 48 档缩放取决于当前激活档位）；请先把系统切到 48px 档并注销重登后再重建，"
            "或保留现有 48 档采集素材，不要在其他档位下重跑本脚本。"
        )
    catalog = json.loads(CATALOG.read_text(encoding="utf-8"))["catalog"]
    snapshot = {e["Rel"].replace("/", "\\"): e for e in json.loads(SNAPSHOT.read_text(encoding="utf-8-sig"))}
    if len(catalog) != 18:
        raise SystemExit(f"catalog must have 18 items, got {len(catalog)}")
    if OUT_PNG.exists():
        shutil.rmtree(OUT_PNG)
    OUT_PNG.mkdir(parents=True)
    if OUT_MASTER.exists():
        shutil.rmtree(OUT_MASTER)
    OUT_MASTER.mkdir(parents=True)
    if TMP.exists():
        shutil.rmtree(TMP)
    TMP.mkdir(parents=True)

    items: list[dict] = []
    total_frames = 0
    arrow_comp: list[tuple[int, tuple[int, int, int, int]]] = []
    empty_bbox: tuple[int, int, int, int] | None = None
    arrow_display_hs: list[int] = [2, 2]

    for item in catalog:
        filename = item["filename"]
        src = CURSORS / filename
        if not src.is_file():
            raise SystemExit(f"missing cursor: {src}")
        # 1) the file in cursors/ must be byte-identical to the original v2 source
        want = snapshot.get("cursors\\" + filename)
        if not want:
            raise SystemExit(f"no source snapshot entry for {filename}")
        got_len, got_hash = src.stat().st_size, __import__("hashlib").sha256(src.read_bytes()).hexdigest().upper()
        if got_len != int(want["Length"]) or got_hash != str(want["Hash"]).upper():
            raise SystemExit(f"{filename}: cursor is not the original v2 file (hash mismatch)")

        animated = bool(item["animated"])
        if animated:
            raw = src.read_bytes()
            blobs, jiffies = parse_ani(raw)
            if len(blobs) != int(item["frames"]):
                raise SystemExit(f"{filename}: frame count {len(blobs)} != catalog {item['frames']}")
            master_hs = first_icon_hotspot(blobs[0])
            frames, display_hs = ani_display_frames(raw, item["key"], TMP)
            rels = [f"preview_assets/{item['key']}/{item['key']}_{fi:02d}.png" for fi in range(len(frames))]
        else:
            entries = parse_cur_entries(src.read_bytes())
            sizes = sorted((w, h) for w, h, _hot in entries)
            if sizes != [(32, 32), (64, 64)]:
                raise SystemExit(f"{filename}: expected original 32+64 .cur entries, got {sizes}")
            master_hs = next(hot for w, h, hot in entries if w == 64)
            logical_hs = next(hot for w, h, hot in entries if w == 32)
            if logical_hs != (master_hs[0] // 2, master_hs[1] // 2):
                raise SystemExit(f"{filename}: logical hotspot {logical_hs} != master/2 {master_hs}")
            im, display_hs = render_at_48(src)
            frames = [im]
            jiffies = 0
            rels = [f"preview_assets/{item['key']}/{item['key']}.png"]
            if (master_hs[0] // 2, master_hs[1] // 2) != (logical_hs[0], logical_hs[1]):
                raise SystemExit(f"{filename}: inconsistent 32px hotspot")

        for rel, im in zip(rels, frames):
            outp = SRC_DIR / rel
            outp.parent.mkdir(parents=True, exist_ok=True)
            im.save(outp)
        # 64x64 master art (crisp source frames) used by the preview's large showcase
        # images; the preview keeps the 48px display captures for CSS cursors and the
        # actual-size 48px sample.
        master_frames = master_images(src)
        if len(master_frames) != len(frames):
            raise SystemExit(f"{filename}: master frame count {len(master_frames)} != {len(frames)}")
        master_rels = [r.replace("preview_assets/", "master_assets/", 1) for r in rels]
        for rel, im in zip(master_rels, master_frames):
            if im.size != (MASTER, MASTER):
                raise SystemExit(f"{filename}: master frame is {im.size}, expected 64x64")
            outp = SRC_DIR / rel
            outp.parent.mkdir(parents=True, exist_ok=True)
            im.save(outp)
        if animated:
            total_frames += len(frames)

        if item["key"] == "arrow":
            arrow_display_hs = list(display_hs)
            # Measure what Windows actually draws at 48px (white rim + AA included).
            im = frames[0]
            px = im.load()
            w, h = im.size
            mask = [[1 if px[x, y][3] > 0 else 0 for x in range(w)] for y in range(h)]
            seen: set[tuple[int, int]] = set()
            for y in range(h):
                for x in range(w):
                    if mask[y][x] and (x, y) not in seen:
                        st = [(x, y)]
                        seen.add((x, y))
                        cells = []
                        while st:
                            cx, cy = st.pop()
                            cells.append((cx, cy))
                            for dx in (-1, 0, 1):
                                for dy in (-1, 0, 1):
                                    nx, ny = cx + dx, cy + dy
                                    if 0 <= nx < w and 0 <= ny < h and mask[ny][nx] and (nx, ny) not in seen:
                                        seen.add((nx, ny))
                                        st.append((nx, ny))
                        xs = [c[0] for c in cells]
                        ys = [c[1] for c in cells]
                        arrow_comp.append((len(cells), (min(xs), min(ys), max(xs) + 1, max(ys) + 1)))
            arrow_comp.sort(reverse=True)
            empty_bbox = im.getchannel("A").getbbox()

        delay_ms = round(jiffies * 1000 / 60, 3) if jiffies else 0.0
        duration_ms = round(len(frames) * delay_ms, 1) if animated else 0.0
        logical_hs = (master_hs[0] // 2, master_hs[1] // 2)
        sizes_label = ("64 × 64 px 帧 · 48 档显示" if animated else "32 / 64 双档 · 48 档显示")
        items.append({
            "key": item["key"],
            "index": item["index"],
            "filename": filename,
            "title": item["title"],
            "short": item["short"],
            "subtitle": item["subtitle"],
            "roles": list(item.get("roles") or []),
            "role_label": item.get("role_label"),
            "kind": item["kind"],
            "animated": animated,
            "extra": bool(item.get("extra")),
            "frames": len(frames),
            "jiffies": jiffies,
            "delay_ms": delay_ms,
            "duration_ms": duration_ms,
            "logical_size": LOGICAL,
            "master_size": MASTER,
            "display_size": DISPLAY,
            "logical_hotspot": list(logical_hs),
            "master_hotspot": list(master_hs),
            "hotspot": list(display_hs),
            "note": item["note"],
            "motion": item.get("motion", ""),
            "tip": item["tip"],
            "tags": list(item.get("tags") or []),
            "preview_files": rels,
            "master_files": master_rels,
            "poster_frame": int(item.get("poster_frame", 0) or 0),
            "badge": (f"{len(frames)} 帧 · 动态" if animated else ("可选静态" if item.get("extra") else "极简静态")),
            "tag": (f".ani · {len(frames)} 帧" if animated else (".cur · 可选静态" if item.get("extra") else ".cur · 静态")),
            "fmt": (f".ani · {len(frames)} 帧 · {delay_ms:g} ms/帧" if animated else ".cur · 32/64 双档"),
            "sizes_label": sizes_label,
        })

    # Components of the 48px main pointer (animated arrow first frame): arrow + cat.
    comps = [c for c in arrow_comp if c[0] >= 20]
    arrow_bbox = next((b for _n, b in comps if b[0] <= 4 and b[2] <= 24), comps[0][1] if comps else None)
    cat_bbox = next((b for _n, b in comps if b != arrow_bbox and b[2] > 24), None)
    if arrow_bbox is None or cat_bbox is None or empty_bbox is None:
        raise SystemExit(f"could not measure main pointer display components: {arrow_comp}")

    manifest = {
        "name": "Gemini 紫猫指针 v2 · 48px 小号版",
        "version": "2.0.0",
        "edition": "48px 小号版",
        "native_size": MASTER,
        "master_size": MASTER,
        "display_size": DISPLAY,
        "logical_size": LOGICAL,
        "scale": 2,
        "display_scale": 0.75,
        "source": "D:\\AI-Studio\\05-gemini-cat-cursors-v2",
        "source_note": "小号版把 18 个游标文件（12 枚 64×64 动效帧 + 6 枚 32/64 双档静态 .cur）装入 48px 档，CursorBaseSize=48；由 Windows 对 64px 原稿等比缩放并平滑显示。",
        "display_note": "preview_assets 里的 48×48 图是用 LoadImageW(48,48)+DrawIconEx 从游标文件实机采集的 48 档显示画面（黑/白双底反解 straight alpha）。",
        "master_note": "master_assets 是从 .ani/.cur 的 64×64 帧直接解码出的清晰原稿，供预览页的大图展示；48 档实际由 Windows 缩放，预览的悬停光标与 48px 小样仍使用 preview_assets 的实机 48 档采集帧。",
        "capture": {
            "cursor_base_size": base_size,
            "accessibility_cursor_size": acc_size,
            "sm_cxcursor_at_capture": int(u.GetSystemMetrics(13)),
            "note": "48×48 帧与 48 档热点在系统激活 48 档（CursorBaseSize=48）时采集；Windows 的 48 档缩放取决于当前激活档位，换到 64/96 后 LoadImageW(48) 会走另一条缩放路径。",
        },
        "counts": {
            "files": len(items),
            "roles": sum(len(i["roles"]) for i in items),
            "animated": sum(1 for i in items if i["animated"]),
            "static": sum(1 for i in items if not i["animated"]),
            "extra": sum(1 for i in items if i["extra"]),
            "frames": total_frames,
        },
        "geometry": {
            "master_arrow_px": [22, 32],
            "master_cat_px": [28, 22],
            "master_gap_px": [6, 4],
            "master_hotspot": [2, 2],
            "display_hotspot": arrow_display_hs,
            "display_arrow_bbox": list(arrow_bbox),
            "display_arrow_px": [arrow_bbox[2] - arrow_bbox[0], arrow_bbox[3] - arrow_bbox[1]],
            "display_cat_bbox": list(cat_bbox),
            "display_cat_px": [cat_bbox[2] - cat_bbox[0], cat_bbox[3] - cat_bbox[1]],
            "display_bbox": list(empty_bbox),
            "display_components": len(comps),
        },
        "cursors": items,
    }
    MANIFEST.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    shutil.rmtree(TMP, ignore_errors=True)

    c = manifest["counts"]
    print(f"Built {c['files']} original-v2 cursors for the {DISPLAY}px display tier: "
          f"{c['animated']} ani ({c['frames']} frames) + {c['static']} cur; {c['roles']} Windows roles.")
    print(f"Manifest: {MANIFEST}")
    print(f"Display geometry measured from Windows 48px render: arrow {manifest['geometry']['display_arrow_px']} "
          f"bbox {manifest['geometry']['display_arrow_bbox']}, cat {manifest['geometry']['display_cat_px']} "
          f"bbox {manifest['geometry']['display_cat_bbox']}, full bbox {manifest['geometry']['display_bbox']}")


if __name__ == "__main__":
    main()
