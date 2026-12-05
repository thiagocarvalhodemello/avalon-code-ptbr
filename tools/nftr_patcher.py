#!/usr/bin/env python3
"""
NFTR font patcher for Avalon Code (NDS, USA).
Adds 30 Brazilian Portuguese glyphs (accented vowels, cedilla, ordinals, dashes)
to MG04_event.NFTR (9x9) and MG04_6x6.NFTR (6x7), updating PLGC, HDWC, PAMC,
FNIF pointers, and RTFN file size strictly in Nitro NFTR v1.01 format.
"""

from __future__ import annotations

import argparse
import os
import struct
from dataclasses import dataclass
from typing import Dict, List, Tuple


@dataclass
class NftrBlock:
    magic: bytes
    payload: bytes  # everything after the 8-byte (magic, size) header


@dataclass
class NftrFont:
    bom: int
    version: int
    header_size: int
    fnif: bytes
    plgc_hdr: Tuple[int, int, int, int, int, int, int]  # cw, ch, clen, baseline, maxw, bpp, rot
    glyphs: List[bytes]
    hdwc_first: int
    hdwc_last: int
    hdwc_next: int
    widths: List[Tuple[int, int, int]]  # (left, glyph_width, char_width)
    hdwc_tail_pad: bytes
    pamcs: List[bytes]  # raw PAMC payloads (without 8-byte block header)


def parse_nftr(data: bytes) -> NftrFont:
    magic, bom, ver, fsize, hdr_sz, num_blocks = struct.unpack_from("<4sHHIHH", data, 0)
    if magic != b"RTFN":
        raise ValueError(f"Expected RTFN magic, got {magic!r}")
    if fsize != len(data):
        raise ValueError(f"Header fsize {fsize} != data len {len(data)}")

    pos = hdr_sz
    fnif_payload = None
    plgc_hdr = None
    glyphs: List[bytes] = []
    hdwc_first = hdwc_last = hdwc_next = 0
    widths: List[Tuple[int, int, int]] = []
    hdwc_tail_pad = b""
    pamcs: List[bytes] = []

    for _ in range(num_blocks):
        bmagic, bsize = struct.unpack_from("<4sI", data, pos)
        payload = data[pos + 8 : pos + bsize]
        if bmagic == b"FNIF":
            fnif_payload = payload
        elif bmagic == b"PLGC":
            cw, ch, clen, baseline, maxw, bpp, rot = struct.unpack_from("<BBHBBBB", payload, 0)
            plgc_hdr = (cw, ch, clen, baseline, maxw, bpp, rot)
            gbytes = payload[8:]
            nglyphs = len(gbytes) // clen
            glyphs = [gbytes[i * clen : (i + 1) * clen] for i in range(nglyphs)]
        elif bmagic == b"HDWC":
            hdwc_first, hdwc_last, hdwc_next = struct.unpack_from("<HHI", payload, 0)
            cnt = hdwc_last - hdwc_first + 1
            for i in range(cnt):
                l, gw, adv = struct.unpack_from("<bBB", payload, 8 + i * 3)
                widths.append((l, gw, adv))
            hdwc_tail_pad = payload[8 + cnt * 3 :]
        elif bmagic == b"PAMC":
            pamcs.append(payload)
        else:
            raise ValueError(f"Unexpected NFTR block {bmagic!r}")
        pos += bsize

    assert fnif_payload is not None and plgc_hdr is not None
    return NftrFont(
        bom=bom,
        version=ver,
        header_size=hdr_sz,
        fnif=fnif_payload,
        plgc_hdr=plgc_hdr,
        glyphs=glyphs,
        hdwc_first=hdwc_first,
        hdwc_last=hdwc_last,
        hdwc_next=hdwc_next,
        widths=widths,
        hdwc_tail_pad=hdwc_tail_pad,
        pamcs=pamcs,
    )


