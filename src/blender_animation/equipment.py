"""Equipment pieces worn by a character (spec section 8)."""

import bmesh
import bpy
from mathutils import Vector

FAMILY = "ba_family"
PIECE = "ba_piece"


def is_equipment(obj):
    return FAMILY in obj


def layer_name(obj):
    """Nom de la couche d'une pièce, utilisé dans les fichiers : famille puis nom de la pièce."""
    return f"{obj[FAMILY]}_{obj[PIECE]}"


def _material(name, definition):
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    shader = material.node_tree.nodes["Principled BSDF"]
    shader.inputs["Base Color"].default_value = (*definition["color"], 1.0)
    shader.inputs["Roughness"].default_value = definition.get("roughness", 0.6)
    return material


def _descendants(bone):
    yield bone
    for child in bone.children:
        yield from _descendants(child)


def _cut_neckline(mesh, skeleton, definition):
    """Ouvre un décolleté en V sur le devant de la pièce, à partir du col.

    « widthMeters » est la largeur du V à la hauteur du col, « depthMeters »
    la distance entre le col et la pointe du V. Seules les faces tournées
    vers l'avant sont retirées : le dos reste fermé.
    """
    neckline = definition["neckline"]
    half_width = neckline["widthMeters"] / 2.0
    depth = neckline["depthMeters"]
    neck = skeleton.data.bones["neck_01"]
    # L'avant du personnage : la direction de la pointe des pieds
    toes = skeleton.data.bones["ball_l"].head_local - skeleton.data.bones["foot_l"].head_local
    front = Vector((0.0, 1.0 if toes.y > 0.0 else -1.0, 0.0))
    apex = Vector((0.0, neck.head_local.y, neck.head_local.z - depth))

    def in_front(face):
        center = face.calc_center_median()
        return face.normal.dot(front) > 0.0 and center.z > apex.z - 0.02 and abs(center.x) < half_width * 2.0

    for side in (-1.0, 1.0):
        # Un plan par bord du V : il contient la pointe, le bord et l'axe avant-arrière
        edge = Vector((side * half_width, 0.0, depth))
        faces = [face for face in mesh.faces if in_front(face)]
        geometry = faces + list({e for face in faces for e in face.edges}) \
            + list({vertex for face in faces for vertex in face.verts})
        bmesh.ops.bisect_plane(mesh, geom=geometry, plane_co=apex, plane_no=edge.cross(front), dist=1e-5)

    def inside(face):
        center = face.calc_center_median()
        return in_front(face) and center.z > apex.z \
            and abs(center.x) < half_width * (center.z - apex.z) / depth

    bmesh.ops.delete(mesh, geom=[face for face in mesh.faces if inside(face)], context="FACES")


def create_fitted(body, name, definition):
    """Crée un juste-au-corps : une copie de la peau, décollée de quelques millimètres.

    La pièce est taillée dans le corps lui-même. Elle a donc exactement sa
    forme et ses poids : elle le suit dans toutes les animations sans jamais
    dépasser son volume. Chaque coupe (« cuts ») retire ce qui dépasse
    l'articulation d'un os : la tête au-delà du cou, la main au-delà du
    poignet… Le bord est une ligne nette, perpendiculaire au membre.
    """
    skeleton = body.parent
    piece = body.copy()
    piece.data = body.data.copy()
    piece.name = f"{body.name}_{name}"
    for collection in body.users_collection:
        collection.objects.link(piece)
    groups = {group.name: group.index for group in piece.vertex_groups}

    mesh = bmesh.new()
    mesh.from_mesh(piece.data)
    layer = mesh.verts.layers.deform.verify()
    for cut in definition["cuts"]:
        bone = skeleton.data.bones[cut["bone"]]
        # Le plan de coupe passe par l'articulation, en travers du membre qui y mène
        normal = (bone.parent.tail_local - bone.parent.head_local).normalized()
        point = bone.head_local + normal * cut.get("offsetMeters", 0.0)
        # Seule la région de cette articulation est coupée : le plan est infini
        region = {groups[b.name] for b in _descendants(bone) if b.name in groups}
        region.add(groups[bone.parent.name])

        def in_region(vertex):
            return any(group in region and weight > 0.0 for group, weight in vertex[layer].items())

        faces = [face for face in mesh.faces if all(in_region(vertex) for vertex in face.verts)]
        geometry = faces + list({edge for face in faces for edge in face.edges}) \
            + list({vertex for face in faces for vertex in face.verts})
        bmesh.ops.bisect_plane(mesh, geom=geometry, plane_co=point, plane_no=normal, dist=1e-5)
        beyond = [vertex for vertex in mesh.verts
                  if in_region(vertex) and (vertex.co - point).dot(normal) > 1e-5]
        bmesh.ops.delete(mesh, geom=beyond, context="VERTS")

    if "neckline" in definition:
        _cut_neckline(mesh, skeleton, definition)

    mesh.normal_update()
    offset = definition.get("offsetMeters", 0.004)
    for vertex in mesh.verts:
        vertex.co += vertex.normal * offset
    mesh.to_mesh(piece.data)
    mesh.free()

    piece.data.materials.clear()
    piece.data.materials.append(_material(piece.name, definition))
    piece[FAMILY] = definition["family"]
    piece[PIECE] = name
    return piece


def create_piece(body, name, definition):
    # Une pièce peut avoir des réglages propres à un personnage (« variants »)
    definition = {**definition, **definition.get("variants", {}).get(body.name, {})}
    family = definition["family"]
    if family == "fitted":
        return create_fitted(body, name, definition)
    raise ValueError(f"Equipment family not supported yet: {family}")
