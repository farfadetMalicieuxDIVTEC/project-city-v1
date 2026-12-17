"""Lancer le village.

    py -m village                          # ouvre la carte dans le navigateur
    py -m village --sans-affichage --jours 20   # simule sans affichage et résume
"""

import argparse
import sys
import time

from .donnees import TICKS_PAR_JOUR
from .simulation import Simulation


def resumer(sim: Simulation, duree: float) -> None:
    t = sim.temps
    print(f"\nJour {t.jour}, {t.horloge}, {t.saison} — simulé en {duree:.1f} s\n")
    for v in sim.villageois:
        besoins = "  ".join(f"{k} {round(x):3d}" for k, x in v.besoins.items())
        print(f"  {v.nom:<8} {v.libelle:<12} {besoins}   {v.inventaire.resume()}")
    print("\nÉvénements :", dict(sim.compteur_evenements.most_common()))


def brancher_ia(sim: Simulation, modele: str | None) -> None:
    from .llm import MODELE_PAR_DEFAUT, ClientOllama, FileReflexions
    client = ClientOllama(modele or MODELE_PAR_DEFAUT)
    raison = client.verifier()
    if raison:
        sim.ia["raison"] = raison
        print(f"IA éteinte : {raison}. Le village vivra sans pensées ni paroles.")
        return
    sim.brancher_ia(FileReflexions(client, lambda: sim.temps.tick), client.modele)
    print(f"IA branchée : {client.modele} (via Ollama).")


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(prog="py -m village", description="Project City v1 : le village.")
    p.add_argument("--sans-affichage", action="store_true", help="simuler sans navigateur")
    p.add_argument("--jours", type=int, default=20, help="durée en mode sans affichage")
    p.add_argument("--graine", type=int, default=42, help="graine du hasard (même graine = même village)")
    p.add_argument("--port", type=int, default=8000)
    p.add_argument("--sans-navigateur", action="store_true", help="ne pas ouvrir le navigateur")
    p.add_argument("--sans-ia", action="store_true", help="ne pas brancher le modèle de langage")
    p.add_argument("--modele", default=None, help="modèle Ollama à utiliser (défaut : gemma3:4b)")
    args = p.parse_args()

    sim = Simulation(graine=args.graine)
    if not args.sans_affichage and not args.sans_ia:
        brancher_ia(sim, args.modele)
    if args.sans_affichage:
        debut = time.perf_counter()
        sim.avancer(args.jours * TICKS_PAR_JOUR)
        resumer(sim, time.perf_counter() - debut)
        return
    from .serveur import lancer
    lancer(sim, port=args.port, ouvrir_navigateur=not args.sans_navigateur)


if __name__ == "__main__":
    main()
