# Feuille de route

Chaque jalon se termine par quelque chose de **visible et testable**. On ne passe au suivant que quand le précédent est stable.

## Jalon 0 — Conception ✅
- [x] Document de conception
- [x] Décisions d'architecture initiales
- [x] Mise en place du dépôt et du journal de bord
- [x] Publication sur GitHub

## Jalon 1 — Banc d'essai LLM ✅
Objectif : savoir **quel modèle** utiliser et **combien de temps** prend un appel sur la machine de référence.
- [x] Installer Ollama
- [x] Tester 3 ou 4 petits modèles sur des décisions types (menu fermé, réponse JSON)
- [x] Mesurer : temps de réponse, taux de JSON valides, cohérence des choix, respect de l'immersion
- [ ] Tester l'accélération Intel (OpenVINO / puce IA) — reporté, optionnel
- [x] Choisir le modèle → [décision 0003](docs/decisions/0003-choix-du-modele.md) : gemma3:4b (acceptée)
- [x] Raccourcir les réponses : 11,5 s par décision au lieu de 19 s

## Jalon 2 — Le monde sans IA 🔄 (presque terminé)
Objectif : un village qui tourne **avec le cerveau rapide seul**, visible sur une carte.
- [x] Carte, temps, saisons, ressources qui repoussent
- [x] Villageois avec besoins, inventaire, déplacements
- [x] Récolte et recettes
- [x] Journal d'événements (en mémoire)
- [ ] Sauvegarde SQLite (mettre en pause, reprendre, revoir une partie)
- [x] Mode « sans tête » et tests automatiques
- [x] Carte 2D en direct dans le navigateur (avancé depuis le jalon 5) → [décision 0004](docs/decisions/0004-affichage-web-sans-dependance.md)

## Jalon 3 — Les villageois pensent 🔄
- [x] Client LLM + file d'attente prioritaire → [décision 0005](docs/decisions/0005-cerveau-lent-plans-et-conversations.md)
- [x] Plan du jour au réveil
- [ ] Bilan au coucher
- [x] Souvenirs simples (résumé de chaque conversation)
- [ ] Mémoire complète : importance, résumé nocturne
- [x] Tests d'immersion (vocabulaire interdit, filtre de sortie)

## Jalon 4 — Parler et troquer
- [x] Conversations courtes entre voisins (avancé : bulles sur la carte)
- [x] Troc : le code propose des échanges équitables, l'IA marchande et conclut → [décision 0006](docs/decisions/0006-troc.md)
- [x] Relations et confiance (premiers pas)
- [x] La place sert de marché
- [ ] Contre-proposition en plusieurs tours
- [ ] Promesses, dettes, rumeurs

## Jalon 5 — L'observateur graphique
- [x] Carte 2D en direct dans le navigateur (fait au jalon 2)
- [x] Fiche villageois : portrait, caractère, humeur, pensées, souvenirs, conversations
- [x] Pixel art, saisons, nuit éclairée, caméra
- [ ] Relations entre villageois
- [ ] Tableaux de bord de l'économie
- [ ] Relecture d'une partie enregistrée

## Plus tard (idées)
- Naissance, vieillissement, mort
- Construction de bâtiments
- Événements (incendie, épidémie, étranger de passage)
- Plus de villageois, plusieurs villages qui commercent
