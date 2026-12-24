# Compte rendu du projet Blender Animation

Moteur graphique utilisant Blender pour des animations de personnages en 2.5D isométrique.

Ce document suit l'évolution du projet : ce qui a été fait, les décisions prises (et pourquoi), et ce qu'il reste à faire. Les entrées les plus récentes sont en haut du journal.

## État actuel

Phase : **personnages de base** (cahier § 10, jalon 3). L'homme et la femme sont construits et validés (morphologie, visage nordique, teint uniforme), et marchent. Le rendu des autres animations est suspendu (demande du porteur de projet). Le système d'équipement est défini (cahier § 8). Neuf pièces sont posées (cahier § 8.6), dont une épée et un bouclier. La marche habillée s'affiche dans MapIso. Prochaine étape : rendre les animations au format 2:3 sur le PC.

## Journal d'évolution

### 2026-12-24

- **Images des personnages en 2:3** (choix du porteur de projet) : 512 × 768, pieds en (256, 640), planches en cases de 256 × 384 et 128 × 192. C'est le rectangle de MapIso pour un personnage ; le personnage garde sa taille en pixels. Dans le JSON, `frameWidth` et `frameHeight` remplacent `frameSize`. Toutes les planches sont à rendre de nouveau.
- Vérifié avec le personnage du PC : la nouvelle marche se superpose à celle adaptée pour l'essai MapIso (99 % de recouvrement), la garde est en boucle. Le cadre agrandi de l'attaque reste nécessaire (l'épée sort sur les côtés).

### 2026-12-23

- **Avis d'expert sur le projet**, puis correction des erreurs trouvées dans le code (accord du porteur de projet) :
  - la garde à l'épée (`Sword_Idle`) est exportée comme une boucle : le code ne reconnaissait que les noms en `_Loop` (nouvelle clé `loop` de `config/animations.json`) ;
  - rendre quelques couches (`--layers`) garde les autres dans le JSON ; si les anciennes planches ne correspondent plus (rythme, cadre), le rendu est refusé avant de commencer ;
  - un essai sur une direction (`--only-direction`) va dans son propre dossier et n'écrase plus les planches complètes ;
  - le rythme par animation (cahier § 6.6) est réglable (clé `framesPerSecond`) ;
  - les fichiers `.bat` demandent à Blender de signaler les erreurs Python (`--python-exit-code 1`) ; `render_walk.bat` affiche les échecs.
- **Marche habillée affichée dans MapIso** (page d'essai `C:\Moteur Iso\EssaiBlender`, MapIso non modifié) : directions, pieds et passage derrière un mur corrects. Dans un navigateur sans carte graphique : 60 images par seconde jusqu'à 7 couches, 4,5 avec 13 couches, 60 avec ces 13 couches réunies en une planche. Les pieds glissent : MapIso compte 3,3 m par cycle de marche, l'animation environ 1,25 m.
- **L'essai dans MapIso est repris** : il était reporté depuis le 13 décembre. Raison : une planche en 256 occupe 32 Mo une fois décompressée, soit environ 416 Mo pour les 13 couches de la femme tout équipée. Mieux vaut le vérifier avant d'ajouter des pièces.

### 2026-12-14

- **Rendu complet sur le PC** (13/12 au soir) : marche, garde et attaque à l'épée pour la femme et l'homme, 8 directions, sans erreur (environ 6 minutes par animation avec 14 à 15 couches). Une erreur trouvée et corrigée : l'ordre des deux objets en main (`heldOrder`) était le même pour toutes les directions.
- **Cadre agrandi pour les attaques** (choix du porteur de projet) : l'épée sortait du cadre sur un quart des images de l'attaque. `Sword_Attack` est maintenant rendue dans un cadre 1,5 fois plus grand (768, livré en 384 et 192), le personnage gardant sa taille. Réglage par animation dans `config/animations.json` (`frameScale`).
- **Objets rangés rapprochés à 5 cm** (choix du porteur de projet) au lieu des 13 cm de l'enveloppe : ils flottaient loin du corps.
- Constat à traiter : la jupe de la femme sort de l'enveloppe de 13 cm en posture de combat (15,5 cm en garde, 22,9 cm en attaque).

### 2026-12-13

- **Premiers objets tenus** : une épée et un bouclier rond du pack Quaternius « Medieval Weapons » (CC0), sans retouche. Chaque objet est rigide et fixé à un os : la main quand il est tenu, le bassin ou le dos quand il est rangé. La prise est calculée d'après les os de la main (manche le long des phalanges, pointe du côté du pouce), donc sans réglage par personnage. `config/animations.json` dit quelles animations prennent l'objet en main ; `render_walk.bat` rend maintenant la marche (objets rangés) et les deux animations d'épée (objets en main). Le porteur de projet a levé la suspension pour ces deux animations seulement. Limites notées au cahier § 8.5 : cache réduit au corps nu, pas d'ombre des objets, pas d'animation de bouclier.
- **Premier couvre-chef** : le chapeau de feutre du pack MakeHuman, pour l'homme et la femme, sans retouche. Il est dessiné par-dessus les cheveux, sans mode particulier, comme décidé. En 3D les cheveux traversent le chapeau, mais cela ne se voit pas dans les planches puisque sa couche est au-dessus. Le chapeau n'est pas encore agrandi à l'enveloppe des cheveux (non chiffrée).
- **Premier pardessus** : la robe de moine du pack communautaire MakeHuman `suits02` (auteur Donitz, CC0), pour l'homme et la femme, sans retouche. Le modèle `Cape.blend` trouvé sur CGTrader est écarté (licence non vérifiée, décision du porteur de projet : rester en CC0). La capuche choisie est la version rabattue sur les épaules : la version portée cachait le visage et les cheveux étaient dessinés par-dessus. La pièce est rendue en deux images (derrière et devant) avec sa couche d'ombre ; une clé `pack` dans `equipment.json` indique le dossier du pack. Essai de marche (sud et nord) : la robe recouvre la veste et la jupe, aucun débordement du cadre.

- **Ombre du vêtement et enveloppe maximale.** Chaque vêtement a maintenant sa couche d'ombre (`shadow_garment_…`), en plus de l'ombre du corps nu. Le contrôle de l'enveloppe maximale est écrit : au rendu, l'écart entre le vêtement et le corps est mesuré sur plusieurs images. Mesures de la marche : jupe 12,0 cm, veste 7,8 cm, chaussures 5,4 cm, bottes 3,7 cm. Marges fixées à 13 cm, et 6 cm aux mains et aux pieds (provisoires, à confirmer par le porteur de projet).

- **Premier vêtement** (famille vêtement) : veste, chemise, jean et chaussures pour l'homme ; chemisier, jupe et bottes pour la femme. Habits du pack MakeHuman choisis par le porteur de projet sur aperçu, posés sans retouche ; l'habit et ses chaussures forment une seule pièce. Problème rencontré : la peau traverse ces habits par endroits, ce qui trouait la couche du vêtement. Solution : au rendu d'un vêtement, la partie du corps qu'il recouvre ne sert plus de cache (`mark_covered`) ; seuls les mains, la tête et le reste du corps découvert le masquent encore. Reste à faire pour cette famille : l'ombre propre du vêtement et le contrôle de l'enveloppe maximale.

- **Cheveux de l'homme** : coupe courte ébouriffée (`short01`), choisie par le porteur de projet sur un aperçu des quatre coupes courtes du pack. Une seule image.

- **Chevelure : cheveux longs détachés pour la femme.** Nouvelle famille dans le code : une chevelure est une pièce de `equipment.json` (coiffure du pack MakeHuman), posée par `build_character.py`. Première pièce à **deux images** : « derrière » (la chevelure entière, dessinée avant le corps) et « devant » (ce qui passe devant le corps). `render_sprites.py` ordonne désormais toutes les couches selon le § 8.3. Des mèches ramenées devant sur la poitrine par le code (`frontLocks`) ont été essayées en deux versions, puis **retirées** à la demande du porteur de projet : la coiffure du pack est gardée telle quelle, tombant dans le dos.
- **Tenue ajustée : décolleté** pour la femme (option `neckline`, en V ou arrondi ; `variants` pour des réglages par personnage). Retenu : arrondi.

- **Première pièce d'équipement : tenue ajustée complète** (famille juste-au-corps). `build_equipment.py` la découpe dans le corps (col, poignets, chevilles) ; `render_sprites.py` la rend seule, le corps servant de cache. Marche rendue **sur le PC** avec `render_walk.bat` (carte graphique) : 384 images par personnage (8 directions × 16 images × 3 couches) en **environ 1 minute**, contre environ 40 minutes dans le cloud sans carte graphique. Aucun débordement, empilement correct. La connexion directe à Blender par l'extension « MCP for Blender » n'a pas fonctionné (pas de réponse) : on lance les rendus par fichier `.bat`.
- **Outils et armes décidés** (cahier v0.9, § 8.5). Une seule famille, l'objet tenu : prise à une main, à deux mains, ou un objet dans chaque main ; fixé à l'os de la main ; visible rangé sur le personnage (hanche ou dos) quand il n'est pas en main ; deux images derrière et devant ; treize couches au plus. Les animations à deux mains et avec bouclier restent à trouver.
- **Système d'équipement décidé** (cahier v0.8, § 8). Cinq familles : juste-au-corps, vêtement, pardessus, chevelure, couvre-chef. Pièces uniques, rendues seules et empilées par MapIso ; deux enveloppes de volume (corps et maximum) plus une pour les cheveux ; deux images (derrière et devant) pour le pardessus et les cheveux longs ; neuf couches au plus. Rien n'est encore codé ni rendu : prochaine étape, un essai avec une pièce.
- **Personnages validés par le porteur de projet** (morphologie, visages nordiques, teint). Marche rendue de nouveau pour l'homme et la femme (8 directions, corps et ombre, aucun débordement) ; personnages, planches et portraits copiés dans `C:\\Projets\\BlenderAnimation`. Prochaine étape : l'équipement, pas à pas (cahier § 8), en commençant sans doute par les cheveux.
- **Teint uniformisé et visage nordique de l'homme** (demande du porteur de projet : couleur des corps mauvaise, genoux trop rouges). Nouveaux réglages `skinTone` et `skinEvenness` : les plages de couleur de la texture (genoux rouges, visage pâle, ombre du crâne) sont ramenées vers une même teinte pour l'homme et la femme, le grain de la peau est gardé, les lèvres ne sont pas touchées. Le calcul se fait le long de la surface du corps et non dans l'image : un premier essai dans l'image laissait une couture visible dans le dos, parce que des zones voisines dans la texture ne le sont pas sur le corps. Homme : type caucasien seul, visage un peu allongé, pommettes et menton marqués, yeux bleus, sourcils blonds.
- **Visage de la femme, finitions.** Deuxième photo de référence : ovale plus long, pommettes hautes, nez droit, yeux bleus. Trois nouveaux réglages dans `config/characters.json` : `eyebrowColor` (sourcils reteints, ici blond, forme `eyebrow001`), `eyelidLightening` (le tour des yeux de la texture, trop sombre, est rapproché de la peau voisine) et `eyeColor`. Lumière des portraits (`render_portrait.py`) plus frontale, pour ne plus creuser les orbites.
- **Visage de la femme adouci** d'après une photo de référence fournie par le porteur de projet : ovale plus doux, lèvres plus pleines, yeux un peu plus grands et très clairs (`ice`), nez plus petit. Seuls les traits généraux sont repris : le personnage ne doit pas être reconnaissable comme une personne réelle (projet commercial, exigence G8). La photo n'est pas rangée dans le projet.
- **Aperçu de chevelure** (demande du porteur de projet). `build_character.py` accepte deux clés facultatives, `hair` (dossier de `sources/makehuman/hair`) et `hairColor` (rouge, vert, bleu de 0 à 1 : la texture est reteinte). Deux essais blonds sur la femme : tresse (`braid01`) et cheveux longs (`long01`). Ce n'est qu'un aperçu : `config/characters.json` ne contient pas de cheveux, car dans le jeu ils seront une couche d'équipement rendue à part (cahier § 8).
- **Visage de la femme, type nordique** (demande du porteur de projet). Curseur `race` mis sur `caucasian` seul (il valait un tiers pour chacun des trois types), visage rétréci et allongé, pommettes marquées, joues creusées, menton plus haut, nez plus étroit, yeux bleus. Nouvelle clé `eyeColor` dans `config/characters.json`. En attente de validation.
- **Morphologie, deuxième passe** (demande du porteur de projet). Femme : poitrine 0,65, fermeté 0,8, proportions 0,6, taille resserrée, visage affiné (ovale, menton et joues réduits). Homme : muscles ajoutés par zone (pectoraux, dorsaux, forme en V, épaules, bras, cuisses, mollets), le curseur général étant déjà au maximum. En attente de validation avant de rendre la marche.
- **Corps affinés** (demande du porteur de projet). Femme : poids 0,36, hanches rétrécies, cuisses et fesses un peu réduites. Homme : poids 0,45, musculature au maximum (1,0). `config/characters.json` accepte maintenant des réglages de détail (`targets` : nom d'une cible MPFB et sa force), en plus des curseurs généraux. L'âge ne change pas (curseur à 0,5, environ 25 ans) : les personnages restent des adultes.
- **Visage et peau ajoutés.** Le pack « system assets » de MakeHuman (CC0) est rangé dans `sources/makehuman/`. `build_character.py` (nouvelle option `--assets`) ajoute les yeux, les sourcils, les cils, les dents, la langue et une texture de peau ; MPFB ajuste chaque pièce au corps. Le corps reste lissé : les tétons sont effacés de la texture (`smooth_skin_texture`) et le relief des tétons et de l'entrejambe est aplani (`smooth_shape`). Lumière un peu baissée, car la texture est plus claire que l'ancienne couleur unie. Nouveau script `render_portrait.py` : gros plans du visage et vues du corps, pour contrôler. Pas de cheveux : ils feront partie de l'équipement (couche à part, exigence G3).
- Décision du porteur de projet : ne pas rendre les autres animations pour l'instant.
- **Épaules et genou corrigés.** Cause des épaules : le corps était déformé pour prendre la pose de repos de Quaternius (bras à l'horizontale), puis figé ainsi. Désormais le corps garde sa pose d'origine ; ce sont les os de Quaternius qui tournent pour le suivre, et la même rotation est retirée de chaque image des 43 animations. Cause du genou : le pli de l'articulation s'écrasait ; l'armature conserve maintenant le volume (« preserve volume ») et un lissage correctif (« corrective smooth ») efface le pli restant.
- **Jalon 3 : l'homme et la femme existent.** `build_character.py` crée chaque corps avec MPFB 2.0.18 (compatible avec Blender 5.3.1, vérifié), nu et lissé, puis l'attache au squelette Quaternius. La version gratuite de UAL 1 a suffi : son fichier GLB contient le squelette. Les 43 animations gratuites s'appliquent aux deux personnages. Méthode : le corps est mis dans la pose de repos de Quaternius (bras et jambes seulement), les articulations du squelette sont déplacées sur celles du corps sans changer l'orientation des os, les déplacements d'os sont retirés des animations sauf pour le bassin, mis à l'échelle des jambes (× 1,048 pour l'homme, × 0,963 pour la femme).
- Décisions du porteur de projet : pas d'intégration dans MapIso pour l'instant ; pas de style particulier (rendu neutre conservé).
- **Banc d'essai, première moitié réussie.** `render_sprites.py` rend la marche du mannequin Quaternius (`Walk_Loop`, 1,33 s) : 16 images × 8 directions × 2 couches (corps, ombre) en 512, puis planches en 256 et 128, JSON, aperçu HTML. Rendu fait avec Blender 5.3.1 (Cycles, 48 échantillons, processeur : 20 minutes ; bien plus rapide avec une carte graphique). Résultat : aucun débordement, pieds sur le point prévu, tête du mannequin (1,83 m) sous le haut du cadre. Reste : affichage dans MapIso et choix du style.
- Dépôt GitHub `MignotMorgan/BlenderAnimation` créé et premier commit poussé.
- UAL 1 Standard (gratuit) copié dans `sources/quaternius/` : squelette et animations en FBX (Unity) et GLB (Unreal-Godot), chacun avec et sans root motion (`_RM`). Licence CC0 confirmée par le `License.txt` de l'archive.
- Création du projet `C:\Projets\BlenderAnimation`, avec son dépôt git : README, documents (cahier des charges, compte rendu, registre des licences), format des sprites (`config/sprite_format.json`) et son lecteur Python. Calcul vérifié : la boîte de référence se projette sur 256 px et la tête d'un homme de 1,80 m arrive à y = 42.
- MPFB 2 validé pour les corps ; poitrine de la femme lissée. Toutes les questions de cadrage ont une réponse : cahier v0.5. Prochaine étape : banc d'essai.
- Réponses aux questions ouvertes : produit vendu = moteur MapIso ; web et Steam ; corps nu lissé entre les jambes ; Blender 5.3 ; images actuelles temporaires ; style à voir au rendu. Cahier passé en v0.4.
- Cahier des charges v0.3 : l'outil s'appelle Blender Animation et ne fait que produire des sprites ; MapIso ne fait que les afficher. Ajout du format des sprites et du contrat d'échange (§ 6.2 à 6.7).

### 2026-12-12
- Décision : les animations viennent de Quaternius UAL 1 et 2 (qualité et licence CC0 plutôt que volume). Le squelette Quaternius devient le squelette commun ; cahier passé en v0.2.
- Cahier des charges v0.1 rédigé : choix du personnage de base (6 options comparées, MPFB 2 recommandé), animations (Mixamo recommandé), pipeline de rendu, inventaire des licences.
- Licences vérifiées : 1 pack non commercial (engvee Prototyping Hero), 2 packs d'origine inconnue, 1 pack non redistribuable (PVGames).
- Demandes : homme et femme nus, animations ajoutables, équipement défini pas à pas.
- Réponses partielles : le projet est le moteur existant dans `C:\Moteur Iso` (MapIso + Control, JavaScript, canvas, sans dépendance) ; le projet est commercial.
- Lecture de l'existant : MapIso dessine déjà des personnages en planches de sprites à couches (corps, vêtements, chaussures, cheveux), 8 directions, selon la « règle du rectangle » décidée le 12 décembre (pas de point d'ancrage). Un compte rendu d'analyse existe déjà dans `C:\Moteur Iso\Compte-rendu\compte-rendu.md`.
- Questions de cadrage restantes envoyées (rôle exact de Blender, ce qui est vendu, plateformes, style, volume, version de Blender).
- Lancement du projet.
- Création de ce compte rendu.
- Envoi des questions de cadrage pour le cahier des charges (cible, rendu, pipeline Blender, plateformes, style, périmètre).

## Décisions

| Date | Décision | Raison |
|------|----------|--------|
| 2026-12-24 | **MapIso n'est jamais modifié** : tout se règle dans Blender Animation ou à côté de MapIso | Décision du porteur de projet |
| 2026-12-24 | Images des personnages en 2:3 (512 × 768) | Rectangle de MapIso pour un personnage |
| 2026-12-12 | Documents tenus en Markdown dans `docs/` | Versionnés avec le code |
| 2026-12-13 | Projet dans `C:\Projets\BlenderAnimation`, dépôt git à part | Outil indépendant de MapIso, relié par le contrat d'échange |
| 2026-12-12 | Code en anglais, commentaires en français | Préférence du porteur de projet |
| 2026-12-12 | Le moteur cible est MapIso (JavaScript, canvas) | Moteur déjà existant dans `C:\Moteur Iso` |
| 2026-12-12 | Projet commercial | Réponse du porteur de projet (question 8) |
| 2026-12-12 | Deux personnages de base, homme et femme, nus ; équipement en couches défini pas à pas | Demande du porteur de projet |
| 2026-12-13 | **MPFB 2 pour les corps** (validé) | CC0, riggé, vêtements ajustables ; voir cahier § 4.3 |
| 2026-12-12 | **Animations : Quaternius UAL 1 et 2**, squelette Quaternius commun à l'homme et à la femme ; Mixamo seulement en complément | Choix de la qualité : boucles propres, style homogène, CC0 ; voir cahier § 5.2 |
| 2026-12-12 | Images de 512 × 512, un cube par image, pieds à y = 384 | Choix du porteur de projet |
| 2026-12-13 | Blender Animation produit les images, MapIso les affiche ; contrat PNG + JSON entre les deux | Indépendance des deux outils |
| 2026-12-13 | Boîte de référence de 0,816 × le côté en hauteur, caméra à 30° | Seul moyen d'obtenir le losange 2:1 et un carré |
| 2026-12-13 | Case de 1,65 m ; même échelle pour tous ; débordements signalés automatiquement | Marge de 40 px au-dessus de la tête, tailles cohérentes |
| 2026-12-13 | Référence en 512, planches livrées en 256 et 128, 4 096 px maximum | Mémoire et limites des navigateurs |
| 2026-12-13 | 12 images par seconde par défaut ; ombre en couche séparée | Fluidité suffisante en isométrie, poids réduit |
| 2026-12-13 | Produit vendu : le moteur de jeu MapIso | Contenu livré avec le moteur : licence de redistribution obligatoire |
| 2026-12-13 | Plateformes : web et Steam | Réponse du porteur de projet |
| 2026-12-13 | Corps de base nu et lissé (entre les jambes, poitrine sans tétons) | Réponse du porteur de projet |
| 2026-12-13 | Blender 5.3 | Version installée |
| 2026-12-13 | Rendu avec Cycles ; ombre à 45 % d'opacité (`shadowOpacity`) ; soleil fixe par rapport à la caméra | Cycles sait isoler l'ombre (« shadow catcher ») ; la lumière vient toujours du même côté de l'écran, comme dans le jeu |
| 2026-12-13 | Pas d'intégration dans MapIso pour l'instant ; pas de style particulier | Réponses du porteur de projet |
| 2026-12-13 | Homme : 1,80 m ; femme : 1,70 m ; réglages dans `config/characters.json` | Même échelle pour tous (cahier § 6.4) |
| 2026-12-13 | Visage et peau : pack « system assets » de MakeHuman ; tétons effacés de la texture, relief lissé | CC0, prévu pour le maillage MPFB : chaque pièce s'ajuste seule au corps |
| 2026-12-13 | Corps plus fins, hanches de la femme plus étroites, homme plus musclé ; les personnages restent adultes (âge 25 ans environ) | Demande du porteur de projet |
| 2026-12-13 | Même teinte de peau pour l'homme et la femme (`skinTone`), obtenue en corrigeant la copie des textures du pack | Les textures d'origine ont des genoux rouges et des teints différents |
| 2026-12-13 | Équipement en trois types selon le volume (juste-au-corps, vêtement, pardessus), portables ensemble ; pièce unique avec ses gants et chaussures | Idée du porteur de projet : des règles de volume permettent de combiner les pièces sans rendre les combinaisons |
| 2026-12-13 | Le vêtement a un volume libre sous un maximum ; le pardessus est construit sur ce maximum | Le vêtement ne dépasse jamais du pardessus, qui est rendu une seule fois |
| 2026-12-13 | Pardessus et cheveux longs en deux images, derrière et devant | Proposition du porteur de projet : règle le recouvrement des bras et permet capes et cheveux longs |
| 2026-12-13 | Couvre-chef sans mode : construit sur le volume maximum des cheveux | Plus simple, un seul rendu par chevelure |
| 2026-12-13 | Outils et armes : une famille « objet tenu », trois prises (une main, deux mains, une dans chaque main), objet visible rangé sur le personnage | Réponses du porteur de projet |
| 2026-12-13 | Les autres animations ne sont pas rendues pour l'instant | Demande du porteur de projet |
| 2026-12-13 | Le corps MPFB n'est jamais déformé à la construction : le squelette Quaternius prend sa pose de repos (bras, mains, jambes), et les animations sont corrigées d'autant | Déformer le corps abîmait les épaules ; ses poids sont faits pour sa propre pose |
| 2026-12-13 | Armature avec conservation du volume, suivie d'un lissage correctif | Évite l'écrasement et les plis sombres des genoux et des coudes pliés |
| 2026-12-13 | Nom des planches : `<personnage>_<couche>_<animation>_<taille>_<n>.png` | `<n>` numérote les planches quand une animation dépasse 4 096 px |
| 2026-12-13 | Images actuelles temporaires, jamais livrées | Remplacées par les images de Blender Animation |

## À faire

- [x] Rédiger le cahier des charges v0.1 (`cahier-des-charges.md`)
- [x] Valider le choix du personnage de base (MPFB 2)
- [ ] Acheter les versions complètes de Quaternius UAL 1 et UAL 2 (pour avoir toutes les animations ; le squelette de la version gratuite suffit)
- [x] Répondre aux questions ouvertes (cahier § 9)
- [x] Préciser : poitrine de la femme lissée (oui)
- [x] Vérifier MPFB avec Blender 5.3 au banc d'essai
- [ ] Choisir l'emballage pour Steam (Electron, Tauri…)
- [ ] Retirer toutes les images temporaires avant toute sortie
- [x] Créer un registre des licences (`docs/licences.md`)
- [ ] Valider le cahier des charges
- [x] Créer le projet et son dépôt git
- [x] Télécharger UAL 1 gratuit dans `sources/quaternius/`
- [x] Créer le dépôt GitHub
- [x] Écrire le script du banc d'essai et rendre la marche
- [x] Créer l'homme et la femme (MPFB + squelette Quaternius)
- [x] Afficher la marche habillée dans MapIso et mesurer la mémoire (23/12/2026)
- [ ] Rendre de nouveau les trois animations sur le PC (images en 2:3, garde en boucle, objets rangés à 5 cm)
- [ ] Sans modifier MapIso : réunir les couches d'une tenue en une seule planche, accorder la marche à la vitesse de MapIso, faire tenir l'attaque dans le cadre normal
- [ ] Rendre les 43 animations gratuites pour l'homme et la femme (suspendu)
- [x] Corriger les épaules et le pli du genou
- [x] Ajouter le visage (yeux, sourcils, cils, dents, langue) et une texture de peau (pack « system assets » de MakeHuman, CC0)
- [x] Définir le système d'équipement (cahier § 8)
- [x] Fixer la marge de l'enveloppe maximale et faire un essai avec une première pièce (13 cm et 6 cm, 13/12/2026)
- [x] Écrire le rendu des couches d'équipement (cache, deux images, ombre) et le contrôle des enveloppes
- [x] Poser les premiers objets tenus : épée et bouclier, en main et rangés (13/12/2026)
- [ ] Rendre l'ombre des grands objets tenus et utiliser le corps à l'enveloppe maximale comme cache (cahier § 8.5)
- [ ] Trouver des animations à deux mains et avec bouclier (vérifier les versions complètes de Quaternius UAL)
- [x] Trouver un pardessus sous licence libre (robe de moine du pack communautaire MakeHuman `suits02`, CC0, 13/12/2026)
- [x] Vérifier Blender 5.3 et la carte graphique sur le PC (fait avec `render_walk.bat`, 13/12/2026)
- [ ] Valider la tenue ajustée (couleur, hauteur du col) et choisir la pièce suivante