def build_nftr(font: NftrFont, align4: bool = True) -> bytes:
    """Serialize NftrFont back to binary NFTR, recalculating all block offsets."""
    cw, ch, clen, baseline, maxw, bpp, rot = font.plgc_hdr

    def pad4(b: bytes) -> bytes:
        if not align4:
            return b
        rem = len(b) % 4
        return b + (b"\x00" * (4 - rem) if rem else b"")

    # Build PLGC
    plgc_payload = bytearray(struct.pack("<BBHBBBB", cw, ch, clen, baseline, maxw, bpp, rot))
    for g in font.glyphs:
        assert len(g) == clen
        plgc_payload.extend(g)
    plgc_block = pad4(struct.pack("<4sI", b"PLGC", 0) + bytes(plgc_payload))
    plgc_block = struct.pack("<4sI", b"PLGC", len(plgc_block)) + plgc_block[8:]

    # Build HDWC
    hdwc_last = font.hdwc_first + len(font.widths) - 1
    hdwc_payload = bytearray(struct.pack("<HHI", font.hdwc_first, hdwc_last, 0))
    for l, gw, adv in font.widths:
        hdwc_payload.extend(struct.pack("<bBB", l, gw, adv))
    if not align4:
        hdwc_payload.extend(font.hdwc_tail_pad)
    hdwc_raw_len = 8 + len(hdwc_payload)
    if align4 and (hdwc_raw_len % 4) != 0:
        hdwc_payload.extend(b"\x00" * (4 - (hdwc_raw_len % 4)))
    hdwc_block = struct.pack("<4sI", b"HDWC", 8 + len(hdwc_payload)) + bytes(hdwc_payload)

    # Offsets
    fnif_size = 8 + len(font.fnif)
    plgc_off = font.header_size + fnif_size
    hdwc_off = plgc_off + len(plgc_block)
    pamc_start_off = hdwc_off + len(hdwc_block)

    # Build PAMC chain with updated next pointers
    pamc_blocks: List[bytes] = []
    cur_off = pamc_start_off
    for idx, raw_p in enumerate(font.pamcs):
        p = bytearray(raw_p)
        rem = (8 + len(p)) % 4
        if align4 and rem:
            p.extend(b"\x00" * (4 - rem))
        blk_len = 8 + len(p)
        next_ptr = (cur_off + blk_len + 8) if idx + 1 < len(font.pamcs) else 0
        struct.pack_into("<I", p, 8, next_ptr)
        pamc_blocks.append(struct.pack("<4sI", b"PAMC", blk_len) + bytes(p))
        cur_off += blk_len

    # Update FNIF pointers (point to block payload = block_off + 8)
    fnif_mut = bytearray(font.fnif)
    struct.pack_into("<III", fnif_mut, 8, plgc_off + 8, hdwc_off + 8, pamc_start_off + 8)
    fnif_block = struct.pack("<4sI", b"FNIF", 8 + len(fnif_mut)) + bytes(fnif_mut)

    body = fnif_block + plgc_block + hdwc_block + b"".join(pamc_blocks)
    total_size = font.header_size + len(body)
    num_blocks = 3 + len(pamc_blocks)
    rtfn_hdr = struct.pack("<4sHHIHH", b"RTFN", font.bom, font.version, total_size, font.header_size, num_blocks)
    return rtfn_hdr + body


def get_cmap(font: NftrFont) -> Dict[int, int]:
    cmaps: Dict[int, int] = {}
    for p in font.pamcs:
        cf, cl, mt, _ = struct.unpack_from("<HHII", p, 0)
        if mt == 0:
            s = struct.unpack_from("<H", p, 12)[0]
            for i, cp in enumerate(range(cf, cl + 1)):
                cmaps[cp] = s + i
        elif mt == 1:
            for i, cp in enumerate(range(cf, cl + 1)):
                g = struct.unpack_from("<H", p, 12 + i * 2)[0]
                if g != 0xFFFF:
                    cmaps[cp] = g
        elif mt == 2:
            cnt = struct.unpack_from("<H", p, 12)[0]
            for i in range(cnt):
                cp, g = struct.unpack_from("<HH", p, 14 + i * 4)
                cmaps[cp] = g
    return cmaps


