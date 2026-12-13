"""Build a MPFB body bound to the Quaternius skeleton."""

import importlib
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

from . import equipment

# Pour chaque os, l'os enfant qui donne sa direction. Les os absents gardent leur pose :
# le tronc, le cou et les clavicules restent ceux du corps, sinon les épaules remontent.
DIRECTION_CHILD = {}
for _side in ("l", "r"):
    DIRECTION_CHILD.update({
        f"upperarm_{_side}": f"lowerarm_{_side}",
        f"lowerarm_{_side}": f"hand_{_side}", f"hand_{_side}": f"middle_01_{_side}",
        f"thigh_{_side}": f"calf_{_side}", f"calf_{_side}": f"foot_{_side}", f"foot_{_side}": f"ball_{_side}",
    })
    for _finger in ("index", "middle", "ring", "pinky", "thumb"):
        DIRECTION_CHILD[f"{_finger}_01_{_side}"] = f"{_finger}_02_{_side}"
        DIRECTION_CHILD[f"{_finger}_02_{_side}"] = f"{_finger}_03_{_side}"

# Os dont la position suit l'animation ; les autres ne font que tourner
TRANSLATED_BONES = ("root", "pelvis")


# Famille d'une pièce -> dossier du pack et type MPFB
ASSET_FOLDERS = {
    "hair": ("hair", "Hair"),
    "garment": ("clothes", "Clothes"),
    "overcoat": ("clothes", "Clothes"),
    "headgear": ("clothes", "Clothes"),
}


def mpfb_module(name):
    """Renvoie un module de MPFB, où que Blender ait rangé l'extension."""
    for module in list(sys.modules):
        if module.endswith(".mpfb") or module == "mpfb":
            return importlib.import_module(f"{module}.{name}")
    raise RuntimeError("MPFB is not installed: install it from extensions.blender.org (Edit > Preferences > Get Extensions)")


