# Journal de bord

Une entrée par journée de travail sur le projet, nommée `AAAA-MM-JJ.md`.
Le but : que n'importe qui puisse suivre l'histoire du projet, comprendre pourquoi les choses ont été faites, et voir ce qui a été appris en route.

## Entrées

| Date | Résumé |
|---|---|
| [2026-12-17](2026-12-17.md) | Naissance du projet : conception, GitHub, choix du modèle, le village prend vie sur une carte |

## Modèle d'entrée

Copier ce modèle pour chaque nouvelle journée :

```markdown
# Jour N — AAAA-MM-JJ

**Jalon en cours :** …

## Ce qui a été fait
- …

## Décisions prises
- … (lien vers l'ADR si c'est une décision d'architecture)

## Ce qu'on a appris / observé
- …

## Problèmes rencontrés
- …

## Prochaine étape
- …
```

## Les trois outils de suivi

| Outil | Rôle | Quand le mettre à jour |
|---|---|---|
| **Journal** (`journal/`) | Le récit : ce qui s'est passé, jour par jour | À chaque journée de travail |
| **Décisions** (`docs/decisions/`) | Le *pourquoi* de chaque grand choix, figé dans le temps | À chaque choix structurant |
| **Historique** (`CHANGELOG.md`) | Ce qui change pour l'utilisateur, version par version | À chaque ajout ou correction notable |
