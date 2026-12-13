"""Sprite format shared by every step of the pipeline."""

import json
import math
from dataclasses import dataclass
from pathlib import Path

# Fichier de configuration par défaut, à la racine du projet
DEFAULT_CONFIG = Path(__file__).resolve().parents[2] / "config" / "sprite_format.json"


@dataclass(frozen=True)
class SpriteFormat:
    """Format des sprites, lu depuis config/sprite_format.json (cahier des charges, § 6)."""

    frame_size: int
    feet_x: int
    feet_y: int
    tile_size_meters: float
    reference_box_height_ratio: float
    camera_elevation_degrees: float
    camera_azimuth_degrees: float
    delivered_sizes: tuple
    max_sheet_size: int
    frames_per_second: int
    directions: tuple
    shadow_layer: bool
    shadow_opacity: float

    @classmethod
    def load(cls, path=DEFAULT_CONFIG):
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        return cls(
            frame_size=data["frameSize"],
            feet_x=data["feet"]["x"],
            feet_y=data["feet"]["y"],
            tile_size_meters=data["tileSizeMeters"],
            reference_box_height_ratio=data["referenceBoxHeightRatio"],
            camera_elevation_degrees=data["camera"]["elevationDegrees"],
            camera_azimuth_degrees=data["camera"]["azimuthDegrees"],
            delivered_sizes=tuple(data["deliveredSizes"]),
            max_sheet_size=data["maxSheetSize"],
            frames_per_second=data["framesPerSecond"],
            directions=tuple(data["directions"]),
            shadow_layer=data["shadowLayer"],
            shadow_opacity=data["shadowOpacity"],
        )

    def pixels_per_meter(self):
        # La diagonale du sol (côté × √2) occupe toute la largeur de l'image
        return self.frame_size / (self.tile_size_meters * math.sqrt(2))

    def ortho_scale(self):
        # Largeur visible par la caméra orthographique, en mètres
        return self.tile_size_meters * math.sqrt(2)

    def reference_box_height_meters(self):
        # Hauteur de la boîte qui se projette en carré (√(2/3) × côté)
        return self.tile_size_meters * self.reference_box_height_ratio

    def max_frames_per_row(self, size):
        # Nombre d'images qui tiennent sur une ligne sans dépasser la limite des navigateurs
        return self.max_sheet_size // size
