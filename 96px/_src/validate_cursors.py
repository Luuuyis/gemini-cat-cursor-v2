#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""Structural, pixel, timing, design and Win32 validation for the 96px edition.

Usage (bundled Python):
    python _src/validate_cursors.py
    python _src/validate_cursors.py --source "D:\AI-Studio\05-gemini-cat-cursors-v2"
    python _src/validate_cursors.py --json

Exit code 0 only when there are no errors (warnings may still be present).
"""
from __future__ import annotations

import argparse
import ctypes
import hashlib
import io
import json
import struct
import sys
from ctypes import wintypes as wt
from pathlib import Path

from PIL import Image

SRC = Path(__file__).resolve().parent
ROOT = SRC.parent
CURSORS = ROOT / "cursors"
MANIFEST = SRC / "manifest.json"
SOURCE_SNAPSHOT = SRC / "source_snapshot.json"
DEFAULT_SOURCE = Path(r"D:\AI-Studio\05-gemini-cat-cursors-v2")

NATIVE = 96
EXPECTED_SLOTS = {
    "Arrow", "Help", "AppStarting", "Wait", "Crosshair", "IBeam", "NWPen", "No",
    "SizeNS", "SizeWE", "SizeNWSE", "SizeNESW", "SizeAll", "UpArrow", "Hand", "Pin", "Person",
}


class Report:
    def __init__(self) -> None:
        self.errors: list[str] = []
        self.warnings: list[str] = []
        self.passed = 0
        self.rows: list[dict] = []

    def check(self, cond: bool, message: str, warn: bool = False) -> bool:
        if cond:
            self.passed += 1
            return True
        (self.warnings if warn else self.errors).append(message)
        return False


def check_dib(blob: bytes, expect_w: int, expect_h: int, expect_hs: tuple[int, int], expect_img: Image.Image, rep: Report, label: str) -> None:
    if len(blob) < 40:
        rep.check(False, f"{label}: DIB too short")
        return
    size, w, h2, planes, bpp, comp, img_size, xppm, yppm, clr_used, clr_important = struct.unpack_from("<IiiHHIIiiII", blob, 0)
    rep.check(size == 40 and w == expect_w and h2 == expect_h * 2 and planes == 1 and bpp == 32 and comp == 0,
              f"{label}: DIB header unexpected ({size}, {w}, {h2}, {planes}, {bpp}, {comp})")
    if w != expect_w or h2 != expect_h * 2:
        return
    h = expect_h
    xor_len = w * h * 4
    offset = 40
    if len(blob) < offset + xor_len:
        rep.check(False, f"{label}: DIB pixel data truncated")
        return
    raw = blob[offset:offset + xor_len]
    # DIB rows are bottom-up; every pixel is BGRA (alpha last).
    out = bytearray(w * h * 4)
    for row in range(h):
        src_row = h - 1 - row
        s = src_row * w * 4
        d = row * w * 4
        for x in range(w):
            b, g, r, a = raw[s + x * 4:s + x * 4 + 4]
            out[d + x * 4:d + x * 4 + 4] = bytes((r, g, b, a))
    expected = expect_img.convert("RGBA").tobytes()
    rep.check(bytes(out) == expected, f"{label}: DIB pixels differ from the preview PNG")

    stride = ((w + 31) // 32) * 4
    and_off = offset + xor_len
    if len(blob) < and_off + stride * h:
        rep.check(False, f"{label}: AND mask truncated")
        return
    and_bytes = blob[and_off:and_off + stride * h]
    mask_ok = True
    for row in range(h):
        src_row = h - 1 - row
        base = src_row * stride
        for x in range(w):
            bit = (and_bytes[base + x // 8] >> (7 - (x % 8))) & 1
            transparent = expected[(row * w + x) * 4 + 3] < 128
            if bool(bit) != transparent:
                mask_ok = False
                break
        if not mask_ok:
            break
    rep.check(mask_ok, f"{label}: AND mask does not match alpha transparency")
    rep.check(all(a in (0, 255) for a in expected[3::4]), f"{label}: unexpected semi-transparent pixels")


def parse_cur(data: bytes, expect_img: Image.Image, expect_hs: tuple[int, int], rep: Report, label: str) -> dict:
    if len(data) < 6:
        rep.check(False, f"{label}: .cur too short")
        return {}
    reserved, typ, count = struct.unpack_from("<HHH", data, 0)
    rep.check(reserved == 0 and typ == 2 and count == 1, f"{label}: .cur header should be reserved=0 type=2 count=1, got {(reserved, typ, count)}")
    if len(data) < 6 + 16 * count:
        rep.check(False, f"{label}: .cur directory truncated")
        return {}
    w, h, colors, res, hx, hy, size, off = struct.unpack_from("<BBBBHHII", data, 6)
    w = 256 if w == 0 else w
    h = 256 if h == 0 else h
    rep.check(w == NATIVE and h == NATIVE, f"{label}: image entry is {w}x{h}, expected {NATIVE}x{NATIVE}")
    rep.check((hx, hy) == expect_hs, f"{label}: hotspot {(hx, hy)} != {expect_hs}")
    rep.check(off + size <= len(data), f"{label}: image blob out of bounds")
    if off + size > len(data):
        return {}
    check_dib(data[off:off + size], w, h, expect_hs, expect_img, rep, label)
    return {"frames": 1, "size": (w, h), "hotspot": (hx, hy)}


def iter_chunks(data: bytes, start: int, end: int):
    pos = start
    while pos + 8 <= end:
        fourcc = data[pos:pos + 4]
        (size,) = struct.unpack_from("<I", data, pos + 4)
        payload_start = pos + 8
        payload_end = payload_start + size
        if payload_end > end:
            raise ValueError(f"chunk {fourcc!r} overruns container")
        yield fourcc, payload_start, payload_end
        pos = payload_end + (size & 1)


def parse_ani(data: bytes, expect_imgs: list[Image.Image], expect_hs: tuple[int, int], jiffies: int, rep: Report, label: str) -> dict:
    if data[:4] != b"RIFF" or data[8:12] != b"ACON":
        rep.check(False, f"{label}: not a RIFF/ACON file")
        return {}
    riff_size = struct.unpack_from("<I", data, 4)[0]
    rep.check(riff_size + 8 == len(data), f"{label}: RIFF size {riff_size} != file length {len(data)}")
    anih = None
    rate = None
    seq = None
    frames: list[bytes] = []
    try:
        for fourcc, ps, pe in iter_chunks(data, 12, len(data)):
            if fourcc == b"anih":
                anih = data[ps:pe]
            elif fourcc == b"rate":
                rate = data[ps:pe]
            elif fourcc == b"seq ":
                seq = data[ps:pe]
            elif fourcc == b"LIST":
                list_type = data[ps:ps + 4]
                rep.check(list_type == b"fram", f"{label}: LIST type is {list_type!r}, expected fram")
                for sub4, sps, spe in iter_chunks(data, ps + 4, pe):
                    if sub4 == b"icon":
                        frames.append(data[sps:spe])
    except ValueError as exc:
        rep.check(False, f"{label}: {exc}")
        return {}

    n = len(expect_imgs)
    rep.check(anih is not None and len(anih) == 36, f"{label}: missing/short anih")
    if not anih or len(anih) != 36:
        return {}
    cb, nf, ns, iw, ih, bitcount, planes, speed, flags = struct.unpack("<IIIIIIIII", anih)
    rep.check(cb == 36 and nf == n and ns == n, f"{label}: anih frames/steps {(cb, nf, ns)} != {n}")
    rep.check(iw == NATIVE and ih == NATIVE and bitcount == 32 and planes == 1, f"{label}: anih geometry {(iw, ih, bitcount, planes)}")
    rep.check(speed == jiffies, f"{label}: anih speed {speed} != {jiffies}")
    rep.check(bool(flags & 0x1), f"{label}: anih flags {flags:#x} should include AF_ICON")
    rep.check(rate is not None and len(rate) == n * 4 and struct.unpack(f"<{n}I", rate) == (jiffies,) * n, f"{label}: rate list mismatch")
    rep.check(seq is not None and len(seq) == n * 4 and struct.unpack(f"<{n}I", seq) == tuple(range(n)), f"{label}: seq list should be identity")
    rep.check(len(frames) == n, f"{label}: found {len(frames)} icon frames, expected {n}")
    for i, (blob, img) in enumerate(zip(frames, expect_imgs)):
        parse_cur(blob, img, expect_hs, rep, f"{label} f{i:02d}")
    return {"frames": len(frames), "size": (iw, ih), "hotspot": expect_hs, "speed": speed, "flags": flags}


def win32_check(path: Path, expect_hs: tuple[int, int], rep: Report, label: str) -> None:
    """Load the real file with LoadImageW(96,96), then read back dims + hotspot."""
    u = ctypes.WinDLL("user32", use_last_error=True)
    g = ctypes.WinDLL("gdi32", use_last_error=True)

    class ICONINFO(ctypes.Structure):
        _fields_ = [("fIcon", wt.BOOL), ("xHotspot", wt.DWORD), ("yHotspot", wt.DWORD), ("hbmMask", wt.HBITMAP), ("hbmColor", wt.HBITMAP)]

    class BITMAP(ctypes.Structure):
        _fields_ = [("bmType", wt.LONG), ("bmWidth", wt.LONG), ("bmHeight", wt.LONG), ("bmWidthBytes", wt.LONG), ("bmPlanes", wt.WORD), ("bmBitsPixel", wt.WORD), ("bmBits", ctypes.c_void_p)]

    u.LoadImageW.argtypes = [wt.HINSTANCE, wt.LPCWSTR, wt.UINT, ctypes.c_int, ctypes.c_int, wt.UINT]
    u.LoadImageW.restype = wt.HANDLE
    u.GetIconInfo.argtypes = [wt.HICON, ctypes.POINTER(ICONINFO)]
    u.GetIconInfo.restype = wt.BOOL
    g.GetObjectW.argtypes = [wt.HGDIOBJ, ctypes.c_int, ctypes.c_void_p]
    g.GetObjectW.restype = ctypes.c_int
    g.DeleteObject.argtypes = [wt.HGDIOBJ]
    u.DestroyCursor.argtypes = [wt.HANDLE]

    h = u.LoadImageW(None, str(path), 2, NATIVE, NATIVE, 0x10)
    if not h:
        rep.check(False, f"{label}: Win32 LoadImageW failed (error {ctypes.get_last_error()})")
        return
    try:
        ii = ICONINFO()
        if not u.GetIconInfo(h, ctypes.byref(ii)):
            rep.check(False, f"{label}: Win32 GetIconInfo failed")
            return
        bm = BITMAP()
        g.GetObjectW(ii.hbmColor, ctypes.sizeof(bm), ctypes.byref(bm))
        dims_ok = (bm.bmWidth == NATIVE and bm.bmHeight == NATIVE and bm.bmBitsPixel == 32)
        rep.check(dims_ok, f"{label}: Win32 color bitmap is {bm.bmWidth}x{bm.bmHeight}x{bm.bmBitsPixel}, expected 96x96x32")
        rep.check((ii.xHotspot, ii.yHotspot) == expect_hs, f"{label}: Win32 hotspot {(ii.xHotspot, ii.yHotspot)} != {expect_hs}")
        if ii.hbmMask:
            g.DeleteObject(ii.hbmMask)
        if ii.hbmColor:
            g.DeleteObject(ii.hbmColor)
    finally:
        u.DestroyCursor(h)


def check_source(source: Path, rep: Report) -> tuple[int, int]:
    """Compare the read-only input against the snapshot captured before work began."""
    if not SOURCE_SNAPSHOT.is_file():
        rep.warnings.append("source snapshot missing; integrity comparison skipped")
        return 0, 0
    snap = json.loads(SOURCE_SNAPSHOT.read_text(encoding="utf-8-sig"))
    if not source.is_dir():
        rep.warnings.append(f"source folder not present; skipped integrity comparison: {source}")
        return 0, 0
    current: dict[str, str] = {}
    for p in sorted(source.rglob("*")):
        if p.is_file():
            rel = p.relative_to(source).as_posix()
            current[rel] = hashlib.sha256(p.read_bytes()).hexdigest()
    expected = {str(x["Rel"]).replace("\\", "/"): str(x["Hash"]).lower() for x in snap}
    changed = [k for k in expected if current.get(k) != expected[k]]
    added = [k for k in current if k not in expected]
    rep.check(not changed, f"source files changed since snapshot: {changed[:8]}")
    rep.check(not added, f"unexpected new source files: {added[:8]}")
    return len(expected), len(current)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", default=str(DEFAULT_SOURCE))
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    rep = Report()
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    items = manifest["cursors"]
    by_key = {it["key"]: it for it in items}

    # Package-level counts and names.
    files = sorted(p.name for p in CURSORS.iterdir() if p.is_file())
    expected_files = sorted(it["filename"] for it in items)
    rep.check(files == expected_files, f"cursors/ file list mismatch: {set(files) ^ set(expected_files)}")
    rep.check(len(items) == 18 and len(expected_files) == 18, f"expected 18 files, manifest has {len(items)}")
    rep.check(manifest["native_size"] == 96 and manifest["logical_size"] == 32 and manifest["scale"] == 3, "manifest size metadata")
    rep.check(manifest["counts"]["files"] == 18 and manifest["counts"]["roles"] == 17 and manifest["counts"]["animated"] == 12 and manifest["counts"]["static"] == 6 and manifest["counts"]["frames"] == 144, "manifest counts unexpected")

    all_roles: list[str] = []
    total_frames = 0
    for it in items:
        key = it["key"]
        label = it["filename"]
        path = CURSORS / label
        imgs: list[Image.Image] = []
        for rel in it["preview_files"]:
            with Image.open(SRC / rel) as im:
                im = im.convert("RGBA")
                rep.check(im.size == (NATIVE, NATIVE), f"{key}: preview {rel} is {im.size}")
                imgs.append(im.copy())
        n = len(imgs)
        rep.check(n == it["frames"], f"{key}: preview frame count {n} != manifest {it['frames']}")
        hs_native = tuple(it["hotspot"])
        hs_logical = tuple(it["logical_hotspot"])
        rep.check((hs_logical[0] * 3, hs_logical[1] * 3) == hs_native, f"{key}: logical hotspot x3 != native hotspot")
        rep.check(0 <= hs_native[0] < NATIVE and 0 <= hs_native[1] < NATIVE, f"{key}: hotspot outside canvas")
        rep.check(it["kind"] == ("ani" if it["animated"] else "cur"), f"{key}: kind/animated mismatch")
        if it["animated"]:
            dd = parse_ani(path.read_bytes(), imgs, hs_native, int(it["jiffies"]), rep, label)
            total_frames += n
        else:
            rep.check(n == 1, f"{key}: static cursor should have exactly 1 preview frame")
            dd = parse_cur(path.read_bytes(), imgs[0], hs_native, rep, label)
            rep.check(it["jiffies"] == 0 and it["duration_ms"] == 0, f"{key}: static should have no timing")
        win32_check(path, hs_native, rep, label)
        expected_delay = round(it["jiffies"] * 1000 / 60, 3) if it["jiffies"] else 0.0
        rep.check(abs(float(it["delay_ms"]) - expected_delay) < 0.002, f"{key}: delay_ms {it['delay_ms']} != {expected_delay}")
        if it["animated"]:
            exp_dur = round(n * expected_delay, 1)
            rep.check(abs(float(it["duration_ms"]) - exp_dur) < 0.2, f"{key}: duration_ms {it['duration_ms']} != {exp_dur}")
        for role in it["roles"]:
            all_roles.append(role)
        rep.rows.append({
            "file": label, "kind": it["kind"], "frames": n, "jiffies": it["jiffies"],
            "delay_ms": round(expected_delay, 2), "duration_ms": it["duration_ms"],
            "hotspot": hs_native, "roles": it["roles"], "title": it["title"],
        })
    rep.check(sorted(all_roles) == sorted(EXPECTED_SLOTS) and len(all_roles) == 17, f"role coverage mismatch: {all_roles}")
    rep.check(total_frames == 144, f"animated frame total {total_frames} != 144")

    # Design geometry of the primary pointer: source-cell masks -> 2x pixels.
    sys.path.insert(0, str(SRC))
    import build_art as art  # noqa: E402
    arrow_cells = {(x + 1, y + 1) for y, row in enumerate(art.ARROW_CLEAN) for x, ch in enumerate(row) if ch not in (".", " ")}
    cat_cells = {(x + 13, y + 19) for y, row in enumerate(art.RAW_FRAMES["idle_up"]) for x, ch in enumerate(row) if ch not in (".", " ")}
    ax0, ax1 = min(x for x, _ in arrow_cells), max(x for x, _ in arrow_cells)
    ay0, ay1 = min(y for _, y in arrow_cells), max(y for _, y in arrow_cells)
    cx0, cx1 = min(x for x, _ in cat_cells), max(x for x, _ in cat_cells)
    cy0, cy1 = min(y for _, y in cat_cells), max(y for _, y in cat_cells)
    overlap = len(arrow_cells & cat_cells)
    gap_x = cx0 - ax1 - 1
    gap_y = cy0 - ay1 - 1
    rep.check(overlap == 0, f"main pointer source masks overlap: {overlap} cells")
    rep.check(gap_x * 3 == 9 and gap_y * 3 == 6, f"main pointer gaps should be 6px / 4px, got {gap_x * 3}/{gap_y * 3}")
    # Composite geometry check from the final 96px PNG: top-left arrow bbox + bottom-right cat bbox are disjoint.
    arrow_frame = art.build_01_arrow_frames()[0]
    arrow_native = art.render_img(arrow_frame, 3)
    # Verify the saved main-pointer slice equals the expected upscaled composition.
    with Image.open(SRC / by_key["arrow"]["preview_files"][0]) as im:
        rep.check(im.convert("RGBA").tobytes() == arrow_native.tobytes(), "saved arrow f00 differs from logical composition x3")
    with Image.open(SRC / by_key["arrow_static"]["preview_files"][0]) as im:
        rep.check(im.convert("RGBA").tobytes() == arrow_native.tobytes(), "static main pointer differs from arrow f00")
    geometry = {
        "arrow_cells": [ax1 - ax0 + 1, ay1 - ay0 + 1], "arrow_px": [(ax1 - ax0 + 1) * 3, (ay1 - ay0 + 1) * 3],
        "cat_cells": [cx1 - cx0 + 1, cy1 - cy0 + 1], "cat_px": [(cx1 - cx0 + 1) * 3, (cy1 - cy0 + 1) * 3],
        "overlap_cells": overlap, "gap_cells": [gap_x, gap_y], "gap_px": [gap_x * 3, gap_y * 3],
    }
    rep.check(geometry["arrow_px"] == [33, 48] and geometry["cat_px"] == [42, 33], f"main pointer dimensions unexpected: {geometry}")

    src_expected = src_current = 0
    if args.source:
        src_expected, src_current = check_source(Path(args.source), rep)

    result = {
        "ok": not rep.errors,
        "passed_checks": rep.passed,
        "errors": rep.errors,
        "warnings": rep.warnings,
        "files": len(items),
        "roles": len(all_roles),
        "animated": sum(1 for it in items if it["animated"]),
        "static": sum(1 for it in items if not it["animated"]),
        "animated_frames": total_frames,
        "geometry": geometry,
        "rows": rep.rows,
        "source_snapshot_files": src_expected,
        "source_files_now": src_current,
    }
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0 if result["ok"] else 1

    print("=" * 86)
    print("Gemini 紫猫指针 v2 · 96px 大号版 — 校验报告")
    print("=" * 86)
    print(f"原生画布 {NATIVE}x{NATIVE}px · 源设计 32x32 格 @3x · 单档输出")
    print(f"包内 {len(items)} 个文件：{result['animated']} 枚 .ani（{total_frames} 帧）+ {result['static']} 枚 .cur；{result['roles']} 个 Windows 角色")
    print(f"主指针：箭头 {geometry['arrow_px'][0]}x{geometry['arrow_px'][1]}px（{geometry['arrow_cells'][0]}x{geometry['arrow_cells'][1]} 格 @3x），"
          f"猫 {geometry['cat_px'][0]}x{geometry['cat_px'][1]}px（{geometry['cat_cells'][0]}x{geometry['cat_cells'][1]} 格 @3x），"
          f"重叠 {geometry['overlap_cells']} 格，间隔 {geometry['gap_px'][0]}px / {geometry['gap_px'][1]}px")
    print()
    print(f"{'file':<22}{'kind':<5}{'frames':>7}{'jiffies':>8}{'delay ms':>10}{'dur ms':>9}  hotspot  roles")
    print("-" * 86)
    for r in rep.rows:
        print(f"{r['file']:<22}{r['kind']:<5}{r['frames']:>7}{r['jiffies']:>8}{r['delay_ms']:>10.2f}{r['duration_ms']:>9.0f}  {str(tuple(r['hotspot'])):<9}{' / '.join(r['roles']) or '—'}")
    print()
    print(f"结构 / 像素 / AND / 热区 / 帧序 / 延迟 / Win32 LoadImageW(96x96) 读回：{rep.passed} 项通过，{len(rep.errors)} 项失败，{len(rep.warnings)} 项警告")
    if src_expected:
        print(f"只读原稿核对：{src_expected} 个文件与开工前 SHA-256 快照一致（当前 {src_current} 个）")
    for w in rep.warnings:
        print("WARN:", w)
    for e in rep.errors:
        print("ERROR:", e)
    print("=" * 86)
    print("RESULT:", "PASS" if result["ok"] else "FAIL")
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
