"""Le troc : ce que chacun a en trop, ce qui lui manque, et la vérification d'un échange.

L'IA propose un accord au cours d'une conversation ; ce module décide s'il est
possible et raisonnable, puis l'exécute. Voir docs/conception.md §8 et
docs/decisions/0006-troc.md.

Règles :
- échange en face à face, entre deux villageois qui se parlent ;
- atomique : les deux reçoivent leur part, ou rien ne bouge ;
- pas de prix officiel : chacun juge selon ses besoins (valeur subjective).
"""

from .donnees import COMESTIBLES, METIERS, OBJETS, PRODUIT_SANS_METIER, RECETTES, compter

# Valeur de base d'une unité : à peu près le travail qu'il faut pour l'obtenir.
VALEUR_DE_BASE = {"blé": 2, "bois": 3, "baies": 2, "poisson": 7, "minerai": 6, "farine": 7,
                  "pain": 14, "poisson fumé": 10, "outil": 25}
QUANTITE_MAX = 6  # par côté d'un échange
SAISONS_FROIDES = {"automne", "hiver"}
GENEREUX = {"généreuse", "généreux", "attentionnée", "attentionné", "doux", "douce"}


def produit(v) -> str:
    return METIERS.get(v.metier, PRODUIT_SANS_METIER)


def _ingredients(objet: str) -> dict:
    """Ingrédients directs de la recette d'un objet (vide si on le récolte)."""
    return RECETTES.get(objet, {}).get("entrees", {})


def a_garder(v, objet: str, saison: str) -> int:
    """Combien un villageois veut garder pour lui-même de cet objet."""
    garde = 1
    if OBJETS[objet]["nourrit"]:
        garde = 2
    if objet == "bois":
        garde = 2 if saison in SAISONS_FROIDES else 1
    besoin_recette = _ingredients(produit(v)).get(objet, 0)
    for sous_objet in _ingredients(produit(v)):
        besoin_recette = max(besoin_recette, _ingredients(sous_objet).get(objet, 0))
    garde = max(garde, besoin_recette)
    if objet == "outil":
        garde = 1
    return garde


def surplus(v, saison: str) -> dict:
    """Ce qu'il peut céder sans se mettre en difficulté."""
    return {o: n - a_garder(v, o, saison) for o, n in v.inventaire.resume().items()
            if n - a_garder(v, o, saison) > 0}


def besoins(v, saison: str) -> list[str]:
    """Ce qui lui manque, du plus pressant au moins pressant.
    « nourriture » veut dire : n'importe quoi qui se mange."""
    inv = v.inventaire
    manque = []
    vivres = sum(inv.quantite(o) for o in COMESTIBLES)
    if vivres < 2:
        manque.append("nourriture")
    if saison in SAISONS_FROIDES and inv.quantite("bois") < 2 and produit(v) != "bois":
        manque.append("bois")
    cible = produit(v)
    for ingredient, n in _ingredients(cible).items():
        if inv.quantite(ingredient) < n and ingredient not in manque:
            sous = _ingredients(ingredient)
            if sous and all(inv.quantite(s) >= k for s, k in sous.items()):
                continue  # il peut le fabriquer lui-même
            manque.append(ingredient)
    if v.usure_outil == 0 and inv.quantite("outil") == 0 and cible != "outil" \
            and v.metier in ("paysan", "bûcheron", "mineur", "pêcheur"):
        manque.append("outil")
    return manque


def valeur(v, objet: str, n: int, saison: str) -> float:
    """Ce que vaut, pour ce villageois, recevoir (ou céder) n unités de cet objet."""
    base = VALEUR_DE_BASE[objet] * n
    manque = besoins(v, saison)
    if objet in manque or ("nourriture" in manque and OBJETS[objet]["nourrit"]):
        return base * 2  # un affamé paie cher le pain
    if surplus(v, saison).get(objet, 0) >= n:
        return base * 0.6  # ce qu'on a en trop vaut moins à ses yeux
    return base


def en_mots(v, saison: str) -> str:
    """Résumé pour le modèle : ce qu'il peut céder et ce qui lui manque."""
    trop = ", ".join(compter(o, n) for o, n in surplus(v, saison).items()) or "rien"
    manque = ", ".join(besoins(v, saison)) or "rien de pressant"
    return f"Peut céder : {trop}. Lui manque : {manque}."


def complementaires(a, b, saison: str) -> bool:
    """Vrai si l'un a en trop ce dont l'autre a besoin."""
    def aide(x, y):
        trop = surplus(x, saison)
        return any(o in trop or (o == "nourriture" and any(c in trop for c in COMESTIBLES))
                   for o in besoins(y, saison))
    return aide(a, b) or aide(b, a)


