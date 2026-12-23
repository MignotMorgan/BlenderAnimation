"""Render one animation of one character to isometric sprite sheets.

Usage:
    blender --background --python render_sprites.py -- \\
        --source sources/quaternius/UAL1_Standard.glb --animation Walk_Loop --character mannequin
"""

import argparse
import dataclasses
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
# Le dossier src n'est pas connu du Python de Blender : on l'ajoute
sys.path.insert(0, str(ROOT / "src"))

import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402

from blender_animation import equipment, manifest, preview, scene as scene_setup, sheets  # noqa: E402
from blender_animation.sprite_format import SpriteFormat  # noqa: E402


def parse_arguments():
    # Blender garde pour lui les arguments placés avant « -- »
    arguments = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description="Render an animation to isometric sprite sheets.")
    parser.add_argument("--source", required=True, help="glTF/GLB file with the character and its animations")
    parser.add_argument("--animation", required=True, help="name of the animation, e.g. Walk_Loop")
    parser.add_argument("--character", required=True, help="name used in the output files, e.g. mannequin")
    parser.add_argument("--output", default=str(ROOT / "output"), help="output folder")
    parser.add_argument("--config", default=None, help="sprite format file (default: config/sprite_format.json)")
    parser.add_argument("--samples", type=int, default=64, help="Cycles samples per pixel")
    parser.add_argument("--device", choices=["CPU", "GPU"], default="CPU")
    parser.add_argument("--only-direction", default=None, help="render a single direction, for a quick test (written in its own folder)")
    parser.add_argument("--no-loop", action="store_true", help="the animation does not loop (default: config/animations.json, then the _Loop suffix)")
    parser.add_argument("--layers", default=None,
                        help="comma-separated layers to render, added to the sheets already rendered "
                             "(default: shadow, body and every equipment piece)")
    parser.add_argument("--animations", default=str(ROOT / "config" / "animations.json"),
                        help="file giving, for each animation, the grips it accepts (held objects), its frame scale, "
                             "its loop and its frames per second")
    parser.add_argument("--license", default="", help="license of the source, written in the JSON")
    return parser.parse_args(arguments)


def sample_times(action, fps, frames_per_second, loop):
    """Renvoie les instants à rendre, en images de la scène (avec décimales)."""
    start, end = action.frame_range
    duration = (end - start) / fps
    count = max(1, round(duration * frames_per_second))
    # Une boucle ne rend pas sa dernière pose : c'est la même que la première
    if not loop:
        count += 1
    step = (end - start) / (count if loop else max(1, count - 1))
    return [start + i * step for i in range(count)], duration


def render_frames(scene, sprite_format, rig, meshes, shadow_catcher, times, layers, folder, first_row=None):
    """Rend chaque couche, direction et image en taille de référence. Renvoie les chemins."""
    paths = {layer: [] for layer in layers}
    total = len(layers) * len(sprite_format.directions) * len(times)
    done = 0
    started = time.time()
    for layer in layers:
        scene_setup.set_layer(scene, layer, meshes, shadow_catcher)
        for row, direction in enumerate(sprite_format.directions):
            scene_setup.set_direction(rig, row if first_row is None else first_row, 8)
            row_paths = []
            for index, frame in enumerate(times):
                whole = int(frame)
                scene.frame_set(whole, subframe=frame - whole)
                path = folder / layer / f"{direction}_{index:03d}.png"
                scene.render.filepath = str(path)
                bpy.ops.render.render(write_still=True)
                row_paths.append(path)
                done += 1
                print(f"[{done}/{total}] {layer} {direction} {index} ({time.time() - started:.0f} s)", flush=True)
            paths[layer].append(row_paths)
    return paths


