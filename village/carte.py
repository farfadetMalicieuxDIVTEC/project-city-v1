"""La carte du village : terrain, bâtiments et ressources naturelles."""

import math
import random
from collections import deque

from .donnees import (ARBRE_STOCK_MAX, BLE_PAR_CHAMP, BUISSON_STOCK_MAX, CROISSANCE_CHAMP_TICKS,
                      REPOUSSE_ARBRE, REPOUSSE_BAIES)

LARGEUR = 48
HAUTEUR = 48

# Code d'une lettre par terrain, pour envoyer la carte au navigateur.
CODES_TERRAIN = {"herbe": "h", "forêt": "f", "eau": "e", "pont": "p", "champ": "c",
                 "carrière": "r", "buisson": "b", "chemin": "s", "place": "l"}

POSITIONS_MAISONS = [(19, 19), (23, 19), (27, 19), (27, 23), (27, 27), (23, 27), (19, 27), (19, 23)]


class Carte:
    def __init__(self, graine: int = 42):
        self.rng = random.Random(graine)
        self.largeur, self.hauteur = LARGEUR, HAUTEUR
        self.terrain = [["herbe"] * LARGEUR for _ in range(HAUTEUR)]  # terrain[y][x]
        self.batiments: list[dict] = []  # {"type", "x", "y", "proprietaire"}
        self.arbres: dict[tuple, int] = {}  # position -> bois restant
        self.buissons: dict[tuple, int] = {}  # position -> baies restantes
        self.champs: dict[tuple, dict] = {}  # position -> {"etat": vide|semé|mûr, "pousse", "ble"}
        self.carriere: set[tuple] = set()
        self.berges: list[tuple] = []
        self._generer()

    # --- Génération ------------------------------------------------------------
    def _generer(self) -> None:
        rng = self.rng
        # Rivière qui serpente du nord au sud, avec deux ponts.
        for y in range(HAUTEUR):
            cx = 34 + round(1.5 * math.sin(y / 6))
            for x in (cx, cx + 1):
                self.terrain[y][x] = "pont" if y in (6, 22) else "eau"
        # Forêt à l'ouest, bosquets au nord.
        for y in range(HAUTEUR):
            for x in range(12):
                if rng.random() < 0.8 - x * 0.03:
                    self.terrain[y][x] = "forêt"
        for y in range(5):
            for x in range(12, 31):
                if rng.random() < 0.35:
                    self.terrain[y][x] = "forêt"
        # Carrière au nord-est, de l'autre côté de la rivière.
        for y in range(3, 10):
            for x in range(39, 46):
                if rng.random() < 0.85:
                    self.terrain[y][x] = "carrière"
        # Buissons à baies au sud, des deux côtés de la rivière.
        zones = [(8, 31, 37, 46), (37, 46, 28, 44), (12, 30, 8, 13)]
        poses = 0
        while poses < 36:
            x0, x1, y0, y1 = zones[poses % 3]
            x, y = rng.randint(x0, x1), rng.randint(y0, y1)
            if self.terrain[y][x] == "herbe":
                self.terrain[y][x] = "buisson"
                poses += 1
        # Champs au sud-ouest du village.
        for y in range(31, 35):
            for x in range(14, 21):
                self.terrain[y][x] = "champ"
        # Place du village.
        for y in range(22, 25):
            for x in range(22, 25):
                self.terrain[y][x] = "place"
        # Bâtiments.
        self._batir("puits", 23, 23)
        self._batir("four", 29, 16)
        self._batir("forge", 17, 16)
        self._batir("moulin", 31, 30)
        for x, y in POSITIONS_MAISONS:
            self._batir("maison", x, y)
        # Chemins de la place vers chaque bâtiment et vers le pont.
        for b in self.batiments:
            self._tracer_chemin((23, 23), (b["x"], b["y"]))
        self._tracer_chemin((23, 23), (32, 22))
        # Ressources.
        for y in range(HAUTEUR):
            for x in range(LARGEUR):
                t = self.terrain[y][x]
                if t == "forêt":
                    self.arbres[(x, y)] = rng.randint(2, ARBRE_STOCK_MAX)
                elif t == "buisson":
                    self.buissons[(x, y)] = rng.randint(1, BUISSON_STOCK_MAX)
                elif t == "champ":
                    if rng.random() < 0.5:
                        self.champs[(x, y)] = {"etat": "mûr", "pousse": 0, "ble": BLE_PAR_CHAMP}
                    else:
                        self.champs[(x, y)] = {"etat": "semé",
                                               "pousse": rng.randint(0, CROISSANCE_CHAMP_TICKS - 1),
                                               "ble": 0}
                elif t == "carrière":
                    self.carriere.add((x, y))
        occupees = {(b["x"], b["y"]) for b in self.batiments}
        for y in range(HAUTEUR):
            for x in range(LARGEUR):
                if self.franchissable(x, y) and (x, y) not in occupees and any(
                        self.dans(x + dx, y + dy) and self.terrain[y + dy][x + dx] == "eau"
                        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                    self.berges.append((x, y))

    def _batir(self, type_: str, x: int, y: int) -> None:
        self.terrain[y][x] = "chemin" if self.terrain[y][x] != "place" else "place"
        self.batiments.append({"type": type_, "x": x, "y": y, "proprietaire": None})

    def _tracer_chemin(self, a: tuple, b: tuple) -> None:
        (x0, y0), (x1, y1) = a, b
        pas_x = 1 if x1 >= x0 else -1
        pas_y = 1 if y1 >= y0 else -1
        points = [(x, y0) for x in range(x0, x1 + pas_x, pas_x)]
        points += [(x1, y) for y in range(y0, y1 + pas_y, pas_y)]
        for x, y in points:
            if self.terrain[y][x] == "herbe":
                self.terrain[y][x] = "chemin"

    # --- Consultation ----------------------------------------------------------
    def dans(self, x: int, y: int) -> bool:
        return 0 <= x < self.largeur and 0 <= y < self.hauteur

    def franchissable(self, x: int, y: int) -> bool:
        return self.dans(x, y) and self.terrain[y][x] != "eau"

    def batiment(self, type_: str) -> dict | None:
        return next((b for b in self.batiments if b["type"] == type_), None)

    def maisons_libres(self) -> list[dict]:
        return [b for b in self.batiments if b["type"] == "maison" and b["proprietaire"] is None]

    def chemin(self, depart: tuple, arrivee: tuple) -> list[tuple] | None:
        """Plus court chemin (sans la case de départ), ou None si inaccessible."""
        if depart == arrivee:
            return []
        if not self.franchissable(*arrivee):
            return None
        precedent = {depart: None}
        file = deque([depart])
        while file:
            x, y = file.popleft()
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                suivant = (x + dx, y + dy)
                if suivant in precedent or not self.franchissable(*suivant):
                    continue
                precedent[suivant] = (x, y)
                if suivant == arrivee:
                    trajet = [suivant]
                    while precedent[trajet[-1]] != depart:
                        trajet.append(precedent[trajet[-1]])
                    return trajet[::-1]
                file.append(suivant)
        return None

    def sources(self, ressource: str) -> list[tuple]:
        """Positions où l'on peut récolter cette ressource maintenant."""
        if ressource == "bois":
            return [p for p, s in self.arbres.items() if s > 0]
        if ressource == "baies":
            return [p for p, s in self.buissons.items() if s > 0]
        if ressource == "blé":
            return [p for p, c in self.champs.items() if c["etat"] == "mûr"]
        if ressource == "minerai":
            return list(self.carriere)
        if ressource == "poisson":
            return list(self.berges)
        return []

    def disponible(self, ressource: str, pos: tuple) -> bool:
        if ressource == "bois":
            return self.arbres.get(pos, 0) > 0
        if ressource == "baies":
            return self.buissons.get(pos, 0) > 0
        if ressource == "blé":
            return self.champs.get(pos, {}).get("etat") == "mûr"
        if ressource == "minerai":
            return pos in self.carriere
        if ressource == "poisson":
            return pos in self.berges
        return False

    def prendre(self, ressource: str, pos: tuple) -> bool:
        """Retire une unité de la ressource à cet endroit (le poisson ne s'épuise pas)."""
        if not self.disponible(ressource, pos):
            return False
        if ressource == "bois":
            self.arbres[pos] -= 1
        elif ressource == "baies":
            self.buissons[pos] -= 1
        elif ressource == "blé":
            champ = self.champs[pos]
            champ["ble"] -= 1
            if champ["ble"] <= 0:
                champ.update(etat="vide", pousse=0, ble=0)
        return True

    def champs_vides(self) -> list[tuple]:
        return [p for p, c in self.champs.items() if c["etat"] == "vide"]

    def semer(self, pos: tuple) -> bool:
        champ = self.champs.get(pos)
        if not champ or champ["etat"] != "vide":
            return False
        champ.update(etat="semé", pousse=0, ble=0)
        return True

    # --- Évolution -------------------------------------------------------------
    def mettre_a_jour(self, saison: str) -> list[str]:
        """Fait repousser la nature d'un tick. Renvoie les faits notables."""
        rng = self.rng
        for pos, stock in self.arbres.items():
            if stock < ARBRE_STOCK_MAX and rng.random() < REPOUSSE_ARBRE:
                self.arbres[pos] = stock + 1
        chance = REPOUSSE_BAIES[saison]
        if chance:
            for pos, stock in self.buissons.items():
                if stock < BUISSON_STOCK_MAX and rng.random() < chance:
                    self.buissons[pos] = stock + 1
        murs = 0
        if saison != "hiver":
            for champ in self.champs.values():
                if champ["etat"] == "semé":
                    champ["pousse"] += 1
                    if champ["pousse"] >= CROISSANCE_CHAMP_TICKS:
                        champ.update(etat="mûr", ble=BLE_PAR_CHAMP)
                        murs += 1
        return [f"{murs} champ{'s' if murs > 1 else ''} de blé arrivent à maturité."] if murs else []

    # --- Export pour l'affichage -----------------------------------------------
    def statique(self) -> dict:
        return {
            "largeur": self.largeur,
            "hauteur": self.hauteur,
            "terrain": ["".join(CODES_TERRAIN[t] for t in ligne) for ligne in self.terrain],
            "batiments": self.batiments,
        }

    def dynamique(self) -> dict:
        code_champ = {"vide": 0, "semé": 1, "mûr": 2}
        return {
            "arbres": [[x, y, s] for (x, y), s in self.arbres.items()],
            "buissons": [[x, y, s] for (x, y), s in self.buissons.items()],
            "champs": [[x, y, code_champ[c["etat"]], c["pousse"]] for (x, y), c in self.champs.items()],
        }
