"""Blender scene for sprite rendering: character, camera rig, lights, shadow catcher."""

import math

import bpy
from mathutils import Vector

from . import equipment

# Distance de la caméra : sans effet sur une vue orthographique, il suffit d'être hors du personnage
CAMERA_DISTANCE = 20.0
# Éclairage commun à tous les rendus : un soleil et une lumière d'ambiance
SUN_ENERGY = 2.4
AMBIENT_STRENGTH = 0.7


def reset_scene():
    # Scène vide : aucun objet de démarrage, aucun réglage personnel de l'utilisateur
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    # Les animations Quaternius sont à 30 images par seconde
    scene.render.fps = 30
    return scene


def import_character(path):
    """Charge un personnage (.blend construit par build_character.py, ou glTF/GLB) et renvoie (armature, maillages)."""
    if str(path).lower().endswith(".blend"):
        with bpy.data.libraries.load(str(path)) as (source, target):
            target.objects = list(source.objects)
            # Toutes les animations, même celles qu'aucun objet n'utilise
            target.actions = list(source.actions)
        for obj in target.objects:
            bpy.context.scene.collection.objects.link(obj)
    else:
        bpy.ops.import_scene.gltf(filepath=str(path))
    armature = next((o for o in bpy.context.scene.objects if o.type == "ARMATURE"), None)
    if armature is None:
        raise RuntimeError(f"No armature found in {path}")
    meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    return armature, meshes


def find_action(name):
    action = bpy.data.actions.get(name)
    if action is None:
        available = ", ".join(sorted(a.name for a in bpy.data.actions))
        raise RuntimeError(f"Animation '{name}' not found. Available: {available}")
    return action


def assign_action(armature, action):
    """Joue une seule animation sur l'armature."""
    if armature.animation_data is None:
        armature.animation_data_create()
    data = armature.animation_data
    # L'import range chaque animation dans une piste NLA : on les retire,
    # sinon elles se mélangent à l'animation choisie
    for track in list(data.nla_tracks):
        data.nla_tracks.remove(track)
    data.action = action
    # Depuis Blender 4.4, une action contient des « slots » : on prend le premier
    slots = getattr(action, "slots", None)
    if slots and getattr(data, "action_slot", None) is None:
        data.action_slot = slots[0]


def setup_render(scene, sprite_format, samples, device):
    render = scene.render
    render.engine = "CYCLES"
    render.resolution_x = sprite_format.frame_width
    render.resolution_y = sprite_format.frame_height
    render.resolution_percentage = 100
    render.film_transparent = True
    render.image_settings.file_format = "PNG"
    render.image_settings.color_mode = "RGBA"
    render.image_settings.color_depth = "8"
    # Garde la scène en mémoire d'une image à l'autre : rendu plus rapide
    render.use_persistent_data = True
    scene.cycles.samples = samples
    scene.cycles.use_denoising = False
    scene.cycles.device = "GPU" if device == "GPU" and _enable_gpu() else "CPU"
    # « Standard » : les couleurs du sprite sont celles des matériaux, sans effet de pellicule
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"


def _enable_gpu():
    """Active la carte graphique pour Cycles. Renvoie False s'il n'y en a pas."""
    preferences = bpy.context.preferences.addons["cycles"].preferences
    for backend in ("OPTIX", "CUDA", "HIP", "ONEAPI", "METAL"):
        try:
            preferences.compute_device_type = backend
        except TypeError:
            continue
        preferences.get_devices()
        devices = [d for d in preferences.devices if d.type != "CPU"]
        if devices:
            for d in preferences.devices:
                d.use = d.type != "CPU"
            return True
    return False


def setup_world(scene, strength=AMBIENT_STRENGTH):
    # Lumière d'ambiance uniforme, pour qu'aucune face ne soit noire
    world = bpy.data.worlds.new("World")
    world.use_nodes = True
    background = world.node_tree.nodes["Background"]
    background.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    background.inputs["Strength"].default_value = strength
    scene.world = world


def create_rig(scene, sprite_format):
    """Crée le pivot qui porte la caméra et le soleil.

    Tourner le pivot autour de l'axe vertical change la direction du
    personnage à l'écran. Le soleil tourne avec la caméra : la lumière vient
    donc toujours du même côté de l'image, comme dans le jeu.
    """
    rig = bpy.data.objects.new("Rig", None)
    scene.collection.objects.link(rig)

    elevation = math.radians(sprite_format.camera_elevation_degrees)
    # La caméra vise plus haut que les pieds : ceux-ci, à l'origine, tombent
    # alors exactement sur (feet_x, feet_y)
    target_height = sprite_format.camera_target_height()

    camera_data = bpy.data.cameras.new("Camera")
    camera_data.type = "ORTHO"
    # L'échelle est donnée par la largeur du cadre, même quand il est plus haut que large
    camera_data.sensor_fit = "HORIZONTAL"
    camera_data.ortho_scale = sprite_format.ortho_scale()
    camera_data.clip_start = 0.1
    camera_data.clip_end = CAMERA_DISTANCE * 3
    camera = bpy.data.objects.new("Camera", camera_data)
    scene.collection.objects.link(camera)
    camera.parent = rig
    camera.location = (0.0,
                       -math.cos(elevation) * CAMERA_DISTANCE,
                       target_height + math.sin(elevation) * CAMERA_DISTANCE)
    camera.rotation_euler = (math.pi / 2 - elevation, 0.0, 0.0)
    scene.camera = camera

    sun_data = bpy.data.lights.new("Sun", "SUN")
    sun_data.energy = SUN_ENERGY
    # Bord d'ombre légèrement adouci
    sun_data.angle = math.radians(4.0)
    sun = bpy.data.objects.new("Sun", sun_data)
    scene.collection.objects.link(sun)
    sun.parent = rig
    # Lumière venant du haut, de la gauche et de l'avant de l'image
    direction = Vector((0.3, 0.35, -1.0)).normalized()
    sun.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    return rig


