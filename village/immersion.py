"""Garde-fous d'immersion : ce que les villageois ne doivent jamais dire.

Voir docs/conception.md §11 et le banc d'essai (bench/).
"""

import re

# Mots qui trahiraient que le villageois sait qu'il est dans une simulation.
_HORS_MONDE = [
    r"simulation", r"simul[ée]e?s?", r"intelligence artificielle", r"\bIA\b",
    r"mod[èe]le de langage", r"\bLLM\b", r"\bJSON\b", r"\bassistant\b",
    r"\butilisateur", r"\bagents?\b", r"\bjoueurs?\b", r"jeu vid[ée]o", r"\bprogrammes? informatique",
]
# Notions qui n'existent pas dans un village de troc sans monnaie.
_ANACHRONISMES = [
    r"\bargent\b", r"\bmonnaie\b", r"\bclients?\b", r"\brentab", r"\bsalaires?\b",
    r"\beuros?\b", r"\bdollars?\b", r"\bbanques?\b", r"\bmontant\b", r"\bcommerciale?s?\b",
    r"\btéléphone", r"\bvoiture", r"\binternet\b",
]
_GROSSIERETES = [r"\bputain\b", r"\bmerde\b", r"\bbordel\b", r"\bcon(ne)?s?\b", r"\bfoutre\b", r"\bchier\b"]

_MOTIF = re.compile("|".join(_HORS_MONDE + _ANACHRONISMES + _GROSSIERETES), re.IGNORECASE)
_IA_MAJUSCULES = re.compile(r"\bIA\b")


def mots_interdits(texte: str) -> list[str]:
    """Liste des mots interdits trouvés dans le texte (vide si tout va bien)."""
    trouves = {m.group(0).lower() for m in _MOTIF.finditer(texte)}
    if "ia" in trouves and not _IA_MAJUSCULES.search(texte):
        trouves.discard("ia")  # « ia » en minuscules n'est pas un mot français à craindre
    return sorted(trouves)
