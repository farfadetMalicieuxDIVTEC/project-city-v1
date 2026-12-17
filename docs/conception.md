# Project City v1 — Document de conception

> Version 0.1 — 17 décembre 2026
> Statut : **brouillon validé pour démarrer le développement**
> Ce document est la référence du projet. Toute décision qui le modifie est tracée dans [`docs/decisions/`](decisions/).

---

## 1. Vision

**Project City v1** est une simulation de village peuplé de petits agents IA. Chaque villageois :

- a des **besoins** (manger, dormir, se chauffer, voir du monde) ;
- choisit un **métier** pour y répondre ;
- **troque** avec les autres, car personne ne peut tout produire seul ;
- **parle**, se souvient, se fait des amis et des rancunes ;
- **ignore totalement** qu'il vit dans une simulation.

L'utilisateur est un **observateur** : il regarde le village vivre en 2D, clique sur un villageois pour lire ses pensées, et étudie l'économie qui émerge.

Question centrale du projet : *à partir de besoins simples et du troc, quelle société apparaît d'elle-même ?* (spécialisation, entraide, dettes, apparition d'une monnaie, inégalités…)

---

## 2. Principes directeurs

1. **Deux cerveaux.** Le comportement de routine est géré par du code classique (rapide, gratuit). Le modèle de langage (LLM) n'intervient qu'aux moments de décision. → [ADR 0002](decisions/0002-architecture-deux-cerveaux.md)
2. **LLM 100 % local.** Aucun service en ligne, aucun coût. On conçoit pour un ordinateur portable sans carte graphique dédiée. → [ADR 0001](decisions/0001-llm-local.md)
3. **Le monde n'attend jamais l'IA.** Un agent qui « réfléchit » continue sa routine en attendant la réponse.
4. **Le LLM choisit, le code arbitre.** Le LLM apporte personnalité et choix ; le code applique les règles. Un agent ne peut pas donner ce qu'il ne possède pas, quoi que dise le LLM.
5. **Immersion totale.** Rien de ce que voit un agent ne trahit la simulation (voir §11).
6. **Tout est observable et rejouable.** Chaque événement est enregistré.
7. **Commencer petit.** 8 villageois, 5 ressources, quelques recettes. On n'ajoute de la complexité que quand le socle est stable.

---

## 3. Le monde

### 3.1 Carte
- Grille de **48 × 48 cases** vue de dessus.
- Types de cases : herbe, champ, forêt, rivière, carrière, buissons à baies, chemin.
- Bâtiments : maisons (une par villageois), moulin, four, forge, place du village, puits.
- Les ressources naturelles **se régénèrent** lentement (les arbres repoussent, les champs doivent être semés).

### 3.2 Temps

| Unité | Valeur |
|---|---|
| 1 pas (« tick ») | 10 minutes simulées |
| 1 journée | 144 pas |
| 1 saison | 5 journées |
| 1 année | 4 saisons = 20 journées |

La vitesse d'affichage est réglable (pause, ×1, ×4, ×16). En pratique, la vitesse réelle est limitée par le LLM (voir §13).

### 3.3 Saisons
Les saisons créent des **pénuries naturelles**, donc des raisons d'échanger et de prévoir :

| Saison | Effet |
|---|---|
| Printemps | Semailles. Baies rares. |
| Été | Récolte abondante, pêche bonne. |
| Automne | Dernières récoltes, il faut faire des réserves. |
| Hiver | Rien ne pousse, la pêche baisse, **le froid impose du bois**. |

---

## 4. Ressources et recettes

### 4.1 Ressources brutes

| Ressource | Source | Se conserve |
|---|---|---|
| Blé | Champ (semer → récolter) | Longtemps |
| Bois | Forêt | Toujours |
| Poisson | Rivière | **1 jour** |
| Minerai | Carrière | Toujours |
| Baies | Buissons (cueillette libre) | 2 jours |

Les baies sont un **filet de sécurité** : n'importe qui peut en cueillir, mais elles nourrissent peu. Personne ne meurt de faim, mais vivre de baies est pénible.

### 4.2 Produits transformés

| Produit | Recette | Lieu | Se conserve |
|---|---|---|---|
| Farine | 2 blé | Moulin | Longtemps |
| Pain | 1 farine + 1 bois | Four | 3 jours |
| Poisson fumé (×2) | 2 poissons + 1 bois | Four | 10 jours |
| Planches | 2 bois | Atelier | Toujours *(pas encore en jeu : utile quand on construira)* |
| Outil | 1 minerai + 1 bois | Forge | S'use à l'usage |

