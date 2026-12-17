"""Tests du troc : ce qu'on peut céder, ce qui manque, et la vérification des accords."""

import unittest

from village import troc
from village.donnees import OBJETS, TICKS_PAR_JOUR
from village.llm import FileImmediate
from village.simulation import Simulation


def village():
    sim = Simulation(graine=5)
    return sim, {v.nom: v for v in sim.villageois}


def accord(donneur, objet, n, retour="rien", m=0):
    return {"conclu": True, "donneur": donneur, "donne_objet": objet, "donne_n": n,
            "recoit_objet": retour, "recoit_n": m}


class TestValeurs(unittest.TestCase):
    def test_surplus_et_besoins(self):
        sim, v = village()
        paul = v["Paul"]  # bûcheron
        paul.inventaire.ajouter("bois", 8, 0)
        self.assertGreaterEqual(troc.surplus(paul, "été")["bois"], 7)
        jeanne = v["Jeanne"]  # boulangère : il lui faut farine et bois pour le pain
        jeanne.inventaire.retirer("bois", 2)
        self.assertIn("bois", troc.besoins(jeanne, "été"))
        jeanne.inventaire.retirer("pain", 2)
        self.assertEqual(troc.besoins(jeanne, "été")[0], "nourriture")

    def test_un_affame_paie_cher_le_pain(self):
        sim, v = village()
        rose = v["Rose"]
        rose.inventaire.retirer("pain", 2)
        self.assertGreater(troc.valeur(rose, "pain", 1, "été"), troc.VALEUR_DE_BASE["pain"])


class TestVerification(unittest.TestCase):
    def setUp(self):
        self.sim, self.v = village()
        self.paul, self.jeanne = self.v["Paul"], self.v["Jeanne"]
        self.paul.inventaire.ajouter("bois", 8, 0)
        self.jeanne.inventaire.retirer("bois", 2)
        self.jeanne.inventaire.ajouter("pain", 4, 0)

    def test_echange_equitable_accepte(self):
        ok, raison = troc.verifier(self.paul, self.jeanne, accord("Paul", "bois", 3, "pain", 1), "été")
        self.assertTrue(ok, raison)

    def test_on_ne_donne_pas_ce_quon_na_pas(self):
        ok, raison = troc.verifier(self.paul, self.jeanne, accord("Paul", "outil", 1, "pain", 1), "été")
        self.assertFalse(ok)
        self.assertIn("pas assez", raison)

    def test_echange_trop_desavantageux_refuse(self):
        ok, raison = troc.verifier(self.paul, self.jeanne, accord("Jeanne", "pain", 5, "bois", 1), "été")
        self.assertFalse(ok)
        self.assertIn("perdait trop", raison)

    def test_cadeau_de_son_surplus(self):
        ok, raison = troc.verifier(self.paul, self.jeanne, accord("Paul", "bois", 2), "été")
        self.assertTrue(ok, raison)
        self.assertEqual(raison, "cadeau")

    def test_accord_absurde(self):
        for mauvais in (accord("Personne", "bois", 1), accord("Paul", "or", 1),
                        accord("Paul", "bois", 2, "bois", 1), accord("Paul", "bois", 50)):
            self.assertFalse(troc.verifier(self.paul, self.jeanne, mauvais, "été")[0], mauvais)

    def test_execution_atomique_et_fraicheur_gardee(self):
        a = accord("Paul", "bois", 3, "pain", 1)
        bois_avant = self.paul.inventaire.quantite("bois") + self.jeanne.inventaire.quantite("bois")
        troc.executer(self.paul, self.jeanne, a)
        self.assertEqual(self.jeanne.inventaire.quantite("bois"), 3)
        self.assertEqual(self.paul.inventaire.quantite("bois") + 3, bois_avant)
        self.assertEqual(self.paul.inventaire.quantite("pain"), 3)
        # Le pain reçu garde sa date de péremption d'origine.
        peremptions = sorted(lot[2] for lot in self.paul.inventaire.lots if lot[0] == "pain")
        self.assertEqual(peremptions[0], 3 * TICKS_PAR_JOUR)  # le plus vieux pain de Jeanne (ajouté au tick 0)
        # Si l'un n'a plus de quoi payer, rien ne bouge.
        self.jeanne.inventaire.retirer("pain", self.jeanne.inventaire.quantite("pain"))
        avant = (self.paul.inventaire.resume(), self.jeanne.inventaire.resume())
        with self.assertRaises(ValueError):
            troc.executer(self.paul, self.jeanne, a)
        self.assertEqual(avant, (self.paul.inventaire.resume(), self.jeanne.inventaire.resume()))


class Marchand:
    """Faux modèle : il accepte toujours le premier échange du menu."""

    def demander(self, systeme, message, schema, longueur_max=200):
        if "repliques" not in schema["properties"]:
            return {"pensee": "Belle journée.", "priorite": "compagnie", "intention": "Je vais voir du monde."}
        a, b = schema["properties"]["repliques"]["items"]["properties"]["qui"]["enum"]
        return {"repliques": [{"qui": a, "texte": "Trois gerbes de blé contre un bloc de minerai ?"},
                              {"qui": b, "texte": "Marché conclu."}],
                "resume": f"{a} et {b} ont troqué.",
                "accord": "1" if "accord" in schema["properties"] else "aucun"}


class TestTrocDansLeVillage(unittest.TestCase):
    def test_les_villageois_troquent(self):
        sim = Simulation(graine=3)
        for v in sim.villageois:  # des surplus à échanger, et des manques
            v.inventaire.ajouter(v.produit_vise, 8, 0)
            v.inventaire.retirer("bois", 2)
        sim.brancher_ia(FileImmediate(Marchand(), lambda: sim.temps.tick), "faux")
        sim.avancer(2 * TICKS_PAR_JOUR)
        trocs = [e for e in sim.evenements if e["type"] == "troc"]
        self.assertGreater(len(trocs), 0)
        echange = sim.cerveau.echanges[0]
        self.assertIn(echange["donne"][0], OBJETS)
        # Tout échange exécuté venait du menu calculé par le code : jamais d'échec.
        self.assertFalse([e for e in sim.evenements if e["type"] == "troc_rate"])
        donneur = next(v for v in sim.villageois if v.nom == echange["donneur"])
        self.assertGreaterEqual(donneur.relations[echange["autre"]]["echanges"], 1)
        self.assertIn("echanges", sim.etat())


if __name__ == "__main__":
    unittest.main()
