"""JSON description of an animation: loop, per-animation settings, partial renders."""

import json
from pathlib import Path

# Champs qui doivent être identiques pour mélanger d'anciennes et de nouvelles planches
GRID_FIELDS = ("frameCount", "framesPerSecond", "loop", "directions")
# Champs d'une taille livrée qui décrivent la case
CELL_FIELDS = ("frameWidth", "frameHeight", "tileSize", "feet")


def is_looping(animations, name, force_no_loop=False):
    """Dit si une animation tourne en boucle.

    Le nom se termine par « _Loop » dans la bibliothèque Quaternius, mais pas
    toujours (Sword_Idle) : config/animations.json (« loop ») a priorité.
    """
    if force_no_loop:
        return False
    return animations.get("loop", {}).get(name, name.endswith("_Loop"))


def output_folder(root, character, animation, only_direction=None):
    """Dossier de sortie. Un essai sur une direction a le sien : il ne remplace pas les planches complètes."""
    name = f"{animation}_test_{only_direction}" if only_direction else animation
    return Path(root) / character / name


def load_previous(path):
    path = Path(path)
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None


def check_compatible(previous, grid, cells):
    """Refuse un rendu partiel dont les images ne correspondent pas à celles déjà rendues.

    À appeler avant le rendu : des couches de cadence ou de cadre différents ne
    se superposeraient pas dans MapIso. grid donne les champs GRID_FIELDS,
    cells les champs CELL_FIELDS de chaque taille.
    """
    different = [field for field in GRID_FIELDS if previous.get(field) != grid[field]]
    before = {size: {field: data.get(field) for field in CELL_FIELDS} for size, data in previous["sizes"].items()}
    if before != cells:
        different.append("sizes")
    if different:
        raise SystemExit(f"The existing sheets do not match this render ({', '.join(different)}): "
                         "render every layer again, without --layers")


def merge_layers(previous, description, all_layers):
    """Ajoute à la description d'un rendu partiel les couches rendues auparavant.

    all_layers donne toutes les couches du personnage, dans l'ordre de dessin.
    Une couche dont la pièce n'existe plus n'est pas reprise.
    """
    rendered = set(description["layers"])
    kept = {layer for layer in previous["layers"] if layer in all_layers and layer not in rendered}
    layers = [layer for layer in all_layers if layer in rendered or layer in kept]

    def combine(new, old):
        return {layer: (new if layer in rendered else old)[layer] for layer in layers}

    sizes = {
        size: {**data, "sheets": combine(data["sheets"], previous["sizes"][size]["sheets"])}
        for size, data in description["sizes"].items()
    }
    return {**description, "layers": layers, "sizes": sizes,
            "overflow": combine(description["overflow"], previous["overflow"])}
