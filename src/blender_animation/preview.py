"""Standalone HTML preview of a rendered animation."""

import json

TEMPLATE = """<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="utf-8">
<title>__TITLE__</title>
<style>
  body { font-family: sans-serif; background: #2b2b2b; color: #eee; margin: 16px; }
  .grid { display: flex; flex-wrap: wrap; gap: 12px; }
  figure { margin: 0; text-align: center; }
  canvas { background: #5a6b4a; display: block; }
  label { margin-right: 16px; }
</style>
</head>
<body>
<h1>__TITLE__</h1>
<p>
  <label>Taille <select id="size"></select></label>
  <span id="layers"></span>
  <label><input type="checkbox" id="tile" checked> Case du sol</label>
  <label><input type="checkbox" id="frame"> Cadre</label>
</p>
<div class="grid" id="grid"></div>
<script>
// Description de l'animation, la même que dans le fichier JSON
const animation = __JSON__;

const sizeSelect = document.getElementById("size");
for (const size of Object.keys(animation.sizes)) sizeSelect.add(new Option(size + " px", size));

// Une case à cocher par couche, pour l'afficher ou la cacher
const layerNames = { shadow: "Ombre", body: "Corps" };
const layerBoxes = {};
for (const layer of animation.layers) {
    const label = document.createElement("label");
    const box = document.createElement("input");
    box.type = "checkbox";
    // Plusieurs ombres existent (corps nu, corps habillé) : seule la dernière est cochée
    const shadows = animation.layers.filter(name => name.startsWith("shadow"));
    box.checked = !layer.startsWith("shadow") || layer === shadows[shadows.length - 1];
    label.append(box, " " + (layerNames[layer] || layer));
    document.getElementById("layers").append(label);
    layerBoxes[layer] = box;
}

let canvases = [];
let images = {};

function load() {
    const size = animation.sizes[sizeSelect.value];
    images = {};
    for (const layer of animation.layers) {
        images[layer] = size.sheets[layer].map(sheet => {
            const image = new Image();
            image.src = sheet.file;
            return { image, sheet };
        });
    }
    const grid = document.getElementById("grid");
    grid.innerHTML = "";
    canvases = animation.directions.map(name => {
        const figure = document.createElement("figure");
        const canvas = document.createElement("canvas");
        canvas.width = size.frameWidth;
        canvas.height = size.frameHeight;
        figure.append(canvas, name);
        grid.append(figure);
        return canvas;
    });
}

function draw(time) {
    const size = animation.sizes[sizeSelect.value];
    const w = size.frameWidth, h = size.frameHeight;
    let frame = Math.floor(time / 1000 * animation.framesPerSecond);
    frame = animation.loop ? frame % animation.frameCount : Math.min(frame % (animation.frameCount + animation.framesPerSecond), animation.frameCount - 1);
    canvases.forEach((canvas, row) => {
        const context = canvas.getContext("2d");
        context.clearRect(0, 0, w, h);
        if (document.getElementById("tile").checked) {
            // Losange du sol : large d'une case, moitié moins haut, centré sur les pieds.
            // Dans un cadre agrandi (attaques), la case est plus petite que le cadre
            const t = size.tileSize;
            context.beginPath();
            context.moveTo(size.feet.x, size.feet.y - t / 4);
            context.lineTo(size.feet.x + t / 2, size.feet.y);
            context.lineTo(size.feet.x, size.feet.y + t / 4);
            context.lineTo(size.feet.x - t / 2, size.feet.y);
            context.closePath();
            context.fillStyle = "#6f8459";
            context.fill();
        }
        for (const layer of animation.layers) {
            if (!layerBoxes[layer].checked) continue;
            for (const { image, sheet } of images[layer]) {
                const column = frame - sheet.firstFrame;
                if (column < 0 || column >= sheet.columns || !image.complete) continue;
                context.drawImage(image, column * w, row * h, w, h, 0, 0, w, h);
            }
        }
        if (document.getElementById("frame").checked) {
            context.strokeStyle = "#ff0";
            context.strokeRect(0.5, 0.5, w - 1, h - 1);
        }
    });
    requestAnimationFrame(draw);
}

sizeSelect.onchange = load;
load();
requestAnimationFrame(draw);
</script>
</body>
</html>
"""


def write_preview(description, path):
    title = f"{description['character']} : {description['name']}"
    html = TEMPLATE.replace("__TITLE__", title).replace("__JSON__", json.dumps(description, indent=2))
    path.write_text(html, encoding="utf-8")
