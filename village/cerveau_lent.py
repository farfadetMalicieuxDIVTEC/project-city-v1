"""Le cerveau lent : l'IA qui donne aux villageois une vie intérieure et la parole.

Il intervient à deux moments seulement (voir docs/decisions/0002 et 0005) :
- au réveil, chaque villageois se fixe un plan pour la journée et a une pensée ;
- quand deux villageois éveillés se croisent, ils peuvent se parler.

Le modèle ne fait que choisir dans un menu fermé et écrire des phrases.
Le code applique les règles : un plan ne fait qu'orienter le cerveau rapide,
et une phrase qui briserait l'immersion est écartée.
"""

import re

from .donnees import OBJETS
from .immersion import mots_interdits
from .villageois import Tache

PRIORITES = {
    "travail": "avancer dans mon métier",
    "provisions": "faire des provisions de nourriture",
    "compagnie": "passer du temps avec les autres",
    "repos": "me ménager et me reposer",
}
DISTANCE_CONVERSATION = 3
ATTENTE_MAX_PLAN = 240  # ticks : huit plans de ~11 s chacun font la queue au réveil
PAUSE_PAIRE = 144  # ticks avant que les deux mêmes villageois se reparlent (1 jour)
PAUSE_VILLAGEOIS = 24  # ticks de répit pour un villageois après une conversation
ATTENTE_MAX_CONVERSATION = 40  # ticks : au-delà, la réponse arrive trop tard
TICKS_PAR_REPLIQUE = 5
SOUVENIRS_MAX = 20
CONVERSATIONS_GARDEES = 30

MONDE = (
    "Tu écris pour les habitants d'un petit hameau de campagne d'autrefois. Il n'existe "
    "ni argent ni boutique : chacun vit de ce qu'il récolte, fabrique ou échange avec les "
    "autres (le troc). On y trouve des champs de blé, un moulin, un four à pain, une forge, "
    "une rivière poissonneuse, une forêt et une carrière. Les saisons rythment la vie : "
    "l'hiver est rude. Les habitants se tutoient et parlent un français simple et vivant, "
    "en phrases courtes. Ils ne connaissent que leur vie au village."
)

SCHEMA_PLAN = {
    "type": "object",
    "properties": {
        "pensee": {"type": "string"},
        "priorite": {"type": "string", "enum": list(PRIORITES)},
        "intention": {"type": "string"},
    },
    "required": ["pensee", "priorite", "intention"],
}


def schema_dialogue(a: str, b: str) -> dict:
    return {
        "type": "object",
        "properties": {
            "repliques": {
                "type": "array", "minItems": 2, "maxItems": 4,
                "items": {
                    "type": "object",
                    "properties": {"qui": {"type": "string", "enum": [a, b]},
                                   "texte": {"type": "string"}},
                    "required": ["qui", "texte"],
                },
            },
            "resume": {"type": "string"},
        },
        "required": ["repliques", "resume"],
    }


def nettoyer(texte: str, longueur: int = 180) -> str:
    """Retire les guillemets parasites et coupe proprement une phrase trop longue."""
    texte = re.sub(r"\s+", " ", str(texte)).strip().strip("«»\"' ").strip()
    if len(texte) <= longueur:
        return texte
    coupe = texte[:longueur]
    fin = max(coupe.rfind(". "), coupe.rfind("! "), coupe.rfind("? "))
    if fin > longueur // 2:
        return coupe[:fin + 1]
    return coupe[:coupe.rfind(" ")].rstrip(",;:") + "…"


def _besoins_en_mots(v) -> str:
    b = v.besoins
    mots = []
    for besoin, (leger, fort) in {"faim": ("a un peu faim", "a très faim"),
                                  "fatigue": ("est fatigué·e", "est épuisé·e"),
                                  "froid": ("a froid", "est transi·e de froid"),
                                  "solitude": ("se sent un peu seul·e", "souffre de solitude")}.items():
        if b[besoin] >= 70:
            mots.append(fort)
        elif b[besoin] >= 45:
            mots.append(leger)
    return ", ".join(mots) or "se sent bien"


def _portrait(v, sim) -> str:
    sac = v.inventaire.resume()
    sac = ", ".join(f"{n} {o}" for o, n in sac.items()) or "rien"
    vivres = sum(n for o, n in v.inventaire.resume().items() if OBJETS[o]["nourrit"])
    lignes = [
        f"{v.nom}, {v.age} ans, {v.libelle}. Caractère : {', '.join(v.traits)}.",
        f"Qui est {v.nom} : {v.bio}",
        f"En ce moment, {v.nom} {_besoins_en_mots(v)}. Dans son sac : {sac}"
        + (" (pas de quoi manger)." if not vivres else "."),
    ]
    if v.plan:
        lignes.append(f"Son idée du jour : {v.plan}")
    if v.souvenirs:
        lignes.append("Souvenirs récents : " + " ; ".join(s["texte"] for s in v.souvenirs[-3:]))
    return "\n".join(lignes)


