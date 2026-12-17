# 🏘️ Project City v1

**Une simulation de village où de petits agents IA vivent, travaillent, troquent et se parlent, sans savoir qu'ils sont dans une simulation.**

> 🚧 Projet en construction. Le village vit déjà sur une carte, mais sans IA pour l'instant : les villageois suivent des règles simples. Le cerveau IA arrive au jalon 3.
> Suivez l'avancement jour par jour dans le [journal de bord](journal/).

---

## L'idée

Huit villageois. Des besoins simples : manger, dormir, se chauffer, voir du monde.
Des ressources à récolter et transformer : blé, bois, poisson, minerai.
**Pas de monnaie, seulement du troc.**

Chaque villageois choisit son métier, négocie, se souvient, fait confiance ou se méfie.
Vous, vous observez : la carte du village en 2D, les pensées de chacun, et l'économie qui émerge.

**La question :** à partir de besoins et de troc, quelle société apparaît d'elle-même ?
Spécialisation ? Dettes ? Une monnaie spontanée ? Des inégalités ?

## Principes

- 🧠 **Deux cerveaux** : la routine en code classique, les vraies décisions par un modèle de langage.
- 💻 **100 % local** : tourne sur un ordinateur portable ordinaire avec [Ollama](https://ollama.com), sans service en ligne ni coût.
- 🎭 **Immersion totale** : rien de ce que perçoit un villageois ne trahit la simulation.
- 🔍 **Tout est observable** : chaque échange, parole et pensée est enregistré et peut être rejoué.

## Lancer le village

Il suffit de [Python](https://www.python.org/) 3.12 ou plus récent. Rien d'autre à installer.

```
git clone https://github.com/farfadetMalicieuxDIVTEC/project-city-v1.git
cd project-city-v1
py -m village
```

(Sous macOS ou Linux, remplacer `py` par `python3`.)

La carte s'ouvre dans le navigateur. Boutons ⏸ ×1 ×4 ×16 ×64 pour régler la vitesse. Molette pour zoomer, glisser pour se déplacer, clic sur un villageois pour le suivre et ouvrir sa fiche.

Pour que les villageois **pensent, se parlent et troquent**, installer [Ollama](https://ollama.com) puis le modèle : `ollama pull gemma3:4b`. Sans lui, le village vit quand même, mais en silence.

Autres commandes :

| Commande | Effet |
|---|---|
| `py -m village --sans-affichage --jours 40` | Simule 40 jours sans affichage et résume l'état du village |
| `py -m village --graine 7` | Un autre village (même graine = même histoire) |
| `py -m village --sans-ia` | Sans le modèle de langage |
| `py -m village --modele qwen3:4b` | Avec un autre modèle Ollama |
| `py -m unittest` | Lance les tests |

## Documentation

| Document | Contenu |
|---|---|
| [Document de conception](docs/conception.md) | La référence : monde, villageois, troc, mémoire, architecture |
| [Décisions d'architecture](docs/decisions/) | Pourquoi chaque grand choix a été fait |
| [Feuille de route](ROADMAP.md) | Les étapes prévues |
| [Journal de bord](journal/) | Le suivi quotidien du projet |
| [Historique des versions](CHANGELOG.md) | Ce qui change à chaque version |

## Statut

| Jalon | État |
|---|---|
| 0. Conception | ✅ Terminé |
| 1. Banc d'essai LLM | ✅ `gemma3:4b` retenu, 11,5 s par décision : [résultats](bench/resultats/2026-12-17_1028.md) |
| 2. Monde sans IA + carte | ✅ Le village vit sur la carte (sauvegarde encore à faire) |
| 3. Premiers villageois pensants | ⏳ |
| 4. Troc | ⏳ |
| 5. Observateur graphique | ⏳ |

## Licence

[MIT](LICENSE) : libre d'utiliser, modifier et partager.
