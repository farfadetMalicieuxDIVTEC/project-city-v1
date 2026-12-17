"""Le cerveau rapide : la routine des villageois, en code classique (sans IA).

Deux fonctions :
- `choisir_tache` note chaque besoin et choisit ce qu'il y a de plus urgent ;
- `executer` fait avancer la tâche d'un tick : un pas vers la cible, ou l'action sur place.

Voir docs/decisions/0002-architecture-deux-cerveaux.md.
"""

from .donnees import (DUREE_FEU, UNITES, OBJETS, PECHE_CHANCE, RECETTES, RECOLTES,
                      RECOLTES_AVEC_OUTIL, SAISONS_SEMAILLES, STOCK_SUFFISANT, compter)
from .villageois import Tache, Villageois

# Nourriture qu'on trouve directement dans la nature.
NOURRITURE_SAUVAGE = ["baies", "poisson"]
PROVISIONS = 4  # nombre de portions rapportées quand on va chercher à manger


# --- Choix de la tâche ---------------------------------------------------------
def notes(v: Villageois, nuit: bool) -> dict:
    """Note d'urgence de chaque besoin. La plus haute l'emporte."""
    b = v.besoins
    p = v.priorite  # le plan du jour choisi par l'IA, s'il y en a un
    seuil_vivres = 15 if p == "provisions" else 25
    n = {
        "dormir": b["fatigue"] + (60 if nuit else 0) if (nuit or b["fatigue"] > 50) else 0,
        "manger": b["faim"] * 1.3 if b["faim"] > 35 or (b["faim"] > seuil_vivres and not nuit
                                                          and not a_des_vivres(v)) else 0,
        "chauffer": b["froid"] * 1.2 if b["froid"] > 35 else 0,
        "socialiser": b["solitude"] * 0.7 if b["solitude"] > 50 and not nuit else 0,
        "travailler": 0 if nuit else 45,
        "flaner": 10,
        "troquer": 50 if v.envie_marche and not nuit else 0,
    }
    if not nuit:
        if p == "travail":
            n["travailler"] += 10
        elif p == "compagnie" and b["solitude"] > 25:
            n["socialiser"] = max(n["socialiser"], 30 + b["solitude"] * 0.5)
        elif p == "repos":
            n["flaner"] = 40
    return n


def a_des_vivres(v: Villageois) -> bool:
    return any(OBJETS[lot[0]]["nourrit"] for lot in v.inventaire.lots)


def choisir_tache(v: Villageois, sim) -> Tache:
    classement = sorted(notes(v, sim.temps.est_nuit).items(), key=lambda kv: kv[1], reverse=True)
    for besoin, note in classement:
        if note <= 0:
            continue
        tache = {
            "dormir": _tache_dormir,
            "manger": _tache_manger,
            "chauffer": _tache_chauffer,
            "socialiser": _tache_socialiser,
            "travailler": _tache_travailler,
            "flaner": _tache_flaner,
            "troquer": _tache_troquer,
        }[besoin](v, sim)
        if tache:
            return tache
    return _tache_flaner(v, sim)


def _tache_dormir(v, sim):
    return Tache("dormir", "va se coucher", "dormir", cible=v.maison)


def _tache_manger(v, sim):
    if a_des_vivres(v) and v.besoins["faim"] > 35:
        return Tache("manger", "mange", "manger")
    if OBJETS.get(v.produit_vise, {}).get("nourrit") and v.besoins["faim"] < 70:
        tache = obtenir(v, sim, v.produit_vise, objectif=PROVISIONS, nom="manger")
        if tache:
            return tache  # on mange ce qu'on produit, si on a le temps
    # Sinon, la nourriture sauvage la plus rentable compte tenu du trajet.
    meilleure, meilleur_cout = None, float("inf")
    for objet in NOURRITURE_SAUVAGE:
        tache = obtenir(v, sim, objet, objectif=PROVISIONS, nom="manger")
        if tache:
            cout = (2 * _distance(v.pos, tache.cible) + PROVISIONS * _ticks_par_unite(objet, sim)) \
                / (PROVISIONS * OBJETS[objet]["nourrit"])
            if cout < meilleur_cout:
                meilleure, meilleur_cout = tache, cout
    if meilleure:
        meilleure.description = "va chercher à manger : " + meilleure.description
    return meilleure