class CerveauLent:
    def __init__(self, sim, file, modele: str = "?"):
        self.sim = sim
        self.file = file
        self.modele = modele
        self.conversations: list[dict] = []  # conversations terminées ou en cours
        self.en_attente: dict[tuple, int] = {}  # paire -> tick de la demande
        self.en_scene: list[dict] = []  # conversations dont les répliques défilent
        self.derniere_paire: dict[tuple, int] = {}
        self.dernier_echange: dict[int, int] = {}
        self.plans_demandes: dict[int, int] = {}  # id -> jour du dernier plan demandé
        self.essais_plan: dict[tuple, int] = {}  # (id, jour) -> essais ratés
        self.pensees: dict[int, tuple] = {}  # id -> (texte, tick de fin) pour les bulles

    # --- Boucle --------------------------------------------------------------
    def pas(self) -> None:
        for resultat in self.file.recuperer():
            if resultat.demande.type == "plan":
                self._recevoir_plan(resultat)
            else:
                self._recevoir_dialogue(resultat)
        self._abandonner_attentes()
        self._faire_defiler()
        if self.sim.temps.est_nuit:
            return
        for v in self.sim.villageois:
            if not v.dort and self.plans_demandes.get(v.id) != self.sim.temps.jour:
                self._demander_plan(v)
        self._chercher_rencontres()

    # --- Plan du jour --------------------------------------------------------
    def _demander_plan(self, v) -> None:
        self.plans_demandes[v.id] = self.sim.temps.jour
        t = self.sim.temps
        message = (
            f"{_portrait(v, self.sim)}\n\nC'est le matin du jour {t.jour}, en {t.saison}. "
            f"{v.nom} se réveille et réfléchit à sa journée.\n"
            "Réponds en JSON :\n"
            f"- pensee : ce que {v.nom} se dit en se levant, à la première personne, une phrase ;\n"
            "- priorite : ce qui compte le plus aujourd'hui, parmi "
            + ", ".join(f"« {k} » ({d})" for k, d in PRIORITES.items()) + " ;\n"
            "- intention : ce que je compte faire aujourd'hui, à la première personne, une phrase courte."
        )
        self.file.soumettre(2, "plan", v.id, MONDE, message, SCHEMA_PLAN, t.tick + ATTENTE_MAX_PLAN, 220)

    def _recevoir_plan(self, resultat) -> None:
        v = self._villageois(resultat.demande.cle)
        r = resultat.reponse or {}
        pensee, intention = nettoyer(r.get("pensee", "")), nettoyer(r.get("intention", ""))
        if (not pensee or mots_interdits(pensee + " " + intention)
                or r.get("priorite") not in PRIORITES):
            # Réponse inutilisable : il retentera sa chance (deux fois au plus par jour).
            if self.essais_plan.get((v.id, self.sim.temps.jour), 0) < 2:
                self.essais_plan[(v.id, self.sim.temps.jour)] = self.essais_plan.get((v.id, self.sim.temps.jour), 0) + 1
                self.plans_demandes.pop(v.id, None)
            return
        v.pensee, v.plan, v.priorite = pensee, intention, r["priorite"]
        self.pensees[v.id] = (pensee, self.sim.temps.tick + 10)

    # --- Conversations -------------------------------------------------------
    def _disponible(self, v) -> bool:
        t = self.sim.temps.tick
        return (not v.dort and not v.affaibli
                and (v.tache is None or v.tache.nom not in ("dormir", "manger", "discuter"))
                and t - self.dernier_echange.get(v.id, -10**6) >= PAUSE_VILLAGEOIS)

    def _chercher_rencontres(self) -> None:
        if self.en_attente or self.file.taille() > 2:
            return  # une conversation à la fois : le modèle est lent
        t = self.sim.temps.tick
        libres = [v for v in self.sim.villageois if self._disponible(v)]
        self.sim.rng.shuffle(libres)
        for i, a in enumerate(libres):
            for b in libres[i + 1:]:
                if max(abs(a.x - b.x), abs(a.y - b.y)) > DISTANCE_CONVERSATION:
                    continue
                paire = tuple(sorted((a.id, b.id)))
                if t - self.derniere_paire.get(paire, -10**6) < PAUSE_PAIRE:
                    continue
                if self.sim.rng.random() > 0.35:
                    continue
                self._commencer(a, b, paire)
                return

    def _commencer(self, a, b, paire) -> None:
        t = self.sim.temps
        self.en_attente[paire] = t.tick
        self.derniere_paire[paire] = t.tick
        for v in (a, b):
            v.tache = Tache("discuter", f"discute avec {(b if v is a else a).nom}", "rester",
                            duree=ATTENTE_MAX_CONVERSATION)
        lieu = "sur la place" if 21 <= a.x <= 25 and 21 <= a.y <= 25 else "en chemin"
        message = (
            f"Jour {t.jour}, {t.saison}, {t.horloge}. {a.nom} et {b.nom} se croisent {lieu}.\n\n"
            f"{_portrait(a, self.sim)}\n\n{_portrait(b, self.sim)}\n\n"
            f"Écris leur conversation : 2 à 4 répliques courtes (une ou deux phrases chacune), "
            f"en commençant par {a.nom}. Ils parlent de ce qui les préoccupe vraiment "
            "(la nourriture, le travail, le temps, les voisins) et peuvent proposer un échange "
            "de biens. Chacun garde son caractère.\n"
            "Réponds en JSON : repliques (liste de {qui, texte}) et resume "
            "(une phrase à la troisième personne qui résume l'échange)."
        )
        self.file.soumettre(1, "conversation", paire, MONDE, message, schema_dialogue(a.nom, b.nom),
                            t.tick + ATTENTE_MAX_CONVERSATION, 450)

    def _abandonner_attentes(self) -> None:
        t = self.sim.temps.tick
        for paire, depuis in list(self.en_attente.items()):
            if t - depuis > ATTENTE_MAX_CONVERSATION + 5:
                self._liberer(paire)

    def _liberer(self, paire) -> None:
        self.en_attente.pop(paire, None)
        for vid in paire:
            v = self._villageois(vid)
            if v and v.tache and v.tache.nom == "discuter":
                v.tache = None

    def _recevoir_dialogue(self, resultat) -> None:
        paire = resultat.demande.cle
        if paire not in self.en_attente:
            return
        self.en_attente.pop(paire)
        a, b = (self._villageois(i) for i in paire)
        r = resultat.reponse or {}
        noms = {a.nom: a, b.nom: b}
        repliques = []
        for ligne in r.get("repliques", []):
            texte = nettoyer(ligne.get("texte", "")) if isinstance(ligne, dict) else ""
            qui = ligne.get("qui") if isinstance(ligne, dict) else None
            if qui in noms and texte and not mots_interdits(texte):
                repliques.append({"qui": qui, "texte": texte})
        resume = nettoyer(r.get("resume", ""), 200)
        if len(repliques) < 2:
            return self._liberer(paire)
        t = self.sim.temps
        conversation = {"participants": [a.nom, b.nom], "jour": t.jour, "horloge": t.horloge,
                        "repliques": repliques, "resume": "" if mots_interdits(resume) else resume,
                        "affichees": 0, "prochaine": t.tick}
        self.conversations.append(conversation)
        del self.conversations[:-CONVERSATIONS_GARDEES]
        self.en_scene.append(conversation)
        for v in (a, b):
            if v.tache and v.tache.nom == "discuter":
                v.tache.duree = len(repliques) * TICKS_PAR_REPLIQUE + 2

    def _faire_defiler(self) -> None:
        t = self.sim.temps.tick
        for conv in list(self.en_scene):
            if t < conv["prochaine"]:
                continue
            if conv["affichees"] >= len(conv["repliques"]):
                self.en_scene.remove(conv)
                self._clore(conv)
                continue
            ligne = conv["repliques"][conv["affichees"]]
            conv["affichees"] += 1
            conv["prochaine"] = t + TICKS_PAR_REPLIQUE
            v = next(x for x in self.sim.villageois if x.nom == ligne["qui"])
            self.sim.noter(v, "parole", f"{v.nom} : « {ligne['texte']} »")

    def _clore(self, conv) -> None:
        t = self.sim.temps
        a, b = (next(v for v in self.sim.villageois if v.nom == n) for n in conv["participants"])
        for v, autre in ((a, b), (b, a)):
            self.dernier_echange[v.id] = t.tick
            v.besoins["solitude"] = max(0.0, v.besoins["solitude"] - 20)
            texte = conv["resume"] or f"A discuté avec {autre.nom}."
            v.souvenirs.append({"jour": t.jour, "texte": f"Jour {t.jour} — {texte}"})
            del v.souvenirs[:-SOUVENIRS_MAX]

    # --- Export --------------------------------------------------------------
    def bulles(self) -> list[dict]:
        t = self.sim.temps.tick
        bulles, occupes = [], set()
        for conv in self.en_scene:
            if conv["affichees"] and t < conv["prochaine"]:
                ligne = conv["repliques"][conv["affichees"] - 1]
                v = next(x for x in self.sim.villageois if x.nom == ligne["qui"])
                bulles.append({"qui": v.id, "type": "parole", "texte": ligne["texte"]})
                occupes.add(v.id)
        for paire in self.en_attente:
            for vid in paire:
                if vid not in occupes:
                    bulles.append({"qui": vid, "type": "attente", "texte": ""})
                    occupes.add(vid)
        for vid, (texte, fin) in list(self.pensees.items()):
            if t >= fin:
                del self.pensees[vid]
            elif vid not in occupes:
                bulles.append({"qui": vid, "type": "pensee", "texte": texte})
        return bulles

    def conversations_affichables(self) -> list[dict]:
        return [{"participants": c["participants"], "jour": c["jour"], "horloge": c["horloge"],
                 "repliques": c["repliques"][:c["affichees"]], "resume": c["resume"]}
                for c in self.conversations if c["affichees"]]

    def _villageois(self, vid):
        return next((v for v in self.sim.villageois if v.id == vid), None)
