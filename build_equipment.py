"""Add equipment pieces to a character built by build_character.py.

Usage:
    blender --background --python build_equipment.py -- --character homme

The pieces are described in config/equipment.json. They are saved in the
character's own .blend file; render_sprites.py renders each of them as a layer.
"""

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

import bpy  # noqa: E402

from blender_animation import equipment  # noqa: E402


def parse_arguments():
    arguments = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description="Add equipment pieces to a character.")
    parser.add_argument("--character", required=True, help="name of the character, e.g. homme")
    parser.add_argument("--folder", default=str(ROOT / "characters"), help="folder of the .blend files")
    parser.add_argument("--config", default=str(ROOT / "config" / "equipment.json"))
    parser.add_argument("--sources", default=str(ROOT / "sources"),
                        help="folder of the downloaded packs (models of the held objects)")
    parser.add_argument("--pieces", default=None, help="comma-separated piece names (default: all)")
    return parser.parse_args(arguments)


def main():
    arguments = parse_arguments()
    pieces = json.loads(Path(arguments.config).read_text(encoding="utf-8"))["pieces"]
    names = arguments.pieces.split(",") if arguments.pieces else list(pieces)
    path = Path(arguments.folder) / f"{arguments.character}.blend"
    bpy.ops.wm.open_mainfile(filepath=str(path))

    body = bpy.data.objects[arguments.character]
    for name in names:
        definition = equipment.for_character(pieces[name], arguments.character)
        if definition is None:
            continue
        if "assets" in definition:
            # MPFB pose les pièces du pack sur le maillage complet, pendant la construction du corps
            print(f"Skipped {name}: pack assets are fitted by build_character.py")
            continue
        # Une pièce déjà présente est refaite
        for obj in [o for o in bpy.data.objects if equipment.is_equipment(o) and o[equipment.PIECE] == name]:
            bpy.data.objects.remove(obj, do_unlink=True)
        for piece in equipment.create_piece(body, name, definition, arguments.sources):
            print(f"Added {piece.name}: {len(piece.data.polygons)} faces, family {piece[equipment.FAMILY]}")

    # Les textures des nouveaux modèles voyagent avec le fichier
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_mainfile()
    print(f"\nDone: {path}")


if __name__ == "__main__":
    main()
