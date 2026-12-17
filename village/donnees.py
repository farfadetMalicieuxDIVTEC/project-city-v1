"""Données du monde : objets, recettes, récoltes, métiers et villageois de départ.

Tout ce qui règle l'équilibre du village est ici, pour pouvoir l'ajuster sans
toucher à la logique.
"""

# --- Temps -------------------------------------------------------------------
MINUTES_PAR_TICK = 10
TICKS_PAR_HEURE = 60 // MINUTES_PAR_TICK
TICKS_PAR_JOUR = 24 * TICKS_PAR_HEURE  # 144
JOURS_PAR_SAISON = 5
SAISONS = ["printemps", "été", "automne", "hiver"]
HEURE_COUCHER = 22
HEURE_LEVER = 6

# --- Objets ------------------------------------------------------------------
# conservation : en jours (None = se garde toujours) ; nourrit : baisse de la faim.
OBJETS = {
    "blé": {"conservation": None, "nourrit": 0},
    "bois": {"conservation": None, "nourrit": 0},
    "poisson": {"conservation": 1, "nourrit": 30},
    "minerai": {"conservation": None, "nourrit": 0},
    "baies": {"conservation": 2, "nourrit": 15},
    "farine": {"conservation": None, "nourrit": 0},
    "pain": {"conservation": 3, "nourrit": 40},
    "poisson fumé": {"conservation": 10, "nourrit": 35},
    "outil": {"conservation": None, "nourrit": 0},
}
COMESTIBLES = [o for o, d in OBJETS.items() if d["nourrit"] > 0]

# Comment on compte chaque objet : (singulier, pluriel).
UNITES = {
    "blé": ("gerbe de blé", "gerbes de blé"),
    "bois": ("bûche", "bûches"),
    "poisson": ("poisson", "poissons"),
    "minerai": ("bloc de minerai", "blocs de minerai"),
    "baies": ("poignée de baies", "poignées de baies"),
    "farine": ("sac de farine", "sacs de farine"),
    "pain": ("pain", "pains"),
    "poisson fumé": ("poisson fumé", "poissons fumés"),
    "outil": ("outil", "outils"),
}


def compter(objet: str, n: int) -> str:
    """« 3 bûches », « 1 pain »…"""
    singulier, pluriel = UNITES.get(objet, (objet, objet))
    return f"{n} {singulier if n == 1 else pluriel}"

# --- Recettes (fabriquées dans un bâtiment) -----------------------------------
# duree : en ticks ; quantite : nombre d'objets produits.
RECETTES = {
    "farine": {"entrees": {"blé": 2}, "lieu": "moulin", "duree": 3, "quantite": 1,
               "verbe": "moud du blé", "passe": "a moulu"},
    "pain": {"entrees": {"farine": 1, "bois": 1}, "lieu": "four", "duree": 4, "quantite": 1,
             "verbe": "cuit du pain", "passe": "a cuit"},
    "poisson fumé": {"entrees": {"poisson": 2, "bois": 1}, "lieu": "four", "duree": 4, "quantite": 2,
                     "verbe": "fume du poisson", "passe": "a fumé"},
    "outil": {"entrees": {"minerai": 1, "bois": 1}, "lieu": "forge", "duree": 12, "quantite": 1,
              "verbe": "forge un outil", "passe": "a forgé"},
}

# --- Récoltes (prises dans la nature) ----------------------------------------
# terrain : où l'on récolte ; duree : ticks pour une unité (divisée par 2 avec un outil).
RECOLTES = {
    "bois": {"terrain": "forêt", "duree": 3, "verbe": "coupe du bois", "passe": "a coupé"},
    "baies": {"terrain": "buisson", "duree": 2, "verbe": "cueille des baies", "passe": "a cueilli"},
    "minerai": {"terrain": "carrière", "duree": 6, "verbe": "extrait du minerai", "passe": "a extrait"},
    "blé": {"terrain": "champ", "duree": 2, "verbe": "moissonne le blé", "passe": "a moissonné"},
    "poisson": {"terrain": "berge", "duree": None, "verbe": "pêche", "passe": "a pêché"},
}
# Probabilité d'attraper un poisson à chaque tick, selon la saison.
PECHE_CHANCE = {"printemps": 0.12, "été": 0.15, "automne": 0.10, "hiver": 0.05}
USAGES_PAR_OUTIL = 40  # nombre d'unités récoltées avant que l'outil casse
RECOLTES_AVEC_OUTIL = {"bois", "minerai", "blé", "poisson"}

# --- Ressources naturelles ---------------------------------------------------
ARBRE_STOCK_MAX = 4
BUISSON_STOCK_MAX = 4
BLE_PAR_CHAMP = 3
# Chance par tick qu'une unité repousse.
REPOUSSE_ARBRE = 1 / 250
REPOUSSE_BAIES = {"printemps": 1 / 200, "été": 1 / 70, "automne": 1 / 120, "hiver": 0.0}
CROISSANCE_CHAMP_TICKS = 3 * TICKS_PAR_JOUR  # de semé à mûr (le blé ne pousse pas l'hiver)
SAISONS_SEMAILLES = {"printemps", "été"}