def _ticks_par_unite(objet, sim):
    if objet == "poisson":
        return 1 / PECHE_CHANCE[sim.temps.saison]
    return RECOLTES[objet]["duree"]


def _tache_chauffer(v, sim):
    if sim.feux.get(v.maison, 0) > 0:
        return Tache("chauffer", "se réchauffe au coin du feu", "rester", cible=v.maison, duree=12)
    if v.inventaire.quantite("bois") > 0:
        return Tache("chauffer", "rentre allumer un feu", "allumer_feu", cible=v.maison)
    return obtenir(v, sim, "bois", objectif=2, nom="chauffer")


def _tache_socialiser(v, sim):
    cases = [(x, y) for x in range(22, 25) for y in range(22, 25)]
    return Tache("socialiser", "retrouve du monde sur la place", "rester",
                 cible=sim.rng.choice(cases), duree=8)


def _tache_troquer(v, sim):
    v.envie_marche = False
    cases = [(x, y) for x in range(22, 25) for y in range(22, 25)]
    return Tache("troquer", "va sur la place pour troquer", "rester",
                 cible=sim.rng.choice(cases), duree=15)


def _tache_travailler(v, sim):
    produit = v.produit_vise
    assez = v.inventaire.quantite(produit) >= STOCK_SUFFISANT.get(produit, 10)
    if produit == "blé":
        # Le paysan ressème toujours, même grenier plein : sinon les champs restent nus.
        tache = None if assez else obtenir(v, sim, "blé", objectif=3)
        if tache:
            return tache
        vides = sim.carte.champs_vides()
        if sim.temps.saison in SAISONS_SEMAILLES and vides:
            cible = min(vides, key=lambda p: _distance(v.pos, p))
            return Tache("travailler", "sème le blé", "semer", cible=cible)
        return None
    if assez:
        return None  # assez pourvu : il fera autre chose
    return obtenir(v, sim, produit, objectif=3)


def _tache_flaner(v, sim):
    mx, my = v.maison
    for _ in range(10):
        cible = (mx + sim.rng.randint(-4, 4), my + sim.rng.randint(-4, 4))
        if sim.carte.franchissable(*cible):
            return Tache("flaner", "flâne près de chez soi", "rester", cible=cible, duree=4)
    return Tache("flaner", "se repose", "rester", duree=4)


def obtenir(v: Villageois, sim, objet: str, objectif: int = 1, nom: str = "travailler",
            profondeur: int = 0) -> Tache | None:
    """Première étape pour se procurer `objet` : le récolter, ou fabriquer sa recette
    après être allé chercher les ingrédients qui manquent."""
    if profondeur > 3:
        return None
    if objet in RECETTES:
        recette = RECETTES[objet]
        for entree, n in recette["entrees"].items():
            manque = n - v.inventaire.quantite(entree)
            if manque > 0:
                return obtenir(v, sim, entree, objectif=manque, nom=nom, profondeur=profondeur + 1)
        lieu = sim.carte.batiment(recette["lieu"])
        if not lieu:
            return None
        return Tache(nom, recette["verbe"], "fabriquer", cible=(lieu["x"], lieu["y"]), objet=objet)
    if objet in RECOLTES:
        cible = _source_accessible(v, sim, objet)
        if cible is None:
            return None
        return Tache(nom, RECOLTES[objet]["verbe"], "recolter", cible=cible, objet=objet,
                     objectif=objectif)
    return None


def _distance(a: tuple, b: tuple) -> int:
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def _source_accessible(v, sim, ressource):
    sources = sorted(sim.carte.sources(ressource), key=lambda p: _distance(v.pos, p))
    for pos in sources[:6]:
        if sim.carte.chemin(v.pos, pos) is not None:
            return pos
    return None


# --- Exécution -----------------------------------------------------------------
def executer(v: Villageois, sim) -> None:
    t = v.tache
    if t is None:
        return
    if t.cible is not None and v.pos != t.cible:
        if v.affaibli and sim.temps.tick % 2:
            return  # affaibli : il avance deux fois moins vite
        if t.trajet is None:
            t.trajet = sim.carte.chemin(v.pos, t.cible)
        if not t.trajet:
            v.tache = None  # inaccessible : il choisira autre chose
            return
        v.x, v.y = t.trajet.pop(0)
        return
    ACTIONS[t.action](v, sim, t)


