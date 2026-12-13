"""Equipment pieces worn by a character (spec section 8)."""

import bmesh
import bpy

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
    family = definition["family"]
    if family == "fitted":
        return create_fitted(body, name, definition)
    raise ValueError(f"Equipment family not supported yet: {family}")
