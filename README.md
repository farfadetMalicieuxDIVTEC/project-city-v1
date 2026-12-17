# 🏘️ Project City v1

**Une simulation de village où de petits agents IA vivent, travaillent, troquent et se parlent, sans savoir qu'ils sont dans une simulation.**

> 🚧 Projet en phase de préparation : la conception est faite et le modèle de langage est choisi. La simulation elle-même n'est pas encore codée.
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
| 2. Monde sans IA | ⏳ |
| 3. Premiers villageois pensants | ⏳ |
| 4. Troc | ⏳ |
| 5. Observateur graphique | ⏳ |

## Licence

[MIT](LICENSE) : libre d'utiliser, modifier et partager.