def encode_rows_to_glyph(rows: List[str], cw: int, ch: int, clen: int) -> bytes:
    """Encode list of '.'/'#' row strings into 1bpp packed glyph bytes."""
    assert len(rows) == ch, f"Expected {ch} rows, got {len(rows)}"
    bits: List[int] = []
    for r in rows:
        padded = r.ljust(cw, ".")[:cw]
        for ch_px in padded:
            bits.append(1 if ch_px == "#" else 0)
    total_bits = clen * 8
    while len(bits) < total_bits:
        bits.append(0)
    out = bytearray(clen)
    for idx, b in enumerate(bits):
        if b:
            out[idx >> 3] |= 1 << (7 - (idx & 7))
    return bytes(out)


def decode_glyph_to_rows(gbytes: bytes, cw: int, ch: int) -> List[str]:
    bits = "".join(f"{b:08b}" for b in gbytes)
    return [bits[r * cw : (r + 1) * cw].replace("0", ".").replace("1", "#") for r in range(ch)]


# --- Pixel-accurate 9x9 glyph definitions for MG04_event.NFTR ---
# Cell is 9x9; base lowercase body sits at rows 2..8, leaving rows 0..1 for accents.
# Base uppercase is shifted cleanly into rows 2..8 (7px tall) so accents sit cleanly on rows 0..1.
EVENT_GLYPHS: Dict[str, Tuple[Tuple[int, int, int], List[str]]] = {
    # Lowercase vowels (4px wide, left=1, gw=4, adv=5 unless noted)
    "á": ((1, 4, 5), [
        "..#......",
        ".#.......",
        ".##......",
        "#..#.....",
        "...#.....",
        ".###.....",
        "#..#.....",
        "#..#.....",
        ".###.....",
    ]),
    "à": ((1, 4, 5), [
        ".#.......",
        "..#......",
        ".##......",
        "#..#.....",
        "...#.....",
        ".###.....",
        "#..#.....",
        "#..#.....",
        ".###.....",
    ]),
    "â": ((1, 4, 5), [
        ".#.......",
        "#.#......",
        ".##......",
        "#..#.....",
        "...#.....",
        ".###.....",
        "#..#.....",
        "#..#.....",
        ".###.....",
    ]),
    "ã": ((1, 5, 6), [
        ".##.#....",
        "#..#.....",
        ".##......",
        "#..#.....",
        "...#.....",
        ".###.....",
        "#..#.....",
        "#..#.....",
        ".###.....",
    ]),
    "é": ((1, 4, 5), [
        "..#......",
        ".#.......",
        ".##......",
        "#..#.....",
        "#..#.....",
        "####.....",
        "#........",
        "#........",
        ".###.....",
    ]),
    "ê": ((1, 4, 5), [
        ".#.......",
        "#.#......",
        ".##......",
        "#..#.....",
        "#..#.....",
        "####.....",
        "#........",
        "#........",
        ".###.....",
    ]),
    "í": ((1, 2, 4), [
        ".#.......",
        "#........",
        ".#.......",
        ".#.......",
        ".#.......",
        ".#.......",
        ".#.......",
        ".#.......",
        ".#.......",
    ]),
    "ó": ((1, 4, 5), [
        "..#......",
        ".#.......",
        ".##......",
        "#..#.....",
        "#..#.....",
        "#..#.....",
        "#..#.....",
        "#..#.....",
        ".##......",
    ]),
    "ô": ((1, 4, 5), [
        ".#.......",
        "#.#......",
        ".##......",
        "#..#.....",
        "#..#.....",
        "#..#.....",
        "#..#.....",
        "#..#.....",
        ".##......",
    ]),
    "õ": ((1, 5, 6), [
        ".##.#....",
        "#..#.....",
        ".##......",
        "#..#.....",
        "#..#.....",
        "#..#.....",
        "#..#.....",
        "#..#.....",
        ".##......",
    ]),
    "ú": ((1, 4, 5), [
        "..#......",
        ".#.......",
        "#..#.....",
        "#..#.....",
        "#..#.....",
        "#..#.....",
        "#..#.....",
        "#..#.....",
        ".###.....",
    ]),
    "ü": ((1, 4, 5), [
        "#..#.....",
        ".........",
        "#..#.....",
        "#..#.....",
        "#..#.....",
        "#..#.....",
        "#..#.....",
        "#..#.....",
        ".###.....",
    ]),
    "ç": ((1, 4, 5), [
        ".........",
        ".........",
        ".##......",
        "#..#.....",
        "#........",
        "#..#.....",
        ".##......",
        "..#......",
        ".#.......",
    ]),

    # Uppercase accented vowels & Ç (7px cap body on rows 2..8, accents on rows 0..1)
    "Á": ((1, 4, 5), [
        "..#......",
        ".#.......",
        ".##......",
        "#..#.....",
        "#..#.....",
        "####.....",
        "#..#.....",
        "#..#.....",
        "#..#.....",
    ]),
    "À": ((1, 4, 5), [
        ".#.......",
        "..#......",
        ".##......",
        "#..#.....",
        "#..#.....",
        "####.....",
        "#..#.....",
        "#..#.....",
        "#..#.....",
    ]),
    "Â": ((1, 4, 5), [
        ".#.......",
        "#.#......",
        ".##......",
        "#..#.....",
        "#..#.....",
        "####.....",
        "#..#.....",
        "#..#.....",
        "#..#.....",
    ]),
    "Ã": ((1, 5, 6), [
        ".##.#....",
        "#..#.....",
        ".##......",
        "#..#.....",
        "#..#.....",
        "####.....",
        "#..#.....",
        "#..#.....",
        "#..#.....",
    ]),
    "É": ((1, 4, 5), [
        "..#......",
        ".#.......",
        "####.....",
        "#........",
        "#........",
        "###......",
        "#........",
        "#........",
        "####.....",
    ]),
    "Ê": ((1, 4, 5), [
        ".#.......",
        "#.#......",
        "####.....",
        "#........",
        "#........",
        "###......",
        "#........",
        "#........",
        "####.....",
    ]),
    "Í": ((1, 3, 5), [
        "..#......",
        ".#.......",
        "###......",
        ".#.......",
        ".#.......",
        ".#.......",
        ".#.......",
        ".#.......",
        "###......",
    ]),
    "Ó": ((1, 4, 5), [
        "..#......",
        ".#.......",
        ".##......",
        "#..#.....",
        "#..#.....",
        "#..#.....",
        "#..#.....",
        "#..#.....",
        ".##......",
    ]),
    "Ô": ((1, 4, 5), [
        ".#.......",
        "#.#......",
        ".##......",
        "#..#.....",
        "#..#.....",
        "#..#.....",
        "#..#.....",
        "#..#.....",
        ".##......",
    ]),
    "Õ": ((1, 5, 6), [
        ".##.#....",
        "#..#.....",
        ".##......",
        "#..#.....",
        "#..#.....",
        "#..#.....",
        "#..#.....",
        "#..#.....",
        ".##......",
    ]),
    "Ú": ((1, 4, 5), [
        "..#......",
        ".#.......",
        "#..#.....",
        "#..#.....",
        "#..#.....",
        "#..#.....",
        "#..#.....",
        "#..#.....",
        ".##......",
    ]),
    "Ü": ((1, 4, 5), [
        "#..#.....",
        ".........",
        "#..#.....",
        "#..#.....",
        "#..#.....",
        "#..#.....",
        "#..#.....",
        "#..#.....",
        ".##......",
    ]),
    "Ç": ((1, 4, 5), [
        ".##......",
        "#..#.....",
        "#........",
        "#........",
        "#........",
        "#..#.....",
        ".##......",
        "..#......",
        ".#.......",
    ]),

    # Ordinals & dashes
    "ª": ((1, 4, 5), [
        ".##......",
        "#..#.....",
        ".###.....",
        ".........",
        "####.....",
        ".........",
        ".........",
        ".........",
        ".........",
    ]),
    "º": ((1, 3, 4), [
        ".#.......",
        "#.#......",
        ".#.......",
        ".........",
        "###......",
        ".........",
        ".........",
        ".........",
        ".........",
    ]),
    "–": ((1, 4, 5), [
        ".........",
        ".........",
        ".........",
        ".........",
        "####.....",
        ".........",
        ".........",
        ".........",
        ".........",
    ]),
    "—": ((1, 6, 7), [
        ".........",
        ".........",
        ".........",
        ".........",
        "######...",
        ".........",
        ".........",
        ".........",
        ".........",
    ]),
}


