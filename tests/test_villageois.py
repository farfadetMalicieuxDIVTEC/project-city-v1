"""Tests des villageois : décisions du cerveau rapide et vie du village sur la durée."""

import unittest

from village import cerveau_rapide
from village.donnees import TICKS_PAR_JOUR
from village.simulation import Simulation


def villageois(sim, nom):
    return next(v for v in sim.villageois if v.nom == nom)


class TestDecisions(unittest.TestCase):
    def setUp(self):
        self.sim = Simulation(graine=42)  # été, 6 h du matin
        self.hugo = villageois(self.sim, "Hugo")

    def test_affame_avec_du_pain_il_mange(self):
        self.hugo.besoins["faim"] = 90
        tache = cerveau_rapide.choisir_tache(self.hugo, self.sim)
        self.assertEqual(tache.action, "manger")
        self.hugo.tache = tache
        cerveau_rapide.executer(self.hugo, self.sim)
        self.assertLess(self.hugo.besoins["faim"], 90)
        self.assertEqual(self.hugo.inventaire.quantite("pain"), 1)

    def test_affame_sans_nourriture_il_va_en_chercher(self):
        self.hugo.inventaire.retirer("pain", 2)
        self.hugo.besoins["faim"] = 90
        tache = cerveau_rapide.choisir_tache(self.hugo, self.sim)
        self.assertEqual((tache.nom, tache.action), ("manger", "recolter"))
        self.assertIn(tache.objet, ("baies", "poisson"))

    def test_la_nuit_il_dort(self):
        self.sim.temps.tick += 17 * 6  # 23 h
        tache = cerveau_rapide.choisir_tache(self.hugo, self.sim)
        self.assertEqual(tache.action, "dormir")
        self.assertEqual(tache.cible, self.hugo.maison)

    def test_la_nuit_tombee_il_arrete_de_travailler(self):
        jeanne = villageois(self.sim, "Jeanne")
        self.sim.avancer(15 * 6 + 1)  # jusqu'à 21 h 10 : elle a une tâche de jour
        self.sim.avancer(6 * 6)  # 3 heures plus tard, en pleine nuit
        self.assertNotIn(jeanne.tache.nom if jeanne.tache else None, ("travailler", "flaner", "socialiser"))

    def test_gele_avec_du_bois_il_allume_un_feu(self):
        self.hugo.besoins["froid"] = 90
        tache = cerveau_rapide.choisir_tache(self.hugo, self.sim)
        self.assertEqual(tache.action, "allumer_feu")

    def test_la_boulangere_va_chercher_ce_qui_lui_manque(self):
        jeanne = villageois(self.sim, "Jeanne")
        tache = cerveau_rapide.choisir_tache(jeanne, self.sim)
        # Pas de farine : elle commence par la chaîne blé → farine → pain.
        self.assertEqual((tache.action, tache.objet), ("recolter", "blé"))

    def test_fabriquer_consomme_les_ingredients(self):
        jeanne = villageois(self.sim, "Jeanne")
        jeanne.inventaire.ajouter("farine", 1, 0)
        tache = cerveau_rapide.obtenir(jeanne, self.sim, "pain")
        self.assertEqual(tache.action, "fabriquer")
        jeanne.x, jeanne.y = tache.cible
        jeanne.tache = tache
        for _ in range(10):
            cerveau_rapide.executer(jeanne, self.sim)
        self.assertEqual(jeanne.inventaire.quantite("farine"), 0)
        self.assertEqual(jeanne.inventaire.quantite("bois"), 1)
        self.assertEqual(jeanne.inventaire.quantite("pain"), 3)


class TestVieDuVillage(unittest.TestCase):
    """Fait tourner le village une année entière (20 jours) sans affichage."""

    @classmethod
    def setUpClass(cls):
        cls.sim = Simulation(graine=42)
        # Le journal ne garde que les derniers événements : on retient toutes les fabrications.
        fabrications = []
        noter = cls.sim.noter

        def noter_et_retenir(v, type_, texte):
            if type_ == "fabrication":
                fabrications.append(texte)
            noter(v, type_, texte)

        cls.sim.noter = noter_et_retenir
        cls.sim.avancer(20 * TICKS_PAR_JOUR)
        cls.textes_fabrication = " ".join(fabrications)

    def test_l_annee_passe(self):
        self.assertEqual(self.sim.temps.jour, 21)
        self.assertEqual(self.sim.compteur_evenements["saison"], 4)

    def test_les_besoins_restent_bornes(self):
        for v in self.sim.villageois:
            for besoin, valeur in v.besoins.items():
                self.assertTrue(0 <= valeur <= 100, f"{v.nom} {besoin}={valeur}")

    def test_personne_ne_possede_de_quantite_negative(self):
        for v in self.sim.villageois:
            self.assertTrue(all(n > 0 for _, n, _ in v.inventaire.lots), v.nom)

    def test_le_village_produit(self):
        compteur = self.sim.compteur_evenements
        self.assertGreater(compteur["recolte"], 100)
        self.assertGreater(compteur["fabrication"], 10)
        self.assertGreater(compteur["repas"], 200)
        # Chaque maillon des chaînes de fabrication a servi au moins une fois.
        for verbe in ("a moulu", "a cuit", "a forgé"):
            self.assertIn(verbe, self.textes_fabrication)

    def test_le_village_survit_a_l_hiver(self):
        # Au début de l'été suivant, la faim moyenne doit être revenue à un niveau raisonnable.
        faim_moyenne = sum(v.besoins["faim"] for v in self.sim.villageois) / len(self.sim.villageois)
        self.assertLess(faim_moyenne, 75)

    def test_meme_graine_meme_histoire(self):
        autre = Simulation(graine=42)
        autre.avancer(2 * TICKS_PAR_JOUR)
        encore = Simulation(graine=42)
        encore.avancer(2 * TICKS_PAR_JOUR)
        self.assertEqual([v.pos for v in autre.villageois], [v.pos for v in encore.villageois])


if __name__ == "__main__":
    unittest.main()
