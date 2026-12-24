# Cahier des charges : Blender Animation, générateur de sprites isométriques

- **Version** : 0.13, 24 décembre 2026
- **Statut** : en cours de cadrage. Les sections marquées « À décider » attendent une réponse.
- **Journal et liste à faire** : voir `compte-rendu.md` dans le même dossier.

---

## 1. Objet

**Blender Animation** est un outil, basé sur Blender, qui **fabrique des sprites 2D** de personnages animés en isométrie. Il ne fait que produire des images. **MapIso** (`C:\Moteur Iso`) ne fait que les afficher. Il n'y a pas de 3D en temps réel dans le moteur.

Les deux outils sont indépendants : ils ne partagent qu'un **contrat d'échange** (planches PNG et JSON, § 6.5). L'outil peut donc servir à d'autres moteurs, et MapIso ne dépend ni de Blender ni de la 3D.

Attention : cette indépendance vaut pour l'architecture, pas pour les licences. Une licence s'applique au **contenu** utilisé pour fabriquer les images, quel que soit le moteur qui les affiche (voir § 7.1).

Pourquoi ce choix : MapIso dessine déjà des planches à couches, en 8 directions, sur un canvas. Rendre en 2D garde le moteur léger, compatible avec le navigateur, et permet un rendu de haute qualité calculé une seule fois.

## 2. Contexte existant

| Élément | État au 12 décembre 2026 |
|---|---|
| MapIso | Moteur iso en JavaScript, sans dépendance. Modèle testé, vue en cours d'assainissement (voir le rapport d'analyse dans `C:\Moteur Iso\Compte-rendu\compte-rendu.md`). |
| Control | Bibliothèque d'interface sur canvas, utilisée par MapIso. |
| Animation dans MapIso | `AnimListDirection` empile des couches (corps, vêtements, chaussures, cheveux) qui partagent la même grille : une ligne par direction, une colonne par image. |
| Règle du rectangle | Décidée le 12 décembre 2026 : pas de point d'ancrage, les images s'adaptent au rectangle calculé par le moteur (voir § 6.3). |

## 3. Exigences générales

| N° | Exigence | Source |
|---|---|---|
| G1 | Le projet est **commercial** : toute ressource livrée doit avoir une licence qui autorise l'usage commercial. | Porteur de projet |
| G2 | Deux personnages de base : **un homme et une femme**. | Porteur de projet |
| G3 | Les personnages de base sont **nus** ; tout le reste (vêtements, cheveux, équipement) est une couche à part. | Porteur de projet |
| G4 | On doit pouvoir **ajouter des animations** à tout moment, sans refaire les personnages. | Porteur de projet |
| G5 | L'équipement est défini **pas à pas** par le porteur de projet ; chaque demande est notée au § 8. | Porteur de projet |
| G6 | Les planches respectent la règle du rectangle et la disposition des couches de MapIso. | Décision du 12/12/2026 |
| G7 | Code en anglais, commentaires en français. | Porteur de projet |
| G8 | **Le produit vendu est le moteur de jeu MapIso.** Tout contenu livré avec lui (personnages et animations de démonstration) doit donc avoir une licence qui autorise la **redistribution**, pas seulement l'usage dans un jeu. | Réponse du 13/12/2026 |
| G9 | Plateformes : **web et Steam** pour l'instant. Steam suppose d'emballer MapIso en application de bureau (Electron, Tauri ou équivalent, à choisir). Le web reste la contrainte la plus forte (mémoire, taille des planches). | Réponse du 13/12/2026 |
| G10 | Environnement : **Blender 5.3**. MPFB 2.0.17 déclare « Blender 4.2 et plus récent » et a reçu des correctifs pour Blender 5 (versions 2.0.12 et 2.0.14) ; la compatibilité avec 5.3 est à confirmer au banc d'essai. | Réponse du 13/12/2026 |

## 4. Choix du personnage de base (homme et femme)

### 4.1 Ce qu'on attend du personnage

- Un corps humain crédible, homme et femme, **sans vêtements**.
- Un **squelette** (rig) prêt pour l'animation, **le même pour l'homme et la femme**, pour qu'une seule bibliothèque d'animations serve aux deux.
- Une **licence** compatible avec la vente (G1).
- Un moyen d'**ajuster des vêtements** sur le corps, puisque l'équipement viendra ensuite.

### 4.2 Options comparées

