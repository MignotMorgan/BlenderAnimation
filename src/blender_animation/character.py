"""Build a MPFB body bound to the Quaternius skeleton."""

import importlib
import sys

import bmesh
import bpy
from mathutils import Matrix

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


def mpfb_module(name):
    """Renvoie un module de MPFB, où que Blender ait rangé l'extension."""
    for module in list(sys.modules):
        if module.endswith(".mpfb") or module == "mpfb":
            return importlib.import_module(f"{module}.{name}")
    raise RuntimeError("MPFB is not installed: install it from extensions.blender.org (Edit > Preferences > Get Extensions)")


def create_body(macros, height_meters):
    """Crée un corps MPFB avec son squelette « game_engine ». Renvoie (maillage, armature)."""
    human_service = mpfb_module("services.humanservice").HumanService
    target_service = mpfb_module("services.targetservice").TargetService

    details = target_service.get_default_macro_info_dict()
    details.update(macros)
    body = human_service.create_human(macro_detail_dict=details)
    rig = human_service.add_builtin_rig(body, "game_engine")
    # Les curseurs de morphologie deviennent la forme définitive du maillage
    target_service.bake_targets(body)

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
    body.data.transform(transform)
    rig.data.transform(transform)
    bpy.context.view_layer.update()
    return body, rig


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


def match_rest_pose(body, rig, skeleton):
    """Met le corps dans la pose de repos du squelette Quaternius.

    Chaque os du corps est tourné pour pointer dans la même direction que
    l'os Quaternius du même nom, puis la pose est figée dans le maillage.
    Renvoie la position de chaque articulation du corps, par nom d'os.
    """
    def rest_head(name):
        bone = _find_bone(skeleton.data.bones, name)
        return skeleton.matrix_world @ bone.head_local

    def ordered(bones):
        # Parents avant enfants
        result = []
        for bone in bones:
            if bone.parent is None:
                result.append(bone)
                result.extend(bone.children_recursive)
        return result

    for bone in ordered(rig.pose.bones):
        child_name = DIRECTION_CHILD.get(bone.name)
        child = rig.pose.bones.get(child_name) if child_name else None
        if child is None or _find_bone(skeleton.data.bones, bone.name) is None:
            continue
        world = rig.matrix_world @ bone.matrix
        head = world.translation.copy()
        current = (rig.matrix_world @ child.matrix).translation - head
        wanted = rest_head(child_name) - rest_head(bone.name)
        rotation = current.rotation_difference(wanted).to_matrix().to_4x4()
        pivot = Matrix.Translation(head)
        bone.matrix = rig.matrix_world.inverted() @ pivot @ rotation @ pivot.inverted() @ world
        bpy.context.view_layer.update()

    joints = {bone.name.lower(): (rig.matrix_world @ bone.matrix).translation.copy() for bone in rig.pose.bones}

    # La pose devient la forme de repos du maillage
    bpy.context.view_layer.objects.active = body
    for modifier in [m for m in body.modifiers if m.type == "ARMATURE"]:
        bpy.ops.object.modifier_apply(modifier=modifier.name)
    bpy.data.objects.remove(rig, do_unlink=True)
    return joints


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


def bind(body, skeleton):
    """Attache le corps au squelette : les groupes de sommets prennent le nom des os."""
    for group in body.vertex_groups:
        bone = _find_bone(skeleton.data.bones, group.name)
        if bone is not None and bone.name != group.name:
            group.name = bone.name
    body.parent = skeleton
    modifier = body.modifiers.new("Armature", "ARMATURE")
    modifier.object = skeleton


def action_fcurves(action):
    """Renvoie toutes les courbes d'une action (actions à couches de Blender 4.4 et suivants)."""
    curves = []
    for layer in action.layers:
        for strip in layer.strips:
            for channelbag in strip.channelbags:
                curves.append((channelbag, list(channelbag.fcurves)))
    return curves


def adapt_actions(pelvis_ratio):
    """Adapte les animations aux proportions du personnage.

    Les déplacements d'os autres que la racine et le bassin sont retirés : ils
    imposeraient les longueurs du mannequin. Ceux du bassin sont mis à
    l'échelle des jambes, pour que les pieds restent au sol.
    """
    for action in bpy.data.actions:
        action.use_fake_user = True
        for channelbag, curves in action_fcurves(action):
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


def apply_skin(body, color):
    material = bpy.data.materials.new("Skin")
    material.use_nodes = True
    shader = material.node_tree.nodes["Principled BSDF"]
    shader.inputs["Base Color"].default_value = (*color, 1.0)
    shader.inputs["Roughness"].default_value = 0.65
    body.data.materials.clear()
    body.data.materials.append(material)
    for polygon in body.data.polygons:
        polygon.use_smooth = True
