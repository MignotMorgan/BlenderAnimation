"""Equipment pieces worn by a character (spec section 8)."""

import math

import bmesh
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

FAMILY = "ba_family"
PIECE = "ba_piece"
IMAGES = "ba_images"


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


def drape_front_locks(hair, body, skeleton, locks):
    """Ramène les côtés d'une chevelure longue vers l'avant, sur la poitrine.

    Les coiffures du pack tombent entièrement dans le dos. De chaque côté, la
    bande extérieure de la chevelure (au-delà de « splitMeters » de l'axe) est
    détachée à la hauteur de l'épaule, puis couchée sur le devant du corps :
    elle part de la clavicule et descend sur le sein.
    « lengthMeters » est la longueur de la mèche, « widthMeters » sa largeur.
    Les sommets déplacés prennent les poids du corps qu'ils recouvrent : la
    mèche suit le buste dans les animations.
    """
    split = locks["splitMeters"]
    length = locks["lengthMeters"]
    width = locks["widthMeters"]
    gap = locks.get("offsetMeters", 0.008)
    bones = skeleton.data.bones
    toes = bones["ball_l"].head_local - bones["foot_l"].head_local
    front = 1.0 if toes.y > 0.0 else -1.0
    # La mèche est coupée au-dessus de l'épaule et repart de la clavicule,
    # là où tombent les cheveux qui encadrent le cou
    cut = bones["clavicle_l"].head_local.z + 0.04
    start = cut - 0.03

    mesh = bmesh.new()
    mesh.from_mesh(hair.data)
    low = min(vertex.co.z for vertex in mesh.verts)
    outer = max(abs(vertex.co.x) for vertex in mesh.verts)
    # Découpe la bande : deux plans verticaux, un plan horizontal, puis les
    # bords de la bande sont séparés du reste de la chevelure
    for point, normal in ((Vector((-split, 0.0, 0.0)), Vector((1.0, 0.0, 0.0))),
                          (Vector((split, 0.0, 0.0)), Vector((1.0, 0.0, 0.0))),
                          (Vector((0.0, 0.0, cut)), Vector((0.0, 0.0, 1.0)))):
        geometry = list(mesh.verts) + list(mesh.edges) + list(mesh.faces)
        bmesh.ops.bisect_plane(mesh, geom=geometry, plane_co=point, plane_no=normal, dist=1e-5)

    def in_lock(face):
        center = face.calc_center_median()
        return abs(center.x) > split and center.z < cut

    border = [edge for edge in mesh.edges
              if len({in_lock(face) for face in edge.link_faces}) == 2]
    bmesh.ops.split_edges(mesh, edges=border)

    body_mesh = bmesh.new()
    body_mesh.from_mesh(body.data)
    body_mesh.verts.ensure_lookup_table()
    surface = BVHTree.FromBMesh(body_mesh)
    nearest = KDTree(len(body_mesh.verts))
    for vertex in body_mesh.verts:
        nearest.insert(vertex.co, vertex.index)
    nearest.balance()

    candidates = [vertex for vertex in mesh.verts
                  if vertex.link_faces and all(in_lock(face) for face in vertex.link_faces)]
    # Les nappes superposées de la chevelure gardent leur écart : la plus
    # proche de la nuque reste la plus proche du corps
    nape = min((-front * vertex.co.y for vertex in candidates), default=0.0)
    moved = []
    for vertex in candidates:
        side = 1.0 if vertex.co.x > 0.0 else -1.0
        across = (abs(vertex.co.x) - split) / (outer - split)
        along = (cut - vertex.co.z) / (cut - low)
        # Position sur le devant : la mèche descend droit et s'affine vers la pointe
        x = side * (0.105 - 0.02 * along + (across - 0.5) * width * (1.0 - 0.6 * along * along))
        z = start - along * length
        hit = surface.ray_cast(Vector((x, front * 1.0, z)), Vector((0.0, -front, 0.0)))[0]
        if hit is None:
            continue
        depth = gap + 0.12 * (-front * vertex.co.y - nape)
        vertex.co = Vector((x, hit.y + front * depth, z))
        moved.append(vertex)

    # Poids : ceux du corps recouvert, sans les bras (la mèche ne suit pas le bras)
    layer = mesh.verts.layers.deform.verify()
    body_layer = body_mesh.verts.layers.deform.verify()
    body_groups = {group.index: group.name for group in body.vertex_groups}
    hair_groups = {group.name: group.index for group in hair.vertex_groups}
    for vertex in moved:
        source = body_mesh.verts[nearest.find(vertex.co)[1]]
        weights = {body_groups[group]: weight for group, weight in source[body_layer].items()
                   if not body_groups[group].startswith(("upperarm", "lowerarm", "hand"))}
        if not weights:
            continue
        vertex[layer].clear()
        for name, weight in weights.items():
            if name not in hair_groups:
                hair_groups[name] = hair.vertex_groups.new(name=name).index
            vertex[layer][hair_groups[name]] = weight
    body_mesh.free()
    chosen = set(moved)

    def in_lock_moved(face):
        return all(vertex in chosen for vertex in face.verts)

    # Les nappes ramenées devant ont fait demi-tour : leurs faces sont retournées
    # pour regarder vers l'extérieur
    turned = [face for face in mesh.faces if in_lock_moved(face)]
    bmesh.ops.reverse_faces(mesh, faces=turned)
    mesh.normal_update()
    mesh.to_mesh(hair.data)
    mesh.free()
    # Les normales fournies avec la coiffure ne valent plus pour la forme modifiée
    if hair.data.has_custom_normals:
        with bpy.context.temp_override(object=hair, active_object=hair, selected_objects=[hair]):
            bpy.ops.mesh.customdata_custom_splitnormals_clear()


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
