# Décisions d'architecture (ADR)

Chaque choix structurant du projet est noté ici, avec son contexte et ses conséquences.
Une décision n'est jamais effacée : si elle change, une nouvelle décision la **remplace** et l'ancienne est marquée « remplacée ».

| N° | Titre | Statut | Date |
|---|---|---|---|
| [0001](0001-llm-local.md) | LLM 100 % local | Acceptée | 2026-12-17 |
| [0002](0002-architecture-deux-cerveaux.md) | Architecture « deux cerveaux » | Acceptée | 2026-12-17 |
| [0003](0003-choix-du-modele.md) | Choix du modèle : gemma3:4b | Acceptée | 2026-12-17 |
| [0004](0004-affichage-web-sans-dependance.md) | Affichage web sans dépendance (SSE) | Acceptée | 2026-12-17 |
| [0005](0005-cerveau-lent-plans-et-conversations.md) | Cerveau lent : plans du jour et conversations | Acceptée | 2026-12-17 |
| [0006](0006-troc.md) | Le troc : le code propose, l'IA choisit et marchande | Acceptée | 2026-12-17 |

## Modèle

```markdown
# NNNN — Titre

- **Statut :** Proposée | Acceptée | Remplacée par NNNN
- **Date :** AAAA-MM-JJ

## Contexte
Quel problème, quelles contraintes ?

## Décision
Ce qu'on a choisi.

## Alternatives écartées
Ce qu'on n'a pas choisi, et pourquoi.

## Conséquences
Ce que ça implique, en bien et en moins bien.
```
