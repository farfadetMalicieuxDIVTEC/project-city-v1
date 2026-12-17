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

## Jalon 2 — Le monde sans IA
Objectif : un village qui tourne **avec le cerveau rapide seul**.
- [ ] Carte, temps, saisons, ressources qui repoussent
- [ ] Villageois avec besoins, inventaire, déplacements
- [ ] Récolte et recettes
- [ ] Journal d'événements + sauvegarde SQLite
- [ ] Mode « sans tête » et tests automatiques

## Jalon 3 — Les villageois pensent
- [ ] Client LLM + file d'attente prioritaire
- [ ] Plan du jour au réveil, bilan au coucher
- [ ] Mémoire : journal, importance, résumé nocturne
- [ ] Tests d'immersion (vocabulaire interdit, filtre de sortie)

## Jalon 4 — Parler et troquer
- [ ] Conversations courtes entre voisins
- [ ] Protocole de troc (proposition / contre-proposition / accord)
- [ ] Promesses, confiance, rumeurs

## Jalon 5 — L'observateur graphique
- [ ] Carte 2D en direct dans le navigateur
- [ ] Fiche villageois (pensées, besoins, relations)
- [ ] Tableaux de bord de l'économie
- [ ] Relecture d'une partie enregistrée

## Plus tard (idées)
- Naissance, vieillissement, mort
- Construction de bâtiments
- Événements (incendie, épidémie, étranger de passage)
- Plus de villageois, plusieurs villages qui commercent
