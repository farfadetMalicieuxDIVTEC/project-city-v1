# 0002 — Architecture « deux cerveaux »

- **Statut :** Acceptée
- **Date :** 2026-12-17

## Contexte
Faire réfléchir le LLM à chaque pas de temps pour chaque villageois est impossible avec un modèle local (voir [0001](0001-llm-local.md)) : 8 villageois × 144 pas par jour = plus de 1 000 appels par journée simulée.

## Décision
Chaque villageois a deux niveaux de décision :
- **Cerveau rapide** (code classique) : exécute la tâche courante et choisit la prochaine par notation d'utilité selon les besoins. Tourne à chaque pas.
- **Cerveau lent** (LLM) : sollicité seulement aux moments de décision (réveil, rencontre, échange, imprévu, coucher), soit 4 à 6 fois par jour simulé.

Le monde n'attend jamais le LLM : les demandes passent par une file d'attente prioritaire, et l'agent poursuit sa routine en attendant la réponse.

## Alternatives écartées
- **Tout par le LLM** : trop lent, et le LLM ferait des erreurs sur des choses triviales (manger quand on a faim).
- **Tout en règles, sans LLM** : rapide, mais pas de personnalité, pas de vraie négociation ni de dialogue.

## Conséquences
- ✅ Simulation fluide malgré un LLM lent ; ~40 appels par journée simulée pour 8 villageois.
- ✅ Les règles du monde restent garanties par le code.
- ⚠️ Deux systèmes à faire cohabiter : le plan décidé par le LLM doit être traduit en tâches pour le cerveau rapide.
- Même architecture que les « Generative Agents » de Stanford (Park et al., 2023), adaptée aux petits modèles.
