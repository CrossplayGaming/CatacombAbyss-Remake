# The Catacomb Abyss → UZDoom (personal remake)

A standalone [UZDoom](https://github.com/nashmuhandes/UZDoom) IPK3 remake of
Softdisk's **The Catacomb Abyss** (1992), first of the Catacomb Adventure
Series. Sibling of the [Catacomb 3-D remake](https://github.com/CrossplayGaming/Catacomb3D-Remake).

**Status: playable, in testing.** All 13 monsters, items/keys/gems, Use-operated
gates with the original warp graph, destructable walls, the wizard's hand, the
live gem-powered radar, day→night + lightning over the Towne Cemetery, all 34
AdLib sounds, Novice/Warrior difficulty, scrolls with number-key re-reading,
menus, finale.

## Try it (testers)

1. Download **CatacombAbyss-Builder.zip** from
   [Releases](../../releases) and extract it anywhere.
2. Copy your own Catacomb Abyss game files into its `gamedata/` folder
   (at minimum `EGAGRAPH.ABS`, `AUDIO.ABS`, `GAMEMAPS.ABS` — any layout works).
   The game is sold in the [Catacombs Pack on GOG](https://www.gog.com/game/catacombs_pack).
3. Run `BUILD CATACOMB ABYSS.bat`. It produces:
   - a **portable folder** (`Catacomb Abyss/` — run the exe or Play bat inside), and
   - a **single self-contained exe** (note: Windows Smart App Control may block
     unsigned self-extractors; the folder always works).

No original game data is included in this repository or the builder kit, and
none is ever redistributed — everything is rebuilt from *your* copy.

## Controls

Arrows or WASD move (Alt strafes, Shift = fast turn) · mouse turns ·
**Ctrl** fire · **Space** use/open gates · **Z** bolt · **X** nuke ·
**C** potion · **1-8** re-read scrolls · +/- HUD size

## Build from source

Requires Python 3 with Pillow and pyopl, your game files in `gamedata/`, and a
UZDoom build in `engine/uzdoom/`:

```
python tools/import_abyss_walls.py && python tools/import_abyss_hud.py
python tools/import_abyss_items.py && python tools/import_abyss_monsters.py
python tools/import_abyss_hand.py && python tools/import_abyss_shp.py
python tools/extract_font.py && python tools/extract_levels.py
python tools/convert_udmf.py && python tools/render_sfx.py
python build.py --check          # assemble dist/catacomb.ipk3 + verify
python build.py --play
```

## Credits & legal

- Original game © 1992 Softdisk Publishing; engine source released under GPLv2
  by Flat Rock Software ([CatacombAbyss](https://github.com/FlatRockSoft/CatacombAbyss)).
- [UZDoom](https://github.com/nashmuhandes/UZDoom) engine (GPLv3).
- This project ships no copyrighted game data; buy the originals.
