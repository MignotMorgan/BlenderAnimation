"""Sprite format shared by every step of the pipeline."""

import json
import math
from dataclasses import dataclass, replace
from pathlib import Path

# Fichier de configuration par défaut, à la racine du projet
DEFAULT_CONFIG = Path(__file__).resolve().parents[2] / "config" / "sprite_format.json"


@dataclass(frozen=True)
class SpriteFormat:
    """Format des sprites, lu depuis config/sprite_format.json (cahier des charges, § 6)."""

    # Cadre d'une image, en pixels, et position des pieds dans ce cadre
    frame_width: int
    frame_height: int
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
    # Agrandissement du cadre : 1 pour le cadre normal (voir enlarged)
    frame_scale: float = 1.0

    @classmethod
    def load(cls, path=DEFAULT_CONFIG):
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        # Règle du rectangle de MapIso, pour une entité d'une case de large et de
        # « cubes » cubes de haut : largeur / hauteur = 2 / (cubes + 1), pieds au
        # centre du losange du sol, un quart de largeur au-dessus du bas
        width, cubes = data["frameWidth"], data["entityHeightCubes"]
        height = width * (cubes + 1) // 2
        return cls(
            frame_width=width,
            frame_height=height,
            feet_x=width // 2,
            feet_y=height - width // 4,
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

    def enlarged(self, scale):
        """Le même format dans un cadre plus grand, pour les gestes amples (attaques).

        Le personnage garde exactement sa taille en pixels : seul le cadre
        grandit, de la même marge de chaque côté. Les pieds restent donc au
        même endroit par rapport au centre, et les tailles livrées grandissent
        dans le même rapport (cahier des charges, § 6.5).
        """
        if scale == 1.0:
            return self
        frame_width = round(self.frame_width * scale)
        sizes = tuple(round(size * scale) for size in self.delivered_sizes)
        margin = (frame_width - self.frame_width) // 2
        frame_height = self.frame_height + 2 * margin
        if any(frame_width % size or frame_height % (frame_width // size) for size in sizes):
            raise ValueError(f"Frame scale {scale}: delivered sizes {sizes} do not divide "
                             f"the frame {frame_width} x {frame_height}")
        return replace(self, frame_width=frame_width, frame_height=frame_height, feet_x=self.feet_x + margin, feet_y=self.feet_y + margin,
                       delivered_sizes=sizes, frame_scale=scale)

    def tile_pixels(self):
        # Largeur à l'image d'une case du sol, dans le cadre de référence
        return round(self.frame_width / self.frame_scale)

    def pixels_per_meter(self):
        # La diagonale du sol (côté × √2) occupe toute la largeur du cadre normal
        return self.tile_pixels() / (self.tile_size_meters * math.sqrt(2))

    def ortho_scale(self):
        # Largeur visible par la caméra orthographique, en mètres
        return self.tile_size_meters * math.sqrt(2) * self.frame_scale

    def reference_box_height_meters(self):
        # Hauteur de la boîte qui se projette en carré (√(2/3) × côté)
        return self.tile_size_meters * self.reference_box_height_ratio

    def camera_target_height(self):
        # Hauteur, au-dessus des pieds, du point visé au centre de l'image. En vue
        # inclinée, un mètre de hauteur se projette sur cos(élévation) mètre
        pixels = self.feet_y - self.frame_height / 2
        return pixels / (self.pixels_per_meter() * math.cos(math.radians(self.camera_elevation_degrees)))

    def cell(self, size):
        """Case d'une planche livrée, « size » étant sa largeur : cadre, case du sol et pieds, en pixels."""
        factor = self.frame_width // size
        return {
            "frameWidth": size,
            "frameHeight": self.frame_height // factor,
            "tileSize": round(self.tile_pixels() / factor),
            "feet": {"x": round(self.feet_x / factor), "y": round(self.feet_y / factor)},
        }

    def max_frames_per_row(self, size):
        # Nombre d'images qui tiennent sur une ligne sans dépasser la limite des navigateurs
        return self.max_sheet_size // size
