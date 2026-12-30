#!/usr/bin/env python3
"""
Gemini 紫猫指针 v2 · 48px 小号版 (v2) — validator.

The 48px small edition is the original v2 cursor kit installed at the 48px
display tier:
  * cursors/ are the 18 original v2 files, byte-identical to the read-only source
      - 12 x .ani : 64x64 frames
      -  6 x .cur : dual-size 32x32 + 64x64
  * CursorBaseSize=48, so Windows itself scales the 64px artwork to 48px.
  * preview_assets/*.png are the 48x48 images Windows draws at 48px, captured
    with LoadImageW(48,48) + DrawIconEx on black/white.

This script checks file integrity, RIFF/DIB structure, hotspots, the Win32 48px
readback, and re-renders every preview frame to confirm it matches the saved
asset.  Read-only: it never edits cursors/ or the source folder.
"""

from __future__ import annotations

import argparse
import ctypes
import hashlib
import json
import struct
import sys
import tempfile
from pathlib import Path

from PIL import Image

SRC_DIR = Path(__file__).resolve().parent
ROOT = SRC_DIR.parent
CURSORS = ROOT / "cursors"
MANIFEST = SRC_DIR / "manifest.json"
SNAPSHOT = SRC_DIR / "source_snapshot.json"
DISPLAY = 48
MASTER = 64


class Report:
    def __init__(self) -> None:
        self.passed = 0
        self.errors: list[str] = []
        self.warnings: list[str] = []

    def check(self, cond: bool, msg: str) -> bool:
        if cond:
            self.passed += 1
        else:
            self.errors.append(msg)
        return bool(cond)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def dib_of_entry(blob: bytes) -> tuple[int, int, int, int, tuple[int, int], int]:
    """Return (w, h, bpp, comp, hotspot, xor_bytes_len) for a single-entry .cur blob."""
    w, h, _c, _r, hx, hy, size, off = struct.unpack_from("<BBBBHHII", blob, 6)
    w = w or 256
    h = h or 256
    d = blob[off:off + size]
    bi_size, bw, bh, planes, bpp, comp = struct.unpack_from("<IiiHHI", d, 0)
    return bw, abs(bh) // 2, bpp, comp, (hx, hy), bw * (abs(bh) // 2) * 4