# --- Pixel-accurate 6x7 glyph definitions for MG04_6x6.NFTR ---
# Cell is 6x7; lowercase sits on rows 1..4, row 0 free for accents, rows 5..6 free for cedilla.
SMALL_GLYPHS: Dict[str, Tuple[Tuple[int, int, int], List[str]]] = {
    "á": ((0, 4, 4), [
        "..#...",
        ".##...",
        "#..#..",
        "####..",
        ".#.#..",
        "......",
        "......",
    ]),
    "à": ((0, 4, 4), [
        ".#....",
        ".##...",
        "#..#..",
        "####..",
        ".#.#..",
        "......",
        "......",
    ]),
    "â": ((0, 4, 4), [
        ".#....",
        "#.#...",
        ".##...",
        "#..#..",
        "####..",
        ".#.#..",
        "......",
    ]),
    "ã": ((0, 5, 5), [
        ".##.#.",
        "#..#..",
        ".##...",
        "#..#..",
        "####..",
        ".#.#..",
        "......",
    ]),
    "é": ((0, 4, 4), [
        "..#...",
        ".##...",
        "#..#..",
        "####..",
        ".##...",
        "......",
        "......",
    ]),
    "ê": ((0, 4, 4), [
        ".#....",
        "#.#...",
        ".##...",
        "#..#..",
        "####..",
        ".##...",
        "......",
    ]),
    "í": ((0, 2, 3), [
        ".#....",
        "#.....",
        ".#....",
        ".#....",
        ".#....",
        "......",
        "......",
    ]),
    "ó": ((0, 4, 4), [
        "..#...",
        ".##...",
        "#..#..",
        "#..#..",
        ".###..",
        "......",
        "......",
    ]),
    "ô": ((0, 4, 4), [
        ".#....",
        "#.#...",
        ".##...",
        "#..#..",
        "#..#..",
        ".###..",
        "......",
    ]),
    "õ": ((0, 5, 5), [
        ".##.#.",
        "#..#..",
        ".##...",
        "#..#..",
        "#..#..",
        ".###..",
        "......",
    ]),
    "ú": ((0, 4, 4), [
        "..#...",
        "......",
        "#..#..",
        "#..#..",
        ".###..",
        "......",
        "......",
    ]),
    "ü": ((0, 4, 4), [
        "#..#..",
        "......",
        "#..#..",
        "#..#..",
        ".###..",
        "......",
        "......",
    ]),
    "ç": ((0, 4, 4), [
        "......",
        ".##...",
        "#..#..",
        "#.....",
        ".##...",
        "..#...",
        ".#....",
    ]),

    # Uppercase 6x7 (accent on row 0, compact 4-5px cap body on rows 1..4/5)
    "Á": ((0, 5, 5), [
        "...#..",
        "..#...",
        ".#.#..",
        ".###..",
        "#...#.",
        "......",
        "......",
    ]),
    "À": ((0, 5, 5), [
        ".#....",
        "..#...",
        ".#.#..",
        ".###..",
        "#...#.",
        "......",
        "......",
    ]),
    "Â": ((0, 5, 5), [
        "..#...",
        ".#.#..",
        ".#.#..",
        ".###..",
        "#...#.",
        "......",
        "......",
    ]),
    "Ã": ((0, 5, 5), [
        ".#.#..",
        "..#...",
        ".#.#..",
        ".###..",
        "#...#.",
        "......",
        "......",
    ]),
    "É": ((0, 4, 4), [
        "..#...",
        "####..",
        "#.....",
        "###...",
        "####..",
        "......",
        "......",
    ]),
    "Ê": ((0, 4, 4), [
        ".##...",
        "####..",
        "#.....",
        "###...",
        "####..",
        "......",
        "......",
    ]),
    "Í": ((0, 3, 4), [
        "..#...",
        "###...",
        ".#....",
        ".#....",
        "###...",
        "......",
        "......",
    ]),
    "Ó": ((0, 5, 5), [
        "...#..",
        ".###..",
        "#...#.",
        "#...#.",
        ".###..",
        "......",
        "......",
    ]),
    "Ô": ((0, 5, 5), [
        "..#...",
        ".###..",
        "#...#.",
        "#...#.",
        ".###..",
        "......",
        "......",
    ]),
    "Õ": ((0, 5, 5), [
        ".#.#..",
        ".###..",
        "#...#.",
        "#...#.",
        ".###..",
        "......",
        "......",
    ]),
    "Ú": ((0, 5, 5), [
        "...#..",
        "#...#.",
        "#...#.",
        "#...#.",
        ".###..",
        "......",
        "......",
    ]),
    "Ü": ((0, 5, 5), [
        "#...#.",
        "#...#.",
        "#...#.",
        "#...#.",
        ".###..",
        "......",
        "......",
    ]),
    "Ç": ((0, 5, 5), [
        ".###..",
        "#...#.",
        "#.....",
        "#...#.",
        ".###..",
        "..#...",
        ".#....",
    ]),

    "ª": ((0, 3, 4), [
        ".##...",
        "###...",
        "......",
        "###...",
        "......",
        "......",
        "......",
    ]),
    "º": ((0, 3, 4), [
        ".#....",
        "#.#...",
        ".#....",
        "###...",
        "......",
        "......",
        "......",
    ]),
    "–": ((0, 3, 4), [
        "......",
        "......",
        "###...",
        "......",
        "......",
        "......",
        "......",
    ]),
    "—": ((0, 4, 5), [
        "......",
        "......",
        "####..",
        "......",
        "......",
        "......",
        "......",
    ]),
}