def verifier(a, b, accord: dict, saison: str) -> tuple[bool, str]:
    """L'accord est-il possible et raisonnable pour les deux ? Renvoie (oui/non, raison).

    accord = {donneur, donne_objet, donne_n, recoit_objet, recoit_n}
    Le donneur cède donne_n donne_objet ; l'autre lui rend recoit_n recoit_objet
    (recoit_n = 0 : c'est un cadeau).
    """
    noms = {a.nom: a, b.nom: b}
    if accord.get("donneur") not in noms:
        return False, "on ne sait pas qui donne"
    donneur = noms[accord["donneur"]]
    autre = b if donneur is a else a
    objet, n = accord.get("donne_objet"), int(accord.get("donne_n") or 0)
    retour, m = accord.get("recoit_objet"), int(accord.get("recoit_n") or 0)
    if retour in (None, "rien"):
        m = 0
    if objet not in OBJETS or not 1 <= n <= QUANTITE_MAX or (m and retour not in OBJETS) \
            or not 0 <= m <= QUANTITE_MAX or (m and retour == objet):
        return False, "l'accord n'a pas de sens"
    if donneur.inventaire.quantite(objet) < n:
        return False, f"{donneur.nom} n'avait pas assez de {objet}"
    if m and autre.inventaire.quantite(retour) < m:
        return False, f"{autre.nom} n'avait pas assez de {retour}"

    # Chacun y gagne-t-il à ses propres yeux ?
    cede_donneur = valeur(donneur, objet, n, saison)
    gagne_donneur = valeur(donneur, retour, m, saison) if m else 0
    cede_autre = valeur(autre, retour, m, saison) if m else 0
    gagne_autre = valeur(autre, objet, n, saison)
    genereux = bool(GENEREUX & set(donneur.traits))
    if not m:  # un cadeau : seulement ce qu'on a en trop, ou par bonté pour qui en manque
        if surplus(donneur, saison).get(objet, 0) < n and not (genereux and gagne_autre > cede_donneur):
            return False, f"{donneur.nom} ne pouvait pas se permettre ce cadeau"
        return True, "cadeau"
    tolerance = 1.6 if genereux else 1.25
    if cede_donneur > gagne_donneur * tolerance:
        return False, f"{donneur.nom} y perdait trop"
    if cede_autre > gagne_autre * 1.25:
        return False, f"{autre.nom} y perdait trop"
    return True, "échange"


def executer(a, b, accord: dict) -> None:
    """Exécute un accord vérifié. Atomique : tout ou rien."""
    noms = {a.nom: a, b.nom: b}
    donneur = noms[accord["donneur"]]
    autre = b if donneur is a else a
    objet, n = accord["donne_objet"], int(accord["donne_n"])
    retour, m = accord.get("recoit_objet"), int(accord.get("recoit_n") or 0)
    if retour in (None, "rien"):
        m = 0
    if donneur.inventaire.quantite(objet) < n or (m and autre.inventaire.quantite(retour) < m):
        raise ValueError("l'un des deux n'a plus ce qu'il faut")
    donneur.inventaire.transferer(objet, n, autre.inventaire)
    if m:
        autre.inventaire.transferer(retour, m, donneur.inventaire)


def decrire(accord: dict) -> str:
    """« Marthe donne 3 gerbes de blé à Jeanne contre 1 bûche »."""
    m = int(accord.get("recoit_n") or 0)
    texte = f"{compter(accord['donne_objet'], int(accord['donne_n']))}"
    if m and accord.get("recoit_objet") not in (None, "rien"):
        return texte + f" contre {compter(accord['recoit_objet'], m)}"
    return texte + " (cadeau)"


def propositions(a, b, saison: str, maximum: int = 3) -> list[dict]:
    """Les échanges possibles et acceptables pour les deux, calculés par le code.

    L'IA choisit dans cette liste (ou aucun) : elle ne peut pas inventer un échange
    impossible. Les plus utiles (ceux qui comblent un manque) viennent en premier.
    """
    trouves = []
    for donneur, autre in ((a, b), (b, a)):
        manque = besoins(autre, saison)
        trop_d, trop_a = surplus(donneur, saison), surplus(autre, saison)
        voulus = [o for o in trop_d if o in manque or ("nourriture" in manque and OBJETS[o]["nourrit"])]
        for objet in voulus:
            n = min(trop_d[objet], 3 if OBJETS[objet]["nourrit"] else 4)
            # D'abord un vrai échange : la plus petite contrepartie qui convient aux deux.
            for retour, dispo in sorted(trop_a.items(), key=lambda kv: -VALEUR_DE_BASE[kv[0]]):
                if retour == objet:
                    continue
                for m in range(1, min(dispo, QUANTITE_MAX) + 1):
                    for k in range(n, 0, -1):
                        accord = {"conclu": True, "donneur": donneur.nom, "donne_objet": objet,
                                  "donne_n": k, "recoit_objet": retour, "recoit_n": m}
                        if verifier(a, b, accord, saison)[0]:
                            trouves.append(accord)
                            break
                    else:
                        continue
                    break
            cadeau = {"conclu": True, "donneur": donneur.nom, "donne_objet": objet,
                      "donne_n": min(n, 2), "recoit_objet": "rien", "recoit_n": 0}
            if verifier(a, b, cadeau, saison)[0]:
                trouves.append(cadeau)
    uniques = []
    for p in trouves:
        if p not in uniques:
            uniques.append(p)
    return uniques[:maximum]



def phrase(accord: dict, a, b) -> str:
    """« Paul donne 4 bûches à Jeanne, qui lui donne 1 pain en retour »."""
    donneur = accord["donneur"]
    autre = b.nom if donneur == a.nom else a.nom
    texte = f"{donneur} donne {compter(accord['donne_objet'], int(accord['donne_n']))} à {autre}"
    if int(accord.get("recoit_n") or 0) and accord.get("recoit_objet") not in (None, "rien"):
        return texte + f", qui lui donne {compter(accord['recoit_objet'], int(accord['recoit_n']))} en retour"
    return texte + ", sans rien demander en retour (un cadeau)"
