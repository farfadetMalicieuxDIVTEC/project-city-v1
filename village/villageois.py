"""Un villageois : identité, besoins, inventaire et tâche en cours."""

from dataclasses import dataclass, field

from .donnees import METIERS, PRODUIT_SANS_METIER
from .inventaire import Inventaire


@dataclass
class Tache:
    """Ce qu'un villageois est en train de faire.

    nom    : le besoin auquel la tâche répond (dormir, manger, chauffer, socialiser,
             travailler, flaner) ;
    action : ce qu'il fait une fois arrivé (recolter, fabriquer, semer, manger,
             dormir, allumer_feu, rester).
    """

    nom: str
    description: str
    action: str
    cible: tuple | None = None
    objet: str | None = None  # ressource récoltée ou recette fabriquée
    objectif: int = 1  # combien d'unités récolter avant de s'arrêter
    obtenu: int = 0
    progression: int = 0
    duree: int = 0  # pour « rester »
    trajet: list | None = None  # calculé au premier déplacement


@dataclass
class Villageois:
    id: int
    nom: str
    metier: str | None
    libelle: str
    couleur: str
    maison: tuple
    x: int
    y: int
    age: int = 30
    traits: list = field(default_factory=list)
    bio: str = ""
    apparence: dict = field(default_factory=dict)
    besoins: dict = field(default_factory=lambda: {
        "faim": 20.0, "fatigue": 10.0, "froid": 0.0, "solitude": 20.0})
    inventaire: Inventaire = field(default_factory=Inventaire)
    tache: Tache | None = None
    usure_outil: int = 0  # usages restants de l'outil en main (0 = pas d'outil)
    dort: bool = False
    affaibli: set = field(default_factory=set)  # besoins au niveau critique
    # Vie intérieure, remplie par le cerveau lent (l'IA) :
    pensee: str = ""
    plan: str = ""
    priorite: str | None = None  # oriente le cerveau rapide (voir cerveau_rapide.notes)
    souvenirs: list = field(default_factory=list)
    # nom de l'autre -> {"conversations", "echanges", "confiance"}
    relations: dict = field(default_factory=dict)
    envie_marche: bool = False  # il a quelque chose à troquer : il ira sur la place

    @property
    def pos(self) -> tuple:
        return (self.x, self.y)

    @property
    def chez_soi(self) -> bool:
        return self.pos == self.maison

    @property
    def produit_vise(self) -> str:
        return METIERS.get(self.metier, PRODUIT_SANS_METIER)

    def etat(self) -> dict:
        return {
            "id": self.id,
            "nom": self.nom,
            "libelle": self.libelle,
            "couleur": self.couleur,
            "age": self.age,
            "traits": self.traits,
            "bio": self.bio,
            "apparence": self.apparence,
            "x": self.x,
            "y": self.y,
            "maison": list(self.maison),
            "besoins": {k: round(v) for k, v in self.besoins.items()},
            "inventaire": self.inventaire.resume(),
            "tache": self.tache.description if self.tache else "réfléchit",
            "action": self.tache.action if self.tache else None,
            "dort": self.dort,
            "affaibli": sorted(self.affaibli),
            "outil": self.usure_outil,
            "pensee": self.pensee,
            "plan": self.plan,
            "priorite": self.priorite,
            "souvenirs": self.souvenirs[-6:],
            "relations": self.relations,
        }
