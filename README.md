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
- `src/blender_animation/` : le code Python lancé par Blender.
- `sources/` : les ressources téléchargées (Quaternius, MPFB…). Hors de git.
- `output/` : les images produites. Hors de git.

## Prérequis

- Blender 5.3.

## État du projet

Cadrage terminé. Prochaine étape : le banc d'essai (cahier des charges, § 10, jalon 2).
