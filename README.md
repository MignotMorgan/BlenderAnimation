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
- `build_character.py` : construit un personnage (corps MPFB + squelette Quaternius).
- `build_equipment.py` : ajoute les pièces d'équipement de `config/equipment.json` à un personnage construit.
- `render_sprites.py` : rend une animation en planches de sprites, une planche par couche (ombre, corps, chaque pièce d'équipement).
- `render_portrait.py` : rend des gros plans d'un personnage (visage, corps de face et de dos), pour contrôler.
- `config/characters.json` : la morphologie (curseurs généraux `macros` et réglages de détail `targets`), la taille, la peau et le visage des personnages.
- `src/blender_animation/` : le personnage (`character.py`), l'équipement (`equipment.py`), la scène (`scene.py`), les planches (`sheets.py`), l'aperçu (`preview.py`), le format (`sprite_format.py`).
- `sources/` : les ressources téléchargées (Quaternius, MPFB…). Hors de git.
- `characters/` : les personnages construits (.blend). Hors de git.
- `output/` : les images produites. Hors de git.

## Prérequis

- Blender 5.3, avec l'extension MPFB pour construire les personnages.
- L'archive gratuite de Quaternius (Universal Animation Library, Standard), décompressée
  dans `sources/quaternius/`.
- Le pack « system assets » de MakeHuman (CC0), décompressé dans `sources/makehuman/` :
  https://static.makehumancommunity.org/assets/assetpacks.html

## Construire un personnage

```
blender --background --python build_character.py -- --character homme --skeleton <UAL1_Standard.glb> --assets sources/makehuman
```

Le script crée le corps avec MPFB (réglages dans `config/characters.json`), lui ajoute
le visage et la peau du pack MakeHuman, adapte le squelette Quaternius à la pose et aux
articulations du corps, corrige les animations d'autant, puis enregistre `characters/<personnage>.blend` avec toutes les animations.
Il demande l'extension MPFB (Édition > Préférences > Obtenir des extensions).

## Ajouter l'équipement

```
blender --background --python build_equipment.py -- --character homme
```

Le script ouvre `characters/<personnage>.blend`, y ajoute les pièces décrites dans
`config/equipment.json` et l'enregistre. Il n'a pas besoin de MPFB. Chaque pièce devient
une couche au rendu : elle est rendue seule, le corps servant de cache.

## Rendre une animation

```
blender --background --python render_sprites.py -- --source <characters/homme.blend ou fichier.glb> --animation Walk_Loop --character mannequin
```

Sous Windows, `render_test.bat` lance ce rendu pour la marche du mannequin.

Options utiles : `--samples 64` (qualité), `--device GPU` (carte graphique),
`--only-direction south` (une seule direction, pour un essai rapide, dans un dossier
`<animation>_test_south` à part), `--layers fitted_tenue_ajustee` (quelques couches
seulement : les autres, déjà rendues, sont gardées).

Le résultat est dans `output/<personnage>/<animation>/` :

- `frames/` : les images de référence en 512 × 768, par couche et par direction ;
- `<personnage>_<couche>_<animation>_<taille>_<n>.png` : les planches, une ligne par
  direction, une colonne par image ;
- `<personnage>_<animation>.json` : la description lue par MapIso (images, rythme,
  couches, planches, débordements) ;
- `preview.html` : un aperçu animé, à ouvrir dans un navigateur.

## État du projet

Banc d'essai en cours (cahier des charges, § 10, jalon 2) : la marche du mannequin Quaternius est rendue en 8 directions. La marche habillée de l'homme et de la femme s'affiche dans MapIso (page d'essai, hors de ce dépôt).
