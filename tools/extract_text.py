#!/usr/bin/env python3
"""
Exact MSDA / SSAM parser, round-trip verifier, and contextual batch extractor
for Avalon Code (NDS, USA).
"""

from __future__ import annotations

import argparse
import json
import os
import struct
from typing import Dict, List, Tuple

import ndspy.rom


def parse_msda(data: bytes) -> Tuple[int, int, List[Tuple[int, int, int, List[str]]]]:
    magic, ver, count, unk = struct.unpack_from("<4sIII", data, 0)
    if magic != b"MSDA":
        raise ValueError(f"Expected MSDA magic, got {magic!r}")
    entries: List[Tuple[int, int, int, List[str]]] = []
    for i in range(count):
        eid, subcnt, pad, off = struct.unpack_from("<IHHI", data, 16 + i * 12)
        end = struct.unpack_from("<I", data, 16 + (i + 1) * 12 + 8)[0] if i + 1 < count else len(data)
        raw = data[off:end]
        u16s = struct.unpack(f"<{len(raw) // 2}H", raw)
        parts: List[str] = []
        cur: List[int] = []
        for u in u16s:
            if u == 0:
                parts.append("".join(chr(c) for c in cur))
                cur = []
            else:
                cur.append(u)
        if cur:
            raise ValueError(f"Unterminated UTF-16LE string in eid={eid}")
        if len(parts) != subcnt + 1 or parts[-1] != "":
            raise ValueError(f"Unexpected page count in eid={eid}: subcnt={subcnt}, parts={len(parts)}")
        entries.append((eid, subcnt, pad, parts[:-1]))
    return ver, unk, entries


def build_msda(ver: int, unk: int, entries: List[Tuple[int, int, int, List[str]]]) -> bytes:
    hdr = bytearray(struct.pack("<4sIII", b"MSDA", ver, len(entries), unk))
    body = bytearray()
    base = 16 + len(entries) * 12
    for eid, subcnt, pad, pages in entries:
        assert len(pages) == subcnt
        off = base + len(body)
        hdr.extend(struct.pack("<IHHI", eid, subcnt, pad, off))
        for page in pages:
            body.extend(page.encode("utf-16-le") + b"\x00\x00")
        body.extend(b"\x00\x00")
    return bytes(hdr + body)


def parse_ssam(data: bytes) -> List[Tuple[bytes, bytes]]:
    magic, cnt = struct.unpack_from("<4sI", data, 0)
    if magic != b"SSAM":
        raise ValueError(f"Expected SSAM magic, got {magic!r}")
    table_end = 8 + cnt * 40
    items: List[Tuple[bytes, bytes]] = []
    for i in range(cnt):
        off = 8 + i * 40
        rel, sz = struct.unpack_from("<II", data, off)
        raw_name = data[off + 8 : off + 40]
        items.append((raw_name, data[table_end + rel : table_end + rel + sz]))
    return items


