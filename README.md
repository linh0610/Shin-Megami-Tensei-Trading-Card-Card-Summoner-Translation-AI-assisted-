# SMT Trading Card: Card Summoner — English Translation Project

> **Disclaimer**: This is an **unofficial, AI-assisted fan translation** of *Shin Megami Tensei Trading Card: Card Summoner* (Game Boy Color). **No original `.gbc` ROM is included in this repository.** You must provide your own legally obtained Japanese ROM (`CRC32: 85264877`).

## Credits
- **Original Game**: *Shin Megami Tensei Trading Card: Card Summoner* © 2001 Atlus / Enterbrain, Inc.
- **Community Research**: Built upon technical groundwork by **[GreyCart/cardsummoner](https://github.com/GreyCart/cardsummoner)** (Moody, Brent, and contributors).
- **AI-Assisted Tooling & Translation**: Extraction tools, 2BPP/1BPP font injectors, LZSS `.scr` packer, and English script drafts were developed with AI assistance.

See [CREDITS_AND_DISCLAIMER.md](CREDITS_AND_DISCLAIMER.md) for full details.

## Requirements
- Python 3.10+ (standard library only — no third-party pip packages required)
- Your own legally dumped Japanese ROM of *Shin Megami Tensei Trading Card: Card Summoner*

## Applying the Patch / Building the ROM
```powershell
python scripts/build_patch.py path/to/card_summoner_jp.gbc
```
This outputs:
- `build/card_summoner_en_proto.gbc` (playable patched ROM with verified header/global checksums)
- `build/card_summoner_en_proto.ips` (distributable IPS patch)

## Inserting Your Own Translation
You can easily customize or contribute translations using `scripts/insert_translation.py`:

1. **From a custom JSON file** (`[{"offset": "0x0B40F2", "max_bytes": 9, "en": "So late!"}]`):
   ```powershell
   python scripts/insert_translation.py path/to/card_summoner_jp.gbc --json my_lines.json
   ```
2. **Directly from a dumped `.txt` file** (copy lines from `dumps/script_sections.txt`, edit the text after `] `, and insert):
   ```powershell
   python scripts/insert_translation.py path/to/card_summoner_jp.gbc --txt my_script.txt
   ```
3. **Validating without building** (check character encoding and byte-length limits):
   ```powershell
   python scripts/insert_translation.py path/to/card_summoner_jp.gbc --txt my_script.txt --dry-run
   ```

## Repository Structure
- `tables/` — Clean Japanese (`jp_clean.tbl`) and English (`en_patch.tbl`) character tables
- `translation/` — Translated JSON files (`prologue_en.json`, `cards_en.json`, `sp_skills_en.json`, `section*_en.json`, `tutorial*_en.json`, `menus_en.json`)
- `scripts/` — ROM inspector, script/card/SP extractors, 2BPP/1BPP font builders, LZSS `.scr` packer, custom translation inserter, and ROM/IPS builder
- `build/` — Distributable `.ips` patch (no `.gbc` ROMs committed)

## Versioned builds

See the [changelog and screenshots](CHANGELOG.md). For each release, commit the rebuilt IPS, a matching `## vX.Y.Z` changelog section and Gambatte captures under `screenshots/vX.Y.Z/`. Push the corresponding version tag to publish the GitHub release. Keep ROMs and saves local.
