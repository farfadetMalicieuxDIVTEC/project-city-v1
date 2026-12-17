"""Le cerveau lent : l'IA qui donne aux villageois une vie intérieure et la parole.

Il intervient à deux moments seulement (voir docs/decisions/0002 et 0005) :
- au réveil, chaque villageois se fixe un plan pour la journée et a une pensée ;
- quand deux villageois éveillés se croisent, ils peuvent se parler.

Le modèle ne fait que choisir dans un menu fermé et écrire des phrases.
Le code applique les règles : un plan ne fait qu'orienter le cerveau rapide,
et une phrase qui briserait l'immersion est écartée.
"""

import re

from . import troc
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
ATTENTE_MAX_PLAN = 240  # ticks : huit plans de 10 à 25 s chacun font la queue au réveil
PAUSE_PAIRE = 144  # ticks avant que les deux mêmes villageois se reparlent (1 jour)
PAUSE_VILLAGEOIS = 24  # ticks de répit pour un villageois après une conversation
ATTENTE_SUR_PLACE = 20  # ticks pendant lesquels les deux s'arrêtent en attendant la réponse
ATTENTE_MAX_CONVERSATION = 240  # ticks : au-delà, la réponse arrive trop tard (≈ 1 min par réponse)
TICKS_PAR_REPLIQUE = 5
PAUSE_MARCHE = 144  # ticks entre deux visites au marché pour un même villageois
SOUVENIRS_MAX = 20
CONVERSATIONS_GARDEES = 30

