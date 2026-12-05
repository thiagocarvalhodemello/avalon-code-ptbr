#!/usr/bin/env python3
"""
Translation validator and auto-normalizer for Avalon Code (PT-BR).
Checks JSON structure, key parity, control tokens, NFTR character coverage,
4-char code icon limits, pixel width / line-count bounds, and untranslated text.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from typing import Dict, List, Optional, Tuple

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from nftr_patcher import get_cmap, parse_nftr


PUNCT_REPLACEMENTS = {
    "\u201c": '"',
    "\u201d": '"',
    "\u2018": "'",
    "\u2019": "'",
    "\u2026": "...",
    "\u00a0": " ",
    "\u2022": "・",
    "\u2212": "-",
}

MANDATORY_TOKENS = ["%SCC0%", "%SCC1%", "%SCC2%", "%SCC3%", "●Hero●", "●●"]

EN_STOPWORD_RE = re.compile(r"\b(the|you|your|and|with|from|that|this|have|will|what|when|where|there|would|could|should)\b", re.IGNORECASE)


def load_event_font_metrics(nftr_path: str = "work/MG04_event_ptbr.NFTR") -> Tuple[set[int], Dict[int, int]]:
    data = open(nftr_path, "rb").read()
    font = parse_nftr(data)
    cmap = get_cmap(font)
    widths: Dict[int, int] = {}
    for cp, gid in cmap.items():
        widths[cp] = font.widths[gid - font.hdwc_first][2]
    return set(cmap.keys()), widths


def normalize_text(s: str) -> str:
    for k, v in PUNCT_REPLACEMENTS.items():
        s = s.replace(k, v)
    return s


def line_pixel_width(line: str, widths: Dict[int, int]) -> int:
    return sum(widths.get(ord(c), 5) for c in line)


def wrap_line_to_px(line: str, max_px: int, widths: Dict[int, int]) -> List[str]:
    if line_pixel_width(line, widths) <= max_px:
        return [line]
    # Preserve leading full-width space or ASCII spaces
    m = re.match(r"^([\u3000 ]+)", line)
    prefix = m.group(1) if m else ""
    rest = line[len(prefix) :]
    words = rest.split(" ")
    if len(words) <= 1:
        return [line]
    out: List[str] = []
    cur = prefix + words[0]
    for w in words[1:]:
        cand = cur + " " + w
        if line_pixel_width(cand, widths) <= max_px:
            cur = cand
        else:
            out.append(cur)
            cur = (prefix if "\u3000" not in prefix else "") + w
    out.append(cur)
    return out


def validate_batch(
    en_path: str,
    pt_path: str,
    supported_cps: set[int],
    widths: Dict[int, int],
    auto_fix: bool = True,
) -> Tuple[List[str], List[str]]:
    """Return (errors, warnings). If auto_fix=True, normalizes punctuation & wraps long lines in-place."""
    errors: List[str] = []
    warnings: List[str] = []

    if not os.path.exists(pt_path):
        return [f"Missing translation file: {pt_path}"], []

    try:
        en_items = json.load(open(en_path, "r", encoding="utf-8"))
        pt_raw = json.load(open(pt_path, "r", encoding="utf-8"))
    except Exception as exc:
        return [f"JSON parse error in {pt_path}: {exc}"], []

    if not isinstance(pt_raw, dict):
        return [f"{pt_path} must be a JSON object {{id: translated_text}}"], []

    en_map = {it["id"]: it for it in en_items}
    missing = [sid for sid in en_map if sid not in pt_raw]
    extra = [sid for sid in pt_raw if sid not in en_map]
    if missing:
        errors.append(f"Missing {len(missing)} keys (e.g. {missing[:5]})")
    if extra:
        errors.append(f"Extra {len(extra)} unknown keys (e.g. {extra[:5]})")
    if errors:
        return errors, warnings

    modified = False
    fixed_dict: Dict[str, str] = {}

    for sid, it in en_map.items():
        src = it["source"]
        dst = pt_raw[sid]
        if not isinstance(dst, str):
            errors.append(f"{sid}: value is not a string")
            continue

        if auto_fix:
            norm = normalize_text(dst)
            if norm != dst:
                dst = norm
                modified = True

        if src.strip() and not dst.strip():
            errors.append(f"{sid}: empty translation for non-empty source {src!r}")
            continue

        # Token preservation
        for tok in MANDATORY_TOKENS:
            if src.count(tok) != dst.count(tok):
                # Allow ●主人公● -> ●Hero●
                if tok == "●Hero●" and "●主人公●" in src and dst.count("●Hero●") == src.count("●主人公●"):
                    continue
                errors.append(f"{sid}: token {tok!r} count mismatch (src={src.count(tok)}, dst={dst.count(tok)})")

        if "●主人公●" in src and "●Hero●" not in dst and "●主人公●" not in dst:
            errors.append(f"{sid}: missing ●Hero● placeholder for JP ●主人公●")

        # Brackets check (ignore known [Blob】 typo)
        if "[Blob】" not in src:
            if src.count("【") != dst.count("【") or src.count("】") != dst.count("】"):
                errors.append(f"{sid}: bracket 【】 mismatch (src={src!r}, dst={dst!r})")

        # Font coverage check
        bad_chars = sorted({c for c in dst if c not in ("\n", "\r") and ord(c) not in supported_cps})
        if bad_chars:
            errors.append(f"{sid}: unsupported font chars {bad_chars} in {dst!r}")

        # Code icon short label check
        cat = it["category"]
        if cat == "common_codes" and len(dst) > 4:
            errors.append(f"{sid}: common_codes label {dst!r} exceeds 4 chars ({len(dst)})")

        # Line width check & optional wrap
        src_lines = src.split("\n")
        src_max_px = max(line_pixel_width(l, widths) for l in src_lines)
        max_px = max(it["max_px"], src_max_px)
        max_lines = max(it["max_lines"], len(src_lines))
        lines = dst.split("\n")
        if any(line_pixel_width(l, widths) > max_px for l in lines):
            if auto_fix and cat in ("scenario", "book", "book_history", "book_narrow", "spirit", "new_world", "minigame", "shop", "level_up", "backup"):
                wrapped: List[str] = []
                for l in lines:
                    wrapped.extend(wrap_line_to_px(l, max_px, widths))
                new_dst = "\n".join(wrapped)
                if len(wrapped) <= max_lines and all(line_pixel_width(l, widths) <= max_px for l in wrapped):
                    dst = new_dst
                    lines = wrapped
                    modified = True
                else:
                    errors.append(
                        f"{sid} ({cat}, {it['files'][0]}): line exceeds {max_px}px or {max_lines} lines "
                        f"(lines={len(wrapped)}, max_w={max(line_pixel_width(l, widths) for l in wrapped)}px): {dst!r}"
                    )
            else:
                over = [(l, line_pixel_width(l, widths)) for l in lines if line_pixel_width(l, widths) > max_px]
                errors.append(f"{sid} ({cat}): line exceeds {max_px}px: {over[0]}")

        if len(lines) > max_lines:
            errors.append(f"{sid} ({cat}): {len(lines)} lines > max {max_lines} ({dst!r})")

        # Untranslated English heuristic
        if len(src) >= 20 and dst == src and EN_STOPWORD_RE.search(src):
            errors.append(f"{sid}: appears untranslated (identical to English): {src!r}")
        elif any((0x3041 <= ord(c) <= 0x30FA) or (0x4E00 <= ord(c) <= 0x9FFF) for c in dst):
            errors.append(f"{sid}: still contains Japanese characters: {dst!r}")

        fixed_dict[sid] = dst

    if auto_fix and modified and not errors:
        with open(pt_path, "w", encoding="utf-8") as f:
            json.dump(fixed_dict, f, ensure_ascii=False, indent=2)

    return errors, warnings


def main() -> None:
    parser = argparse.ArgumentParser(description="Validate translated PT-BR batches")
    parser.add_argument("--batch", help="Single batch name e.g. batch_001.json")
    parser.add_argument("--all", action="store_true", help="Validate all batches")
    parser.add_argument("--no-fix", action="store_true", help="Do not auto-normalize/wrap")
    args = parser.parse_args()

    supported_cps, widths = load_event_font_metrics()
    en_dir = "work/batches_en"
    pt_dir = "work/batches_pt"

    if args.batch:
        batches = [args.batch]
    elif args.all:
        batches = sorted(f for f in os.listdir(en_dir) if f.startswith("batch_") and f.endswith(".json"))
    else:
        parser.error("Specify --batch <name> or --all")

    total_errors = 0
    done_count = 0
    for b in batches:
        errs, warns = validate_batch(
            os.path.join(en_dir, b),
            os.path.join(pt_dir, b),
            supported_cps,
            widths,
            auto_fix=not args.no_fix,
        )
        if errs:
            total_errors += len(errs)
            print(f"[FAIL] {b}: {len(errs)} error(s)")
            for e in errs[:8]:
                print(f"  - {e}")
        else:
            done_count += 1

    print(f"\nValidated {len(batches)} batch(es): {done_count} OK, {len(batches) - done_count} failed ({total_errors} total errors).")
    if total_errors:
        sys.exit(1)


if __name__ == "__main__":
    main()
