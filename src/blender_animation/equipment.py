"""Equipment pieces worn by a character (spec section 8)."""

import math

import bmesh
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

FAMILY = "ba_family"
PIECE = "ba_piece"
IMAGES = "ba_images"
ENVELOPE = "ba_max_envelope"
ENVELOPE_ENDS = "ba_max_envelope_ends"


def is_equipment(obj):
    return FAMILY in obj


def layer_name(obj):
    """Nom de la couche d'une pièce, utilisé dans les fichiers : famille puis nom de la pièce."""
    return f"{obj[FAMILY]}_{obj[PIECE]}"


def layer_names(obj):
    """Couches rendues pour une pièce : une seule, ou « derrière » puis « devant ».

    Une pièce à deux images (cheveux longs, pardessus) a une image « _back »,
    la pièce entière dessinée avant le corps, et une image « _front », ce qui
    passe devant le corps (cahier des charges, § 8.3).
    """
    name = layer_name(obj)
    if obj.get(IMAGES, 1) == 2:
        return [f"{name}_back", f"{name}_front"]
    return [name]


def shadow_layer(obj):
    """Couche d'ombre d'une pièce qui change la silhouette, ou None pour les autres."""
    if obj[FAMILY] in ("garment", "overcoat"):
        return f"shadow_{layer_name(obj)}"
    return None


def tag(obj, name, definition):
    """Marque un objet comme pièce d'équipement."""
    obj[FAMILY] = definition["family"]
    obj[PIECE] = name
    obj[IMAGES] = definition.get("images", 1)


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
    """Ouvre un décolleté sur le devant de la pièce, à partir du col.

    « widthMeters » est la largeur de l'ouverture à la hauteur du col,
    « depthMeters » la distance entre le col et le point le plus bas.
    « shape » vaut « v » (pointe) ou « round » (arrondi). Seules les faces
    tournées vers l'avant sont retirées : le dos reste fermé.
    """
    neckline = definition["neckline"]
    half_width = neckline["widthMeters"] / 2.0
    depth = neckline["depthMeters"]
    neck = skeleton.data.bones["neck_01"]
    # L'avant du personnage : la direction de la pointe des pieds
    toes = skeleton.data.bones["ball_l"].head_local - skeleton.data.bones["foot_l"].head_local
    front = Vector((0.0, 1.0 if toes.y > 0.0 else -1.0, 0.0))
    top = neck.head_local.z

    # Contour de l'ouverture, vu de face (x, z), ouvert vers le haut
    if neckline.get("shape", "v") == "round":
        steps = 12
        angles = [math.pi * step / steps for step in range(steps + 1)]
        outline = [(-half_width, top + depth)]
        outline += [(-half_width * math.cos(angle), top - depth * math.sin(angle)) for angle in angles]
        outline += [(half_width, top + depth)]
    else:
        outline = [(-half_width, top), (0.0, top - depth), (half_width, top)]
    # Un plan par segment du contour : il contient le segment et l'axe avant-arrière
    planes = []
    for (x1, z1), (x2, z2) in zip(outline, outline[1:]):
        point = Vector((x1, neck.head_local.y, z1))
        planes.append((point, Vector((x2 - x1, 0.0, z2 - z1)).cross(front).normalized()))
    center = Vector((0.0, neck.head_local.y, top - depth / 2.0))

    def in_front(face):
        middle = face.calc_center_median()
        return face.normal.dot(front) > 0.0 and middle.z > top - depth - 0.02 \
            and abs(middle.x) < half_width * 2.0

    for point, normal in planes:
        faces = [face for face in mesh.faces if in_front(face)]
        geometry = faces + list({edge for face in faces for edge in face.edges}) \
            + list({vertex for face in faces for vertex in face.verts})
        bmesh.ops.bisect_plane(mesh, geom=geometry, plane_co=point, plane_no=normal, dist=1e-5)

    def inside(face):
        # L'ouverture est convexe : un point est dedans s'il est du même côté
        # que le centre pour tous les plans
        middle = face.calc_center_median()
        return in_front(face) and all(
            (middle - point).dot(normal) * (center - point).dot(normal) > 0.0 for point, normal in planes)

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
    # La copie ne garde pas ce qui n'appartient qu'au corps : masques des
    # vêtements, marges de l'enveloppe
    for modifier in [m for m in piece.modifiers if m.type == "MASK"]:
        piece.modifiers.remove(modifier)
    for key in (ENVELOPE, ENVELOPE_ENDS):
        if key in piece:
            del piece[key]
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
    tag(piece, name, definition)
    return piece