def check_envelope(scene, meshes, times, samples=4):
    """Contrôle que les vêtements restent dans l'enveloppe maximale (cahier des charges, § 8.2).

    Mesure, sur quelques images de l'animation, le plus grand écart entre
    chaque vêtement et le corps. Renvoie un résultat par pièce.
    """
    body = next((mesh for mesh in meshes if equipment.ENVELOPE in mesh and not equipment.is_equipment(mesh)), None)
    garments = [mesh for mesh in meshes if equipment.is_equipment(mesh) and mesh[equipment.FAMILY] == "garment"]
    if body is None or not garments:
        return {}
    limit, limit_ends = body[equipment.ENVELOPE], body[equipment.ENVELOPE_ENDS]
    widest = {mesh: [0.0, 0.0] for mesh in garments}
    for frame in times[::max(1, len(times) // samples)]:
        whole = int(frame)
        scene.frame_set(whole, subframe=frame - whole)
        depsgraph = bpy.context.evaluated_depsgraph_get()
        posed_body = body.evaluated_get(depsgraph)
        body_mesh = posed_body.to_mesh()
        for mesh in garments:
            posed = mesh.evaluated_get(depsgraph)
            elsewhere, ends = equipment.envelope_distances(body_mesh, mesh, posed.to_mesh())
            posed.to_mesh_clear()
            widest[mesh] = [max(widest[mesh][0], elsewhere), max(widest[mesh][1], ends)]
        posed_body.to_mesh_clear()
    return {
        equipment.layer_name(mesh): {
            "maxMeters": round(elsewhere, 3), "limitMeters": limit,
            "maxExtremitiesMeters": round(ends, 3), "limitExtremitiesMeters": limit_ends,
            "inside": elsewhere <= limit and ends <= limit_ends,
        }
        for mesh, (elsewhere, ends) in widest.items()
    }


def held_order(scene, rig, armature, meshes, times, directions, first_row=None, samples=4):
    """Ordre de dessin des objets en main, pour chaque direction : du plus loin au plus près de la caméra.

    Avec un objet dans chaque main, celui qui se dessine en dernier dépend de
    la direction du personnage (cahier des charges, § 8.5). La distance est
    celle de la main qui tient l'objet, en moyenne sur quelques images.
    """
    held = [mesh for mesh in meshes if mesh[equipment.FAMILY] == "held"]
    if len(held) < 2:
        return {}
    order = {}
    for row, direction in enumerate(directions):
        scene_setup.set_direction(rig, row if first_row is None else first_row, 8)
        depth = {mesh: 0.0 for mesh in held}
        for frame in times[::max(1, len(times) // samples)]:
            whole = int(frame)
            scene.frame_set(whole, subframe=frame - whole)
            # La caméra regarde le long de son axe -Z
            view = -(scene.camera.matrix_world.to_3x3() @ Vector((0.0, 0.0, 1.0)))
            for mesh in held:
                hand = armature.matrix_world @ armature.pose.bones[mesh[equipment.BONE]].head
                depth[mesh] += hand.dot(view)
        order[direction] = [equipment.layer_name(mesh) for mesh in sorted(held, key=lambda mesh: -depth[mesh])]
    return order


def main():
    arguments = parse_arguments()
    sprite_format = SpriteFormat.load(arguments.config) if arguments.config else SpriteFormat.load()
    animations = json.loads(Path(arguments.animations).read_text(encoding="utf-8"))
    # Cadre agrandi pour les gestes amples : l'arme ne sort plus de l'image
    sprite_format = sprite_format.enlarged(animations.get("frameScale", {}).get(arguments.animation, 1.0))
    # Rythme propre à l'animation (cahier des charges, § 6.6)
    rate = animations.get("framesPerSecond", {}).get(arguments.animation)
    if rate:
        sprite_format = dataclasses.replace(sprite_format, frames_per_second=rate)
    loop = manifest.is_looping(animations, arguments.animation, arguments.no_loop)
    if arguments.only_direction:
        # Essai rapide : une seule ligne dans les planches
        index = sprite_format.directions.index(arguments.only_direction)
        sprite_format = dataclasses.replace(sprite_format, directions=(arguments.only_direction,))
    else:
        index = None
    scene = scene_setup.reset_scene()
    armature, meshes = scene_setup.import_character(arguments.source)
    # L'ordre des couches est l'ordre de dessin, du fond vers l'avant
    # Objets tenus : en main si l'animation accepte leur prise, rangés sinon
    grips = animations["grips"].get(arguments.animation, [])
    carried = [mesh for mesh in meshes if equipment.is_carried(mesh, grips)]
    all_layers = scene_setup.ordered_layers(carried, sprite_format.shadow_layer)
    layers = all_layers
    if arguments.layers:
        wanted = arguments.layers.split(",")
        unknown = [layer for layer in wanted if layer not in layers]
        if unknown:
            raise SystemExit(f"Unknown layers: {unknown}. Available: {layers}")
        layers = [layer for layer in layers if layer in wanted]
    action = scene_setup.find_action(arguments.animation)
    scene_setup.assign_action(armature, action)
    scene_setup.setup_render(scene, sprite_format, arguments.samples, arguments.device)
    scene_setup.setup_world(scene)
    rig = scene_setup.create_rig(scene, sprite_format)
    shadow_catcher = scene_setup.create_shadow_catcher(scene)

    times, duration = sample_times(action, scene.render.fps, sprite_format.frames_per_second, loop)
    folder = manifest.output_folder(arguments.output, arguments.character, arguments.animation, arguments.only_direction)
    prefix = f"{arguments.character}_{arguments.animation}"
    description_path = folder / f"{prefix}.json"
    cells = {}
    for size in sprite_format.delivered_sizes:
        scale = size / sprite_format.frame_size
        cells[str(size)] = {
            "frameSize": size,
            "tileSize": round(sprite_format.tile_pixels() * scale),
            "feet": {"x": round(sprite_format.feet_x * scale), "y": round(sprite_format.feet_y * scale)},
        }
    # Rendu de quelques couches : les autres, déjà rendues, restent dans la description.
    # Le contrôle se fait avant le rendu, pour ne pas perdre de temps ni de planches
    previous = manifest.load_previous(description_path) if arguments.layers else None
    if previous:
        manifest.check_compatible(previous, {
            "frameCount": len(times), "framesPerSecond": sprite_format.frames_per_second,
            "loop": loop, "directions": list(sprite_format.directions)}, cells)
    paths = render_frames(scene, sprite_format, rig, meshes, shadow_catcher, times, layers, folder / "frames", index)

    # Une couche à la fois : lecture des images de référence, contrôle des débordements,
    # planches à chaque taille, puis les images sont libérées. Garder toutes les couches
    # en mémoire (float32) demandait environ 21 Go pour une attaque en 768.
    overflow = {}
    layer_sheets = {str(size): {} for size in sprite_format.delivered_sizes}
    for layer in layers:
        frames = [[sheets.load_frame(path) for path in row] for row in paths[layer]]
        if layer.startswith("shadow"):
            for row in frames:
                for frame in row:
                    sheets.clean_shadow(frame, sprite_format.shadow_opacity)
        found = []
        for row, direction in enumerate(sprite_format.directions):
            for number, frame in enumerate(frames[row]):
                edges = sheets.touches_border(frame)
                if edges:
                    found.append({"direction": direction, "frame": number, "edges": edges})
        overflow[layer] = found
        for size in sprite_format.delivered_sizes:
            layer_sheets[str(size)][layer] = sheets.build_sheets(
                frames, size, sprite_format.max_sheet_size,
                folder / (f"{arguments.character}_{layer}_{arguments.animation}_{size}" + "_{index}.png"))
        del frames

    envelope = check_envelope(scene, meshes, times)
    order = held_order(scene, rig, armature, [mesh for mesh in carried if equipment.is_equipment(mesh)],
                       times, sprite_format.directions, index)
    for name, result in envelope.items():
        if not result["inside"]:
            print(f"WARNING: {name} leaves the maximum envelope: {result}")

    sizes = {size: {**cell, "sheets": layer_sheets[size]} for size, cell in cells.items()}

    description = {
        "character": arguments.character,
        "name": arguments.animation,
        "frameCount": len(times),
        "framesPerSecond": sprite_format.frames_per_second,
        "durationMs": round(duration * 1000),
        "loop": loop,
        "directions": list(sprite_format.directions),
        "layers": layers,
        "sizes": sizes,
        "overflow": overflow,
        "envelope": envelope,
        "heldOrder": order,
        "source": {"file": Path(arguments.source).name, "license": arguments.license},
    }
    if previous:
        description = manifest.merge_layers(previous, description, all_layers)
    description_path.write_text(json.dumps(description, indent=2), encoding="utf-8")
    preview.write_preview(description, folder / "preview.html")

    print(f"\nDone: {len(times)} frames x {len(sprite_format.directions)} directions x {len(layers)} layers")
    print(f"Output: {folder}")
    for layer, found in overflow.items():
        if found:
            print(f"WARNING: layer '{layer}' touches the frame border in {len(found)} images (see 'overflow' in the JSON)")


if __name__ == "__main__":
    main()
