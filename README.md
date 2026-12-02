# sacred-gear-reborn-decomp

<a href="https://kirides.github.io/sacred-bild/add-to-mod-manager.html?index=https%3A%2F%2Fraw.githubusercontent.com%2Fkirides%2Fsacred-gear-reborn-decomp%2Fmain%2Fmod-index.json"><img src="https://img.shields.io/badge/Gear_Mod_Manager-Add_this_source-2e7d32?style=for-the-badge" alt="Add to Gear Mod Manager" align="middle"></a>
Have the [Gear Mod Manager](https://github.com/kirides/sacred-mod-manager)? Press the button to add this repository's index as a source (it asks first), then install **Sacred ReBorn HD**.

Sacred ReBorn as a Sacred Gear mod, generated mechanically from the user's own ReBorn install.

**Credit:** Sacred ReBorn is made by the Sacred ReBorn Overlookers group, a non-commercial mod group. It is their
work; this repository only contains the tooling that turns the difference between ReBorn and the original game into
a mod for Sacred Gear / SacredBild, with attribution to them.

## How it works

`tools/reborn_port.py` compares ReBorn's `SacredReborn.exe` with the German `sacred.exe` it was patched from, cuts the
difference into patches at instruction boundaries, classifies them (screen size/UI layout `hd`, `gameplay`, `table`
edits in the exe's data tables, `string`, `cave-hook` jumps into code ReBorn appended, `new-data`), finds each site in
the English `Sacred.exe` through the German -> English address map of
[sacred-bild](https://github.com/kirides/sacred-bild) (`tools/map_de_eng.py`), and lists the data files ReBorn adds or
changes. Run again for a new ReBorn release.

```
python tools/reborn_port.py --reborn "<ReBorn folder>" --base "<German sacred.exe>" --target "<English Sacred.exe>" \
    --map <sacred-bild>/tools/data/map_de_eng.json --out mods/reborn
```

Output: `hunks.json` (every hunk with its German and English address, class and bytes), `analysis.md` (per English
function and data table: vanilla and ReBorn disassembly side by side, decompile location), `manifest.json` (data files
with SHA-256). The hunks are **not applied** to a game: ReBorn is re-created as Lua on Sacred Gear's APIs, and
`behaviours.md` lists the behaviours that Lua has to reproduce. After a new ReBorn release the tool is run again and the
hunks are diffed against the previous set to see which behaviours changed.

Requires Python 3 with `capstone` and `pefile`.

## The mod

`mods/reborn` is the generated Sacred Gear mod (see its README): `overlay.txt` (ReBorn's data files where the game opens the
original ones; the PAKs and all data files are patches of the player's own files),
`abilities_edits.json` (ReBorn's values of the exe's ability tables, `tools/abilities.py`) and `main.lua`. Self test on the English GOG exe:
`Sacred.exe -gear-auto -gear-load=1 -gear-mods=reborn`.

The mod's data is all readable Lua: word tables, text tables, and edits of the compiled scripts by function and instruction (the sector spawn tables);
`DefPos.bin` needs no patch at all. The mod needs a Sacred Gear with `patch:` rules and `kind = 'script'` (branch `reborn-mod` of sacred-bild for now).
File formats, what came from where and the checks: [docs/file-formats.md](docs/file-formats.md).

## Mod index, versions and releases

The repository is a Gear Mod Manager source: `mod-index.json` (schema 1) lists the mod `reborn`. The release workflow writes it after publishing a release: the download is
that tag's `mods.zip` with its sha256, and earlier versions stay listed under `versions`. The tools are the ones of
[sacred-gear-mods](https://github.com/kirides/sacred-gear-mods), set to the `mods/` folder:

- `tools/make_mod_index.py --out draft.json` shows what the next release would list; do not edit versions or addresses in `mod-index.json` by hand.
- Release notes: one file per version, `mods/reborn/changelog/vX.Y.Z.md` (starts with `## vX.Y.Z (date)`, short player-facing bullets);
  `tools/make_changelog.py` writes `changelog/history.md` from them (`--check` in CI), the manager shows what is new from it.
- `tools/bump_versions.py` raises `version` in `mod.lua` from the git history (any change of the mod: patch, a `feat(reborn)` commit: minor, `break(reborn)`: major;
  `--write` edits, `--commit` commits). Run it by hand on main; nothing bumps on its own. After a bump add the
  `changelog/v<new>.md` file and run `tools/make_changelog.py`.
- `.github/workflows/release.yml`: a push to main that changes `mods/` builds `mods.zip` (without `data/`, `cache/`, `save/` and the changelist documents) and
  publishes the release `YYYY-MM-DD HHmm sha7`, its body made by `tools/release_notes.py` from the changelog files added since the previous release.
- Everything ships in the zip, nothing is set up by the player: ReBorn's item, creature and model PAKs are byte-run patches (`patches/pak/*.lua`, made by `tools/pak_patches.py`;
  the model patch is 13 MB because ReBorn changes 8.5 MB of `models.pak`) that Gear applies to the player's own files the first time the game starts.