def _finir(v, sim, t):
    if t.action == "recolter" and t.obtenu:
        sim.noter(v, "recolte", f"{v.nom} {RECOLTES[t.objet]['passe']} {compter(t.objet, t.obtenu)}.")
    v.tache = None


def _recolter(v, sim, t):
    carte = sim.carte
    if not carte.disponible(t.objet, v.pos):
        return _finir(v, sim, t)
    avec_outil = v.usure_outil > 0 and t.objet in RECOLTES_AVEC_OUTIL
    if t.objet == "poisson":
        chance = PECHE_CHANCE[sim.temps.saison] * (2 if avec_outil else 1)
        if sim.rng.random() >= chance:
            return
    else:
        t.progression += 2 if avec_outil else 1
        if t.progression < RECOLTES[t.objet]["duree"]:
            return
        t.progression = 0
        carte.prendre(t.objet, v.pos)
    v.inventaire.ajouter(t.objet, 1, sim.temps.tick)
    t.obtenu += 1
    if avec_outil:
        v.usure_outil -= 1
        if v.usure_outil == 0:
            sim.noter(v, "outil", f"L'outil de {v.nom} s'est cassé.")
    if t.obtenu >= t.objectif:
        _finir(v, sim, t)


def _semer(v, sim, t):
    t.progression += 1
    if t.progression >= 2:
        sim.carte.semer(v.pos)
        _finir(v, sim, t)


def _fabriquer(v, sim, t):
    recette = RECETTES[t.objet]
    if t.progression == 0 and any(v.inventaire.quantite(e) < n for e, n in recette["entrees"].items()):
        return _finir(v, sim, t)  # il lui manque un ingrédient : il abandonne
    t.progression += 1
    if t.progression < recette["duree"]:
        return
    for entree, n in recette["entrees"].items():
        v.inventaire.retirer(entree, n)
    v.inventaire.ajouter(t.objet, recette["quantite"], sim.temps.tick)
    sim.noter(v, "fabrication", f"{v.nom} {recette['passe']} {compter(t.objet, recette['quantite'])}.")
    _finir(v, sim, t)


def _manger(v, sim, t):
    # Il mange d'abord ce qui va pourrir le plus vite.
    lots = [lot for lot in v.inventaire.lots if OBJETS[lot[0]]["nourrit"]]
    if lots:
        objet = min(lots, key=lambda lot: float("inf") if lot[2] is None else lot[2])[0]
        v.inventaire.retirer(objet, 1)
        v.besoins["faim"] = max(0.0, v.besoins["faim"] - OBJETS[objet]["nourrit"])
        singulier = UNITES[objet][0]
        article = "une" if singulier.split()[0] in ("poignée", "gerbe", "bûche") else "un"
        sim.noter(v, "repas", f"{v.nom} mange {article} {singulier}.")
    _finir(v, sim, t)


def _dormir(v, sim, t):
    if not v.dort:
        v.dort = True
        if v.besoins["froid"] > 20 and sim.feux.get(v.maison, 0) <= 0 and v.inventaire.retirer("bois", 1):
            sim.feux[v.maison] = DUREE_FEU
            sim.noter(v, "feu", f"{v.nom} allume un feu avant de dormir.")
        sim.noter(v, "sommeil", f"{v.nom} va se coucher.")
        return
    reveil = not sim.temps.est_nuit and v.besoins["fatigue"] <= 30
    if reveil or v.besoins["faim"] > 85:
        v.dort = False
        sim.noter(v, "sommeil", f"{v.nom} se réveille.")
        _finir(v, sim, t)


def _allumer_feu(v, sim, t):
    if v.inventaire.retirer("bois", 1):
        sim.feux[v.maison] = sim.feux.get(v.maison, 0) + DUREE_FEU
        sim.noter(v, "feu", f"{v.nom} allume un feu chez soi.")
    _finir(v, sim, t)


def _rester(v, sim, t):
    t.duree -= 1
    if t.duree <= 0:
        _finir(v, sim, t)


ACTIONS = {
    "recolter": _recolter,
    "semer": _semer,
    "fabriquer": _fabriquer,
    "manger": _manger,
    "dormir": _dormir,
    "allumer_feu": _allumer_feu,
    "rester": _rester,
}