### 4.3 Pourquoi ces règles créent une économie
- **Les denrées périssent** → on ne peut pas tout stocker, il faut échanger.
- **Les outils s'usent** et doublent la production → demande permanente pour le forgeron.
- **L'hiver exige du bois** → le bûcheron devient indispensable à une saison.
- **Les recettes en chaîne** (blé → farine → pain) → dépendances entre métiers.

---

> Les valeurs exactes (durées, rendements, vitesses des besoins) sont réglées dans [`village/donnees.py`](../village/donnees.py).

## 5. Les villageois

### 5.1 Identité
- Prénom, âge, courte biographie.
- **Traits de personnalité** (3 sur une liste) : généreux, avare, bavard, méfiant, travailleur, rusé, prudent, curieux…
- **Compétences** (0 à 10) dans chaque activité. Elles progressent avec la pratique. Les compétences de départ orientent sans imposer.

### 5.2 Besoins (0 = satisfait, 100 = critique)

| Besoin | Monte quand… | Baisse quand… |
|---|---|---|
| Faim | Le temps passe | On mange |
| Fatigue | On travaille, on marche | On dort |
| Froid | Hiver, nuit, sans feu | On brûle du bois chez soi |
| Solitude | On reste seul | On discute |

Un besoin critique **réduit l'efficacité** (on travaille moins bien, on marche lentement). En v1, **personne ne meurt** : un villageois épuisé ou affamé est « affaibli ». La mortalité est une question ouverte (voir §16).

### 5.3 Inventaire
Chaque villageois a un sac (capacité limitée) et un coffre chez lui.

### 5.4 Les 8 villageois de départ

| Prénom | Penchant initial |
|---|---|
| Marthe | Paysanne |
| Paul | Bûcheron |
| Élise | Pêcheuse |
| Gaspard | Forgeron |
| Jeanne | Meunière / boulangère |
| Victor | Mineur |
| Rose | Cueilleuse, sans métier fixe |
| Hugo | Sans métier fixe |

Rose et Hugo n'ont pas de métier : c'est volontaire, pour observer quel métier ils choisissent selon les besoins du village.

---

## 6. Le cerveau rapide (code classique)

À chaque pas, chaque villageois exécute sa **tâche courante** (aller à la forêt, couper du bois, rentrer, manger…).

Quand il n'a pas de tâche, il en choisit une par **notation d'utilité** :
chaque action possible reçoit une note selon ses besoins et son plan du jour, et il prend la meilleure.

Exemple : faim à 80 → « manger » obtient une note très haute ; si le sac est vide → « aller chercher à manger » ou « demander à quelqu'un ».

Le cerveau rapide suit le **plan du jour** décidé par le cerveau lent (« aujourd'hui je coupe du bois le matin et je vais échanger au marché l'après-midi »), mais il peut l'interrompre en cas d'urgence.

---

## 7. Le cerveau lent (LLM)

### 7.1 Quand le LLM est sollicité

| Déclencheur | Fréquence typique |
|---|---|
| Réveil : planifier la journée | 1 / jour |
| Rencontre avec un autre villageois (s'il y a quelque chose à dire ou échanger) | 1–3 / jour |
| Proposition d'échange reçue | variable |
| Situation inattendue (pénurie, outil cassé, refus) | rare |
| Coucher : bilan de la journée et résumé des souvenirs | 1 / jour |

Objectif : **4 à 6 appels par villageois et par jour simulé**.

### 7.2 Format des demandes
Les petits modèles raisonnent mal en texte libre. Chaque demande :
1. décrit la situation **à la première personne et sans chiffres bruts** ;
2. rappelle les souvenirs pertinents ;
3. propose un **menu fermé** d'actions ;
4. exige une réponse **JSON** : `{"pensee": "...", "choix": "B", "parole": "..."}`.

Exemple de situation présentée :

> Tu es Marthe. C'est le matin, l'automne touche à sa fin. Tu as faim, et il ne te reste que deux pains. Ta charrue est presque usée. Hier, Gaspard t'a dit qu'il manquait de minerai.
> Que fais-tu aujourd'hui ?
> A) Récolter le blé toute la journée
> B) Aller voir Gaspard pour lui proposer du blé contre une nouvelle charrue
> C) Moudre ton blé au moulin
> D) Aller sur la place discuter

