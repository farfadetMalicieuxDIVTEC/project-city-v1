# 0004 — Affichage web sans dépendance

- **Statut :** Acceptée
- **Date :** 2026-12-17

## Contexte
Le jalon 2 doit montrer la carte du village dans le navigateur. Le document de conception (§12) prévoyait une connexion WebSocket entre le moteur Python et la page web.

## Décision
- Le moteur et le serveur n'utilisent **que la bibliothèque standard de Python** (`http.server`, `threading`, `json`).
- L'état du monde est envoyé au navigateur par **Server-Sent Events** (SSE), au plus 10 fois par seconde. Les commandes (pause, vitesse) passent par une simple requête `POST`.
- La page web est en HTML, CSS et JavaScript simples, dessinée sur un `<canvas>`, sans bibliothèque ni étape de compilation.
- Le serveur n'écoute que sur `127.0.0.1` : il n'est pas joignable depuis le réseau.

## Alternatives écartées
- **WebSocket** : nécessite une bibliothèque externe en Python. Inutile ici : l'observateur ne fait que regarder, le flux va dans un seul sens.
- **Phaser ou un autre moteur de jeu** : plus joli à terme, mais ajoute une dépendance et une étape de construction pour un affichage encore simple.

## Conséquences
- ✅ `py -m village` suffit : rien à installer à part Python.
- ✅ Tout le monde peut cloner le dépôt et lancer le village en une commande.
- ⚠️ Si un jour l'observateur doit envoyer beaucoup de commandes (interventions dans le monde), on pourra passer à WebSocket sans toucher au moteur.