| Option | Avantages | Inconvénients | Licence |
|---|---|---|---|
| **A. MPFB 2 (MakeHuman dans Blender)** | Homme et femme réglables par curseurs (âge, poids, musculature, proportions). Squelette automatique, plusieurs rigs au choix. Bibliothèque de vêtements, cheveux et matériaux qui s'ajustent au corps. Gratuit, s'installe depuis le site des extensions Blender. | Style réaliste « générique » par défaut : il faudra travailler les matériaux pour un rendu distinctif. Certaines ressources communautaires ne sont pas en CC0 : vérifier chacune. | Modèles exportés et ressources de base en **CC0** (usage commercial libre, sans mention). L'add-on lui-même est sous GPL, ce qui ne touche pas les images produites. |
| **B. Mannequins Mixamo (X Bot, Y Bot)** | Prêts tout de suite, avec squelette et des milliers d'animations directement compatibles. | Ce sont des mannequins robotiques, pas des humains : inutilisables comme personnages finaux. Dépend d'un service Adobe qui a déjà connu des pannes. | Usage commercial libre de droits dans les jeux, selon la FAQ Adobe. |
| **C. Human Base Meshes du Blender Studio** | Maillages très propres (quads), réalistes ou stylisés, homme et femme. | **Pas de squelette** : il faut tout rigger (Rigify) et peindre les poids. Pas de système de vêtements. | **CC0**. |
| **D. Personnage acheté (Fab, CGTrader, Sketchfab…)** | Qualité et style variés, parfois déjà riggés. | Souvent habillés, rarement en version nue. Licence différente pour chaque modèle. Coût. | Variable : à vérifier modèle par modèle. |
| **E. DAZ 3D ou Character Creator** | Très haute qualité, nombreux vêtements. | Une licence spécifique et payante est exigée pour un usage dans un jeu (à vérifier au moment de l'achat). Modèles lourds, pipeline complexe. | Restrictive pour le jeu vidéo. |
| **F. Personnage sur mesure (sculpté ou commandé)** | Identité visuelle unique, contrôle total. | Le plus long et le plus cher. | À toi, si le contrat de commande le prévoit. |

### 4.3 Recommandation

**Option A, MPFB 2** (validée le 13/12/2026), pour l'homme et la femme, avec les **animations Quaternius UAL 1 et 2** (§ 5, décision du 12/12/2026).

Raisons :
1. C'est la seule option qui coche à la fois « nu », « homme et femme », « riggé », « vêtements ajustables » et « CC0 ».
2. Les curseurs permettent plus tard d'autres silhouettes (PNJ maigre, costaud, âgé) sans nouveau modèle.
3. Rien n'est payé ni verrouillé : si le style ne convient pas, on bascule vers l'option D ou F en gardant le même pipeline.

Le mannequin fourni avec Quaternius UAL peut servir aux **essais** du pipeline, avant que les personnages MPFB soient prêts.

**Visage et peau** (13 décembre 2026) : yeux, sourcils, cils, dents, langue et texture de peau viennent du pack officiel « system assets » de MakeHuman (CC0, registre des licences). Le corps reste lissé : tétons effacés de la texture, relief des tétons et de l'entrejambe aplani. Les cheveux ne font pas partie du corps de base : ce sont une couche d'équipement (§ 8).

**Style des personnages** (décision du 13 décembre 2026) : **pas de style particulier**. Le rendu reste neutre : éclairage simple, couleurs des matériaux, sans contours ni réduction en pixels.

**Nudité (décision du 13 décembre 2026)** : le corps de base est **nu et lissé** : rien entre les jambes, et la poitrine de la femme sans tétons. Comme le produit vendu est un moteur et non un jeu, la classification d'âge (PEGI, ESRB) concerne surtout les jeux de tes clients ; elle reste à surveiller pour la page Steam et les démonstrations.

## 5. Animations

### 5.1 Exigences

- Ajouter une animation = déposer un fichier et relancer le rendu, sans retoucher les personnages (G4).
- Une animation sert à l'homme et à la femme (même squelette).
- Chaque animation est rendue dans les 8 directions.

### 5.2 Décision du 12 décembre 2026 : Quaternius Universal Animation Library 1 et 2

Le porteur de projet choisit **la qualité** : les animations viennent de **Quaternius UAL 1 et 2** (plus de 250 animations au total).

| Critère | Mixamo (écarté comme source principale) | Quaternius UAL 1 + 2 (retenu) |
|---|---|---|
| Nombre | Plus de 2 000 | Environ 250 |
| Qualité | Inégale (captures de mouvement, glissements, boucles imparfaites) | Homogène, boucles propres, pensées pour le jeu |
| Licence | Libre de droits dans un jeu, conditions Adobe ; redistribution des fichiers non garantie | **CC0** : aucune condition, redistribution permise |
| Accès | Gratuit, compte Adobe, service déjà tombé en panne | Partie gratuite ; ensemble complet et fichier `.blend` source dans la version payante |

Conséquences :
- **Acheter la version « Source »** de UAL 1 et de UAL 2 : elle contient toutes les animations et le squelette dans un fichier `.blend` modifiable. La version gratuite n'en contient qu'une partie (environ 70 % pour UAL 2).
- Le CC0 permet aussi de livrer les animations avec le moteur ou l'outil, si c'est ce qui est vendu.
- Mixamo reste possible **en complément**, pour une animation absente de UAL, par transfert (retargeting) sur le squelette Quaternius, en respectant les conditions d'Adobe.
- Les autres sources (animations faites main, capture de mouvement) restent possibles, de la même façon.

### 5.3 Proposition technique

- **Le squelette commun est celui de Quaternius UAL.** Les corps MPFB de l'homme et de la femme sont attachés à ce squelette (poids de peau transférés), au lieu d'utiliser le rig MPFB ou le rig automatique de Mixamo. Ainsi, toutes les animations UAL s'appliquent directement aux deux personnages, sans conversion.
- **Réalisé le 13 décembre 2026** (`build_character.py`) : le squelette est ajusté à chaque personnage. Le corps garde sa pose de repos ; les os du squelette tournent pour suivre ses bras et ses jambes, et leurs articulations sont déplacées sur celles du corps, en gardant le nom de chaque os. Les animations sont corrigées de cette rotation ; elles ne gardent que les rotations, plus le déplacement du bassin, mis à l'échelle des jambes. Une animation sert ainsi à l'homme et à la femme.
- Le squelette contenu dans la version gratuite (fichier GLB) suffit : la version « Source » n'est utile que pour obtenir toutes les animations.
- Chaque animation est rangée dans une **bibliothèque** (un fichier par animation), avec : nom, nombre d'images, durée, boucle ou non, « sur place » (in place) obligatoire, car c'est le moteur qui déplace le personnage.

## 6. Production des planches (pipeline Blender)

### 6.1 Étapes

1. Charger le personnage (homme ou femme) et les couches demandées.
2. Appliquer l'animation.
3. Pour chaque direction (8, tous les 45°), rendre chaque image avec une caméra **orthographique** isométrique.
4. Rendre **chaque couche séparément**, sur fond transparent, les autres couches servant de cache (« holdout ») : ainsi, le dos d'une cape caché par le corps n'apparaît pas.
5. Assembler une planche par couche et par animation (lignes = directions, colonnes = images), avec un fichier JSON de description lisible par MapIso.
6. Tout cela par un **script Python lancé en ligne de commande** (`blender --background`), pour rendre des lots entiers sans surveillance.

### 6.2 Cadre : 512 × 768, un personnage d'une case et de deux cubes de haut

Décision du 24 décembre 2026 (porteur de projet) : **chaque image fait 512 × 768 pixels (2:3)**. C'est le rectangle que MapIso donne à un personnage : une entité d'une case de large et de deux cubes de haut. Elle remplace la décision du 12 décembre (512 × 512, un cube) : l'essai dans MapIso a montré qu'une image carrée y serait étirée de 50 % en hauteur.

- Les **pieds sont au centre du losange du sol, à x = 256, y = 640** (§ 6.3).
- Le losange du sol fait 512 × 256 pixels (rapport 2:1). Un cube de MapIso fait 256 pixels de haut.
- L'échelle ne change pas : le personnage a la même taille en pixels qu'avant, il gagne 256 pixels de place au-dessus de lui.
- `config/sprite_format.json` donne la largeur (`frameWidth`) et la hauteur de l'entité en cubes (`entityHeightCubes`) ; la hauteur de l'image et les pieds en sont calculés.

### 6.3 Caméra et boîte de référence

- Caméra **orthographique**, à **30° au-dessus de l'horizon** (60° par rapport à la verticale), tournée de 45° autour de l'axe vertical : c'est l'angle qui donne exactement le losange 2:1.
- Sous cet angle, un vrai cube paraît 11 % plus haut que large (512 × 569). La **boîte de référence** dans Blender a donc une **hauteur de 0,816 × le côté** (√(2/3)) : c'est le « cube » de MapIso, légèrement écrasé, comme dans tous les jeux isométriques en 2:1.
- Le script calcule le cadrage à partir de ces valeurs : aucun réglage à l'œil.

Rappel de la règle du rectangle, pour une entité de `width` cases de large et `height` cases de haut : largeur ÷ hauteur de la case = `2 × width` ÷ `(height + width)` ; pieds à `(height + width ÷ 2) ÷ (height + width)` de la hauteur. Toutes les couches ont la même grille et le même placement, sur fond transparent.

### 6.4 Échelle et débordements

- **Une case mesure 1,65 m de côté.** Un homme de 1,80 m a alors la tête vers y = 300 : environ 300 pixels de marge pour les cheveux, un casque, un saut ou une arme levée.
- **Même échelle pour tous les personnages** : la femme (1,70 m) paraît plus petite que l'homme. On n'agrandit jamais un personnage pour remplir son cadre.
- **Ce qui dépasse du cadre est coupé** (épée levée, bras tendu, cape, saut). L'outil **signale automatiquement** chaque image dont des pixels touchent le bord. On décide ensuite au cas par cas : garder, remplacer l'animation, ou revoir l'échelle.
- **Cadre agrandi pour les gestes amples** (décidé le 14 décembre 2026). Une animation qui déborde, comme une attaque à l'épée, peut être rendue dans un cadre plus grand : `config/animations.json` lui donne un facteur (`frameScale`, par exemple 1,5). Le personnage garde exactement sa taille en pixels ; seul le cadre grandit, de la même marge de chaque côté. Avec 1,5 : référence 768 × 1024, planches livrées larges de 384 et 192, pieds en (384, 768). Le JSON de l'animation donne pour chaque taille le cadre (`frameWidth`, `frameHeight`), les pieds (`feet`) et la largeur d'une case (`tileSize`, inchangée). **Point ouvert** : ce cadre ne suit pas la règle du rectangle, et MapIso ne l'affiche pas correctement. MapIso n'étant jamais modifié (décision du 24 décembre 2026), la solution est à trouver dans Blender Animation. Il reste nécessaire : dans le cadre normal en 2:3, l'épée de la femme sort encore sur les côtés dans 19 images de l'attaque sur 152.

### 6.5 Contrat d'échange avec MapIso

**Tailles**
- **Référence : 512 × 768**, archivée image par image (PNG). Qualité maximale, réutilisable.
- **Cases livrées à MapIso : 256 × 384** par défaut, et **128 × 192** (zoom arrière, mobile).
- Aucune planche ne dépasse **4 096 pixels** de côté, limite courante des navigateurs. En 256, cela permet 16 images par animation ; au-delà, l'animation est répartie sur plusieurs planches.

**Planches**
- Une planche par **personnage**, **couche** et **animation**, nommée `<personnage>_<couche>_<animation>_<taille>_<n>.png`, par exemple `homme_body_Walk_Loop_256_0.png`. La taille est la largeur d'une case.
- **8 lignes**, une par direction, dans l'ordre par défaut de MapIso : sud-est, sud, sud-ouest, ouest, nord-ouest, nord, nord-est, est.
- **Une colonne par image**, fond transparent.

**Description JSON** (un fichier par animation) : nom, personnage, nombre d'images, images par seconde, boucle ou non, taille des cases, liste des couches et de leurs fichiers, liste des planches par taille.

Tant que ce contrat est respecté, l'outil et MapIso évoluent chacun de leur côté.

### 6.6 Rythme

- **12 images par seconde** par défaut. Les animations de Quaternius (30 ou 60 images par seconde) sont échantillonnées à ce rythme. Le poids est divisé par 2,5 à 5, et le rendu reste fluide en isométrie.
- Réglable par animation (par exemple 8 pour une attente lente), dans `config/animations.json`, clé `framesPerSecond`.
- **Boucle** : une animation tourne en boucle si son nom se termine par `_Loop`. Pour les autres noms, la clé `loop` de `config/animations.json` le précise (`Sword_Idle` est une boucle).

### 6.7 Ombre

- **Couche séparée, rendue par Blender** (« shadow catcher ») : elle suit la vraie forme du personnage.
- Séparée pour que MapIso puisse la désactiver, ou la dessiner sous les autres entités.

## 7. Licences

### 7.1 Règles

- **Images temporaires** : toutes les images actuelles du projet sont des essais. Elles seront remplacées par celles de Blender Animation et ne seront **jamais livrées** avec MapIso.

- Chaque ressource livrée a sa licence notée dans un **registre des licences** (fichier à créer dans le dépôt).
- Seules les ressources qui autorisent l'usage commercial peuvent être livrées.
- Une licence s'applique au contenu, pas au moteur d'affichage : par exemple, les animations du Game Animation Sample d'Epic, réservées aux produits Unreal Engine, ne peuvent pas être rendues en sprites dans Blender, même si le joueur ne voit que des images.
- Les images produites par Blender t'appartiennent. La GPL de Blender ne touche que le logiciel et le code qui utilise son API, s'il est distribué ; un script gardé pour l'usage interne n'est pas concerné.

### 7.2 Inventaire des ressources présentes (vérifié le 12 décembre 2026)

| Ressource | Origine | Usage commercial | Remarque |
|---|---|---|---|
| `Images/SBS - Isometric Overworld Pack - Large` | Screaming Brain Studios | ✅ Oui (CC0) | Licence incluse dans le dossier. |
| `Images/PVGames_Infernus_Free` | Pioneer Valley Games | ✅ Oui, dans un jeu | **Interdit de redistribuer les ressources**, même retouchées. Utilisables dans un jeu vendu, mais **pas** dans un moteur ou une démo distribués avec ses fichiers sources. |
| `Images/2hIdle5` (GreatSwordKnight) | hormelz (itch.io) | ✅ Oui (CC0 selon la page) | Le pack « Premium » est vendu à part. |
| `Images/UPDATE_x180p_Spritesheets` | engvee, « Prototyping Hero » (itch.io) | ❌ **Non** | Gratuit pour le prototypage et l'usage non commercial seulement. À remplacer avant toute sortie. |
| `Images/Assembled_Shadow_Optimized_Spritesheets` | engvee (créature, pack non identifié) | ⚠️ Inconnu | Retrouver la page exacte du pack. À considérer non commercial d'ici là. |
| `Images/mixamo_dummy_v1` | Inconnue | ⚠️ Inconnu | Source à retrouver. À considérer non utilisable d'ici là. |
| `MapIso/Images/*` (arcane3d, vêtements, chaussures, cheveux, cape, armure, mannequin3d) | Temporaires | ⚠️ Non livrables | **Temporaires** (13/12/2026) : remplacées par les images de Blender Animation, qui feront référence. |
| Quaternius UAL 1 et 2 | Quaternius | ✅ Oui (CC0) | Source des animations (décision du 12/12/2026). |
| Mixamo (personnages et animations) | Adobe | ✅ Oui, dans un jeu | Selon la FAQ Adobe, usage libre de droits pour les projets commerciaux. Livrer les sprites rendus plutôt que les fichiers bruts. |
| MPFB 2 / MakeHuman | Communauté MakeHuman | ✅ Oui | Modèles exportés en CC0 ; vérifier les ressources non « core ». |
| Human Base Meshes | Blender Studio | ✅ Oui (CC0) | |

## 8. Équipement (défini pas à pas)

Principe : chaque élément d'équipement est une **couche** ajustée sur le corps de base, rendue comme le § 6, et empilée par `AnimListDirection` dans MapIso. Le système ci-dessous a été décidé le 13 décembre 2026 avec le porteur de projet.

### 8.1 Les familles d'équipement

| Famille | Nom dans le code | Volume | Contenu |
|---|---|---|---|
| **Juste-au-corps** | `fitted` | Colle au corps, ne dépasse pas son volume | Sous-vêtements, collants, habit ajusté |
| **Vêtement** | `garment` | Libre, mais sous un **volume maximum** | Armure, habit épais ; donne du volume au corps |
| **Pardessus** | `overcoat` | Enveloppe le corps, par-dessus le volume maximum | Cape, manteau, robe ample |
| **Chevelure** | `hair` | Reste sous un volume maximum sur le crâne | Cheveux courts ou longs |
| **Couvre-chef** | `headgear` | Construit par-dessus le volume maximum des cheveux | Chapeau, casque, capuche |

Règles communes :
1. Un personnage peut porter les trois types de vêtements **en même temps**, plus une chevelure et un couvre-chef.
2. Chaque pièce est une **pièce unique** : un juste-au-corps, un vêtement ou un pardessus couvre tout le corps sauf la tête. On ne mélange pas les morceaux de deux pièces.
3. Chaque type peut comprendre ses **gants** et ses **chaussures** : ils font partie de la pièce. On voit ceux de la couche la plus extérieure qui en a.
4. Chaque pièce est rendue **seule**, une fois pour l'homme et une fois pour la femme. Aucune combinaison n'est rendue : MapIso empile.
5. Aucun univers n'est fixé pour l'instant (médiéval, moderne…).

### 8.2 Les enveloppes de volume

Ce sont elles qui garantissent qu'une pièce va avec n'importe quelle autre.

- **Enveloppe du corps** : le corps lui-même. Le juste-au-corps s'y colle.
- **Enveloppe maximale** : le corps gonflé d'une marge de **13 cm**, réduite à **6 cm aux mains et aux pieds** (valeurs fixées au premier essai, le 13/12/2026, sur la jupe et la veste du pack ; réglables dans `config/equipment.json`, clé `envelopes`). Le vêtement n'a **pas de volume imposé**, mais il doit rester à l'intérieur ; le pardessus est construit dessus. Un pardessus garde donc la même ampleur quel que soit le vêtement porté dessous.
- **Enveloppe des cheveux** : volume maximum des cheveux sur le crâne. Toute chevelure reste dedans à cet endroit ; tout couvre-chef est construit dessus. Le couvre-chef n'a donc aucun mode particulier : il se dessine par-dessus les cheveux, et ce qui dépasse en dessous reste visible.

Un contrôle automatique signale tout vêtement qui sort de l'enveloppe maximale, sur plusieurs images de l'animation rendue, comme le fait le contrôle de débordement du cadre (§ 6.4). Le résultat est écrit dans le fichier JSON de l'animation (`envelope`). Le contrôle de l'enveloppe des cheveux reste à écrire.

### 8.3 Images et ordre d'empilement

Le pardessus et les cheveux longs ont **deux images** : « derrière » (la pièce entière, dessinée avant le corps) et « devant » (seulement ce qui passe devant le corps). Ainsi un bras, quel que soit le volume du vêtement, se dessine de lui-même par-dessus l'image « derrière », et là où l'image « devant » est coupée, on voit la pièce elle-même et non un trou. Les cheveux courts n'ont qu'une image.

Ordre, du dessous vers le dessus :

| Rang | Couche | Nom dans le code |
|---|---|---|
| 1 | Ombre | `shadow` |
| 2 | Cheveux, derrière | `hair_back` |
| 3 | Pardessus, derrière | `overcoat_back` |
| 4 | Corps | `body` |
| 5 | Juste-au-corps | `fitted` |
| 6 | Vêtement | `garment` |
| 7 | Pardessus, devant | `overcoat_front` |
| 8 | Cheveux, devant | `hair_front` |
| 9 | Couvre-chef | `headgear` |

### 8.4 Rendu

- **Cache** : chaque pièce est rendue avec ce qui peut passer devant elle rendu invisible mais masquant (§ 6.1). Pour le juste-au-corps et le vêtement, c'est le corps. Pour l'image « devant » du pardessus et des cheveux, c'est le corps à l'enveloppe maximale.
- **Ombre** : le vêtement et le pardessus produisent chacun leur ombre. MapIso affiche l'ombre de la couche la plus extérieure portée. La couche `shadow` est l'ombre du corps nu ; chaque vêtement ou pardessus ajoute une couche `shadow_<couche de la pièce>` (par exemple `shadow_garment_veste`), placée avec les ombres au début de la liste des couches.
- **Coût** : chaque pièce est rendue pour deux personnages, chaque animation et 8 directions. Le rendu se fera sur la carte graphique.

Limites connues, acceptées : des cheveux longs vus de profil paraîtront un peu enfoncés dans un vêtement très épais ; une chevelure très volumineuse devra être réduite pour tenir dans l'enveloppe des cheveux.

### 8.5 Objets tenus : outils et armes

Décidé le 13 décembre 2026. Pour le rendu, un outil et une arme sont la même chose : un objet rigide attaché au personnage. Nom dans le code : `held`.

**Prises.** Trois cas sont prévus :

| Prise | Exemple | Attache |
|---|---|---|
| Une main | Épée, pioche, torche, pistolet | Main droite |
| Deux mains | Hache lourde, lance, bâton | Main droite ; la main gauche suit grâce à l'animation |
| Une dans chaque main | Épée et bouclier | Main droite et main gauche, deux objets indépendants |

- L'objet est fixé à l'os de la main du squelette (`hand_r`, `hand_l`) : il suit la main dans toutes les animations. Chaque objet a un point de prise et une orientation, réglés une fois.
- Chaque objet déclare sa prise ; chaque animation déclare les prises qu'elle accepte. Un objet n'est rendu que pour les animations de sa prise.
- Les animations gratuites actuelles couvrent l'épée à une main, le pistolet, la torche et quelques gestes d'outil. Les animations à deux mains et avec bouclier restent **à trouver** (versions complètes de Quaternius UAL, à vérifier ; licence à contrôler comme toujours).

**Objet rangé.** Quand il n'est pas en main, l'objet reste **visible sur le personnage**. Chaque objet déclare son point de rangement : hanche gauche, hanche droite ou dos. Il y est fixé à l'os du bassin ou du dos. Il était d'abord prévu de le poser sur l'enveloppe maximale (§ 8.2) ; depuis le 14 décembre 2026 il est posé à **5 cm du corps** (`marginMeters`, réglable par objet) : à 13 cm il flottait loin du corps sans vêtement épais, et comme sa couche est dessinée par-dessus les vêtements, il ne peut de toute façon pas être traversé à l'image. Avec un pardessus, l'objet rangé se dessine par-dessus. Il n'y a pas d'animation pour dégainer : le passage de « rangé » à « en main » est immédiat.

**Images.** Un objet, en main comme rangé, a deux images, « derrière » et « devant », comme le pardessus (§ 8.3). Le cache de l'image « devant » est le corps à l'enveloppe maximale ; la faible marge aux mains laisse les doigts se refermer sur le manche, avec ou sans gants.

**Ordre d'empilement complet**, du dessous vers le dessus :

| Rang | Couche | Nom dans le code |
|---|---|---|
| 1 | Ombre | `shadow` |
| 2 | Cheveux, derrière | `hair_back` |
| 3 | Objet rangé, derrière | `stowed_back` |
| 4 | Pardessus, derrière | `overcoat_back` |
| 5 | Objet en main, derrière | `held_back` |
| 6 | Corps | `body` |
| 7 | Juste-au-corps | `fitted` |
| 8 | Vêtement | `garment` |
| 9 | Pardessus, devant | `overcoat_front` |
| 10 | Objet rangé, devant | `stowed_front` |
| 11 | Cheveux, devant | `hair_front` |
| 12 | Couvre-chef | `headgear` |
| 13 | Objet en main, devant | `held_front` |

Avec un objet dans chaque main, les rangs 5 et 13 contiennent deux images chacun. Celle qui se dessine en dernier dépend de la direction du personnage : le fichier JSON l'indiquera pour chaque direction, MapIso n'a rien à calculer.

**Points ouverts.** Les objets longs (lance, bâton) sortiront du cadre dans certains gestes : le contrôle de débordement (§ 6.4) le signalera. L'ombre n'est rendue que pour les objets déclarés grands (bouclier, lance). La position des mains sera écrite dans le JSON, pour les effets (étincelles, lueur, projectiles).

**Réalisation (13 décembre 2026).** Chaque objet tenu existe deux fois dans le personnage : en main et rangé. Ses couches s'appellent `held_<pièce>_back`, `held_<pièce>_front`, `stowed_<pièce>_back` et `stowed_<pièce>_front`. Le fichier `config/animations.json` donne les prises que chaque animation accepte (`oneHand`, `offHand`, `twoHands`) : pour ces animations l'objet est rendu en main, pour toutes les autres il est rendu rangé. Une animation ne contient donc jamais les deux états du même objet. Avec deux objets en main, le fichier JSON de l'animation donne dans `heldOrder`, pour chaque direction, l'objet le plus loin de la caméra puis le plus proche. Limites de cette première version : le cache de l'image « devant » est le corps nu et non le corps à l'enveloppe maximale ; les objets n'ont pas encore d'ombre ; aucune animation de bouclier n'existe dans la bibliothèque gratuite, le bouclier suit donc simplement la main gauche pendant les animations d'épée.

### 8.6 Pièces demandées

| N° | Date | Famille | Élément demandé | Détails | Statut |
|---|---|---|---|---|---|
| 1 | 13/12/2026 | Juste-au-corps | Tenue ajustée complète | Découpée dans le corps : col au cou, poignets, chevilles (mains et pieds nus). Pour la femme, décolleté arrondi (20 cm de large, 19 cm de profondeur) ; col fermé pour l'homme. Couleur bleu-gris provisoire. Couche `fitted_tenue_ajustee`. | Marche rendue sur le PC pour l'homme et la femme (13/12/2026), à valider |
| 2 | 13/12/2026 | Chevelure | Cheveux longs détachés (femme) | Coiffure `long01` du pack MakeHuman (CC0), blond clair. Elle tombe dans le dos, sans modification (des mèches ramenées devant par le code ont été essayées puis retirées à la demande du porteur de projet). Deux images : `hair_cheveux_longs_back` et `hair_cheveux_longs_front`. | Essai rendu dans le cloud (13/12/2026), à valider |
| 3 | 13/12/2026 | Chevelure | Cheveux courts ébouriffés (homme) | Coiffure `short01` du pack MakeHuman (CC0), choisie sur aperçu parmi les quatre coupes courtes ; blond foncé. Une seule image : `hair_cheveux_courts`. | Posée (13/12/2026), à valider |
| 4 | 13/12/2026 | Vêtement | Veste, chemise, jean et chaussures (homme) | Tenue `male_casualsuit05` et chaussures `shoes01` du pack MakeHuman (CC0), réunies en une seule pièce, sans retouche. Couche `garment_veste`. | Posée, essai de marche fait (13/12/2026), à valider |
| 5 | 13/12/2026 | Vêtement | Chemisier, jupe et bottes (femme) | Tenue `female_elegantsuit01` et bottes `shoes03` du pack MakeHuman (CC0), réunies en une seule pièce, sans retouche. Couche `garment_chemisier_jupe`. | Posée, essai de marche fait (13/12/2026), à valider |
| 6 | 13/12/2026 | Couvre-chef | Chapeau de feutre (homme et femme) | Chapeau `fedora01` du pack MakeHuman (CC0), sans retouche. Dessiné par-dessus les cheveux ; ce qui dépasse sous le bord reste visible. Couche `headgear_chapeau`. | Posé, essai de marche fait (13/12/2026), à valider |
| 7 | 13/12/2026 | Pardessus | Robe de moine, capuche rabattue sur les épaules (homme et femme) | Robe `donitz_monk_robe` et capuche `donitz_monk_robe_hood_off` du pack communautaire MakeHuman `suits02` (auteur Donitz, CC0), réunies en une seule pièce, sans retouche. Deux images : `overcoat_robe_moine_back` et `overcoat_robe_moine_front`, ombre `shadow_overcoat_robe_moine`. La robe vient d'un pack : elle n'est pas construite sur l'enveloppe maximale de 13 cm, elle recouvre les vêtements essayés mais cela reste à contrôler pour chaque nouveau vêtement. | Posée, essai de marche fait (13/12/2026), à valider |
| 8 | 13/12/2026 | Objet tenu | Épée (homme et femme) | Modèle `Sword` du pack Quaternius « Medieval Weapons » (CC0), sans retouche, mis à l'échelle à 0,85 m. Prise à une main (`oneHand`), main droite. Rangée sur la hanche gauche, pointe vers le bas et l'arrière. Couches `held_epee_*` et `stowed_epee_*`. | Posée, essai fait (13/12/2026), à valider |
| 9 | 13/12/2026 | Objet tenu | Bouclier rond (homme et femme) | Modèle `Shield_Round` du même pack (CC0), sans retouche, diamètre 0,60 m. Prise `offHand`, main gauche, face tournée vers l'extérieur. Rangé dans le dos. Couches `held_bouclier_*` et `stowed_bouclier_*`. | Posé, essai fait (13/12/2026), à valider |

## 9. Questions ouvertes

| N° | Question | Réponse |
|---|---|---|
| 1 | Qu'est-ce qui est vendu ? | **Le moteur de jeu MapIso** (13/12/2026) → exigence G8. |
| 2 | Plateformes ? | **Web et Steam** pour l'instant (13/12/2026) → exigence G9. |
| 3 | Style visuel ? | **Pas de style particulier**, rendu neutre (13/12/2026). |
| 4 | Nudité ? | **Nu, lissé entre les jambes** (13/12/2026). |
| 5 | Version de Blender ? | **Blender 5.3** (13/12/2026) → exigence G10. |
| 6 | Origine des images actuelles ? | **Temporaires**, remplacées par les images de Blender Animation (13/12/2026). |
| 7 | Corps de base : MPFB 2 ? | **Oui** (13/12/2026). |
| 8 | Poitrine de la femme lissée ? | **Oui, sans tétons** (13/12/2026). |

## 10. Jalons proposés

1. **Cahier des charges validé.**
2. **Banc d'essai** : le mannequin Quaternius, une animation (marche), 8 directions, cadre 512, planches 256 et 128 avec leur JSON (§ 6.5), affichées dans MapIso, et le rapport des débordements (§ 6.4).
3. **Personnages de base** : homme et femme MPFB, attachés au squelette Quaternius UAL, nus.
4. **Bibliothèque d'animations** : marche, course, attente, puis au fil des besoins.
5. **Couches d'équipement**, au fil des demandes (§ 8).
6. **Registre des licences** et remplacement des ressources non commerciales.

---

### Sources consultées (12 décembre 2026)

- FAQ Mixamo (Adobe) : https://helpx.adobe.com/en/creative-cloud/faq/mixamo-faq.html
- Licence MakeHuman : https://static.makehumancommunity.org/about/license.html et https://static.makehumancommunity.org/oldsite/faq/can_i_sell_models_created_with_makehuman.html
- MPFB sur le site des extensions Blender : https://extensions.blender.org/add-ons/mpfb/
- Human Base Meshes : https://www.cgchannel.com/2023/06/download-blender-studios-free-human-base-meshes
- GreatSword Knight (hormelz) : https://hormelz.itch.io/8-directional-great-sword-knight-character
- Quaternius UAL : https://quaternius.com/packs/universalanimationlibrary.html et https://digitalproduction.com/2026/02/10/130-animations-one-rig-zero-drama/
- Prototyping Hero (engvee) : https://engvee.itch.io/animated-isometric-prototyping-hero
- Licences incluses dans `Images/SBS…/License.txt` et `Images/PVGames_Infernus_Free/Read Me FreeAssets.docx`