def add_glyphs_to_font(font: NftrFont, glyph_defs: Dict[str, Tuple[Tuple[int, int, int], List[str]]]) -> NftrFont:
    cw, ch, clen, *_ = font.plgc_hdr
    cmap = get_cmap(font)

    # Locate the final PAMC type-2 block (range 0x0..0xffff)
    type2_idx = None
    existing_pairs: Dict[int, int] = {}
    for idx, p in enumerate(font.pamcs):
        cf, cl, mt, _ = struct.unpack_from("<HHII", p, 0)
        if mt == 2:
            type2_idx = idx
            cnt = struct.unpack_from("<H", p, 12)[0]
            for i in range(cnt):
                cp, gid = struct.unpack_from("<HH", p, 14 + i * 4)
                existing_pairs[cp] = gid
    if type2_idx is None:
        raise RuntimeError("No PAMC type-2 block found in NFTR")

    new_glyphs = list(font.glyphs)
    new_widths = list(font.widths)

    for ch_s, (metrics, rows) in glyph_defs.items():
        cp = ord(ch_s)
        if cp in cmap:
            continue  # already present
        gid = len(new_glyphs)
        new_glyphs.append(encode_rows_to_glyph(rows, cw, ch, clen))
        new_widths.append(metrics)
        existing_pairs[cp] = gid

    # Rebuild PAMC type-2 payload sorted ascending by codepoint
    sorted_items = sorted(existing_pairs.items())
    p2 = bytearray(struct.pack("<HHIIH", 0x0000, 0xFFFF, 2, 0, len(sorted_items)))
    for cp, gid in sorted_items:
        p2.extend(struct.pack("<HH", cp, gid))

    new_pamcs = list(font.pamcs)
    new_pamcs[type2_idx] = bytes(p2)

    return NftrFont(
        bom=font.bom,
        version=font.version,
        header_size=font.header_size,
        fnif=font.fnif,
        plgc_hdr=font.plgc_hdr,
        glyphs=new_glyphs,
        hdwc_first=font.hdwc_first,
        hdwc_last=font.hdwc_first + len(new_widths) - 1,
        hdwc_next=0,
        widths=new_widths,
        hdwc_tail_pad=b"",
        pamcs=new_pamcs,
    )


