#!/usr/bin/env python3
"""Safe global style & readability polish respecting exact ROM max_bytes limits."""
import json
import re
from pathlib import Path

from build_patch import encode_text, load_encode_table

ROOT = Path(r"C:\Users\linh0\.gemini\antigravity\scratch\smt-card-summoner-en")
TR_DIR = ROOT / "translation"
ENC = load_encode_table(ROOT / "tables" / "en_patch.tbl")

RULES: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"(?<![A-Za-z0-9'])u(?![A-Za-z0-9'])"), "you"),
    (re.compile(r"(?<![A-Za-z0-9'])U(?![A-Za-z0-9'])"), "You"),
    (re.compile(r"\bur\b"), "your"),
    (re.compile(r"\bUr\b"), "Your"),
    (re.compile(r"(?<![A-Za-z0-9'])r(?![A-Za-z0-9'])"), "are"),
    (re.compile(r"\bthx\b"), "thanks"),
    (re.compile(r"\bcuz\b"), "cause"),
    (re.compile(r",([A-Za-z])"), r", \1"),
    (re.compile(r"!([A-Za-z])"), r"! \1"),
    (re.compile(r"\?([A-Za-z])"), r"? \1"),
]


def safe_len(s: str) -> int:
    try:
        return len(encode_text(s, ENC))
    except ValueError:
        return 10**9


def main() -> int:
    total_files = 0
    total_lines = 0
    for fp in sorted(TR_DIR.glob("*.json")):
        if fp.name in ("cards_en.json", "sp_skills_en.json") or fp.name.startswith("card_lore"):
            continue
        data = json.loads(fp.read_text(encoding="utf-8"))
        changed = False
        for it in data:
            en = it.get("en", "")
            if not en or "max_bytes" not in it:
                continue
            mb = int(it["max_bytes"])
            cur = en
            for pat, repl in RULES:
                if pat.search(cur):
                    cand = pat.sub(repl, cur)
                    if cand != cur and safe_len(cand) <= mb:
                        cur = cand
            if cur != en:
                it["en"] = cur
                changed = True
                total_lines += 1
        if changed:
            fp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
            total_files += 1
    print(f"Polished {total_lines} line(s) across {total_files} file(s).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
