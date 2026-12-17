# 0003 — Choix du modèle : gemma3:4b

- **Statut :** Acceptée (validée le 2026-12-17)
- **Date :** 2026-12-17

## Contexte
Le jalon 1 a comparé 4 petits modèles locaux sur 7 situations de villageois, 3 essais chacune, sur la machine de référence (Intel Core Ultra 7 255U, 16 Go, sans carte graphique dédiée, Ollama 0.40.23).
Rapport complet : [`bench/resultats/2026-12-17_1017.md`](../../bench/resultats/2026-12-17_1017.md).

| Modèle | Temps moyen / décision | Choix cohérents | Réponses valides | Mots hors-monde |
|---|---|---|---|---|
| `llama3.2:3b` | **7,7 s** | 81 % | 100 % | aucun |
| `phi4-mini` | 13,5 s | 86 % | 100 % | aucun |
| `qwen3:4b` | 18,4 s | 95 % | 100 % | aucun |
| `gemma3:4b` | 19,0 s | **100 %** | 100 % | aucun |

Observations qualitatives (lecture des pensées et paroles) :
- **gemma3:4b** : les personnages les plus vivants (méfiance du forgeron, colère de Paul face à la dette). Défaut : langage parfois grossier, pensées longues.
- **qwen3:4b** : raisonnement clair et juste, français correct, mais pensées très longues et ton un peu « scolaire ».
- **phi4-mini** : parle d'**argent**, de **clients** et de **rentabilité** alors que le village ne connaît que le troc. Recopie parfois la situation au lieu de penser.
- **llama3.2:3b** : rapide, mais français approximatif et paroles parfois en contradiction avec le choix fait.

## Décision
**gemma3:4b** devient le modèle de référence des villageois, **qwen3:4b** le modèle de secours.

## Alternatives écartées
- **llama3.2:3b** : deux fois plus rapide, mais une décision sur cinq est incohérente, ce qui ruinerait l'économie du village.
- **phi4-mini** : fait entrer des notions modernes (argent, clients) qui cassent le monde du troc.
- **Deux modèles** (un rapide pour bavarder, un bon pour décider) : idée à garder pour plus tard, inutile tant que le modèle unique suffit.

## Conséquences
- ⚠️ **19 s par décision** au lieu des 5–10 s estimés : avec 8 villageois et ~40 décisions par journée simulée, une journée durerait **≈ 13 minutes**. Le temps dépend surtout de la longueur des réponses ; il faudra les raccourcir (limite de longueur plus basse, consigne plus stricte). Objectif : ≈ 10 s par décision.
- La consigne devra préciser le **ton** (parler simplement, sans grossièretés) et rappeler que **l'argent n'existe pas**.
- La détection des mots hors-monde doit être élargie aux **anachronismes** (argent, client, payer en monnaie…).
- Le client LLM reste interchangeable : refaire ce banc d'essai à chaque nouveau modèle prometteur.

## Mise à jour du 2026-12-17 : consigne version 2
Après raccourcissement des réponses (pensée ≤ 160 caractères, parole ≤ 140), consigne précisant le ton et l'absence d'argent, et détection des anachronismes ([rapport](../../bench/resultats/2026-12-17_1028.md)) :

| Modèle | Temps moyen / décision | Choix cohérents | Immersion | Ton correct |
|---|---|---|---|---|
| `gemma3:4b` | **11,5 s** (au lieu de 19,0) | **100 %** | 100 % | 100 % |
| `qwen3:4b` | 12,2 s (au lieu de 18,4) | 86 % (au lieu de 95) | 90 % | 100 % |

Le choix de gemma3:4b est confirmé : il garde sa justesse avec des réponses courtes, alors que qwen3:4b perd en qualité.
Effet secondaire : la limite de longueur coupe parfois une parole en plein mot ; à régler au jalon 3 (consigne plus brève plutôt que coupure brutale).