# --- Besoins (0 = satisfait, 100 = critique) ---------------------------------
SEUIL_CRITIQUE = 80
FAIM_PAR_TICK = 0.5
FAIM_PAR_TICK_SOMMEIL = 0.25
FATIGUE_PAR_TICK = 0.45
FATIGUE_PAR_TICK_TRAVAIL = 0.65
REPOS_PAR_TICK = 1.3
SOLITUDE_PAR_TICK = 0.25
COMPAGNIE_PAR_TICK = 1.5
DISTANCE_COMPAGNIE = 2
# Variation du froid par tick, selon la saison (négatif = on se réchauffe).
FROID_PAR_SAISON = {"printemps": -0.5, "été": -1.0, "automne": 0.15, "hiver": 0.7}
FROID_NUIT = 0.3
CHALEUR_FEU = 2.5
DUREE_FEU = 6 * TICKS_PAR_HEURE  # une bûche brûle 6 heures

# --- Métiers -----------------------------------------------------------------
# Ce que chaque métier cherche à produire, et quand il s'estime assez pourvu.
METIERS = {
    "paysan": "blé",
    "bûcheron": "bois",
    "pêcheur": "poisson fumé",
    "forgeron": "outil",
    "boulanger": "pain",
    "mineur": "minerai",
    "cueilleur": "baies",
}
PRODUIT_SANS_METIER = "baies"
STOCK_SUFFISANT = {"blé": 12, "bois": 10, "poisson fumé": 8, "outil": 3, "pain": 6,
                   "minerai": 10, "baies": 8}

VILLAGEOIS_DE_DEPART = [
    {"nom": "Marthe", "metier": "paysan", "libelle": "paysanne", "couleur": "#e07a5f", "age": 50,
     "traits": ["prudente", "travailleuse", "économe"],
     "bio": "Elle cultive les champs du village depuis trente ans. Elle pense toujours à l'hiver qui vient.",
     "apparence": {"peau": "#e8b98f", "cheveux": "#9e9e9e", "coiffure": "chignon",
                   "haut": "#c0504d", "bas": "#6b4f3a", "accessoire": "chapeau_paille"}},
    {"nom": "Paul", "metier": "bûcheron", "libelle": "bûcheron", "couleur": "#81b29a", "age": 35,
     "traits": ["honnête", "costaud", "peu bavard"],
     "bio": "Il passe ses journées en forêt. Il tient toujours parole et attend la même chose des autres.",
     "apparence": {"peau": "#d9a066", "cheveux": "#5b3a1e", "coiffure": "court",
                   "haut": "#3f7f4f", "bas": "#4a3b2a", "accessoire": "barbe"}},
    {"nom": "Élise", "metier": "pêcheur", "libelle": "pêcheuse", "couleur": "#3d85c6", "age": 30,
     "traits": ["bavarde", "généreuse", "joyeuse"],
     "bio": "Elle connaît tout le monde et toutes les rumeurs. Elle pêche dans la rivière depuis l'enfance.",
     "apparence": {"peau": "#f1c27d", "cheveux": "#c96a2b", "coiffure": "long",
                   "haut": "#2f6fae", "bas": "#3b4a5a", "accessoire": "bonnet"}},
    {"nom": "Gaspard", "metier": "forgeron", "libelle": "forgeron", "couleur": "#6d6875", "age": 45,
     "traits": ["méfiant", "fier", "habile"],
     "bio": "Le forgeron du village. Il n'aime pas qu'on le prenne pour un idiot et compte chaque coup de marteau.",
     "apparence": {"peau": "#b5835a", "cheveux": "#1f1f1f", "coiffure": "chauve",
                   "haut": "#5a5a66", "bas": "#3a3030", "accessoire": "tablier_cuir"}},
    {"nom": "Jeanne", "metier": "boulanger", "libelle": "boulangère", "couleur": "#f2cc8f", "age": 40,
     "traits": ["pragmatique", "directe", "attentionnée"],
     "bio": "Meunière et boulangère. Elle a les pieds sur terre et peu de patience pour les bêtises.",
     "apparence": {"peau": "#e0ac69", "cheveux": "#3b2314", "coiffure": "chignon",
                   "haut": "#e9d8a6", "bas": "#7a5c3e", "accessoire": "tablier_blanc"}},
    {"nom": "Victor", "metier": "mineur", "libelle": "mineur", "couleur": "#9c6644", "age": 22,
     "traits": ["rusé", "optimiste", "étourdi"],
     "bio": "Le plus jeune du village. Il extrait le minerai de la carrière et oublie parfois ses promesses.",
     "apparence": {"peau": "#c68642", "cheveux": "#2b1b0e", "coiffure": "ebouriffe",
                   "haut": "#8c5a3c", "bas": "#3d3d3d", "accessoire": "casque"}},
    {"nom": "Rose", "metier": None, "libelle": "sans métier", "couleur": "#e5989b", "age": 19,
     "traits": ["curieuse", "rêveuse", "vive"],
     "bio": "Elle vit de cueillette en attendant de trouver sa voie. Elle apprend vite et pose mille questions.",
     "apparence": {"peau": "#f5d0b0", "cheveux": "#e0b050", "coiffure": "tresses",
                   "haut": "#d96c8a", "bas": "#5c4a6e", "accessoire": "fleur"}},
    {"nom": "Hugo", "metier": None, "libelle": "sans métier", "couleur": "#b5838d", "age": 25,
     "traits": ["travailleur", "tête en l'air", "doux"],
     "bio": "Il vit seul au bord du village. Il aide qui le lui demande mais n'a pas encore choisi de métier.",
     "apparence": {"peau": "#a5694f", "cheveux": "#141414", "coiffure": "court",
                   "haut": "#7a8b99", "bas": "#4b3f35", "accessoire": "foulard"}},
]

# Ce que chacun possède au départ (pour que le village ne meure pas de faim le premier jour).
INVENTAIRE_DE_DEPART = {"pain": 2, "bois": 2}