def check_dib(blob: bytes, exp_w: int, exp_h: int, rep: Report, label: str) -> bool:
    try:
        bw, bh, bpp, comp, hot, need = dib_of_entry(blob)
    except Exception as exc:  # noqa: BLE001
        return rep.check(False, f"{label}: cannot parse DIB ({exc})")
    ok = bw == exp_w and bh == exp_h and bpp == 32 and comp == 0
    rep.check(ok, f"{label}: DIB is {bw}x{bh}x{bpp}, expected {exp_w}x{exp_h}x32")
    return ok


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", default="", help="original v2 source folder to verify is unchanged")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    rep = Report()
    sys.path.insert(0, str(SRC_DIR))
    import build_display as bd  # noqa: E402

    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    items = manifest["cursors"]
    snapshot = {e["Rel"].replace("/", "\\"): e for e in json.loads(SNAPSHOT.read_text(encoding="utf-8-sig"))}
    current_base, current_acc = bd.current_cursor_settings()
    capture = manifest.get("capture", {})
    capture_base = int(capture.get("cursor_base_size", 48))
    live48 = (current_base == capture_base)
    if not live48:
        rep.warnings.append(
            f"当前系统 CursorBaseSize={current_base}（采集 48 档素材时为 {capture_base}）。Windows 的 48 档缩放取决于当前激活档位，"
            "实时 48 档 Win32 复核已跳过；游标文件一致性、RIFF/DIB/32+64 双档结构、manifest 与预览素材尺寸仍会校验。"
            "重新激活 48 档后可复跑完整的实时读回与 150 帧渲染复核。"
        )

    rep.check(len(items) == 18, f"manifest should list 18 cursors, got {len(items)}")
    rep.check(manifest.get("version") == "2.0.0", f"manifest version {manifest.get('version')}")
    rep.check(manifest.get("display_size") == DISPLAY, "manifest display_size != 48")
    rep.check(manifest.get("master_size") == MASTER and manifest.get("native_size") == MASTER, "manifest master/native size != 64")
    c = manifest["counts"]
    rep.check(c == {"files": 18, "roles": 17, "animated": 12, "static": 6, "extra": 1, "frames": 144}, f"manifest counts unexpected: {c}")
    rep.check(manifest.get("geometry", {}).get("display_arrow_px") == [20, 27], "geometry arrow display != 20x27")
    rep.check(manifest.get("geometry", {}).get("display_cat_px") == [24, 20], "geometry cat display != 24x20")
    rep.check(manifest.get("geometry", {}).get("display_hotspot") == [1, 1], "geometry display hotspot != (1,1)")

    files_on_disk = sorted(p.name for p in CURSORS.glob("*") if p.is_file())
    rep.check(files_on_disk == sorted(i["filename"] for i in items), "cursors/ file list differs from manifest")

    all_roles: list[str] = []
    total_anim_frames = 0
    total_rendered = 0
    hotspots_48: dict[str, list[int]] = {}
    tmpdir = tempfile.TemporaryDirectory(prefix="gemini48_val_")
    tmp = Path(tmpdir.name)
    try:
        for it in items:
            key, fn = it["key"], it["filename"]
            src = CURSORS / fn
            if not rep.check(src.is_file(), f"{fn}: missing in cursors/"):
                continue

            # 1) byte-identical to the original v2 source
            want = snapshot.get("cursors\\" + fn)
            rep.check(want is not None, f"{fn}: no source snapshot entry")
            if want:
                rep.check(src.stat().st_size == int(want["Length"]), f"{fn}: size differs from original source")
                rep.check(sha256(src) == str(want["Hash"]).upper(), f"{fn}: SHA-256 differs from original source")

            animated = bool(it["animated"])
            frames_n = int(it["frames"])
            jiffies = int(it["jiffies"])
            frames_rendered: list[Image.Image] = []

            if animated:
                data = src.read_bytes()
                rep.check(data[:4] == b"RIFF" and data[8:12] == b"ACON", f"{fn}: not RIFF/ACON")
                anih = None
                rate = None
                seq = None
                blobs: list[bytes] = []
                for fourcc, ps, pe in bd._iter_chunks(data, 12, len(data)):
                    if fourcc == b"anih":
                        anih = data[ps:pe]
                    elif fourcc == b"rate":
                        rate = data[ps:pe]
                    elif fourcc == b"seq ":
                        seq = data[ps:pe]
                    elif fourcc == b"LIST" and data[ps:ps + 4] == b"fram":
                        for sub, sps, spe in bd._iter_chunks(data, ps + 4, pe):
                            if sub == b"icon":
                                blobs.append(data[sps:spe])
                if not rep.check(anih is not None and len(anih) == 36, f"{fn}: missing/short anih"):
                    continue
                cb, nf, ns, iw, ih, bitcount, planes, speed, flags = struct.unpack("<IIIIIIIII", anih)
                rep.check(cb == 36 and nf == frames_n and ns == frames_n, f"{fn}: anih frame/step counts {(cb, nf, ns)} != {frames_n}")
                rep.check(bitcount == 32 and planes == 1 and bool(flags & 0x1), f"{fn}: anih bitcount/planes/flags unexpected")
                rep.check(speed == jiffies, f"{fn}: anih speed {speed} != {jiffies}")
                rep.check(rate is not None and struct.unpack(f"<{frames_n}I", rate) == (jiffies,) * frames_n if rate and len(rate) == frames_n * 4 else False, f"{fn}: rate table mismatch")
                rep.check(seq is not None and len(seq) == frames_n * 4 and struct.unpack(f"<{frames_n}I", seq) == tuple(range(frames_n)), f"{fn}: seq table != identity")
                rep.check(len(blobs) == frames_n, f"{fn}: {len(blobs)} icon frames, expected {frames_n}")
                total_anim_frames += len(blobs)
                final_hot = None
                for fi, blob in enumerate(blobs):
                    label = f"{fn} f{fi:02d}"
                    rep.check(blob[:4] == b"\x00\x00\x02\x00" and struct.unpack_from("<H", blob, 4)[0] == 1, f"{label}: not a single-entry .cur")
                    check_dib(blob, MASTER, MASTER, rep, label)
                    _bw, _bh, _bpp, _comp, hot, _need = dib_of_entry(blob)
                    rep.check(hot == tuple(it["master_hotspot"]), f"{label}: frame hotspot {hot} != master {tuple(it['master_hotspot'])}")
                    if final_hot is None:
                        final_hot = hot
                rep.check(final_hot is not None, f"{fn}: no frames parsed")
                if live48:
                    # Windows scales an .ani at 48px differently from a standalone frame
                    # .cur; render every frame through the real .ani path (frame rotated
                    # to the front) and check the actual 48px hotspot + pixels.
                    frames_rendered, ani_hot = bd.ani_display_frames(data, key, tmp)
                    rep.check(ani_hot == tuple(it["hotspot"]), f"{fn}: Win32 48px ANI hotspot {ani_hot} != manifest {tuple(it['hotspot'])}")
            else:
                data = src.read_bytes()
                rep.check(data[:4] == b"\x00\x00\x02\x00", f"{fn}: not a .cur")
                entries = bd.parse_cur_entries(data)
                rep.check(sorted((w, h) for w, h, _h in entries) == [(32, 32), (64, 64)], f"{fn}: expected 32+64 entries, got {entries}")
                m_hot = next((hot for w, _h, hot in entries if w == 64), None)
                l_hot = next((hot for w, _h, hot in entries if w == 32), None)
                rep.check(m_hot == tuple(it["master_hotspot"]), f"{fn}: 64px entry hotspot {m_hot} != master {tuple(it['master_hotspot'])}")
                rep.check(l_hot == tuple(it["logical_hotspot"]), f"{fn}: 32px entry hotspot {l_hot} != logical {tuple(it['logical_hotspot'])}")
                # Check both DIBs.
                for i in range(2):
                    w, h, _c, _r, _hx, _hy, size, off = struct.unpack_from("<BBBBHHII", data, 6 + i * 16)
                    entry16 = bytearray(data[6 + i * 16:6 + (i + 1) * 16])
                    entry16[12:16] = struct.pack("<I", 22)  # DIB follows the rebuilt header
                    one = data[:6] + bytes(entry16) + data[off:off + size]
                    check_dib(one, 32 if w == 32 else 64, 32 if w == 32 else 64, rep, f"{fn} entry {w}x{h}")
                if live48:
                    im, dhot = bd.render_at_48(src)
                    rep.check(dhot == tuple(it["hotspot"]), f"{fn}: Win32 48px hotspot {dhot} != manifest {tuple(it['hotspot'])}")
                    frames_rendered.append(im)

            # 2) manifest metadata
            if live48:
                rep.check(it["frames"] == len(frames_rendered), f"{key}: manifest frames {it['frames']} != rendered {len(frames_rendered)}")
            rep.check(it["kind"] == ("ani" if animated else "cur"), f"{key}: kind mismatch")
            rep.check(it["display_size"] == DISPLAY and it["master_size"] == MASTER, f"{key}: size fields wrong")
            if live48:
                rep.check(it["hotspot"] == list(bd.render_at_48(src)[1]), f"{key}: manifest hotspot != Win32 48px hotspot")
            for role in it["roles"]:
                all_roles.append(role)

            # 3) preview assets = exact 48px Windows render
            rels = it["preview_files"]
            rep.check(len(rels) == int(it["frames"]), f"{key}: {len(rels)} preview files != {it['frames']} frames")
            for fi, rel in enumerate(rels):
                with Image.open(SRC_DIR / rel) as saved:
                    saved = saved.convert("RGBA")
                    rep.check(saved.size == (DISPLAY, DISPLAY), f"{key}: {rel} is {saved.size}, expected 48x48")
                    if live48:
                        im = frames_rendered[fi]
                        rep.check(saved.tobytes() == im.tobytes(), f"{key}: {rel} differs from fresh Win32 48px render")
                total_rendered += 1

            # 3b) crisp 64x64 master art (state-independent; used by the preview showcase)
            mrels = it.get("master_files", [])
            rep.check(len(mrels) == int(it["frames"]), f"{key}: {len(mrels)} master files != {it['frames']} frames")
            fresh_master = bd.master_images(src)
            rep.check(len(fresh_master) == len(mrels), f"{key}: fresh master frame count {len(fresh_master)} != {len(mrels)}")
            for fi, rel in enumerate(mrels):
                with Image.open(SRC_DIR / rel) as saved:
                    saved = saved.convert("RGBA")
                    rep.check(saved.size == (MASTER, MASTER), f"{key}: {rel} is {saved.size}, expected 64x64")
                    if fi < len(fresh_master):
                        rep.check(saved.tobytes() == fresh_master[fi].tobytes(), f"{key}: {rel} differs from decoded 64px master frame")

            # 4) one Win32 LoadImageW(48) readback on the real file for dims + hotspot
            if live48:
                h = bd.u.LoadImageW(None, str(src), 2, DISPLAY, DISPLAY, 0x10)
                if rep.check(bool(h), f"{fn}: LoadImageW(48) failed"):
                    try:
                        ii = bd.ICONINFO()
                        if rep.check(bool(bd.u.GetIconInfo(h, ctypes.byref(ii))), f"{fn}: GetIconInfo failed"):
                            rep.check((int(ii.xHotspot), int(ii.yHotspot)) == tuple(it["hotspot"]), f"{fn}: GetIconInfo hotspot != manifest")
                            if ii.hbmMask:
                                bd.g.DeleteObject(ii.hbmMask)
                            if ii.hbmColor:
                                bd.g.DeleteObject(ii.hbmColor)
                    finally:
                        bd.u.DestroyCursor(h)
            hotspots_48[key] = list(it["hotspot"])

        rep.check(sorted(all_roles) == sorted([
            "Arrow", "Help", "AppStarting", "Wait", "Crosshair", "IBeam", "NWPen", "No",
            "SizeNS", "SizeWE", "SizeNWSE", "SizeNESW", "SizeAll", "UpArrow", "Hand", "Pin", "Person"]),
            f"role coverage mismatch: {all_roles}")
        rep.check(total_anim_frames == 144, f"animated frame total {total_anim_frames} != 144")
        rep.check(total_rendered == 150, f"rendered preview frame total {total_rendered} != 150")
    finally:
        tmpdir.cleanup()

    # 5) original v2 source folder unchanged (47 files)
    src_expected = src_current = 0
    if args.source:
        source = Path(args.source)
        src_expected = len(snapshot)
        for rel, want in snapshot.items():
            p = source / Path(rel.replace("\\", "/"))
            if p.is_file() and p.stat().st_size == int(want["Length"]) and sha256(p) == str(want["Hash"]).upper():
                src_current += 1
            else:
                rep.warnings.append(f"source file differs or missing: {rel}")
        rep.check(src_current == src_expected, f"source folder integrity: {src_current}/{src_expected}")

    result = {
        "ok": not rep.errors,
        "passed_checks": rep.passed,
        "errors": rep.errors,
        "warnings": rep.warnings,
        "files": len(items),
        "roles": len(all_roles),
        "animated": sum(1 for i in items if i["animated"]),
        "static": sum(1 for i in items if not i["animated"]),
        "animated_frames": total_anim_frames,
        "display_size": DISPLAY,
        "master_size": MASTER,
        "live_48_check": live48,
        "current_cursor_base_size": current_base,
        "capture_cursor_base_size": capture_base,
        "hotspots_48": hotspots_48,
        "source_snapshot_files": src_expected,
        "source_files_now": src_current,
    }
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0 if result["ok"] else 1

    for err in rep.errors:
        print("ERROR:", err)
    for warn in rep.warnings:
        print("WARN:", warn)
    if live48:
        print(f"游标文件完整性 / RIFF·DIB 结构 / 32+64 双档 / 48 档热点 / Win32 LoadImageW(48x48) 读回 / 150 帧实机 48px 渲染复核 / 150 张 64 原稿帧复核：{rep.passed} 项通过，{len(rep.errors)} 项失败，{len(rep.warnings)} 项警告")
    else:
        print(f"游标文件完整性 / RIFF·DIB 结构 / 32+64 双档 / manifest / 150 张 64 原稿帧复核 / 150 张预览素材尺寸（当前激活档位非 48，跳过实时 48 档读回与渲染复核）：{rep.passed} 项通过，{len(rep.errors)} 项失败，{len(rep.warnings)} 项警告")
    if args.source:
        print(f"只读原稿核对：{src_current} 个文件与开工前 SHA-256 快照一致（当前 {src_current} 个；期望 {src_expected} 个）")
    print("=" * 86)
    print("RESULT:", "PASS" if result["ok"] else "FAIL")
    return 0 if result["ok"] else 1
if __name__ == "__main__":
    raise SystemExit(main())
