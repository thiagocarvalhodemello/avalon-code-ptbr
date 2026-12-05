#!/usr/bin/env python3
"""
ROM builder and xdelta3 patch generator/verifier for Avalon Code (NDS, USA -> PT-BR).
"""

from __future__ import annotations

import argparse
import glob
import hashlib
import json
import os
import subprocess
import sys
import zlib
from typing import Dict, List, Tuple

import ndspy.rom

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from extract_text import build_msda, build_ssam, parse_msda, parse_ssam
from nftr_patcher import get_cmap, parse_nftr


def file_hashes(path: str) -> Tuple[int, str, str, str]:
    data = open(path, "rb").read()
    crc = f"{zlib.crc32(data) & 0xFFFFFFFF:08X}"
    md5 = hashlib.md5(data).hexdigest()
    sha256 = hashlib.sha256(data).hexdigest()
    return len(data), crc, md5, sha256


def load_all_translations(pt_dir: str) -> Dict[str, str]:
    merged: Dict[str, str] = {}
    for p in sorted(glob.glob(os.path.join(pt_dir, "batch_*.json"))):
        obj = json.load(open(p, "r", encoding="utf-8"))
        for k, v in obj.items():
            if k in merged:
                raise ValueError(f"Duplicate translation key {k} in {p}")
            merged[k] = v
    return merged


