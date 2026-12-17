"""Serveur local : fait tourner la simulation et la diffuse au navigateur.

Uniquement la bibliothèque standard. L'état du monde est envoyé en continu par
« Server-Sent Events » (voir docs/decisions/0004-affichage-web-sans-dependance.md).
Le serveur n'écoute que sur 127.0.0.1 : il n'est pas visible depuis le réseau.
"""

import json
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from .simulation import Simulation

WEB = Path(__file__).resolve().parent.parent / "web"
TYPES = {".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8",
         ".css": "text/css; charset=utf-8"}
TICKS_PAR_SECONDE = 1  # à la vitesse ×1 : une journée simulée dure 2 min 24, le temps de lire les bulles
VITESSES = (0, 1, 4, 16, 64)
IMAGES_PAR_SECONDE = 10


class Moteur:
    """Fait avancer la simulation dans son propre fil, à la vitesse choisie."""

    def __init__(self, sim: Simulation):
        self.sim = sim
        self.verrou = threading.Lock()
        self.vitesse = 1
        self.version = 0

    def boucle(self) -> None:
        while True:
            if self.vitesse == 0:
                time.sleep(0.05)
                continue
            debut = time.perf_counter()
            with self.verrou:
                self.sim.pas()
            self.version += 1
            attente = 1 / (TICKS_PAR_SECONDE * self.vitesse) - (time.perf_counter() - debut)
            if attente > 0:
                time.sleep(attente)

    def instantane(self) -> bytes:
        with self.verrou:
            etat = self.sim.etat()
        etat["vitesse"] = self.vitesse
        return json.dumps(etat, ensure_ascii=False).encode("utf-8")


def fabriquer_gestionnaire(moteur: Moteur):
    class Gestionnaire(BaseHTTPRequestHandler):
        def log_message(self, *args):  # pas de bruit dans le terminal
            pass

        def _envoyer(self, corps: bytes, type_: str, code: int = 200) -> None:
            self.send_response(code)
            self.send_header("Content-Type", type_)
            self.send_header("Content-Length", str(len(corps)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(corps)

        def do_GET(self):
            fichier = self._fichier_web()
            if fichier:
                return self._envoyer(fichier.read_bytes(), TYPES[fichier.suffix])
            if self.path == "/carte":
                with moteur.verrou:
                    carte = moteur.sim.carte.statique()
                return self._envoyer(json.dumps(carte, ensure_ascii=False).encode("utf-8"),
                                     "application/json; charset=utf-8")
            if self.path == "/flux":
                return self._diffuser()
            self._envoyer(b"Introuvable", "text/plain; charset=utf-8", 404)

        def _fichier_web(self):
            """Un fichier du dossier web/, sans jamais pouvoir en sortir."""
            nom = "index.html" if self.path == "/" else self.path.lstrip("/")
            if "/" in nom or "\\" in nom or ".." in nom:
                return None
            fichier = WEB / nom
            return fichier if fichier.suffix in TYPES and fichier.is_file() else None

        def do_POST(self):
            if self.path != "/vitesse":
                return self._envoyer(b"Introuvable", "text/plain; charset=utf-8", 404)
            try:
                longueur = int(self.headers.get("Content-Length", 0))
                vitesse = int(json.loads(self.rfile.read(longueur))["vitesse"])
            except (ValueError, KeyError, json.JSONDecodeError):
                return self._envoyer(b"Requete invalide", "text/plain; charset=utf-8", 400)
            if vitesse in VITESSES:
                moteur.vitesse = vitesse
            self._envoyer(json.dumps({"vitesse": moteur.vitesse}).encode(), "application/json")

        def _diffuser(self):
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            derniere_version, dernier_envoi = -1, 0.0
            try:
                while True:
                    maintenant = time.monotonic()
                    if moteur.version != derniere_version or maintenant - dernier_envoi > 1:
                        derniere_version, dernier_envoi = moteur.version, maintenant
                        self.wfile.write(b"data: " + moteur.instantane() + b"\n\n")
                        self.wfile.flush()
                    time.sleep(1 / IMAGES_PAR_SECONDE)
            except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
                pass  # le navigateur a fermé la page

    return Gestionnaire


def lancer(sim: Simulation, port: int = 8000, ouvrir_navigateur: bool = True) -> None:
    moteur = Moteur(sim)
    threading.Thread(target=moteur.boucle, daemon=True).start()
    serveur = ThreadingHTTPServer(("127.0.0.1", port), fabriquer_gestionnaire(moteur))
    serveur.daemon_threads = True
    adresse = f"http://127.0.0.1:{port}"
    print(f"Le village est ouvert : {adresse}")
    print("Ctrl+C pour arrêter.")
    if ouvrir_navigateur:
        import webbrowser
        webbrowser.open(adresse)
    try:
        serveur.serve_forever()
    except KeyboardInterrupt:
        print("\nLe village s'endort. À bientôt !")