### 7.3 Validation
- Le code vérifie que la réponse est un JSON valide et que le choix existe.
- En cas d'échec : une nouvelle tentative, puis **choix par défaut** du cerveau rapide.
- La « pensée » est enregistrée et affichée à l'observateur. Elle n'a aucun effet direct sur le monde.

### 7.4 File d'attente
Un seul appel LLM à la fois. Les demandes sont mises en file avec une **priorité** (une conversation en cours passe avant un bilan de journée). Pendant l'attente, l'agent continue sa routine.

---

## 8. Le troc

### 8.1 Règles
- **Pas de monnaie** au départ.
- Échange uniquement **en face à face** (les deux villageois sur des cases voisines).
- Protocole : `proposition → (contre-proposition)* → accepte | refuse`, **3 tours maximum**.
- L'échange est **atomique** : soit les deux reçoivent leur part, soit rien ne se passe.

### 8.2 Valeur subjective
Il n'y a pas de prix officiel. Chaque villageois juge une offre selon :
- ses besoins actuels (un affamé paie cher le pain) ;
- ce qu'il possède déjà en trop ;
- sa relation avec l'autre (confiance) ;
- sa personnalité (avare, généreux…).

### 8.3 Promesses et dettes
Un villageois peut proposer une **promesse** : « je te donne ce poisson maintenant, tu me donneras du bois demain ».
- Les promesses sont enregistrées.
- Une promesse tenue augmente la confiance, une promesse rompue la fait chuter **et se répand en rumeur**.

C'est un premier pas vers le crédit, sans l'imposer.

### 8.4 Ce qu'on veut observer
- Est-ce qu'une ressource devient **monnaie d'échange** de fait (blé, poisson fumé, outils…) ?
- Est-ce qu'un **lieu de marché** apparaît (la place) ?
- Est-ce que des **taux d'échange** stables se forment ?

---

## 9. Les métiers

- Un métier n'est **pas une étiquette imposée** : c'est l'activité principale qu'un villageois choisit de pratiquer.
- Il est réévalué lors du **bilan du soir** : « est-ce que ce que je fais me permet de vivre ? ».
- Changer de métier coûte : les compétences dans la nouvelle activité sont plus faibles au début.
- La spécialisation est récompensée : un villageois expérimenté produit plus.

---

## 10. Communication et mémoire

### 10.1 Communication
- Uniquement entre villageois **proches** (même case ou case voisine).
- Conversations **courtes** : 2 à 4 répliques.
- Ce qui est dit est mémorisé par celui qui l'entend → les **rumeurs** circulent naturellement, y compris les fausses.

### 10.2 Mémoire
Chaque villageois a :
- un **journal** de souvenirs à la première personne (« Paul a refusé mon poisson ce matin »), chacun avec une **importance** (1 à 10) ;
- une **fiche par personne connue** : confiance, affection, dettes, ce qu'elle produit ;
- un **résumé de vie** réécrit chaque soir (compression des vieux souvenirs).

Récupération des souvenirs utiles pour une décision : récence + importance + lien avec la situation (personnes et objets présents). Une recherche par sens (« embeddings ») pourra être ajoutée plus tard.

---

## 11. Immersion : ne jamais briser le quatrième mur

Règles strictes, vérifiées par des tests automatiques :

1. **Vocabulaire interdit** dans tout ce que reçoit un agent : simulation, agent, IA, modèle, joueur, tick, jeu, JSON, utilisateur, programme…
2. **Perceptions seulement.** Un villageois ne connaît que ce qu'il voit, entend ou se rappelle. Pas d'accès à l'état global.
3. **Description sensible, pas chiffrée.** « Ton ventre gargouille fort », pas « faim = 82 ».
4. **Le format technique est caché.** La consigne JSON est présentée comme une manière de « noter ses pensées », séparée du récit.
5. **Filtre de sortie.** Si une réponse du LLM contient du vocabulaire hors-monde, elle est rejetée et redemandée.

Limite assumée : un LLM sait, au fond, qu'il est un LLM. On ne crée pas une vraie ignorance, mais un jeu de rôle cohérent et sans faille.

---

## 12. Architecture technique