def create_body(definition, assets, pieces=None):
    """Crée un corps MPFB avec son visage et son squelette « game_engine ».

    assets est le dossier du pack « MakeHuman system assets » décompressé.
    pieces : chevelures et vêtements du pack à poser, nom de la pièce ->
    définition (equipment.json).
    Renvoie (corps, armature, pièces du visage).
    """
    macros = definition["macros"]
    height_meters = definition["heightMeters"]
    human_service = mpfb_module("services.humanservice").HumanService
    target_service = mpfb_module("services.targetservice").TargetService

    details = target_service.get_default_macro_info_dict()
    details.update(macros)
    body = human_service.create_human(macro_detail_dict=details)
    # Réglages de détail (hanches, cuisses…) : nom d'une cible MPFB -> force de 0 à 1
    for name, value in definition.get("targets", {}).items():
        path = target_service.target_full_path(name)
        if path is None:
            raise ValueError(f"Unknown MPFB target: {name}")
        target_service.load_target(body, path, weight=value, name=name)
    rig = human_service.add_builtin_rig(body, "game_engine")

    # Le visage : MPFB ajuste chaque pièce à la forme du corps et lui donne
    # les poids du squelette
    parts = []
    for folder, name, kind in (
            ("eyes", "low-poly", "Eyes"),
            ("eyebrows", definition["eyebrows"], "Eyebrows"),
            ("eyelashes", definition["eyelashes"], "Eyelashes"),
            ("teeth", "teeth_base", "Teeth"),
            ("tongue", "tongue01", "Tongue")):
        path = Path(assets) / folder / name / f"{name}.mhclo"
        parts.append(human_service.add_mhclo_asset(str(path), body, asset_type=kind, subdiv_levels=0))
    # Chevelures et vêtements du pack : des pièces d'équipement (cahier des
    # charges, § 8), ajustées ici parce que MPFB a besoin du maillage complet
    # pour les poser
    for name, piece in (pieces or {}).items():
        folder, kind = ASSET_FOLDERS[piece["family"]]
        objects = []
        for asset in piece["assets"]:
            # « pack » : un autre pack MakeHuman, rangé à côté du pack système
            root = Path(assets).parent / piece["pack"] if "pack" in piece else Path(assets)
            path = root / folder / asset / f"{asset}.mhclo"
            objects.append(human_service.add_mhclo_asset(str(path), body, asset_type=kind, subdiv_levels=0))
            if piece.get("color"):
                tint_texture(objects[-1], piece["color"])
        # Une pièce est d'un seul tenant : l'habit et ses chaussures ne font qu'un objet
        piece_object = objects[0]
        if len(objects) > 1:
            with bpy.context.temp_override(active_object=piece_object, selected_editable_objects=objects):
                bpy.ops.object.join()
        equipment.tag(piece_object, name, piece)
        parts.append(piece_object)
    if definition.get("eyebrowColor"):
        tint_texture(parts[1], definition["eyebrowColor"])
    # Couleur des yeux : l'image de l'iris est remplacée par celle du pack
    eye_color = definition.get("eyeColor")
    if eye_color:
        image_path = Path(assets) / "eyes" / "materials" / f"{eye_color}_eye.png"
        if not image_path.exists():
            raise ValueError(f"Unknown eye colour: {eye_color}")
        for node in parts[0].active_material.node_tree.nodes:
            if node.type == "TEX_IMAGE":
                node.image = bpy.data.images.load(str(image_path))
    skin = Path(assets) / "skins" / definition["skin"] / f"{definition['skin']}.mhmat"
    human_service.set_character_skin(str(skin), body, skin_type="MAKESKIN", material_instances=False)
    # Les curseurs de morphologie deviennent la forme définitive du maillage
    target_service.bake_targets(body)
    for part in parts:
        # Fige la forme ajustée de chaque pièce
        if part.data.shape_keys:
            bpy.context.view_layer.objects.active = part
            part.shape_key_clear()

    # Le maillage de base contient des aides (repères d'articulations, gabarits
    # de vêtements) : on ne garde que le corps
    for modifier in [m for m in body.modifiers if m.type == "MASK"]:
        body.modifiers.remove(modifier)
    body_group = body.vertex_groups["body"].index
    mesh = bmesh.new()
    mesh.from_mesh(body.data)
    layer = mesh.verts.layers.deform.verify()
    helpers = [v for v in mesh.verts if body_group not in v[layer]]
    bmesh.ops.delete(mesh, geom=helpers, context="VERTS")
    mesh.to_mesh(body.data)
    mesh.free()

    # Taille voulue, pieds au sol
    low = min(v.co.z for v in body.data.vertices)
    high = max(v.co.z for v in body.data.vertices)
    factor = height_meters / (high - low)
    transform = Matrix.Scale(factor, 4) @ Matrix.Translation((0.0, 0.0, -low))
    for obj in [body, rig, *parts]:
        obj.data.transform(transform)
    for polygon in body.data.polygons:
        polygon.use_smooth = True
    smooth_shape(body, height_meters)
    bpy.context.view_layer.update()
    return body, rig, parts


def tint_texture(obj, color):
    """Recolore la texture d'un objet : sa luminosité est gardée, sa teinte remplacée."""
    for node in obj.active_material.node_tree.nodes:
        if node.type != "TEX_IMAGE" or node.image is None:
            continue
        image = node.image
        pixels = np.empty(len(image.pixels), dtype=np.float32)
        image.pixels.foreach_get(pixels)
        pixels = pixels.reshape(-1, 4)
        light = pixels[:, :3] @ np.array([0.2126, 0.7152, 0.0722], dtype=np.float32)
        visible = light[pixels[:, 3] > 0.5]
        # Les mèches les plus claires prennent la couleur demandée
        light = np.clip(light / max(float(np.percentile(visible, 90)), 1e-4), 0.0, 1.2)
        # Contraste réduit : une texture sombre garde ses mèches sans taches noires
        light = 0.45 + 0.55 * light
        pixels[:, :3] = light[:, None] * np.array(color, dtype=np.float32)
        tinted = image.copy()
        tinted.name = f"{obj.name}_tinted"
        tinted.pixels.foreach_set(np.clip(pixels, 0.0, 1.0).ravel())
        tinted.pack()
        node.image = tinted


