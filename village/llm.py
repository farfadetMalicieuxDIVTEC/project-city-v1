"""Connexion au modèle de langage local (Ollama) et file des réflexions.

Le modèle est lent (≈ 10 s par réponse sur un portable) : les demandes passent par
une file traitée dans un fil séparé. La simulation n'attend jamais : elle dépose
ses demandes, puis récupère les réponses quand elles arrivent. Une demande trop
ancienne est abandonnée (voir docs/decisions/0002-architecture-deux-cerveaux.md).
"""

import itertools
import json
import queue
import threading
import urllib.error
import urllib.request
from collections import deque
from dataclasses import dataclass, field

# 127.0.0.1 et pas « localhost » : sous Windows, localhost tente d'abord IPv6.
OLLAMA = "http://127.0.0.1:11434"
MODELE_PAR_DEFAUT = "gemma3:4b"


class ClientOllama:
    def __init__(self, modele: str = MODELE_PAR_DEFAUT, hote: str = OLLAMA, delai: int = 120):
        self.modele = modele
        self.hote = hote
        self.delai = delai

    def _requete(self, chemin: str, corps: dict | None = None, delai: int | None = None) -> dict:
        donnees = json.dumps(corps).encode("utf-8") if corps is not None else None
        req = urllib.request.Request(self.hote + chemin, data=donnees,
                                     headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=delai or self.delai) as rep:
            return json.loads(rep.read().decode("utf-8"))

    def verifier(self) -> str | None:
        """None si tout est prêt, sinon la raison en clair."""
        try:
            modeles = {m["name"] for m in self._requete("/api/tags", delai=3)["models"]}
        except (urllib.error.URLError, TimeoutError, OSError):
            return "Ollama ne répond pas (lance l'application Ollama)"
        if self.modele not in modeles and f"{self.modele}:latest" not in modeles:
            return f"modèle {self.modele} absent (ollama pull {self.modele})"
        return None

    def demander(self, systeme: str, message: str, schema: dict, longueur_max: int = 200,
                 temperature: float = 0.8) -> dict:
        """Envoie une demande et renvoie la réponse décodée. Lève une exception en cas d'échec."""
        corps = {
            "model": self.modele,
            "messages": [{"role": "system", "content": systeme}, {"role": "user", "content": message}],
            "format": schema,
            "stream": False,
            "keep_alive": "30m",
            "options": {"temperature": temperature, "num_ctx": 2048, "num_predict": longueur_max},
        }
        if self.modele.startswith("qwen3"):
            corps["think"] = False
        reponse = self._requete("/api/chat", corps)
        return json.loads(reponse["message"]["content"])


@dataclass(order=True)
class Demande:
    priorite: int  # 0 = urgent
    numero: int
    type: str = field(compare=False)  # « plan » ou « conversation »
    cle: object = field(compare=False)  # identifiant de ce que la réponse concerne
    systeme: str = field(compare=False)
    message: str = field(compare=False)
    schema: dict = field(compare=False)
    expire: int = field(compare=False)  # tick au-delà duquel la réponse ne sert plus
    longueur_max: int = field(compare=False, default=200)


@dataclass
class Resultat:
    demande: Demande
    reponse: dict | None
    erreur: str | None = None


class FileReflexions:
    """File d'attente traitée par un fil séparé, une demande à la fois."""

    def __init__(self, client: ClientOllama, tick_actuel):
        self.client = client
        self.tick_actuel = tick_actuel
        self._file: queue.PriorityQueue = queue.PriorityQueue()
        self._resultats: deque = deque()
        self._numeros = itertools.count()
        self.en_cours: Demande | None = None
        self.stats = {"reussies": 0, "echouees": 0, "abandonnees": 0}
        threading.Thread(target=self._travailler, daemon=True).start()

    def soumettre(self, priorite, type_, cle, systeme, message, schema, expire, longueur_max=200):
        self._file.put(Demande(priorite, next(self._numeros), type_, cle, systeme, message, schema,
                               expire, longueur_max))

    def recuperer(self) -> list[Resultat]:
        sortis = []
        while self._resultats:
            sortis.append(self._resultats.popleft())
        return sortis

    def taille(self) -> int:
        return self._file.qsize() + (1 if self.en_cours else 0)

    def _travailler(self):
        while True:
            demande = self._file.get()
            if self.tick_actuel() > demande.expire:
                self.stats["abandonnees"] += 1
                self._resultats.append(Resultat(demande, None, "trop tard"))
                continue
            self.en_cours = demande
            try:
                reponse = self.client.demander(demande.systeme, demande.message, demande.schema,
                                               demande.longueur_max)
                self.stats["reussies"] += 1
                self._resultats.append(Resultat(demande, reponse))
            except Exception as erreur:  # réseau, délai, JSON invalide : on continue sans
                self.stats["echouees"] += 1
                self._resultats.append(Resultat(demande, None, str(erreur)))
            finally:
                self.en_cours = None


class FileImmediate:
    """Même interface, mais répond tout de suite : pour les tests, avec un faux client."""

    def __init__(self, client, tick_actuel=lambda: 0):
        self.client = client
        self.tick_actuel = tick_actuel
        self._resultats: deque = deque()
        self.stats = {"reussies": 0, "echouees": 0, "abandonnees": 0}

    def soumettre(self, priorite, type_, cle, systeme, message, schema, expire, longueur_max=200):
        demande = Demande(priorite, 0, type_, cle, systeme, message, schema, expire, longueur_max)
        try:
            self._resultats.append(Resultat(demande, self.client.demander(systeme, message, schema)))
            self.stats["reussies"] += 1
        except Exception as erreur:
            self._resultats.append(Resultat(demande, None, str(erreur)))
            self.stats["echouees"] += 1

    def recuperer(self) -> list[Resultat]:
        sortis = list(self._resultats)
        self._resultats.clear()
        return sortis

    def taille(self) -> int:
        return 0