def main() -> None:
    parser = argparse.ArgumentParser(description="Build Avalon Code PT-BR ROM and xdelta3 patch")
    parser.add_argument("--rom", default="Avalon Code.nds")
    parser.add_argument("--manifest", default="work/msd_manifest.json")
    parser.add_argument("--pt-dir", default="work/batches_pt")
    parser.add_argument("--event-nftr", default="work/MG04_event_ptbr.NFTR")
    parser.add_argument("--small-nftr", default="work/MG04_6x6_ptbr.NFTR")
    parser.add_argument("--out-rom", default="build/Avalon Code (PT-BR).nds")
    parser.add_argument("--out-patch", default="Avalon Code (USA) [PT-BR].xdelta")
    args = parser.parse_args()

    manifest = json.load(open(args.manifest, "r", encoding="utf-8"))
    translations = load_all_translations(args.pt_dir)
    expected_total = manifest["total_unique_strings"]
    if len(translations) != expected_total:
        raise RuntimeError(f"Expected {expected_total} translations, found {len(translations)}")

    rom = ndspy.rom.NintendoDSRom.fromFile(args.rom)

    # 1. Inject patched NFTR fonts
    ev_nftr_bytes = open(args.event_nftr, "rb").read()
    sm_nftr_bytes = open(args.small_nftr, "rb").read()
    rom.setFileByName("MG04_event.NFTR", ev_nftr_bytes)
    rom.setFileByName("MG04_6x6.NFTR", sm_nftr_bytes)

    # 2. Rebuild all 515 MSD files
    orig_sm = bytes(rom.getFileByName("MESSAGE/scenario_message_N.mass"))
    orig_ssam_items = parse_ssam(orig_sm)
    raw_name_by_scen = {rn.split(b"\x00", 1)[0].decode("ascii"): rn for rn, _ in orig_ssam_items}

    scenario_rebuilt: Dict[str, bytes] = {}
    loose_count = 0

    for fmeta in manifest["files"]:
        entries = []
        for em in fmeta["entries"]:
            pages = ["" if pid == "" else translations[pid] for pid in em["pages"]]
            entries.append((em["eid"], em["subcnt"], em["pad"], pages))
        msda_bytes = build_msda(fmeta["ver"], fmeta["unk"], entries)

        if fmeta["kind"] == "loose":
            rom.setFileByName(fmeta["path"], msda_bytes)
            loose_count += 1
        elif fmeta["kind"] == "scenario":
            scen_name = fmeta["path"].split("/", 1)[1]
            scenario_rebuilt[scen_name] = msda_bytes
        else:
            raise ValueError(f"Unknown file kind: {fmeta['kind']}")

    new_ssam_items = [(raw_name_by_scen[nm], scenario_rebuilt[nm]) for nm in manifest["ssam_order"]]
    new_sm_bytes = build_ssam(new_ssam_items)
    rom.setFileByName("MESSAGE/scenario_message_N.mass", new_sm_bytes)
    print(f"Injected 2 NFTR fonts, {loose_count} loose .msd files, and {len(new_ssam_items)} scenario .msd files.")

    # 3. Save translated ROM
    os.makedirs(os.path.dirname(args.out_rom), exist_ok=True)
    rom.saveToFile(args.out_rom)
    print(f"Saved translated ROM: {args.out_rom}")

    # 4. Reload & verify compiled ROM integrity
    verify_rom = ndspy.rom.NintendoDSRom.fromFile(args.out_rom)
    v_ev = parse_nftr(bytes(verify_rom.getFileByName("MG04_event.NFTR")))
    v_sm = parse_nftr(bytes(verify_rom.getFileByName("MG04_6x6.NFTR")))
    ev_cps = set(get_cmap(v_ev).keys())
    sm_cps = set(get_cmap(v_sm).keys())
    print(f"Reloaded NFTRs OK: MG04_event={len(v_ev.glyphs)} glyphs ({len(ev_cps)} mapped), MG04_6x6={len(v_sm.glyphs)} glyphs ({len(sm_cps)} mapped)")

    v_ssam = parse_ssam(bytes(verify_rom.getFileByName("MESSAGE/scenario_message_N.mass")))
    v_scen_map = {rn.split(b"\x00", 1)[0].decode("ascii"): d for rn, d in v_ssam}

    unmapped_chars = set()
    for fmeta in manifest["files"]:
        if fmeta["kind"] == "loose":
            raw = bytes(verify_rom.getFileByName(fmeta["path"]))
        else:
            raw = v_scen_map[fmeta["path"].split("/", 1)[1]]
        ver, unk, entries = parse_msda(raw)
        assert ver == fmeta["ver"] and unk == fmeta["unk"]
        assert len(entries) == len(fmeta["entries"])
        for (eid, subcnt, pad, pages), em in zip(entries, fmeta["entries"]):
            assert (eid, subcnt, pad) == (em["eid"], em["subcnt"], em["pad"])
            for p in pages:
                for ch in p:
                    if ch not in ("\n", "\r") and ord(ch) not in ev_cps:
                        unmapped_chars.add(ch)

    if unmapped_chars:
        raise RuntimeError(f"Unmapped characters found in compiled ROM: {sorted(unmapped_chars)}")
    print("Compiled ROM verification OK: 515/515 MSD files valid, 0 unmapped characters!")

    # 5. Generate & round-trip verify xdelta3 patch
    cmd_enc = ["xdelta3", "-e", "-9", "-f", "-s", args.rom, args.out_rom, args.out_patch]
    subprocess.run(cmd_enc, check=True)
    print(f"Generated xdelta3 patch: {args.out_patch}")

    verify_tmp = os.path.join(os.path.dirname(args.out_rom), "verify_patched.nds")
    cmd_dec = ["xdelta3", "-d", "-f", "-s", args.rom, args.out_patch, verify_tmp]
    subprocess.run(cmd_dec, check=True)

    orig_sz, orig_crc, orig_md5, orig_sha = file_hashes(args.rom)
    out_sz, out_crc, out_md5, out_sha = file_hashes(args.out_rom)
    ver_sz, ver_crc, ver_md5, ver_sha = file_hashes(verify_tmp)
    pat_sz, pat_crc, pat_md5, pat_sha = file_hashes(args.out_patch)

    assert ver_sha == out_sha, f"xdelta3 round-trip mismatch: {ver_sha} != {out_sha}"
    os.remove(verify_tmp)
    print("xdelta3 round-trip SHA-256 verification PASSED!")

    print("\n=== Checksums ===")
    print(f"Original ROM : size={orig_sz} CRC32={orig_crc} MD5={orig_md5} SHA256={orig_sha}")
    print(f"Patched ROM  : size={out_sz} CRC32={out_crc} MD5={out_md5} SHA256={out_sha}")
    print(f"xdelta Patch : size={pat_sz} CRC32={pat_crc} MD5={pat_md5} SHA256={pat_sha}")


if __name__ == "__main__":
    main()
