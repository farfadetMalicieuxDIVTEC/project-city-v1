"""Tests du cerveau lent avec un faux modèle (pas besoin d'Ollama)."""

import unittest

from village.cerveau_lent import nettoyer
from village.donnees import TICKS_PAR_JOUR
from village.immersion import mots_interdits
from village.llm import FileImmediate
from village.simulation import Simulation


class FauxModele:
    """Répond comme le ferait le modèle, selon le schéma demandé."""

    def __init__(self, replique="Belle journée pour la pêche, pas vrai ?"):
        self.replique = replique
        self.appels = 0

    def demander(self, systeme, message, schema, longueur_max=200):
        self.appels += 1
        proprietes = schema["properties"]
        if "repliques" in proprietes:
            a, b = proprietes["repliques"]["items"]["properties"]["qui"]["enum"]
            return {"repliques": [{"qui": a, "texte": self.replique},
                                  {"qui": b, "texte": "Oui, et j'ai du pain si tu as du poisson."}],
                    "resume": f"{a} et {b} ont parlé d'échanger du pain contre du poisson."}
        return {"pensee": "Il fait doux ce matin.", "priorite": "travail",
                "intention": "Je vais travailler dur aujourd'hui."}


class ModeleEnPanne:
    def demander(self, *args, **kwargs):
        raise TimeoutError("le modèle ne répond pas")


def simulation_avec(modele, jours=2):
    sim = Simulation(graine=3)
    sim.brancher_ia(FileImmediate(modele, lambda: sim.temps.tick), "faux")
    sim.avancer(jours * TICKS_PAR_JOUR)
    return sim


class TestCerveauLent(unittest.TestCase):
    def test_chacun_a_un_plan_et_une_pensee(self):
        sim = simulation_avec(FauxModele(), jours=1)
        for v in sim.villageois:
            self.assertEqual(v.priorite, "travail", v.nom)
            self.assertTrue(v.pensee)
            self.assertTrue(v.plan)

    def test_les_villageois_se_parlent(self):
        sim = simulation_avec(FauxModele())
        paroles = [e for e in sim.evenements if e["type"] == "parole"]
        self.assertGreater(len(paroles), 0)
        conversations = sim.cerveau.conversations_affichables()
        self.assertGreater(len(conversations), 0)
        # Les deux participants se souviennent de la conversation.
        a, b = conversations[0]["participants"]
        for nom in (a, b):
            v = next(x for x in sim.villageois if x.nom == nom)
            self.assertTrue(any("échanger" in s["texte"] for s in v.souvenirs), nom)
        # Personne ne reste bloqué en conversation.
        self.assertTrue(all(v.tache is None or v.tache.nom != "discuter" or sim.cerveau.en_attente
                            or sim.cerveau.en_scene for v in sim.villageois))

    def test_une_replique_hors_monde_est_ecartee(self):
        sim = simulation_avec(FauxModele("Je suis une IA dans une simulation."))
        for e in sim.evenements:
            self.assertNotIn("simulation", e["texte"])
        # Une seule réplique valable sur deux : la conversation est abandonnée.
        self.assertEqual(sim.cerveau.conversations_affichables(), [])

    def test_le_village_vit_meme_si_le_modele_tombe_en_panne(self):
        sim = simulation_avec(ModeleEnPanne())
        self.assertEqual(sim.temps.jour, 3)
        self.assertTrue(all(v.plan == "" for v in sim.villageois))
        self.assertFalse(any(v.tache and v.tache.nom == "discuter" for v in sim.villageois))

    def test_etat_exporte_les_bulles_et_conversations(self):
        sim = simulation_avec(FauxModele(), jours=1)
        etat = sim.etat()
        self.assertTrue(etat["ia"]["actif"])
        self.assertIn("bulles", etat)
        self.assertIn("conversations", etat)


class TestImmersion(unittest.TestCase):
    def test_mots_interdits(self):
        self.assertEqual(mots_interdits("Il fait beau, allons pêcher."), [])
        self.assertIn("argent", mots_interdits("Tu as de l'argent ?"))
        self.assertIn("simulation", mots_interdits("C'est une simulation"))
        self.assertEqual(mots_interdits("Je vais chez Lia demain"), [])

    def test_nettoyer_coupe_proprement(self):
        texte = "Bonjour à toi. " * 30
        propre = nettoyer(texte, 60)
        self.assertLessEqual(len(propre), 60)
        self.assertTrue(propre.endswith("."))
        self.assertEqual(nettoyer("« Salut ! »"), "Salut !")


if __name__ == "__main__":
    unittest.main()
