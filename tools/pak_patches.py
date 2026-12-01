#!/usr/bin/env python3
"""The item PAKs of ReBorn as delta patches against the game's own files (mods/reborn/patches/pak/*.lua, rules appended to overlay.txt).

  python tools/pak_patches.py --reborn "<ReBorn folder>" --gog "<English GOG folder>" --out mods/reborn

`PAK/SRwpon.pak` (the game's `pak/weapon.pak`) holds the item records: stats, bonuses, the 123 combat art runes' socket bonuses,
potions, the blacksmith's smith actions. `PAK/SRitm.pak` (`pak/items.pak`) is the item graphics list. All files have the size of the
game's own, so the patch is the list of changed byte runs (the format `tools/make_patches.py` writes for the other files, applied by
Gear's file overlay); each patch is applied again in memory and must give ReBorn's file. `PAK/SRcreate.pak` (`pak/creature.pak`) holds the creature records. The model PAK (8.5 MB of changes in 665000 runs) and the
HD UI textures are served as whole files in mods/reborn/data (not in git).
"""
import argparse
import os
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_patches as mp

BS = chr(92)
# game path (as the overlay writes it), ReBorn's name, patch file
PAKS = [
    ('pak' + BS + 'weapon.pak', 'SRwpon.pak', 'patches/pak/weapon.lua', 'Item records (weapon.pak): stats, bonuses, runes, potions, smith actions.'),
    ('pak' + BS + 'creature.pak', 'SRcreate.pak', 'patches/pak/creature.lua', 'Creature records (creature.pak).'),
    ('pak' + BS + 'items.pak', 'SRitm.pak', 'patches/pak/items.lua', 'Item graphics list (items.pak).'),
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--reborn', required=True)
    ap.add_argument('--gog', required=True)
    ap.add_argument('--out', required=True, help='mods/reborn')
    a = ap.parse_args()
    rules = []
    for game, name, rel, note in PAKS:
        mine = open(os.path.join(a.reborn, 'PAK', name), 'rb').read()
        orig = open(os.path.join(a.gog, *game.split(BS)), 'rb').read()
        if len(mine) != len(orig):
            raise SystemExit('%s: ReBorn changes the size of %s' % (name, game))
        if mine == orig:
            continue
        ops = mp.diff_runs(mine, orig)
        assert mp.apply_ops(orig, ops) == mine, 'the patch for %s does not rebuild the file' % game
        dest = os.path.join(a.out, *rel.split('/'))
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        with open(dest, 'w', encoding='utf8', newline='\n') as f:
            f.write(mp.lua_patch(game, orig, ops, note))
        rules.append((game, 'patch:' + rel.replace('/', BS)))
        print('%s: %d runs, %d bytes' % (game, len(ops), sum(len(d) for _, d in ops)))
    # whole files, hard-linked (else copied) into mods/reborn/data and not kept in git: the models (8.5 MB changed in 665000 runs: no readable patch)
    # and the HD UI textures (new files). The overlay serves them where the game opens the original path (a missing data file: the game's own).
    datadir = os.path.join(a.out, 'data', 'PAK')
    os.makedirs(datadir, exist_ok=True)
    whole = [('pak' + BS + 'models.pak', 'SRmdls.pak')]
    for n in sorted(os.listdir(os.path.join(a.reborn, 'PAK'))):
        if n.lower().startswith('sui_uw_option') and n.lower().endswith('.tga'):
            whole.append(('pak' + BS + n.lower(), n))
    for game, name in whole:
        src, dst = os.path.join(a.reborn, 'PAK', name), os.path.join(datadir, name)
        if os.path.exists(dst):
            os.remove(dst)
        try:
            os.link(src, dst)
        except OSError:
            shutil.copy2(src, dst)
        rules.append((game, 'data' + BS + 'PAK' + BS + name))
        print('%s: whole file %s (%d bytes)' % (game, name, os.path.getsize(src)))
    path = os.path.join(a.out, 'overlay.txt')
    lines = [l for l in open(path, encoding='utf8').read().splitlines() if not l.lower().startswith('pak' + BS)]
    lines += ['%s = %s' % r for r in rules]
    head = [l for l in lines if l.startswith('#') or l.lower().startswith('saves')]
    body = sorted(l for l in lines if l not in head)
    with open(path, 'w', encoding='utf8', newline='\n') as f:
        f.write('\n'.join(head + body) + '\n')


if __name__ == '__main__':
    sys.exit(main())