def smooth_shape(body, height_meters):
    """Lisse le relief des tétons et de l'entrejambe (cahier des charges, § 4.3).

    Les sommets de ces zones sont ramenés sur la surface que dessinent leurs
    voisins : la poitrine et le bassin gardent leur volume, le détail disparaît.
    """
    unit = height_meters / 1.70
    groups = {g.index for g in body.vertex_groups if g.name in ("nipple", "nippleTip")}
    middle = body.vertex_groups["Mid"].index
    crotch = min(v.co.z for v in body.data.vertices if any(g.group == middle for g in v.groups))

    mesh = bmesh.new()
    mesh.from_mesh(body.data)
    layer = mesh.verts.layers.deform.verify()
    zone = [
        v for v in mesh.verts
        if any(group in v[layer] for group in groups)
        # L'entrejambe : une bande étroite au milieu, du bas du bassin vers l'avant
        or (abs(v.co.x) < 0.035 * unit and v.co.z < crotch + 0.11 * unit and v.co.y < 0.02 * unit)
    ]
    for _ in range(40):
        bmesh.ops.smooth_vert(mesh, verts=zone, factor=0.5, use_axis_x=True, use_axis_y=True, use_axis_z=True)
    mesh.to_mesh(body.data)
    mesh.free()


def import_skeleton(path):
    """Importe le fichier Quaternius. Renvoie son armature ; son mannequin est supprimé."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(path))
    imported = [o for o in bpy.data.objects if o not in before]
    armature = next(o for o in imported if o.type == "ARMATURE")
    for obj in imported:
        if obj is not armature:
            bpy.data.objects.remove(obj, do_unlink=True)
    # L'armature reste dans sa pose de repos : aucune animation active
    if armature.animation_data:
        for track in list(armature.animation_data.nla_tracks):
            armature.animation_data.nla_tracks.remove(track)
        armature.animation_data.action = None
    for bone in armature.pose.bones:
        bone.matrix_basis = Matrix.Identity(4)
    bpy.context.view_layer.update()
    return armature


def _find_bone(collection, name):
    # Les deux squelettes ont les mêmes noms, à la casse près (head / Head)
    for bone in collection:
        if bone.name.lower() == name.lower():
            return bone
    return None


def _ordered(bones):
    # Parents avant enfants
    result = []
    for bone in bones:
        if bone.parent is None:
            result.append(bone)
            result.extend(bone.children_recursive)
    return result


def _turn(armature, bone, rotation):
    """Tourne un os en pose autour de sa tête, dans le repère du monde."""
    world = armature.matrix_world @ bone.matrix
    pivot = Matrix.Translation(world.translation)
    bone.matrix = armature.matrix_world.inverted() @ pivot @ rotation.to_matrix().to_4x4() @ pivot.inverted() @ world
    bpy.context.view_layer.update()


def match_rest_pose(meshes, rig, skeleton):
    """Donne au squelette Quaternius la pose de repos du corps MPFB.

    Le corps n'est pas déformé : ce sont les os de Quaternius qui tournent
    pour suivre ses bras et ses jambes, puis cette pose devient leur repos.
    Le corps est ainsi attaché dans la pose pour laquelle ses poids ont été
    faits, et les épaules gardent leur forme.

    Renvoie (joints, corrections) : la position de chaque articulation du
    corps, et la rotation appliquée à chaque os, à retirer des animations.
    """
    def body_head(name):
        bone = _find_bone(rig.data.bones, name)
        return rig.matrix_world @ bone.head_local

    def posed_head(name):
        return (skeleton.matrix_world @ _find_bone(skeleton.pose.bones, name).matrix).translation

    for bone in _ordered(skeleton.pose.bones):
        name = bone.name.lower()
        child_name = DIRECTION_CHILD.get(name)
        if child_name is None or _find_bone(rig.data.bones, name) is None:
            continue
        current = posed_head(child_name) - posed_head(name)
        wanted = body_head(child_name) - body_head(name)
        _turn(skeleton, bone, current.rotation_difference(wanted))

        # La main tourne aussi autour de son axe, pour que la paume soit du bon côté
        if name.startswith("hand_"):
            side = name[-1]
            axis = wanted.normalized()

            def across(head):
                vector = head(f"pinky_01_{side}") - head(f"index_01_{side}")
                return (vector - axis * vector.dot(axis)).normalized()

            _turn(skeleton, bone, across(posed_head).rotation_difference(across(body_head)))

    corrections = {bone.name: bone.matrix_basis.to_quaternion() for bone in skeleton.pose.bones}
    joints = {bone.name.lower(): rig.matrix_world @ bone.head_local for bone in rig.data.bones}

    # La pose devient le repos du squelette
    bpy.context.view_layer.objects.active = skeleton
    bpy.ops.object.mode_set(mode="POSE")
    bpy.ops.pose.armature_apply(selected=False)
    bpy.ops.object.mode_set(mode="OBJECT")

    # Le squelette de MPFB n'a servi qu'à donner les poids et les articulations
    for mesh in meshes:
        for modifier in [m for m in mesh.modifiers if m.type in ("ARMATURE", "MASK")]:
            mesh.modifiers.remove(modifier)
        mesh.parent = None
    bpy.data.objects.remove(rig, do_unlink=True)
    return joints, corrections


def fit_skeleton(skeleton, joints):
    """Déplace les articulations du squelette Quaternius sur celles du corps.

    L'orientation de chaque os est conservée : les rotations des animations
    gardent donc leur sens. Seules les longueurs changent.
    """
    to_local = skeleton.matrix_world.inverted().to_3x3()
    bpy.context.view_layer.objects.active = skeleton
    bpy.ops.object.mode_set(mode="EDIT")
    offsets = {}
    edit_bones = skeleton.data.edit_bones
    roots = [b for b in edit_bones if b.parent is None]
    queue = list(roots)
    while queue:
        bone = queue.pop(0)
        queue.extend(bone.children)
        target = joints.get(bone.name.lower())
        if bone.parent is None:
            offset = bone.head * 0.0
        elif target is not None:
            offset = to_local @ (target - skeleton.matrix_world @ bone.head)
        else:
            # Os sans équivalent (bouts de doigts) : il suit son parent
            offset = offsets[bone.parent.name]
        offsets[bone.name] = offset
        bone.use_connect = False
        bone.head += offset
        bone.tail += offset
    bpy.ops.object.mode_set(mode="OBJECT")


def bind(body, skeleton, smooth_folds=True):
    """Attache un maillage au squelette : les groupes de sommets prennent le nom des os."""
    for group in body.vertex_groups:
        bone = _find_bone(skeleton.data.bones, group.name)
        if bone is not None and bone.name != group.name:
            group.name = bone.name
    body.parent = skeleton
    modifier = body.modifiers.new("Armature", "ARMATURE")
    modifier.object = skeleton
    # Garde le volume des articulations pliées : sans cela, l'arrière du
    # genou et le coude s'écrasent en un pli sombre
    modifier.use_deform_preserve_volume = True
    if not smooth_folds:
        return
    # Lisse les plis que la peau forme en se pliant (arrière du genou, aine)
    smooth = body.modifiers.new("CorrectiveSmooth", "CORRECTIVE_SMOOTH")
    smooth.factor = 0.6
    smooth.iterations = 8
    smooth.use_only_smooth = False


def action_fcurves(action):
    """Renvoie toutes les courbes d'une action (actions à couches de Blender 4.4 et suivants)."""
    curves = []
    for layer in action.layers:
        for strip in layer.strips:
            for channelbag in strip.channelbags:
                curves.append((channelbag, list(channelbag.fcurves)))
    return curves