```
┌──────────────────────────────────────────────────────────┐
│                    MOTEUR (Python)                        │
│                                                          │
│  Monde ──► Boucle de pas ──► Cerveaux rapides (×8)       │
│               │                    │                     │
│               │                    ▼                     │
│               │            File de décisions             │
│               │                    │                     │
│               │                    ▼                     │
│               │         Client LLM ──► Ollama (local)    │
│               ▼                                          │
│     Journal d'événements ──► SQLite (sauvegardes)        │
│               │                                          │
└───────────────┼──────────────────────────────────────────┘
                │ Server-Sent Events (état du monde en direct)
                ▼
┌──────────────────────────────────────────────────────────┐
│              OBSERVATEUR (navigateur web)                 │
│   Carte 2D · Fiche villageois · Journal · Graphiques     │
└──────────────────────────────────────────────────────────┘
```

| Brique | Choix | Raison |
|---|---|---|
| Moteur | Python 3.12+ | Simple, riche en outils IA |
| LLM | Ollama, `gemma3:4b` (secours : `qwen3:4b`), choisi par banc d'essai → [ADR 0003](decisions/0003-choix-du-modele.md) | Local, gratuit, facile à changer |
| Sortie structurée | Mode JSON / grammaire de sortie d'Ollama | Fiabilise les petits modèles |
| Stockage | SQLite | Un seul fichier, sauvegarde et relecture |
| Communication | Server-Sent Events (bibliothèque standard) → [ADR 0004](decisions/0004-affichage-web-sans-dependance.md) | Affichage en direct, rien à installer |
| Affichage | Page web, Canvas 2D sans bibliothèque | Rien à installer, facile à partager |
| Tests | unittest (bibliothèque standard) | Règles du monde, troc, immersion |

Le moteur doit pouvoir tourner **sans affichage** (mode « sans tête ») pour les tests et les longues simulations.

Le **client LLM est interchangeable** : changer de modèle ou passer un jour à une API ne touche qu'un module.

---

## 13. Budget de performance (machine de référence)

Machine de référence : portable Intel Core Ultra 7 255U, 16 Go de mémoire, graphique intégré.

| Hypothèse | Valeur estimée |
|---|---|
| Durée d'un appel LLM | **11,5 s mesurées** avec gemma3:4b et des réponses courtes |
| Appels par villageois et par jour | 4 à 6 |
| Villageois | 8 |
| **Durée réelle d'une journée simulée** | **≈ 8 minutes** |

Mesures du banc d'essai du 17 décembre 2026 ([rapport](../bench/resultats/2026-12-17_1028.md)). Le temps dépend surtout de la **longueur des réponses** : les raccourcir est le premier levier. Les gains possibles via l'accélération Intel (OpenVINO, puce IA) restent à tester.

---

## 14. Observation et mesures

- **Journal d'événements** complet : déplacements, productions, échanges, paroles, pensées.
- **Fiche villageois** : besoins, inventaire, métier, pensées récentes, relations.
- **Tableaux de bord** :
  - taux d'échange implicites entre ressources au fil du temps ;
  - degré de spécialisation de chaque villageois ;
  - répartition des richesses (inégalités) ;
  - réseau des relations (qui fait confiance à qui).
- **Relecture** d'une partie enregistrée.
- **Graine aléatoire** fixe pour pouvoir reproduire une partie (le LLM restant, lui, partiellement imprévisible).

---

## 15. Hors périmètre de la v1

- Mort, naissance, vieillissement.
- Construction de nouveaux bâtiments.
- Monnaie imposée, propriété du terrain, lois, chef de village.
- Événements dramatiques (incendie, épidémie).
- Plus de 15 villageois.

Ces sujets sont candidats pour les versions suivantes (voir [`ROADMAP.md`](../ROADMAP.md)).

---

## 16. Risques et questions ouvertes

| Sujet | Risque / question | Piste |
|---|---|---|
| Lenteur du LLM | Simulation trop lente pour être regardable | Réduire les appels, prompts courts, accélération Intel |
| Qualité des petits modèles | Décisions incohérentes | Menus fermés, validation, banc d'essai de plusieurs modèles |
| Économie bloquée | Tout le monde cueille des baies, plus personne n'échange | Régler la valeur nutritive des baies, les rendements |
| Mémoire qui gonfle | Prompts trop longs | Résumé nocturne, limite stricte de souvenirs injectés |
| Mortalité | Faut-il que les villageois puissent mourir ? | À décider après la v1 |
| Reproductibilité | Le LLM n'est pas déterministe | Température basse + graine fixe + journal complet |