def create_shadow_catcher(scene):
    # Un sol invisible qui ne garde que l'ombre du personnage
    bpy.ops.mesh.primitive_plane_add(size=20.0, location=(0.0, 0.0, 0.0))
    plane = bpy.context.active_object
    plane.name = "ShadowCatcher"
    plane.is_shadow_catcher = True
    return plane


def set_direction(rig, index, count):
    # Ligne 0 : de face. Les suivantes : le personnage tourne dans le sens
    # horaire vu de dessus, donc la caméra tourne dans le sens inverse
    rig.rotation_euler = (0.0, 0.0, index * 2 * math.pi / count)


def set_layer(scene, layer, meshes, shadow_catcher, ambient_strength=AMBIENT_STRENGTH):
    """Prépare la scène pour une couche.

    "shadow" : l'ombre du corps seule. "shadow_<pièce>" : l'ombre du corps
    portant cette pièce (vêtement, pardessus). "body" : le corps nu. Toute autre couche
    est une pièce d'équipement (voir equipment.layer_names) : elle est rendue
    seule, le corps servant de cache. Il est invisible, mais il masque ce qui
    passe derrière lui : une main nue devant le torse découpe ainsi la pièce.
    Pour une image « derrière » (_back), le corps ne masque rien : la pièce
    est rendue entière, et MapIso dessine le corps par-dessus.
    """
    is_shadow = layer.startswith("shadow")
    is_back = layer.endswith("_back")
    shadow_catcher.hide_render = not is_shadow
    # Pour l'ombre, seul le soleil éclaire : la lumière d'ambiance laisserait
    # un voile sur toute l'image
    background = scene.world.node_tree.nodes["Background"]
    background.inputs["Strength"].default_value = 0.0 if is_shadow else ambient_strength
    # Parties du corps recouvertes par la pièce rendue : elles ne la masquent pas
    covered = {equipment.covered_group(mesh) for mesh in meshes
               if equipment.is_equipment(mesh) and layer in equipment.layer_names(mesh)}
    for mesh in meshes:
        if equipment.is_equipment(mesh):
            # Dans sa couche d'ombre, la pièce est invisible mais projette son ombre
            casts = layer == equipment.shadow_layer(mesh)
            mesh.hide_render = not casts and layer not in equipment.layer_names(mesh)
            mesh.visible_camera = not casts
            continue
        for modifier in mesh.modifiers:
            if modifier.type == "MASK":
                modifier.show_render = modifier.name in covered
        # Pour l'ombre et les images « derrière » : invisible pour la caméra,
        # mais projette toujours son ombre
        mesh.visible_camera = not (is_shadow or is_back)
        mesh.is_holdout = not is_shadow and layer != "body" and not is_back


def ordered_layers(meshes, shadow=True):
    """Toutes les couches du personnage, dans l'ordre de dessin (cahier des charges, § 8.3 et § 8.5)."""
    back_order = ["hair", "stowed", "overcoat", "held"]
    front_order = ["fitted", "garment", "overcoat", "stowed", "hair", "headgear", "held"]
    pieces = sorted((mesh for mesh in meshes if equipment.is_equipment(mesh)),
                    key=lambda mesh: mesh[equipment.PIECE])
    back = []
    front = []
    for mesh in pieces:
        names = equipment.layer_names(mesh)
        family = mesh[equipment.FAMILY]
        if len(names) == 2:
            back.append((back_order.index(family), names[0]))
        front.append((front_order.index(family), names[-1]))
    layers = ["shadow"] if shadow else []
    if shadow:
        # Une ombre par pièce qui change la silhouette ; MapIso affiche celle
        # de la couche la plus extérieure portée (cahier des charges, § 8.4)
        casting = sorted((mesh for mesh in pieces if equipment.shadow_layer(mesh)),
                         key=lambda mesh: front_order.index(mesh[equipment.FAMILY]))
        layers += [equipment.shadow_layer(mesh) for mesh in casting]
    layers += [name for _, name in sorted(back)]
    layers.append("body")
    layers += [name for _, name in sorted(front)]
    return layers
