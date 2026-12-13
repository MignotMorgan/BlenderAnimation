"""Build a character: a MPFB body bound to the Quaternius skeleton, saved with its animations.

Usage:
    blender --background --python build_character.py -- \\
        --character homme --skeleton sources/quaternius/.../UAL1_Standard.glb --assets sources/makehuman

Requires the MPFB extension (https://extensions.blender.org/add-ons/mpfb/) and the
MakeHuman system assets pack, unzipped (https://static.makehumancommunity.org/assets/assetpacks.html).
"""

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

import bpy  # noqa: E402

from blender_animation import character, equipment  # noqa: E402


def parse_arguments():
    arguments = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description="Build a character bound to the Quaternius skeleton.")
    parser.add_argument("--character", required=True, help="name in config/characters.json, e.g. homme")
    parser.add_argument("--skeleton", required=True, help="Quaternius glTF/GLB file (skeleton and animations)")
    parser.add_argument("--assets", required=True, help="unzipped MakeHuman system assets pack (eyes, skins...)")
    parser.add_argument("--output", default=str(ROOT / "characters"), help="folder of the .blend files")
    parser.add_argument("--config", default=str(ROOT / "config" / "characters.json"))
    parser.add_argument("--equipment", default=str(ROOT / "config" / "equipment.json"),
                        help="equipment file: its pieces made of pack assets (hair, clothes) are fitted while the body is built")
    return parser.parse_args(arguments)


def main():
    arguments = parse_arguments()
    config = json.loads(Path(arguments.config).read_text(encoding="utf-8"))
    definition = config["characters"][arguments.character]

    # Scène vide, mais les extensions de l'utilisateur (MPFB) restent chargées
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    scene = bpy.context.scene
    scene.render.fps = 30

    # Les pièces tirées du pack (chevelures, vêtements) sont posées avec le visage
    equipment_config = json.loads(Path(arguments.equipment).read_text(encoding="utf-8"))
    definitions = equipment_config["pieces"]
    pieces = {}
    for name, piece in definitions.items():
        piece = equipment.for_character(piece, arguments.character)
        if piece and "assets" in piece:
            pieces[name] = piece

    body, rig, parts = character.create_body(definition, arguments.assets, pieces)
    skeleton = character.import_skeleton(arguments.skeleton)

    # Hauteur du bassin avant et après : c'est le rapport des longueurs de jambes
    pelvis = skeleton.data.bones["pelvis"]
    pelvis_before = (skeleton.matrix_world @ pelvis.head_local).z

    joints, corrections = character.match_rest_pose([body, *parts], rig, skeleton)
    character.fit_skeleton(skeleton, joints)
    character.bind(body, skeleton)
    for part in parts:
        character.bind(part, skeleton, smooth_folds=False)

    for part in parts:
        if equipment.is_equipment(part) and part[equipment.FAMILY] in ("garment", "overcoat", "headgear"):
            equipment.mark_covered(body, part)

    pelvis_after = (skeleton.matrix_world @ skeleton.data.bones["pelvis"].head_local).z
    character.adapt_actions(pelvis_after / pelvis_before, corrections)

    body.name = arguments.character
    # Les marges de l'enveloppe maximale voyagent avec le personnage : le rendu les contrôle
    body[equipment.ENVELOPE] = equipment_config["envelopes"]["maximumMeters"]
    body[equipment.ENVELOPE_ENDS] = equipment_config["envelopes"]["extremitiesMeters"]
    folder = Path(arguments.output)
    character.smooth_skin_texture(body, folder / "textures", eyes=parts[0],
                                    eyelid_lightening=definition.get("eyelidLightening", 0.0),
                                    tone=definition.get("skinTone"), evenness=definition.get("skinEvenness", 0.0))
    skeleton.name = f"{arguments.character}_skeleton"
    folder.mkdir(parents=True, exist_ok=True)
    # Les textures voyagent avec le fichier
    bpy.ops.file.pack_all()
    path = folder / f"{arguments.character}.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(path))
    print(f"\nDone: {path}")
    print(f"Height: {definition['heightMeters']} m, pelvis ratio: {pelvis_after / pelvis_before:.3f}, animations: {len(bpy.data.actions)}")


if __name__ == "__main__":
    main()