def adapt_actions(pelvis_ratio, corrections):
    """Adapte les animations au personnage.

    Le repos de certains os a tourné (match_rest_pose) : la même rotation est
    retirée de chaque image, pour que la pose finale reste celle de l'animation.

    Les déplacements d'os autres que la racine et le bassin sont retirés : ils
    imposeraient les longueurs du mannequin. Ceux du bassin sont mis à
    l'échelle des jambes, pour que les pieds restent au sol.
    """
    for action in bpy.data.actions:
        action.use_fake_user = True
        for channelbag, curves in action_fcurves(action):
            _correct_rotations(curves, corrections)
            for curve in curves:
                if not curve.data_path.endswith(".location"):
                    continue
                bone = curve.data_path.split('"')[1].lower()
                if bone not in TRANSLATED_BONES:
                    channelbag.fcurves.remove(curve)
                elif bone == "pelvis":
                    for point in curve.keyframe_points:
                        point.co.y *= pelvis_ratio
                        point.handle_left.y *= pelvis_ratio
                        point.handle_right.y *= pelvis_ratio


def _correct_rotations(curves, corrections):
    # Les quatre courbes (w, x, y, z) de la rotation de chaque os
    by_bone = {}
    for curve in curves:
        if curve.data_path.endswith(".rotation_quaternion"):
            by_bone.setdefault(curve.data_path.split('"')[1], {})[curve.array_index] = curve
    for name, components in by_bone.items():
        correction = corrections.get(name)
        if correction is None or len(components) != 4 or correction.angle < 1e-6:
            continue
        inverse = correction.inverted()
        points = [components[i].keyframe_points for i in range(4)]
        for index in range(len(points[0])):
            rotation = inverse @ Quaternion([points[i][index].co.y for i in range(4)])
            for i in range(4):
                point = points[i][index]
                point.co.y = rotation[i]
                point.handle_left.y = rotation[i]
                point.handle_right.y = rotation[i]


