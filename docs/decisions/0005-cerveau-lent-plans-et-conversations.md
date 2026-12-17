# 0005 — Cerveau lent : plans du jour et conversations

- **Statut :** Acceptée
- **Date :** 2026-12-17

## Contexte
Le village tournait sans IA : les villageois vivaient, mais ne pensaient ni ne se parlaient, et rien ne le montrait à l'écran. Le modèle choisi (gemma3:4b, [décision 0003](0003-choix-du-modele.md)) met environ 11 secondes par réponse sur un ordinateur portable. Il faut donc choisir avec soin quand l'appeler.

## Décision
- L'IA n'intervient qu'à **deux moments** :
  - **au réveil**, chaque villageois écrit une pensée et une intention, et choisit une priorité dans un menu fermé : travail, provisions, compagnie ou repos. Cette priorité ne fait qu'ajuster les notes du cerveau rapide ;
  - **quand deux villageois éveillés se croisent** (à 3 cases au plus), ils peuvent se parler. Un seul appel écrit toute la conversation, de 2 à 4 répliques.
- Les demandes passent par une **file à priorité traitée dans un fil séparé** (`village/llm.py`). Le monde n'attend jamais. Une demande périmée est abandonnée. Une seule conversation est préparée à la fois.
- Pendant que le modèle réfléchit, les deux villageois s'arrêtent et une bulle « … » s'affiche. Les répliques s'affichent ensuite une à une, cinq ticks chacune.
- Chaque réplique passe par le **filtre d'immersion** (`village/immersion.py`). Une réplique qui parle de simulation ou d'argent, ou qui est grossière, est écartée. S'il reste moins de deux répliques, la conversation est abandonnée.
- Le résumé de la conversation devient un **souvenir** des deux villageois. Ce souvenir leur est rappelé dans les conversations suivantes.
- La vitesse ×1 passe à **1 tick par seconde**, pour laisser le temps de lire les bulles.
- Sans Ollama, ou avec `--sans-ia`, le village vit comme avant et l'écran l'indique.

## Alternatives écartées
- **Un appel par réplique**, chacun répondant à l'autre : plus « vrai », mais quatre fois plus lent (environ 45 s par conversation).
- **Appeler l'IA à chaque décision** : impossible à cette vitesse, et inutile, puisque le cerveau rapide s'en charge.

## Conséquences
- ✅ Les villageois ont une vie intérieure visible et se parlent vraiment, en proposant déjà des échanges.
- ✅ Tout est testé avec un faux modèle (`tests/test_ia.py`) : on n'a pas besoin d'Ollama pour lancer les tests.
- ⚠️ À ×16 ou ×64, les demandes expirent avant d'avoir une réponse : l'IA ne suit qu'aux vitesses ×1 et ×4.
- ⚠️ Les échanges proposés en paroles ne sont **pas encore exécutés** : c'est l'objet du protocole de troc (jalon 4).
