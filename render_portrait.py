"""Render close-up views of a character: face, then whole body from the front and from the back.

Usage:
    blender --background --python render_portrait.py -- --source characters/homme.blend --character homme
"""

import argparse
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402

from blender_animation import scene as scene_setup  # noqa: E402
from blender_animation.sprite_format import SpriteFormat  # noqa: E402


def parse_arguments():
    arguments = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description="Render close-up views of a character.")
    parser.add_argument("--source", required=True, help="character .blend built by build_character.py")
    parser.add_argument("--character", required=True)
    parser.add_argument("--animation", default="Idle_Loop", help="pose taken from the first image of this animation")
    parser.add_argument("--output", default=str(ROOT / "output"))
    parser.add_argument("--samples", type=int, default=64)
    return parser.parse_args(arguments)


def main():
    arguments = parse_arguments()
    scene = scene_setup.reset_scene()
    armature, meshes = scene_setup.import_character(arguments.source)
    scene_setup.assign_action(armature, scene_setup.find_action(arguments.animation))
    scene_setup.setup_render(scene, SpriteFormat.load(), arguments.samples, "CPU")
    scene_setup.setup_world(scene)
    scene.render.resolution_x = scene.render.resolution_y = 768
    scene.frame_set(int(scene_setup.find_action(arguments.animation).frame_range[0]))

    head = armature.matrix_world @ armature.pose.bones["Head"].head
    top = max((mesh.matrix_world @ Vector(corner)).z for mesh in meshes for corner in mesh.bound_box)

    camera_data = bpy.data.cameras.new("Camera")
    camera_data.type = "ORTHO"
    camera = bpy.data.objects.new("Camera", camera_data)
    scene.collection.objects.link(camera)
    scene.camera = camera
    sun_data = bpy.data.lights.new("Sun", "SUN")
    sun_data.energy = scene_setup.SUN_ENERGY
    sun = bpy.data.objects.new("Sun", sun_data)
    scene.collection.objects.link(sun)

    folder = Path(arguments.output) / arguments.character
    # (nom, hauteur visée, largeur visible en mètres, angle autour du personnage)
    views = [
        ("visage", head.z + 0.02, 0.5, 0.0),
        ("visage_profil", head.z + 0.02, 0.5, 60.0),
        ("corps_face", top / 2, top * 1.08, 0.0),
        ("corps_dos", top / 2, top * 1.08, 180.0),
    ]
    for name, height, width, angle in views:
        direction = Vector((math.sin(math.radians(angle)), -math.cos(math.radians(angle)), 0.0))
        camera_data.ortho_scale = width
        camera.location = Vector((0.0, 0.0, height)) + direction * 10.0
        camera.rotation_euler = (math.pi / 2, 0.0, math.radians(angle))
        # Lumière presque de face, à peine au-dessus et de côté : elle ne creuse pas les orbites
        light = (-direction + Vector((0.0, 0.0, -0.3)) + direction.cross(Vector((0, 0, 1))) * 0.35).normalized()
        sun.rotation_euler = light.to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = str(folder / f"{arguments.character}_{name}.png")
        bpy.ops.render.render(write_still=True)
        print(f"Wrote {scene.render.filepath}")


if __name__ == "__main__":
    main()
