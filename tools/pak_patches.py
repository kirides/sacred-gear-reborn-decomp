#!/usr/bin/env python3
"""The item PAKs of ReBorn as delta patches against the game's own files (mods/reborn/patches/pak/*.lua, rules appended to overlay.txt).

  python tools/pak_patches.py --reborn "<ReBorn folder>" --gog "<English GOG folder>" --out mods/reborn

`PAK/SRwpon.pak` (the game's `pak/weapon.pak`) holds the item records: stats, bonuses, the 123 combat art runes' socket bonuses,
potions, the blacksmith's smith actions. `PAK/SRitm.pak` (`pak/items.pak`) is the item graphics list. All files have the size of the
game's own, so the patch is the list of changed byte runs (the format `tools/make_patches.py` writes for the other files, applied by
Gear's file overlay); each patch is applied again in memory and must give ReBorn's file. `PAK/SRcreate.pak` (`pak/creature.pak`) holds the creature records. `PAK/SRmdls.pak` (`pak/models.pak`, 8.5 MB changed, joined to 5000 runs) is a patch too.
The HD UI textures (`SUI_UW_OPTION*.tga`) are not served: only ReBorn's exe opens them, the HD UI is SacredBild's.
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_patches as mp

BS = chr(92)
# game path (as the overlay writes it), ReBorn's name, patch file
PAKS = [
    ('pak' + BS + 'weapon.pak', 'SRwpon.pak', 'patches/pak/weapon.lua', 'Item records (weapon.pak): stats, bonuses, runes, potions, smith actions.', 0),
    ('pak' + BS + 'creature.pak', 'SRcreate.pak', 'patches/pak/creature.lua', 'Creature records (creature.pak).', 0),
    ('pak' + BS + 'items.pak', 'SRitm.pak', 'patches/pak/items.lua', 'Item graphics list (items.pak).', 0),
    ('pak' + BS + 'models.pak', 'SRmdls.pak', 'patches/pak/models.lua', 'Models (models.pak).', 8),
]


def joined_runs(mine, orig, gap):
    """[(offset, new bytes)] where `mine` differs from `orig` (equal sizes); runs closer than `gap` equal bytes are one run (fewer, longer ops).
    The big model PAK: 665000 single runs become 5000."""
    if gap == 0:
        return mp.diff_runs(mine, orig)
    import numpy as np
    a, b = np.frombuffer(mine, dtype=np.uint8), np.frombuffer(orig, dtype=np.uint8)
    idx = np.nonzero(a != b)[0]
    if not len(idx):
        return []
    cuts = np.nonzero(np.diff(idx) > gap)[0]
    starts = np.concatenate(([idx[0]], idx[cuts + 1]))
    ends = np.concatenate((idx[cuts], [idx[-1]])) + 1
    return [(int(x), mine[int(x):int(y)]) for x, y in zip(starts, ends)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--reborn', required=True)
    ap.add_argument('--gog', required=True)
    ap.add_argument('--out', required=True, help='mods/reborn')
    a = ap.parse_args()
    rules = []
    for game, name, rel, note, gap in PAKS:
        mine = open(os.path.join(a.reborn, 'PAK', name), 'rb').read()
        orig = open(os.path.join(a.gog, *game.split(BS)), 'rb').read()
        if len(mine) != len(orig):
            raise SystemExit('%s: ReBorn changes the size of %s' % (name, game))
        if mine == orig:
            continue
        ops = joined_runs(mine, orig, gap)
        assert mp.apply_ops(orig, ops) == mine, 'the patch for %s does not rebuild the file' % game
        dest = os.path.join(a.out, *rel.split('/'))
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        with open(dest, 'w', encoding='utf8', newline='\n') as f:
            f.write(mp.lua_patch(game, orig, ops, note))
        rules.append((game, 'patch:' + rel.replace('/', BS)))
        print('%s: %d runs, %d bytes' % (game, len(ops), sum(len(d) for _, d in ops)))
    path = os.path.join(a.out, 'overlay.txt')
    lines = [l for l in open(path, encoding='utf8').read().splitlines() if not l.lower().startswith('pak' + BS)]
    lines += ['%s = %s' % r for r in rules]
    head = [l for l in lines if l.startswith('#') or l.lower().startswith('saves')]
    body = sorted(l for l in lines if l not in head)
    with open(path, 'w', encoding='utf8', newline='\n') as f:
        f.write('\n'.join(head + body) + '\n')


if __name__ == '__main__':
    sys.exit(main())
