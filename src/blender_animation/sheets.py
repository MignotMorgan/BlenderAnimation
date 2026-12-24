"""Sprite sheets: assembly, resizing, overflow report. Uses Blender's bundled numpy."""

from pathlib import Path

import bpy
import numpy as np


def load_frame(path):
    """Lit un PNG et renvoie un tableau (hauteur, largeur, 4), ligne 0 en haut, valeurs de 0 à 1."""
    image = bpy.data.images.load(str(path), check_existing=False)
    try:
        width, height = image.size
        pixels = np.empty(width * height * 4, dtype=np.float32)
        image.pixels.foreach_get(pixels)
    finally:
        bpy.data.images.remove(image)
    # Blender range les lignes de bas en haut
    return pixels.reshape(height, width, 4)[::-1].copy()


def save_image(pixels, path):
    height, width, _ = pixels.shape
    image = bpy.data.images.new("sheet", width, height, alpha=True)
    try:
        image.pixels.foreach_set(np.ascontiguousarray(pixels[::-1]).ravel())
        image.filepath_raw = str(path)
        image.file_format = "PNG"
        image.save()
    finally:
        bpy.data.images.remove(image)


def downscale(pixels, factor):
    """Réduit l'image d'un facteur entier, par moyenne de blocs."""
    if factor == 1:
        return pixels
    height, width, _ = pixels.shape
    # Couleurs multipliées par l'alpha : sinon les pixels transparents
    # assombrissent le bord du personnage
    premultiplied = pixels.copy()
    premultiplied[..., :3] *= premultiplied[..., 3:4]
    blocks = premultiplied.reshape(height // factor, factor, width // factor, factor, 4).mean(axis=(1, 3))
    alpha = blocks[..., 3:4]
    blocks[..., :3] = np.divide(blocks[..., :3], alpha, out=np.zeros_like(blocks[..., :3]), where=alpha > 0)
    return blocks


def clean_shadow(pixels, opacity, threshold=0.03):
    """Nettoie une image d'ombre : noir pur, bruit retiré, opacité réglée."""
    alpha = pixels[..., 3]
    alpha[alpha < threshold] = 0.0
    pixels[..., :3] = 0.0
    pixels[..., 3] = alpha * opacity
    return pixels


def touches_border(pixels, threshold=0.02):
    """Renvoie les bords touchés par des pixels visibles : l'image est peut-être coupée."""
    alpha = pixels[..., 3]
    edges = {"top": alpha[0], "bottom": alpha[-1], "left": alpha[:, 0], "right": alpha[:, -1]}
    return [name for name, line in edges.items() if (line > threshold).any()]


def build_sheets(frames, size, max_sheet_size, path_pattern):
    """Assemble les planches d'une couche à une taille donnée.

    frames[direction][image] est une image de référence, « size » la largeur
    d'une case livrée (sa hauteur suit). Une ligne par
    direction, une colonne par image. Si la planche dépassait max_sheet_size
    en largeur, l'animation est répartie sur plusieurs planches.
    Renvoie la description de chaque planche écrite.
    """
    reference_height, reference_width = frames[0][0].shape[:2]
    factor = reference_width // size
    cell_height = reference_height // factor
    rows = len(frames)
    if rows * cell_height > max_sheet_size:
        raise ValueError(f"Sheet too tall: {rows} rows of {cell_height} pixels (maximum {max_sheet_size})")
    frame_count = len(frames[0])
    max_columns = max(1, max_sheet_size // size)
    sheets = []
    for index, first in enumerate(range(0, frame_count, max_columns)):
        columns = min(max_columns, frame_count - first)
        sheet = np.zeros((rows * cell_height, columns * size, 4), dtype=np.float32)
        for row in range(rows):
            for column in range(columns):
                frame = downscale(frames[row][first + column], factor)
                sheet[row * cell_height:(row + 1) * cell_height, column * size:(column + 1) * size] = frame
        path = Path(str(path_pattern).format(index=index))
        save_image(sheet, path)
        sheets.append({"file": path.name, "firstFrame": first, "columns": columns, "rows": rows})
    return sheets