MONDE = (
    "Tu écris pour les habitants d'un petit hameau de campagne d'autrefois. Il n'existe "
    "ni argent ni boutique : chacun vit de ce qu'il récolte, fabrique ou échange avec les "
    "autres (le troc) : on ne vend ni n'achète, on échange ou on donne. On y trouve des champs de blé, un moulin, un four à pain, une forge, "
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


def schema_dialogue(a: str, b: str, nb_propositions: int = 0) -> dict:
    proprietes = {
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
    }
    if nb_propositions:
        # Un menu fermé : « aucun » ou le numéro d'un échange calculé par le code.
        proprietes["accord"] = {"type": "string",
                                "enum": ["aucun"] + [str(i + 1) for i in range(nb_propositions)]}
    return {"type": "object", "properties": proprietes, "required": list(proprietes)}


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
        troc.en_mots(v, sim.temps.saison),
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
        self.menus: dict[tuple, list] = {}  # paire -> échanges proposés par le code
        self.en_scene: list[dict] = []  # conversations dont les répliques défilent
        self.derniere_paire: dict[tuple, int] = {}
        self.dernier_echange: dict[int, int] = {}
        self.plans_demandes: dict[int, int] = {}  # id -> jour du dernier plan demandé
        self.essais_plan: dict[tuple, int] = {}  # (id, jour) -> essais ratés
        self.pensees: dict[int, tuple] = {}  # id -> (texte, tick de fin) pour les bulles
        self.poignees: dict[int, tuple] = {}  # id -> (texte, tick de fin) après un échange
        self.echanges: list[dict] = []  # tous les échanges conclus (pour l'économie)
        self.dernier_marche: dict[int, int] = {}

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
        if self.sim.temps.tick % 6 == 0:
            self._donner_envie_de_troquer()
        self._chercher_rencontres()
        # Les plans du jour remplissent les temps morts du modèle : un à la fois, et
        # seulement quand aucune conversation n'attend (elles sont plus visibles).
        if self.en_attente or self.file.taille():
            return
        for v in self.sim.villageois:
            if not v.dort and self.plans_demandes.get(v.id) != self.sim.temps.jour:
                self._demander_plan(v)
                return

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
        self.file.soumettre(2, "plan", v.id, MONDE, message, SCHEMA_PLAN, t.tick + ATTENTE_MAX_PLAN, 160)

    def _recevoir_plan(self, resultat) -> None:
        v = self._villageois(resultat.demande.cle)
        r = resultat.reponse or {}
        pensee, intention = nettoyer(r.get("pensee", "")), nettoyer(r.get("intention", ""))
        if (not pensee or mots_interdits(pensee + " " + intention)
                or r.get("priorite") not in PRIORITES):
            # Réponse inutilisable : il retentera sa chance (deux fois au plus par jour),
            # sauf si elle est arrivée trop tard : le modèle est déjà débordé.
            if resultat.erreur != "trop tard" and self.essais_plan.get((v.id, self.sim.temps.jour), 0) < 2:
                self.essais_plan[(v.id, self.sim.temps.jour)] = self.essais_plan.get((v.id, self.sim.temps.jour), 0) + 1
                self.plans_demandes.pop(v.id, None)
            return
        v.pensee, v.plan, v.priorite = pensee, intention, r["priorite"]
        self.pensees[v.id] = (pensee, self.sim.temps.tick + 10)

    # --- Marché ---------------------------------------------------------------
    def _donner_envie_de_troquer(self) -> None:
        """Qui manque de quelque chose et a de quoi échanger ira faire un tour sur la place."""
        t, saison = self.sim.temps.tick, self.sim.temps.saison
        for v in self.sim.villageois:
            if v.dort or v.envie_marche or t - self.dernier_marche.get(v.id, -10**6) < PAUSE_MARCHE:
                continue
            if troc.besoins(v, saison) and troc.surplus(v, saison):
                v.envie_marche = True
                self.dernier_marche[v.id] = t

    # --- Conversations -------------------------------------------------------
    def _disponible(self, v) -> bool:
        t = self.sim.temps.tick
        return (not v.dort and not v.affaibli
                and (v.tache is None or v.tache.nom not in ("dormir", "manger", "discuter"))
                and t - self.dernier_echange.get(v.id, -10**6) >= PAUSE_VILLAGEOIS)

    def _chercher_rencontres(self) -> None:
        if self.en_attente:
            return  # une conversation à la fois : le modèle est lent (elles passent avant les plans)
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
                envie = 0.8 if troc.complementaires(a, b, self.sim.temps.saison) else 0.35
                if self.sim.rng.random() > envie:
                    continue
                self._commencer(a, b, paire)
                return

    def _commencer(self, a, b, paire) -> None:
        t = self.sim.temps
        self.en_attente[paire] = t.tick
        self.derniere_paire[paire] = t.tick
        for v in (a, b):
            v.tache = Tache("discuter", f"discute avec {(b if v is a else a).nom}", "rester",
                            duree=ATTENTE_SUR_PLACE)
        menu = troc.propositions(a, b, t.saison)
        self.menus[paire] = menu
        lieu = "sur la place" if 21 <= a.x <= 25 and 21 <= a.y <= 25 else "en chemin"
        if menu:
            options = "\n".join(f"{i + 1}. {troc.phrase(p, a, b)}" for i, p in enumerate(menu))
            consigne_troc = (
                "Échanges possibles entre eux (personne d'autre ne peut en inventer) :\n"
                f"{options}\n"
                "Celui à qui il manque quelque chose en parle et propose l'un de ces échanges ; "
                "ils le marchandent selon leur caractère (un méfiant hésite, un généreux donne "
                "volontiers) en nommant les objets et les quantités exactement comme dans la liste. "
                "À la fin, ils concluent ou refusent.\n"
                "- accord : le numéro de l'échange conclu à la fin, ou « aucun »."
            )
        else:
            consigne_troc = "Ils n'ont rien à échanger aujourd'hui : ils parlent d'autre chose."
        message = (
            f"Jour {t.jour}, {t.saison}, {t.horloge}. {a.nom} et {b.nom} se croisent {lieu}.\n\n"
            f"{_portrait(a, self.sim)}\n{self._relation(a, b)}\n\n"
            f"{_portrait(b, self.sim)}\n{self._relation(b, a)}\n\n"
            f"Écris leur conversation : 2 à 4 répliques courtes (une phrase chacune), en commençant "
            f"par {a.nom}. Ils parlent de ce qui les préoccupe vraiment, chacun avec son caractère, "
            "sans rien inventer qui ne soit pas dans leur sac.\n"
            f"{consigne_troc}\n"
            "Réponds en JSON : repliques (liste de {qui, texte}), resume (une phrase à la "
            "troisième personne)" + (", accord." if menu else ".")
        )
        self.file.soumettre(1, "conversation", paire, MONDE, message,
                            schema_dialogue(a.nom, b.nom, len(menu)),
                            t.tick + ATTENTE_MAX_CONVERSATION, 650)

    def _abandonner_attentes(self) -> None:
        """Le modèle est lent : après un moment, les deux reprennent leur journée.
        Si la réponse arrive plus tard, ils s'arrêteront pour la dire."""
        t = self.sim.temps.tick
        for paire, depuis in list(self.en_attente.items()):
            if t - depuis > ATTENTE_MAX_CONVERSATION + 5:
                self.en_attente.pop(paire, None)
                self.menus.pop(paire, None)
            if t - depuis >= ATTENTE_SUR_PLACE:
                self._liberer(paire, garder=True)

    def _liberer(self, paire, garder: bool = False) -> None:
        if not garder:
            self.en_attente.pop(paire, None)
            self.menus.pop(paire, None)
        for vid in paire:
            v = self._villageois(vid)
            if v and v.tache and v.tache.nom == "discuter" and paire not in self._paires_en_scene():
                v.tache = None

    def _paires_en_scene(self) -> set:
        return {tuple(sorted(self._villageois_nomme(n).id for n in c["participants"]))
                for c in self.en_scene}

    def _recevoir_dialogue(self, resultat) -> None:
        paire = resultat.demande.cle
        if paire not in self.en_attente:
            return
        self.en_attente.pop(paire)
        menu = self.menus.pop(paire, [])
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
        choix = str(r.get("accord", "aucun"))
        accord = menu[int(choix) - 1] if choix.isdigit() and 1 <= int(choix) <= len(menu) else None
        t = self.sim.temps
        conversation = {"participants": [a.nom, b.nom], "jour": t.jour, "horloge": t.horloge,
                        "repliques": repliques, "resume": "" if mots_interdits(resume) else resume,
                        "accord": accord, "echange": None, "affichees": 0, "prochaine": t.tick,
                        "nb_propositions": len(menu)}
        self.conversations.append(conversation)
        del self.conversations[:-CONVERSATIONS_GARDEES]
        self.en_scene.append(conversation)
        duree = len(repliques) * TICKS_PAR_REPLIQUE + 2
        for v in (a, b):
            # La réponse est arrivée : ils s'arrêtent (ou restent) pour se parler.
            if not v.dort and not v.affaibli:
                v.tache = Tache("discuter", f"discute avec {(b if v is a else a).nom}", "rester",
                                duree=duree)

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
        a, b = (self._villageois_nomme(n) for n in conv["participants"])
        if conv["accord"]:
            self._conclure(a, b, conv)
        for v, autre in ((a, b), (b, a)):
            self.dernier_echange[v.id] = t.tick
            v.besoins["solitude"] = max(0.0, v.besoins["solitude"] - 20)
            texte = conv["resume"] or f"A discuté avec {autre.nom}."
            if conv["echange"]:
                texte += f" ({conv['echange']})"
            v.souvenirs.append({"jour": t.jour, "texte": f"Jour {t.jour} — {texte}"})
            del v.souvenirs[:-SOUVENIRS_MAX]
            rel = self._lien(v, autre)
            rel["conversations"] += 1
            rel["confiance"] += 1

    def _conclure(self, a, b, conv) -> None:
        """La conversation s'est finie sur un accord : le code vérifie, puis exécute."""
        accord, t = conv["accord"], self.sim.temps
        possible, raison = troc.verifier(a, b, accord, t.saison)
        donneur = a if accord.get("donneur") == a.nom else b
        autre = b if donneur is a else a
        if not possible:
            conv["echange"] = f"pas d'échange : {raison}"
            self.sim.noter(donneur, "troc_rate",
                           f"{a.nom} et {b.nom} n'ont pas fait affaire : {raison}.")
            return
        troc.executer(a, b, accord)
        description = troc.decrire(accord)
        conv["echange"] = f"{donneur.nom} a donné {description}"
        cadeau = raison == "cadeau"
        self.sim.noter(donneur, "troc", f"🤝 {donneur.nom} donne {description} à {autre.nom}.")
        self.echanges.append({
            "jour": t.jour, "horloge": t.horloge, "donneur": donneur.nom, "autre": autre.nom,
            "donne": [accord["donne_objet"], int(accord["donne_n"])],
            "recoit": None if cadeau else [accord["recoit_objet"], int(accord["recoit_n"])],
        })
        for v, x in ((donneur, autre), (autre, donneur)):
            rel = self._lien(v, x)
            rel["echanges"] += 1
            rel["confiance"] += 2
            self.poignees[v.id] = (f"🤝 {description}", t.tick + 8)
        if cadeau:
            self._lien(autre, donneur)["confiance"] += 3  # on n'oublie pas un cadeau

    def _lien(self, v, autre) -> dict:
        return v.relations.setdefault(autre.nom, {"conversations": 0, "echanges": 0, "confiance": 0})

    def _relation(self, v, autre) -> str:
        rel = v.relations.get(autre.nom)
        if not rel:
            return f"{v.nom} connaît {autre.nom} de vue, sans plus."
        confiance = ("a pleinement confiance en" if rel["confiance"] >= 8
                     else "s'entend bien avec" if rel["confiance"] >= 3 else "connaît un peu")
        return (f"{v.nom} {confiance} {autre.nom} ({rel['conversations']} conversations, "
                f"{rel['echanges']} échanges).")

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
                v = self._villageois(vid)
                if vid not in occupes and v.tache and v.tache.nom == "discuter":
                    bulles.append({"qui": vid, "type": "attente", "texte": ""})
                    occupes.add(vid)
        for vid, (texte, fin) in list(self.poignees.items()):
            if t >= fin:
                del self.poignees[vid]
            elif vid not in occupes:
                bulles.append({"qui": vid, "type": "troc", "texte": texte})
                occupes.add(vid)
        for vid, (texte, fin) in list(self.pensees.items()):
            if t >= fin:
                del self.pensees[vid]
            elif vid not in occupes:
                bulles.append({"qui": vid, "type": "pensee", "texte": texte})
        return bulles

    def conversations_affichables(self) -> list[dict]:
        return [{"participants": c["participants"], "jour": c["jour"], "horloge": c["horloge"],
                 "repliques": c["repliques"][:c["affichees"]], "resume": c["resume"],
                 "echange": c["echange"]}
                for c in self.conversations if c["affichees"]]

    def _villageois_nomme(self, nom):
        return next(v for v in self.sim.villageois if v.nom == nom)

    def _villageois(self, vid):
        return next((v for v in self.sim.villageois if v.id == vid), None)
