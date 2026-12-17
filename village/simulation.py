"""La simulation : le monde, les villageois et la boucle des ticks."""

import random
from collections import Counter, deque

from . import cerveau_rapide
from .carte import Carte
from .donnees import (CHALEUR_FEU, COMPAGNIE_PAR_TICK, DISTANCE_COMPAGNIE, FAIM_PAR_TICK,
                      FAIM_PAR_TICK_SOMMEIL, FATIGUE_PAR_TICK, FATIGUE_PAR_TICK_TRAVAIL,
                      FROID_NUIT, FROID_PAR_SAISON, INVENTAIRE_DE_DEPART, REPOS_PAR_TICK,
                      SAISONS, SEUIL_CRITIQUE, SOLITUDE_PAR_TICK, USAGES_PAR_OUTIL,
                      VILLAGEOIS_DE_DEPART, compter)
from .temps import Temps
from .villageois import Villageois

# Quel besoin critique interrompt quelle tâche.
REPONSE_AU_BESOIN = {"faim": "manger", "froid": "chauffer", "fatigue": "dormir"}
NOMS_BESOINS = {"faim": "la faim", "fatigue": "la fatigue", "froid": "le froid",
                "solitude": "la solitude"}
ANNONCES_SAISON = {"printemps": "Le printemps revient.", "été": "L'été commence.",
                   "automne": "L'automne arrive.", "hiver": "L'hiver tombe sur le village."}


