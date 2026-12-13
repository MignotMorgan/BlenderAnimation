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


def _smooth_step(low, high, value):
    amount = min(1.0, max(0.0, (value - low) / (high - low)))
    return amount * amount * (3.0 - 2.0 * amount)


def _islands(vertices):
    """Numéro de nappe de chaque sommet : les sommets reliés entre eux ont le même."""
    chosen = set(vertices)
    numbers = {}
    for vertex in vertices:
        if vertex in numbers:
            continue
        number = len(set(numbers.values()))
        stack = [vertex]
        numbers[vertex] = number
        while stack:
            current = stack.pop()
            for edge in current.link_edges:
                other = edge.other_vert(current)
                if other in chosen and other not in numbers:
                    numbers[other] = number
                    stack.append(other)
    return numbers


def drape_front_locks(hair, body, skeleton, locks):
    """Ramène les côtés d'une chevelure longue vers l'avant, sur la poitrine.

    Les coiffures du pack tombent entièrement dans le dos. De chaque côté, la
    bande extérieure de la chevelure (au-delà de « splitMeters » de l'axe) est
    copiée sous l'oreille, et la copie suit un nouveau tracé : elle longe le cou,
    passe devant l'épaule et descend sur le sein. « lengthMeters » est la
    longueur de la mèche sous l'oreille, « widthMeters » sa largeur,
    « waveMeters » l'ampleur de ses ondulations. Chaque nappe de la coiffure
    devient un brin un peu différent des autres (longueur, ondulation). Les
    sommets déplacés prennent les poids du corps qu'ils recouvrent : la mèche
    suit le buste dans les animations.
    """
    split = locks["splitMeters"]
    length = locks["lengthMeters"]
    width = locks["widthMeters"]
    wave = locks.get("waveMeters", 0.006)
    gap = locks.get("offsetMeters", 0.008)
    bones = skeleton.data.bones
    toes = bones["ball_l"].head_local - bones["foot_l"].head_local
    front = 1.0 if toes.y > 0.0 else -1.0
    # La mèche se détache à la hauteur de l'oreille
    top = bones["Head"].head_local.z + 0.02

    mesh = bmesh.new()
    mesh.from_mesh(hair.data)
    low = min(vertex.co.z for vertex in mesh.verts)
    outer = max(abs(vertex.co.x) for vertex in mesh.verts)
    # Coupe la chevelure le long de la limite de la bande
    for side in (-1.0, 1.0):
        geometry = list(mesh.verts) + list(mesh.edges) + list(mesh.faces)
        bmesh.ops.bisect_plane(mesh, geom=geometry, plane_co=Vector((side * split, 0.0, 0.0)),
                               plane_no=Vector((1.0, 0.0, 0.0)), dist=1e-5)
    # La bande est copiée : la chevelure du dos reste entière, vue de dos comme de profil
    band = [face for face in mesh.faces
            if abs(face.calc_center_median().x) > split and all(vertex.co.z < top for vertex in face.verts)]
    copy = bmesh.ops.duplicate(mesh, geom=band)["geom"]
    candidates = [element for element in copy if isinstance(element, bmesh.types.BMVert)]

    body_mesh = bmesh.new()
    body_mesh.from_mesh(body.data)
    body_mesh.verts.ensure_lookup_table()
    surface = BVHTree.FromBMesh(body_mesh)
    nearest = KDTree(len(body_mesh.verts))
    for vertex in body_mesh.verts:
        nearest.insert(vertex.co, vertex.index)
    nearest.balance()

    def chest(x, z):
        """Profondeur du devant du corps en (x, z), ou None hors du corps."""
        hit = surface.ray_cast(Vector((x, front * 1.0, z)), Vector((0.0, -front, 0.0)))[0]
        return None if hit is None else hit.y

    def center(along):
        """Axe de la mèche, vu de face : elle se rapproche un peu du milieu en descendant."""
        return 0.1 - 0.015 * along

    if not candidates:
        mesh.free()
        body_mesh.free()
        return
    # Au-dessus de l'épaule, la mèche n'a pas de corps derrière elle : sa
    # profondeur va en ligne droite de l'oreille au premier point de la clavicule
    ear = sorted(-front * vertex.co.y for vertex in candidates if vertex.co.z > top - 0.03)
    ear_depth = -front * ear[len(ear) // 2] if ear else 0.0
    shoulder = None
    for step in range(200):
        along = step / 200.0
        depth = chest(center(along), top - along * length)
        if depth is not None:
            shoulder = (along, depth + front * gap)
            break

    def beside_neck(along):
        if shoulder is None or along >= shoulder[0]:
            return None if shoulder is None else shoulder[1]
        return ear_depth + (shoulder[1] - ear_depth) * along / shoulder[0]

    # Les nappes superposées gardent leur écart, et chacune devient un brin
    nape = min(-front * vertex.co.y for vertex in candidates)
    strands = _islands(candidates)
    moved = {}
    for vertex in candidates:
        side = 1.0 if vertex.co.x > 0.0 else -1.0
        across = (abs(vertex.co.x) - split) / (outer - split)
        along = (top - vertex.co.z) / (top - low)
        strand = strands[vertex]
        # Chaque brin a sa longueur, son décalage et sa phase d'ondulation
        shorter = 1.0 - 0.04 * (strand * 7 % 5)
        shift = 0.004 * ((strand * 5 % 7) - 3)
        ripple = wave * math.sin(along * 5.0 * math.pi + strand * 1.7) * _smooth_step(0.15, 0.4, along)
        thin = 1.0 - 0.75 * along ** 1.5
        x = side * (center(along) + shift * along + ripple + (across - 0.5) * width * thin)
        z = top - along * length * shorter
        depth = chest(x, z)
        if depth is None:
            depth = beside_neck(along)
            if depth is None:
                continue
        else:
            depth += front * gap
        depth += front * 0.12 * (-front * vertex.co.y - nape)
        amount = _smooth_step(0.0, 0.3, along)
        vertex.co = vertex.co.lerp(Vector((x, depth, z)), amount)
        moved[vertex] = amount
    # Près du cou et de l'épaule, la mèche reste à la surface du corps
    for vertex in moved:
        point, normal, _, distance = surface.find_nearest(vertex.co)
        if (vertex.co - point).dot(normal) < 0.0 or distance < gap * 0.5:
            vertex.co = point + normal * gap

    # Poids : ceux du corps recouvert, sans les bras (la mèche ne suit pas le bras)
    layer = mesh.verts.layers.deform.verify()
    body_layer = body_mesh.verts.layers.deform.verify()
    body_groups = {group.index: group.name for group in body.vertex_groups}
    hair_groups = {group.name: group.index for group in hair.vertex_groups}
    for vertex, amount in moved.items():
        if amount < 0.5:
            continue
        source = body_mesh.verts[nearest.find(vertex.co)[1]]
        weights = {body_groups[group]: weight for group, weight in source[body_layer].items()
                   if not body_groups[group].startswith(("upperarm", "lowerarm", "hand"))}
        if vertex.co.z > bones["neck_01"].head_local.z:
            # Le long du cou, la mèche suit la tête
            weights = {"Head": 1.0}
        if not weights:
            continue
        vertex[layer].clear()
        for name, weight in weights.items():
            if name not in hair_groups:
                hair_groups[name] = hair.vertex_groups.new(name=name).index
            vertex[layer][hair_groups[name]] = weight
    body_mesh.free()
    chosen = {vertex for vertex, amount in moved.items() if amount > 0.5}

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