def _even_tone(body, pixels, tone, evenness):
    """Ramène les grandes plages de couleur de la peau vers une seule teinte.

    Le calcul se fait sur la surface du corps et non dans l'image : la couleur
    de chaque sommet est lissée de proche en proche le long du maillage, ce qui
    passe sans marque par-dessus les coutures de la texture. L'écart entre cette
    couleur lissée et la teinte voulue est ensuite retiré de l'image ; le grain
    de la peau, lui, reste.
    """
    height, width = pixels.shape[:2]
    mesh = body.data
    uv_layer = mesh.uv_layers.active.data
    count = len(mesh.vertices)

    # Couleur moyenne autour de chaque sommet, lue dans une image réduite
    step = 8
    small = pixels[..., :3].reshape(height // step, step, width // step, step, 3).mean(axis=(1, 3))
    colors = np.zeros((count, 3), dtype=np.float32)
    for loop in mesh.loops:
        uv = uv_layer[loop.index].uv
        row = min(int(uv.y * height / step), small.shape[0] - 1)
        column = min(int(uv.x * width / step), small.shape[1] - 1)
        colors[loop.vertex_index] = small[row, column]

    # Ce qui n'a pas la couleur de la peau (lèvres, intérieur de la bouche) ne
    # compte pas et ne sera pas corrigé
    skin = np.median(colors, axis=0)
    weights = (np.abs(colors - skin).max(axis=1) < 0.4).astype(np.float32)
    lips = {g.index for g in body.vertex_groups if g.name == "lips"}
    for vertex in mesh.vertices:
        if any(g.group in lips for g in vertex.groups):
            weights[vertex.index] = 0.0

    edges = np.array([e.vertices[:] for e in mesh.edges])
    first, second = edges[:, 0], edges[:, 1]

    def spread(values, passes):
        # Moyenne répétée avec les voisins : un flou le long de la surface
        for _ in range(passes):
            total = values.copy()
            np.add.at(total, first, values[second])
            np.add.at(total, second, values[first])
            values = total / (1.0 + neighbours)
        return values

    neighbours = np.zeros(count, dtype=np.float32)
    np.add.at(neighbours, first, 1.0)
    np.add.at(neighbours, second, 1.0)
    neighbours = neighbours[:, None]
    packed = spread(np.concatenate([colors * weights[:, None], weights[:, None]], axis=1), 30)
    large = packed[:, :3] / np.maximum(packed[:, 3:], 1e-4)
    strength = spread(weights[:, None].copy(), 3)
    correction = (np.array(tone, dtype=np.float32) - large) * evenness * strength

    # La correction de chaque sommet est peinte dans l'image, triangle par triangle
    original = pixels[..., :3].copy()
    mesh.calc_loop_triangles()
    for triangle in mesh.loop_triangles:
        points = np.array([(uv_layer[i].uv.x * width, uv_layer[i].uv.y * height) for i in triangle.loops])
        low = np.clip(np.floor(points.min(axis=0)).astype(int) - 1, 0, (width - 1, height - 1))
        high = np.clip(np.ceil(points.max(axis=0)).astype(int) + 1, 0, (width - 1, height - 1))
        (ax, ay), (bx, by), (cx, cy) = points
        area = (bx - ax) * (cy - ay) - (cx - ax) * (by - ay)
        if abs(area) < 1e-6:
            continue
        ys, xs = np.mgrid[low[1]:high[1] + 1, low[0]:high[0] + 1]
        xs = xs + 0.5
        ys = ys + 0.5
        u = ((bx - xs) * (cy - ys) - (cx - xs) * (by - ys)) / area
        v = ((cx - xs) * (ay - ys) - (ax - xs) * (cy - ys)) / area
        w = 1.0 - u - v
        # Petite marge : la correction déborde d'un point au-delà des coutures
        inside = (u > -0.2) & (v > -0.2) & (w > -0.2)
        if not inside.any():
            continue
        values = [correction[v_index] for v_index in triangle.vertices]
        painted = u[..., None] * values[0] + v[..., None] * values[1] + w[..., None] * values[2]
        region = pixels[low[1]:high[1] + 1, low[0]:high[0] + 1, :3]
        target = original[low[1]:high[1] + 1, low[0]:high[0] + 1] + painted
        region[inside] = target[inside]


def smooth_skin_texture(body, folder, eyes=None, eyelid_lightening=0.0, tone=None, evenness=0.0):
    """Efface les tétons de la texture de peau : le corps est lissé (cahier des charges, § 4.3).

    Le relief, lui, est lissé par smooth_shape.

    La zone est retrouvée par les groupes de sommets « nipple » du corps. Elle
    est repeinte avec la couleur de la peau qui l'entoure. La texture modifiée
    est enregistrée à part : celle du pack n'est pas touchée.
    """
    node = next((n for n in body.active_material.node_tree.nodes if n.type == "TEX_IMAGE" and n.image), None)
    if node is None:
        return
    image = node.image
    width, height = image.size
    pixels = np.empty(width * height * 4, dtype=np.float32)
    image.pixels.foreach_get(pixels)
    pixels = pixels.reshape(height, width, 4)

    uv_layer = body.data.uv_layers.active.data
    rows, columns = np.mgrid[0:height, 0:width]

    def zone_points(names):
        # Position, dans la texture, des sommets des groupes donnés
        groups = {g.index for g in body.vertex_groups if g.name in names}
        points = []
        for polygon in body.data.polygons:
            for loop_index in polygon.loop_indices:
                vertex = body.data.vertices[body.data.loops[loop_index].vertex_index]
                if any(g.group in groups for g in vertex.groups):
                    uv = uv_layer[loop_index].uv
                    points.append((uv.x * width, uv.y * height))
        return np.array(points)

    def repaint(points, margin, strength=1.0):
        if len(points) == 0:
            return
        center = points.mean(axis=0)
        radius = np.linalg.norm(points - center, axis=1).max() * margin
        distance = np.hypot(columns - center[0], rows - center[1])
        ring = (distance > radius * 1.05) & (distance < radius * 1.5)
        color = pixels[ring][:, :3].mean(axis=0)
        # Bord fondu, pour ne pas voir la retouche
        weight = np.clip((radius - distance) / (radius * 0.35), 0.0, 1.0)[..., None] * strength
        pixels[..., :3] = pixels[..., :3] * (1 - weight) + color * weight

    # Teint uniforme : les grandes plages de couleur (genoux rouges, visage pâle,
    # ombre du crâne) sont ramenées vers la teinte voulue ; le grain de la peau,
    # lui, est gardé. Les lèvres ne sont pas touchées.
    if tone is not None and evenness > 0.0:
        _even_tone(body, pixels, tone, evenness)

    # Les tétons : une zone de chaque côté du milieu de la texture
    nipples = zone_points(("nipple", "nippleTip"))
    if len(nipples):
        middle = nipples[:, 0].mean()
        repaint(nipples[nipples[:, 0] < middle], 2.2)
        repaint(nipples[nipples[:, 0] >= middle], 2.2)

    # Le tour des yeux : la texture du pack y est sombre, ce qui durcit le regard.
    # Il est rapproché de la couleur de la peau voisine
    if eyes is not None and eyelid_lightening > 0.0:
        centers = [v.co for v in eyes.data.vertices]
        for side in (-1.0, 1.0):
            half = [co for co in centers if co.x * side > 0.0]
            center = sum(half, Vector()) / len(half)
            radius = max((co - center).length for co in half) * 1.5
            near = {v.index for v in body.data.vertices if (v.co - center).length < radius}
            points = np.array([
                (uv_layer[loop_index].uv.x * width, uv_layer[loop_index].uv.y * height)
                for polygon in body.data.polygons for loop_index in polygon.loop_indices
                if body.data.loops[loop_index].vertex_index in near])
            # Le fond de l'orbite est rangé ailleurs dans la texture : on ne garde
            # que les points groupés autour de l'œil
            middle = np.median(points, axis=0)
            spread = np.linalg.norm(points - middle, axis=1)
            repaint(points[spread < 2.5 * np.median(spread)], 1.15, eyelid_lightening)

    Path(folder).mkdir(parents=True, exist_ok=True)
    smoothed = bpy.data.images.new(f"{body.name}_skin", width, height, alpha=True)
    smoothed.pixels.foreach_set(np.clip(pixels, 0.0, 1.0).ravel())
    smoothed.filepath_raw = str(Path(folder) / f"{body.name}_skin.png")
    smoothed.file_format = "PNG"
    smoothed.save()
    node.image = smoothed