def covered_group(obj):
    """Nom du groupe des sommets du corps recouverts par une pièce."""
    return f"covered_{obj[PIECE]}"


def mark_covered(body, piece, reach=0.08):
    """Repère la partie du corps qu'un vêtement recouvre.

    Un vêtement du pack n'est pas taillé au millimètre : en mouvement, la
    peau le traverse par endroits. Au rendu de sa couche, la partie du corps
    qu'il recouvre ne sert donc pas de cache : sinon chaque traversée ferait
    un trou dans le vêtement. Seul le reste du corps (mains, tête…) masque
    encore la pièce quand il passe devant elle. Un sommet du corps est
    recouvert si le vêtement se trouve juste au-dessus de lui (à moins de
    « reach » mètres vers l'extérieur) ou juste en dessous.
    """
    cloth = bmesh.new()
    cloth.from_mesh(piece.data)
    surface = BVHTree.FromBMesh(cloth)
    indices = []
    for vertex in body.data.vertices:
        outside = surface.ray_cast(vertex.co + vertex.normal * 0.001, vertex.normal, reach)[0]
        inside = surface.ray_cast(vertex.co, -vertex.normal, 0.03)[0]
        if outside is not None or inside is not None:
            indices.append(vertex.index)
    cloth.free()
    name = covered_group(piece)
    group = body.vertex_groups.new(name=name)
    group.add(indices, 1.0, "REPLACE")
    # Le masque retire la partie recouverte ; il n'est actif qu'au rendu de la pièce
    mask = body.modifiers.new(name, "MASK")
    mask.vertex_group = name
    mask.invert_vertex_group = True
    mask.show_render = False
    mask.show_viewport = False


EXTREMITIES = ("hand", "foot", "ball", "thumb", "index", "middle", "ring", "pinky")


def envelope_distances(body_mesh, piece, piece_mesh):
    """Plus grand écart entre une pièce et le corps, en mètres : (ailleurs, mains et pieds).

    body_mesh et piece_mesh sont les maillages dans la pose à contrôler. Les
    sommets de la pièce attachés aux mains et aux pieds sont comptés à part :
    leur marge est plus faible (cahier des charges, § 8.2).
    """
    skin = bmesh.new()
    skin.from_mesh(body_mesh)
    surface = BVHTree.FromBMesh(skin)
    ends = {group.index for group in piece.vertex_groups if group.name.startswith(EXTREMITIES)}
    widest = [0.0, 0.0]
    for vertex in piece_mesh.vertices:
        weights = {element.group: element.weight for element in vertex.groups}
        total = sum(weights.values())
        at_end = total > 0.0 and sum(weight for group, weight in weights.items() if group in ends) > total / 2.0
        distance = surface.find_nearest(vertex.co)[3]
        widest[at_end] = max(widest[at_end], distance)
    skin.free()
    return widest[0], widest[1]


def for_character(definition, character):
    """Définition d'une pièce pour un personnage, ou None s'il ne la porte pas.

    « characters » limite la pièce à certains personnages ; « variants » donne
    des réglages propres à un personnage.
    """
    if "characters" in definition and character not in definition["characters"]:
        return None
    return {**definition, **definition.get("variants", {}).get(character, {})}


def create_piece(body, name, definition):
    family = definition["family"]
    if family == "fitted":
        return create_fitted(body, name, definition)
    raise ValueError(f"Equipment family not supported yet: {family}")
