"""Tests du monde : temps, inventaire, carte.

Lancer tous les tests :  py -m unittest
"""

import unittest

from village.carte import Carte
from village.donnees import TICKS_PAR_JOUR
from village.inventaire import Inventaire
from village.temps import Temps


class TestTemps(unittest.TestCase):
    def test_horloge(self):
        t = Temps.a_heure(1, 6)
        self.assertEqual(t.horloge, "06:00")
        t.avancer()
        self.assertEqual(t.horloge, "06:10")

    def test_jour_et_saison(self):
        t = Temps(0, saison_depart=1)  # été
        self.assertEqual((t.jour, t.saison), (1, "été"))
        t.tick = 5 * TICKS_PAR_JOUR
        self.assertEqual((t.jour, t.saison), (6, "automne"))
        t.tick = 15 * TICKS_PAR_JOUR
        self.assertEqual(t.saison, "printemps")  # on fait le tour de l'année

    def test_nuit(self):
        self.assertTrue(Temps.a_heure(1, 23).est_nuit)
        self.assertTrue(Temps.a_heure(1, 3).est_nuit)
        self.assertFalse(Temps.a_heure(1, 12).est_nuit)


class TestInventaire(unittest.TestCase):
    def test_ajouter_retirer(self):
        inv = Inventaire()
        inv.ajouter("bois", 3, 0)
        self.assertTrue(inv.retirer("bois", 2))
        self.assertEqual(inv.quantite("bois"), 1)
        self.assertFalse(inv.retirer("bois", 5))  # pas assez : rien ne bouge
        self.assertEqual(inv.quantite("bois"), 1)

    def test_on_retire_le_plus_vieux_d_abord(self):
        inv = Inventaire()
        inv.ajouter("pain", 1, 0)
        inv.ajouter("pain", 1, TICKS_PAR_JOUR)
        inv.retirer("pain", 1)
        self.assertEqual(inv.lots[0][2], TICKS_PAR_JOUR + 3 * TICKS_PAR_JOUR)

    def test_peremption(self):
        inv = Inventaire()
        inv.ajouter("poisson", 2, 0)  # se garde 1 jour
        inv.ajouter("bois", 2, 0)  # se garde toujours
        self.assertEqual(inv.perimer(TICKS_PAR_JOUR - 1), {})
        self.assertEqual(inv.perimer(TICKS_PAR_JOUR), {"poisson": 2})
        self.assertEqual(inv.resume(), {"bois": 2})


class TestCarte(unittest.TestCase):
    def setUp(self):
        self.carte = Carte(graine=42)

    def test_meme_graine_meme_carte(self):
        self.assertEqual(self.carte.statique(), Carte(graine=42).statique())

    def test_tout_est_accessible_depuis_chaque_maison(self):
        maisons = [b for b in self.carte.batiments if b["type"] == "maison"]
        self.assertEqual(len(maisons), 8)
        for maison in maisons:
            depart = (maison["x"], maison["y"])
            for b in self.carte.batiments:
                self.assertIsNotNone(self.carte.chemin(depart, (b["x"], b["y"])), f"{b['type']} inaccessible")
            # La carrière est de l'autre côté de la rivière : il faut un pont.
            self.assertIsNotNone(self.carte.chemin(depart, next(iter(self.carte.carriere))))

    def test_on_ne_marche_pas_sur_l_eau(self):
        maison = self.carte.batiments[4]
        trajet = self.carte.chemin((maison["x"], maison["y"]), next(iter(self.carte.carriere)))
        self.assertTrue(all(self.carte.terrain[y][x] != "eau" for x, y in trajet))

    def test_ressources_presentes(self):
        for ressource in ("bois", "baies", "blé", "minerai", "poisson"):
            self.assertTrue(self.carte.sources(ressource), ressource)

    def test_recolter_un_champ_le_vide(self):
        pos = self.carte.sources("blé")[0]
        while self.carte.disponible("blé", pos):
            self.carte.prendre("blé", pos)
        self.assertEqual(self.carte.champs[pos]["etat"], "vide")
        self.assertTrue(self.carte.semer(pos))
        self.assertEqual(self.carte.champs[pos]["etat"], "semé")


if __name__ == "__main__":
    unittest.main()
