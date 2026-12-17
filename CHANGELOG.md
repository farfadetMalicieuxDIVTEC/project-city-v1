# Historique des versions

Format inspiré de [Keep a Changelog](https://keepachangelog.com/fr/1.1.0/). Numérotation [SemVer](https://semver.org/lang/fr/).

## [Non publié]

### Ajouté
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
