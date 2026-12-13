# Blender Animation

Un outil qui fabrique, avec Blender, les sprites 2D de personnages animés en
isométrie. Il ne fait que produire des images : [MapIso](https://github.com/MignotMorgan/MapIso)
les affiche. Les deux outils ne partagent qu'un contrat d'échange (planches PNG et
JSON), décrit au § 6.5 du cahier des charges.

## Documents

- [Cahier des charges](docs/cahier-des-charges.md) : ce que l'outil doit faire, et pourquoi.
- [Compte rendu](docs/compte-rendu.md) : journal d'évolution, décisions, choses à faire.
- [Registre des licences](docs/licences.md) : l'origine et la licence de chaque ressource.

## Organisation

- `config/sprite_format.json` : le format des sprites (cadre, échelle, caméra, tailles, directions).
- `render_sprites.py` : le script à lancer.
- `src/blender_animation/` : la scène (`scene.py`), les planches (`sheets.py`), l'aperçu (`preview.py`), le format (`sprite_format.py`).
- `sources/` : les ressources téléchargées (Quaternius, MPFB…). Hors de git.
- `output/` : les images produites. Hors de git.

## Prérequis

- Blender 5.3.
- L'archive gratuite de Quaternius (Universal Animation Library, Standard), décompressée
  dans `sources/quaternius/`.

## Rendre une animation

```
blender --background --python render_sprites.py -- --source <fichier.glb> --animation Walk_Loop --character mannequin
```

Sous Windows, `render_test.bat` lance ce rendu pour la marche du mannequin.

Options utiles : `--samples 64` (qualité), `--device GPU` (carte graphique),
`--only-direction south` (une seule direction, pour un essai rapide).

Le résultat est dans `output/<personnage>/<animation>/` :

- `frames/` : les images de référence en 512 × 512, par couche et par direction ;
- `<personnage>_<couche>_<animation>_<taille>_<n>.png` : les planches, une ligne par
  direction, une colonne par image ;
- `<personnage>_<animation>.json` : la description lue par MapIso (images, rythme,
  couches, planches, débordements) ;
- `preview.html` : un aperçu animé, à ouvrir dans un navigateur.

## État du projet

Banc d'essai en cours (cahier des charges, § 10, jalon 2) : la marche du mannequin Quaternius est rendue en 8 directions. Reste à l'afficher dans MapIso et à choisir le style.