def build_ssam(items: List[Tuple[bytes, bytes]]) -> bytes:
    cnt = len(items)
    hdr = bytearray(struct.pack("<4sI", b"SSAM", cnt))
    rel = 0x1F8
    body = bytearray(b"\x00" * 0x1F8)
    for raw_name, payload in items:
        assert len(raw_name) == 32
        hdr.extend(struct.pack("<II", rel, len(payload)) + raw_name)
        stride = ((len(payload) // 0x200) + 1) * 0x200
        body.extend(payload)
        body.extend(b"\x00" * (stride - len(payload)))
        rel += stride
    return bytes(hdr + body)


def walk_rom_files(folder, prefix: str = "") -> List[Tuple[str, int]]:
    res: List[Tuple[str, int]] = []
    for name in folder.files:
        res.append((prefix + name, folder.idOf(name)))
    for subname, sub in folder.folders:
        res.extend(walk_rom_files(sub, prefix + subname + "/"))
    return res


def classify_file(path: str, eid: int) -> Tuple[str, int, int]:
    """Return (category, max_px, max_lines) for a given file path and entry id."""
    if path == "MESSAGE/mg04_common_N.msd":
        if 3100 <= eid <= 3124:
            return "common_codes", 40, 1
        return "common_ui", 180, 2
    if path == "MESSAGE/mg04_backup_N.msd":
        return "backup", 200, 4
    if path == "MESSAGE/mg04_gimmick_N.msd":
        return "gimmick", 155, 2
    if path == "MESSAGE/mg04_level_up_N.msd":
        return "level_up", 180, 3
    if path == "MESSAGE/mg04_kiza_shop_N.msd":
        return "shop", 180, 3
    if path == "MESSAGE/mg04_final_N.msd":
        return "final", 180, 10
    if path.startswith("MESSAGE/mg04_book_mini_game") or path.startswith("MESSAGE/mg04_book_theater") or path.startswith("MESSAGE/mg04_book_tutorial"):
        return "book_narrow", 110, 8
    if path.startswith("MESSAGE/mg04_book_history"):
        return "book_history", 185, 65
    if path.startswith("MESSAGE/mg04_book_"):
        return "book", 190, 65
    if path.startswith("MESSAGE/mg04_spirit_"):
        return "spirit", 220, 2
    if path == "MESSAGE/mg04_new_world_N.msd":
        return "new_world", 210, 3
    if path.startswith("MESSAGE/MINIGAME/"):
        return "minigame", 200, 6
    if path.startswith("SCENARIO/"):
        return "scenario", 240, 4
    return "other", 210, 4


def main() -> None:
    parser = argparse.ArgumentParser(description="Extract all MSD text from Avalon Code ROM into batches")
    parser.add_argument("--rom", default="Avalon Code.nds")
    parser.add_argument("--out-dir", default="work")
    parser.add_argument("--batch-size", type=int, default=165)
    args = parser.parse_args()

    rom = ndspy.rom.NintendoDSRom.fromFile(args.rom)

    # 1. Collect all 78 loose .msd files + 437 scenario .msd files
    loose_files: List[Tuple[str, bytes]] = []
    for path, fid in walk_rom_files(rom.filenames):
        if path.lower().endswith(".msd"):
            loose_files.append((path, bytes(rom.files[fid])))

    sm_raw = bytes(rom.getFileByName("MESSAGE/scenario_message_N.mass"))
    ssam_items = parse_ssam(sm_raw)
    assert build_ssam(ssam_items) == sm_raw, "SSAM exact byte round-trip failed!"
    print(f"SSAM exact round-trip OK ({len(sm_raw)} bytes, {len(ssam_items)} scenario files)")

    all_msds: List[Tuple[str, str, bytes]] = []  # (kind, path, raw_bytes)
    for path, data in loose_files:
        all_msds.append(("loose", path, data))
    for raw_name, data in ssam_items:
        nm = raw_name.split(b"\x00", 1)[0].decode("ascii")
        all_msds.append(("scenario", f"SCENARIO/{nm}", data))

    # 2. Verify byte-exact MSDA round-trip on all 515 files and extract manifest + unique strings
    manifest_files = []
    str_to_id: Dict[str, str] = {}
    unique_items: List[dict] = []

    for kind, path, data in all_msds:
        ver, unk, entries = parse_msda(data)
        rebuilt = build_msda(ver, unk, entries)
        assert rebuilt == data, f"MSDA exact round-trip failed on {path}"

        file_entries = []
        for eid, subcnt, pad, pages in entries:
            page_ids: List[str] = []
            cat, max_px, max_lines = classify_file(path, eid)
            for page in pages:
                if page == "":
                    page_ids.append("")
                    continue
                if page not in str_to_id:
                    sid = f"S{len(unique_items) + 1:05d}"
                    str_to_id[page] = sid
                    unique_items.append({
                        "id": sid,
                        "source": page,
                        "category": cat,
                        "max_px": max_px,
                        "max_lines": max_lines,
                        "files": [f"{path}#{eid}"],
                    })
                else:
                    sid = str_to_id[page]
                    idx = int(sid[1:]) - 1
                    if len(unique_items[idx]["files"]) < 2:
                        ref = f"{path}#{eid}"
                        if ref not in unique_items[idx]["files"]:
                            unique_items[idx]["files"].append(ref)
                    # If same string appears in tighter category, keep tighter max_px
                    if max_px < unique_items[idx]["max_px"]:
                        unique_items[idx]["max_px"] = max_px
                page_ids.append(sid)
            file_entries.append({
                "eid": eid,
                "subcnt": subcnt,
                "pad": pad,
                "pages": page_ids,
            })

        manifest_files.append({
            "kind": kind,
            "path": path,
            "ver": ver,
            "unk": unk,
            "entries": file_entries,
        })

    print(f"MSDA exact round-trip OK on all {len(all_msds)} files!")
    print(f"Unique non-empty strings extracted: {len(unique_items)}")

    # 3. Partition unique_items into contextual batches (~165 items each)
    batches_dir = os.path.join(args.out_dir, "batches_en")
    os.makedirs(batches_dir, exist_ok=True)
    os.makedirs(os.path.join(args.out_dir, "batches_pt"), exist_ok=True)

    # Clear old batch_en files if any
    for fn in os.listdir(batches_dir):
        if fn.startswith("batch_") and fn.endswith(".json"):
            os.remove(os.path.join(batches_dir, fn))

    batch_index = []
    for start in range(0, len(unique_items), args.batch_size):
        chunk = unique_items[start : start + args.batch_size]
        bnum = (start // args.batch_size) + 1
        bname = f"batch_{bnum:03d}.json"
        bpath = os.path.join(batches_dir, bname)
        with open(bpath, "w", encoding="utf-8") as f:
            json.dump(chunk, f, ensure_ascii=False, indent=2)
        batch_index.append({
            "batch": bname,
            "count": len(chunk),
            "first_id": chunk[0]["id"],
            "last_id": chunk[-1]["id"],
            "categories": sorted({it["category"] for it in chunk}),
        })

    manifest = {
        "total_files": len(manifest_files),
        "total_unique_strings": len(unique_items),
        "total_batches": len(batch_index),
        "ssam_order": [raw_name.split(b"\x00", 1)[0].decode("ascii") for raw_name, _ in ssam_items],
        "batches": batch_index,
        "files": manifest_files,
    }
    manifest_path = os.path.join(args.out_dir, "msd_manifest.json")
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False)

    print(f"Wrote {len(batch_index)} batches to {batches_dir} and manifest to {manifest_path}")


if __name__ == "__main__":
    main()