class Simulation:
    def __init__(self, graine: int = 42, saison_depart: str = "été", heure_depart: int = 6):
        self.cerveau = None  # le cerveau lent (IA), branché par brancher_ia()
        self.ia = {"actif": False, "modele": None, "raison": "désactivée", "en_attente": 0}
        self.rng = random.Random(graine)
        self.carte = Carte(graine)
        self.temps = Temps.a_heure(1, heure_depart, SAISONS.index(saison_depart))
        self.feux: dict[tuple, int] = {}  # maison -> ticks de feu restants
        self.evenements: deque = deque(maxlen=400)
        self.compteur_evenements: Counter = Counter()
        self.villageois: list[Villageois] = []
        for i, modele in enumerate(VILLAGEOIS_DE_DEPART):
            maison = self.carte.maisons_libres()[0]
            maison["proprietaire"] = modele["nom"]
            v = Villageois(id=i, maison=(maison["x"], maison["y"]),
                           x=maison["x"], y=maison["y"], **modele)
            for objet, n in INVENTAIRE_DE_DEPART.items():
                v.inventaire.ajouter(objet, n, self.temps.tick)
            self.villageois.append(v)
        self.noter(None, "jour", f"Jour 1 — {self.temps.saison}. Le village s'éveille.")

    def brancher_ia(self, file, modele: str) -> None:
        from .cerveau_lent import CerveauLent
        self.cerveau = CerveauLent(self, file, modele)
        self.ia = {"actif": True, "modele": modele, "raison": None, "en_attente": 0}

    # --- Journal ---------------------------------------------------------------
    def noter(self, v: Villageois | None, type_: str, texte: str) -> None:
        self.evenements.append({
            "tick": self.temps.tick, "jour": self.temps.jour, "horloge": self.temps.horloge,
            "qui": v.nom if v else None, "type": type_, "texte": texte,
        })
        self.compteur_evenements[type_] += 1

    # --- Boucle ----------------------------------------------------------------
    def pas(self) -> None:
        """Fait avancer le monde de 10 minutes."""
        t = self.temps
        for fait in self.carte.mettre_a_jour(t.saison):
            self.noter(None, "nature", fait)
        for maison in list(self.feux):
            self.feux[maison] -= 1
            if self.feux[maison] <= 0:
                del self.feux[maison]
        for v in self.villageois:
            self._faire_evoluer_besoins(v)
            for objet, n in v.inventaire.perimer(t.tick).items():
                self.noter(v, "perime", f"{compter(objet, n).capitalize()} de {v.nom} ont pourri.")
            if v.usure_outil == 0 and v.inventaire.retirer("outil", 1):
                v.usure_outil = USAGES_PAR_OUTIL
            if v.tache is None or self._doit_interrompre(v):
                v.tache = cerveau_rapide.choisir_tache(v, self)
            cerveau_rapide.executer(v, self)
        if self.cerveau:
            self.cerveau.pas()
            self.ia["en_attente"] = self.cerveau.file.taille()
        saison_avant = t.saison
        t.avancer()
        if t.debut_de_jour:
            self.noter(None, "jour", f"Jour {t.jour} — {t.saison}.")
            if t.saison != saison_avant:
                self.noter(None, "saison", ANNONCES_SAISON[t.saison])

    def avancer(self, ticks: int) -> None:
        for _ in range(ticks):
            self.pas()

    def _doit_interrompre(self, v: Villageois) -> bool:
        if v.tache.nom in ("dormir", "manger"):
            return False
        if v.tache.nom == "discuter" and self.temps.est_nuit:
            return True
        if self.temps.est_nuit and v.tache.nom in ("travailler", "socialiser", "flaner", "troquer"):
            return True  # la nuit tombe : on rentre
        return any(v.besoins[besoin] >= SEUIL_CRITIQUE and v.tache.nom != reponse
                   for besoin, reponse in REPONSE_AU_BESOIN.items())

    def _faire_evoluer_besoins(self, v: Villageois) -> None:
        b = v.besoins
        saison, nuit = self.temps.saison, self.temps.est_nuit
        b["faim"] += FAIM_PAR_TICK_SOMMEIL if v.dort else FAIM_PAR_TICK
        if v.dort:
            b["fatigue"] -= REPOS_PAR_TICK
        elif v.tache and v.tache.nom == "travailler":
            b["fatigue"] += FATIGUE_PAR_TICK_TRAVAIL
        else:
            b["fatigue"] += FATIGUE_PAR_TICK
        froid = FROID_PAR_SAISON[saison] + (FROID_NUIT if nuit and saison != "été" else 0)
        if v.chez_soi:
            if froid > 0:
                froid /= 2  # les murs protègent un peu
            if self.feux.get(v.maison, 0) > 0:
                froid -= CHALEUR_FEU
        b["froid"] += froid
        voisins = any(
            autre is not v and not autre.dort
            and max(abs(autre.x - v.x), abs(autre.y - v.y)) <= DISTANCE_COMPAGNIE
            for autre in self.villageois)
        if voisins and not v.dort:
            b["solitude"] -= COMPAGNIE_PAR_TICK
        else:
            b["solitude"] += SOLITUDE_PAR_TICK
        for besoin in b:
            b[besoin] = min(100.0, max(0.0, b[besoin]))
            critique = b[besoin] >= SEUIL_CRITIQUE
            if critique and besoin not in v.affaibli:
                v.affaibli.add(besoin)
                self.noter(v, "affaibli", f"{v.nom} est affaibli·e par {NOMS_BESOINS[besoin]}.")
            elif not critique and b[besoin] < SEUIL_CRITIQUE - 10:
                v.affaibli.discard(besoin)

    # --- Export pour l'affichage -----------------------------------------------
    def etat(self, nb_evenements: int = 40) -> dict:
        t = self.temps
        return {
            "tick": t.tick,
            "jour": t.jour,
            "horloge": t.horloge,
            "heure": t.minute_du_jour / 60,
            "saison": t.saison,
            "nuit": t.est_nuit,
            "villageois": [v.etat() for v in self.villageois],
            "ressources": self.carte.dynamique(),
            "feux": [list(m) for m in self.feux],
            "evenements": list(self.evenements)[-nb_evenements:],
            "ia": dict(self.ia),
            "bulles": self.cerveau.bulles() if self.cerveau else [],
            "conversations": self.cerveau.conversations_affichables() if self.cerveau else [],
            "echanges": self.cerveau.echanges[-40:] if self.cerveau else [],
        }
