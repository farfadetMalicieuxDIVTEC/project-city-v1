# Historique des versions

Format inspiré de [Keep a Changelog](https://keepachangelog.com/fr/1.1.0/). Numérotation [SemVer](https://semver.org/lang/fr/).

## [Non publié]

### Modifié
- La vitesse ×1 passe à 1 tick par seconde pour laisser le temps de lire les bulles

### Ajouté
- **Le troc** (jalon 4) : les villageois échangent pour de vrai. Le code calcule ce que chacun peut céder et ce qui lui manque, propose des échanges équitables selon la valeur que chacun leur accorde, et l'IA les marchande en conversation (décision 0006)
- Cadeaux entre villageois généreux, échanges atomiques, denrées qui gardent leur fraîcheur
- **Relations** : confiance, nombre de conversations et d'échanges, visibles dans la fiche
- **Marché** : qui a besoin de quelque chose va sur la place ; récapitulatif des échanges dans l'onglet Conversations ; bulle 🤝 sur la carte
- 9 tests du troc (40 au total)
- **Nouveau look en pixel art**, dessiné entièrement par le code : herbe, fleurs, chemins, rivière animée, arbres et buissons selon la saison, maisons aux toits colorés, moulin qui tourne, four et forge qui rougeoient, fumée, neige, feuilles, lucioles, nuit éclairée par les fenêtres
- **Caméra** : molette pour zoomer, glisser pour se déplacer, clic pour suivre un villageois
- **Personnages détaillés** : coiffure, vêtements, accessoires, marche animée ; âge, caractère et histoire pour chacun ; fiche avec portrait, humeur, pensées, souvenirs et conversations
- **Les villageois pensent et se parlent** grâce à gemma3:4b : plan du jour au réveil, conversations en bulles sur la carte, onglet Conversations (décision 0005)
- Filtre d'immersion partagé (`village/immersion.py`), option `--sans-ia`, 31 tests
- **Le village vit** (jalon 2) : carte générée, temps et saisons, nature qui repousse, 8 villageois avec besoins, inventaire et denrées périssables, récoltes et recettes, cerveau rapide
- **Carte en direct dans le navigateur** : `py -m village`, vitesses ×1 à ×64, suivi d'un villageois, journal
- Mode sans affichage (`--sans-affichage --jours N`) et 24 tests automatiques
- Décision d'architecture 0004 (affichage web sans dépendance)
- Document de conception v0.1 (`docs/conception.md`)
- Décisions d'architecture 0001 (LLM local) et 0002 (deux cerveaux)
- Feuille de route, journal de bord, licence MIT
- Banc d'essai des modèles locaux (`bench/`) et premiers résultats
- Décision d'architecture 0003 (choix du modèle : gemma3:4b), acceptée
- Consigne version 2 : réponses courtes, ton correct, monde sans argent ; détection des anachronismes et des grossièretés