def verify_nftr_binary(data: bytes, expected_chars: str) -> None:
    magic, bom, ver, fsize, hdr_sz, nblk = struct.unpack_from("<4sHHIHH", data, 0)
    assert magic == b"RTFN"
    assert fsize == len(data)
    assert hdr_sz == 16
    pos = hdr_sz
    block_payloads: List[Tuple[bytes, int, int]] = []
    fnif_ptrs = None
    pamc_ptrs: List[Tuple[int, int]] = []
    for _ in range(nblk):
        bmag, bsz = struct.unpack_from("<4sI", data, pos)
        assert bsz % 4 == 0, f"Block {bmag} size {bsz} not 4-byte aligned"
        block_payloads.append((bmag, pos, pos + 8))
        if bmag == b"FNIF":
            fnif_ptrs = struct.unpack_from("<III", data, pos + 16)
        elif bmag == b"PAMC":
            cf, cl, mt, nxt = struct.unpack_from("<HHII", data, pos + 8)
            pamc_ptrs.append((pos + 8, nxt))
            if mt == 2:
                cnt = struct.unpack_from("<H", data, pos + 20)[0]
                cps = [struct.unpack_from("<H", data, pos + 22 + i * 4)[0] for i in range(cnt)]
                assert cps == sorted(cps) and len(cps) == len(set(cps)), "PAMC type-2 codepoints not strictly sorted!"
        pos += bsz
    assert pos == len(data)
    assert fnif_ptrs is not None
    plgc_payload_off = next(pl for m, _, pl in block_payloads if m == b"PLGC")
    hdwc_payload_off = next(pl for m, _, pl in block_payloads if m == b"HDWC")
    pamc0_payload_off = next(pl for m, _, pl in block_payloads if m == b"PAMC")
    assert fnif_ptrs == (plgc_payload_off, hdwc_payload_off, pamc0_payload_off), f"FNIF ptr mismatch: {fnif_ptrs}"
    for i, (_, nxt) in enumerate(pamc_ptrs):
        expected_nxt = pamc_ptrs[i + 1][0] if i + 1 < len(pamc_ptrs) else 0
        assert nxt == expected_nxt, f"PAMC[{i}] next_ptr={nxt:#x} != {expected_nxt:#x}"

    parsed = parse_nftr(data)
    cmap = get_cmap(parsed)
    for ch in expected_chars:
        cp = ord(ch)
        assert cp in cmap, f"Missing char {ch!r} (U+{cp:04X})"
        gid = cmap[cp]
        assert 0 <= gid < len(parsed.glyphs)
        assert 0 <= gid - parsed.hdwc_first < len(parsed.widths)


