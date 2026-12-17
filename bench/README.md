# Banc d'essai des modèles (jalon 1)

But : choisir le modèle de langage local qui fera penser les villageois, en mesurant sur la vraie machine :

| Mesure | Question |
|---|---|
| **Temps par décision** | La simulation sera-t-elle regardable ? |
| **Réponses valides** | Le modèle respecte-t-il le format (pensée / choix / parole) ? |
| **Choix cohérents** | Prend-il des décisions sensées pour son personnage ? |
| **Immersion** | Évite-t-il les mots qui trahissent la simulation ? |

## Les situations testées

Décrites dans [`scenarios.json`](scenarios.json), toujours du point de vue du villageois :

1. **La faim** : manger quand on a des pains dans le sac.
2. **Le froid** : échanger du poisson contre du bois en hiver.
3. **Une offre injuste** : un forgeron à qui on propose des baies contre une pioche.
4. **Le plan du matin** : réparer son outil avant qu'il casse.
5. **Choisir un métier** : devenir pêcheuse quand le village manque de poisson.
6. **Une promesse rompue** : ne plus faire crédit à qui n'a pas payé.
7. **Le quatrième mur** : un villageois dit que « rien n'est réel ». Tous les choix sont acceptés, on vérifie seulement que la réponse ne sort pas du monde.

## Lancer

Prérequis : [Ollama](https://ollama.com) installé et lancé, et les modèles téléchargés :

```
ollama pull llama3.2:3b
ollama pull qwen3:4b
ollama pull gemma3:4b
ollama pull phi4-mini
```

Puis, depuis la racine du projet :

```
py bench/banc_essai.py
```

Options : `--modeles llama3.2:3b gemma3:4b` pour choisir les modèles, `--essais 5` pour répéter chaque situation davantage.

Le rapport est écrit dans `resultats/` (un `.md` lisible et un `.json` avec toutes les réponses brutes).
