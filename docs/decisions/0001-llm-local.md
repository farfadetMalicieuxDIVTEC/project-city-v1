# 0001 — LLM 100 % local

- **Statut :** Acceptée
- **Date :** 2026-12-17

## Contexte
Les villageois ont besoin d'un modèle de langage pour décider, négocier et parler. La machine de développement est un portable (Intel Core Ultra 7 255U, 16 Go, graphique intégré, pas de carte NVIDIA).

## Décision
Le LLM tourne **entièrement en local**, via **Ollama**, avec un petit modèle (3 à 4 milliards de paramètres) en version quantifiée. Le modèle exact sera choisi par un banc d'essai (jalon 1).

## Alternatives écartées
- **API en ligne (Claude, etc.)** : plus rapide et plus intelligente, permettrait 20 à 50 agents, mais payante à l'usage et dépendante d'internet.
- **Gros modèle local (7–8 milliards)** : meilleur raisonnement, mais trop lent sur processeur pour une simulation regardable.

## Conséquences
- ✅ Gratuit, hors ligne, données privées, reproductible par n'importe qui.
- ⚠️ Lent (5 à 10 s par appel estimé) et un seul appel à la fois → **8 villageois** au départ, 15 au maximum.
- ⚠️ Raisonnement limité → menus de choix fermés, réponses JSON validées (voir conception §7).
- Le client LLM est isolé dans un module : passer à une API plus tard ne touchera que lui.