def render_preview(event_data: bytes, small_data: bytes, chars: str, out_png: str) -> None:
    from PIL import Image, ImageDraw

    f_ev = parse_nftr(event_data)
    f_sm = parse_nftr(small_data)
    c_ev = get_cmap(f_ev)
    c_sm = get_cmap(f_sm)

    scale = 6
    cols = 10
    rows_n = (len(chars) + cols - 1) // cols
    cell_w = 14 * scale
    cell_h = 24 * scale
    img = Image.new("RGB", (cols * cell_w + 20, rows_n * cell_h + 20), (28, 30, 36))
    draw = ImageDraw.Draw(img)

    for idx, ch in enumerate(chars):
        gx = 10 + (idx % cols) * cell_w
        gy = 10 + (idx // cols) * cell_h
        draw.rectangle([gx, gy, gx + cell_w - 4, gy + cell_h - 4], outline=(60, 65, 78))

        # Draw 9x9 glyph at top of cell
        ev_rows = decode_glyph_to_rows(f_ev.glyphs[c_ev[ord(ch)]], f_ev.plgc_hdr[0], f_ev.plgc_hdr[1])
        for r, line in enumerate(ev_rows):
            for c, px in enumerate(line):
                if px == "#":
                    x0 = gx + 6 + c * scale
                    y0 = gy + 6 + r * scale
                    draw.rectangle([x0, y0, x0 + scale - 2, y0 + scale - 2], fill=(240, 240, 220))

        # Draw 6x7 glyph below
        sm_rows = decode_glyph_to_rows(f_sm.glyphs[c_sm[ord(ch)]], f_sm.plgc_hdr[0], f_sm.plgc_hdr[1])
        for r, line in enumerate(sm_rows):
            for c, px in enumerate(line):
                if px == "#":
                    x0 = gx + 6 + c * scale
                    y0 = gy + 6 + 11 * scale + r * scale
                    draw.rectangle([x0, y0, x0 + scale - 2, y0 + scale - 2], fill=(140, 220, 255))

    os.makedirs(os.path.dirname(out_png), exist_ok=True)
    img.save(out_png)


def patch_font_bytes(orig_data: bytes, font_kind: str) -> bytes:
    parsed = parse_nftr(orig_data)
    glyph_defs = EVENT_GLYPHS if font_kind == "event" else SMALL_GLYPHS
    patched = add_glyphs_to_font(parsed, glyph_defs)
    out = build_nftr(patched, align4=True)
    verify_nftr_binary(out, "".join(glyph_defs.keys()))
    return out


def main() -> None:
    import ndspy.rom

    parser = argparse.ArgumentParser(description="Patch Avalon Code NFTR fonts with PT-BR glyphs")
    parser.add_argument("--rom", default="Avalon Code.nds")
    parser.add_argument("--out-dir", default="work")
    args = parser.parse_args()

    rom = ndspy.rom.NintendoDSRom.fromFile(args.rom)
    ev_orig = bytes(rom.getFileByName("MG04_event.NFTR"))
    sm_orig = bytes(rom.getFileByName("MG04_6x6.NFTR"))

    # 1. Verify exact no-op round-trip on both original NFTRs (all blocks are 4-byte aligned)
    assert build_nftr(parse_nftr(ev_orig), align4=True) == ev_orig, "No-op round-trip failed for MG04_event.NFTR"
    assert build_nftr(parse_nftr(sm_orig), align4=True) == sm_orig, "No-op round-trip failed for MG04_6x6.NFTR"
    print("No-op NFTR round-trip OK for both fonts!")

    # 2. Patch both fonts
    ev_pt = patch_font_bytes(ev_orig, "event")
    sm_pt = patch_font_bytes(sm_orig, "6x6")

    os.makedirs(args.out_dir, exist_ok=True)
    ev_path = os.path.join(args.out_dir, "MG04_event_ptbr.NFTR")
    sm_path = os.path.join(args.out_dir, "MG04_6x6_ptbr.NFTR")
    with open(ev_path, "wb") as f:
        f.write(ev_pt)
    with open(sm_path, "wb") as f:
        f.write(sm_pt)

    chars = "".join(EVENT_GLYPHS.keys())
    preview_path = os.path.join(args.out_dir, "font_preview.png")
    render_preview(ev_pt, sm_pt, chars, preview_path)

    ev_parsed = parse_nftr(ev_pt)
    sm_parsed = parse_nftr(sm_pt)
    print(f"Patched MG04_event_ptbr.NFTR: {len(ev_orig)} -> {len(ev_pt)} bytes, glyphs {len(ev_parsed.glyphs)}")
    print(f"Patched MG04_6x6_ptbr.NFTR:   {len(sm_orig)} -> {len(sm_pt)} bytes, glyphs {len(sm_parsed.glyphs)}")
    print(f"Saved preview image: {preview_path}")


if __name__ == "__main__":
    main()
