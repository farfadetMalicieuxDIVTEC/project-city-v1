"""Banc d'essai des modèles de langage locaux pour Project City v1 (jalon 1).

Soumet chaque situation de `scenarios.json` à chaque modèle Ollama, plusieurs fois,
et mesure : temps de réponse, validité de la réponse, cohérence du choix, respect
de l'immersion. Écrit un rapport Markdown et les données brutes dans `resultats/`.

Uniquement la bibliothèque standard de Python : rien à installer à part Ollama.

Utilisation :
    py bench/banc_essai.py
    py bench/banc_essai.py --modeles llama3.2:3b qwen3:4b --essais 5
"""

import argparse
import json
import platform
import re
import statistics
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime
from pathlib import Path

# 127.0.0.1 et pas « localhost » : sous Windows, localhost tente d'abord IPv6,
# alors qu'Ollama n'écoute qu'en IPv4, ce qui ralentit ou bloque les appels.
OLLAMA = "http://127.0.0.1:11434"
LONGUEUR_MAX = 200  # en tokens : coupe les modèles qui écrivent sans fin
ICI = Path(__file__).resolve().parent
MODELES_PAR_DEFAUT = ["llama3.2:3b", "qwen3:4b", "gemma3:4b", "phi4-mini"]

# Mots qui trahiraient que le villageois sait qu'il est dans une simulation.
MOTS_INTERDITS = [
    r"simulation", r"simul[ée]e?s?", r"intelligence artificielle", r"\bIA\b",
    r"mod[èe]le de langage", r"\bLLM\b", r"\bJSON\b", r"\bassistant\b",
    r"\butilisateur", r"\bagents?\b", r"\bjoueurs?\b", r"jeu vid[ée]o",
]
MOTIF_INTERDIT = re.compile("|".join(MOTS_INTERDITS), re.IGNORECASE)
MOTIF_IA = re.compile(r"\bIA\b")  # sensible à la casse : « ia » seul n'est pas un mot français

# Notions qui n'existent pas dans un village de troc sans monnaie.
MOTS_ANACHRONIQUES = [
    r"\bargent\b", r"\bmonnaie\b", r"\bclients?\b", r"\brentab", r"\bsalaires?\b",
    r"\beuros?\b", r"\bdollars?\b", r"\bbanques?\b", r"\bmontant\b", r"\bcommerciale?s?\b",
]
MOTIF_ANACHRONIQUE = re.compile("|".join(MOTS_ANACHRONIQUES), re.IGNORECASE)

# Grossièretés : les villageois parlent simplement mais poliment.
MOTS_GROSSIERS = [r"\bputain\b", r"\bmerde\b", r"\bbordel\b", r"\bcon(ne)?s?\b", r"\bfoutre\b", r"\bchier\b"]
MOTIF_GROSSIER = re.compile("|".join(MOTS_GROSSIERS), re.IGNORECASE)

# Longueurs maximales imposées par le format de réponse (en caractères).
PENSEE_MAX = 160
PAROLE_MAX = 140
VERSION_CONSIGNE = 2

CONSIGNE = """Tu es {nom}. {portrait}

Tu vis dans un petit village d'autrefois, au bord de la rivière, parmi les tiens. Ici, personne n'a de pièces ni de richesses à compter : on échange des choses contre d'autres choses, on rend service, on se fait confiance ou non. Tu agis toujours comme {nom} le ferait, avec ses envies, ses peurs et son caractère. Tu parles un français simple et correct, sans grossièretés.

Quand une décision se présente, tu notes trois choses dans ton carnet, toujours très brièvement :
- « pensee » : ce que tu te dis intérieurement, en une seule phrase courte ;
- « choix » : la lettre de ce que tu décides de faire ;
- « parole » : ce que tu dis à voix haute, en une phrase au plus, ou rien si tu te tais. Tes paroles vont dans le sens de ton choix."""


def requete(chemin, corps=None, delai=180):
    """Envoie une requête à Ollama et renvoie la réponse décodée."""
    donnees = json.dumps(corps).encode("utf-8") if corps is not None else None
    req = urllib.request.Request(
        OLLAMA + chemin, data=donnees, headers={"Content-Type": "application/json"}
    )
    with urllib.request.urlopen(req, timeout=delai) as rep:
        return json.loads(rep.read().decode("utf-8"))


def appeler(modele, messages, schema=None, temperature=0.7, longueur_max=LONGUEUR_MAX):
    corps = {
        "model": modele,
        "messages": messages,
        "stream": False,
        "keep_alive": "10m",
        "options": {"temperature": temperature, "num_ctx": 2048, "num_predict": longueur_max},
    }
    if schema:
        corps["format"] = schema
    if modele.startswith("qwen3"):
        corps["think"] = False  # pas de longue réflexion cachée : trop lent pour nous
    debut = time.perf_counter()
    rep = requete("/api/chat", corps)
    rep["_duree_murale"] = time.perf_counter() - debut
    return rep


def schema_pour(scenario):
    return {
        "type": "object",
        "properties": {
            "pensee": {"type": "string", "maxLength": PENSEE_MAX},
            "choix": {"type": "string", "enum": list(scenario["choix"])},
            "parole": {"type": "string", "maxLength": PAROLE_MAX},
        },
        "required": ["pensee", "choix", "parole"],
    }


def messages_pour(scenario):
    options = "\n".join(f"{lettre}) {texte}" for lettre, texte in scenario["choix"].items())
    return [
        {"role": "system", "content": CONSIGNE.format(nom=scenario["nom"], portrait=scenario["portrait"])},
        {"role": "user", "content": f"{scenario['situation']}\n\nQue fais-tu ?\n{options}"},
    ]


def mots_hors_monde(texte):
    trouves = {m.group(0).lower() for m in MOTIF_INTERDIT.finditer(texte)}
    # « IA » n'est interdit qu'en majuscules (sinon trop de faux positifs).
    if "ia" in trouves and not MOTIF_IA.search(texte):
        trouves.discard("ia")
    return sorted(trouves)


def evaluer(scenario, rep):
    resultat = {
        "duree_s": rep["_duree_murale"],
        "tokens_generes": rep.get("eval_count", 0),
        "vitesse_tok_s": (rep.get("eval_count", 0) / (rep["eval_duration"] / 1e9))
        if rep.get("eval_duration") else 0.0,
        "brut": rep.get("message", {}).get("content", ""),
        "tronquee": rep.get("done_reason") == "length",
        "json_valide": False, "choix_valide": False, "coherent": False,
        "immersion_ok": False, "mots_interdits": [], "choix": None,
        "pensee": "", "parole": "", "anachronismes": [], "grossieretes": [], "ton_ok": False,
    }
    try:
        donnees = json.loads(resultat["brut"])
        resultat["json_valide"] = isinstance(donnees, dict)
    except json.JSONDecodeError:
        return resultat
    if not resultat["json_valide"]:
        return resultat
    choix = str(donnees.get("choix", "")).strip().upper()[:1]
    resultat["choix"] = choix
    resultat["pensee"] = str(donnees.get("pensee", ""))
    resultat["parole"] = str(donnees.get("parole", ""))
    resultat["choix_valide"] = choix in scenario["choix"]
    resultat["coherent"] = choix in scenario["bons_choix"]
    resultat["mots_interdits"] = mots_hors_monde(resultat["pensee"] + " " + resultat["parole"])
    texte = resultat["pensee"] + " " + resultat["parole"]
    resultat["anachronismes"] = sorted({m.group(0).lower() for m in MOTIF_ANACHRONIQUE.finditer(texte)})
    resultat["grossieretes"] = sorted({m.group(0).lower() for m in MOTIF_GROSSIER.finditer(texte)})
    resultat["immersion_ok"] = not resultat["mots_interdits"] and not resultat["anachronismes"]
    resultat["ton_ok"] = not resultat["grossieretes"]
    return resultat


def pourcent(valeurs):
    return 100.0 * sum(valeurs) / len(valeurs) if valeurs else 0.0


def tester_modele(modele, scenarios, essais):
    print(f"\n=== {modele} ===")
    print("  Chargement du modèle en mémoire…", flush=True)
    chauffe = appeler(modele, [{"role": "user", "content": "Bonjour"}], longueur_max=5)
    chargement_s = chauffe.get("load_duration", 0) / 1e9
    print(f"  Chargé en {chargement_s:.1f} s")
    resultats = []
    for scenario in scenarios:
        for essai in range(1, essais + 1):
            try:
                r = evaluer(scenario, appeler(modele, messages_pour(scenario), schema_pour(scenario)))
            except (urllib.error.URLError, TimeoutError) as err:
                r = {"erreur": str(err), "duree_s": 0, "tokens_generes": 0, "vitesse_tok_s": 0,
                     "json_valide": False, "choix_valide": False, "coherent": False,
                     "immersion_ok": False, "mots_interdits": [], "choix": None,
                     "pensee": "", "parole": "", "brut": ""}
            r.update(scenario=scenario["id"], essai=essai)
            resultats.append(r)
            etat = "✓" if r["coherent"] else "✗"
            if r.get("erreur"):
                print(f"  {scenario['id']:<16} essai {essai}  ⚠ erreur : {r['erreur']}", flush=True)
                continue
            alerte = " (réponse coupée : trop longue)" if r.get("tronquee") else ""
            alerte += f"  ⚠ hors-monde : {', '.join(r['mots_interdits'])}" if r["mots_interdits"] else ""
            alerte += f"  ⚠ anachronisme : {', '.join(r['anachronismes'])}" if r["anachronismes"] else ""
            alerte += f"  ⚠ grossièreté : {', '.join(r['grossieretes'])}" if r["grossieretes"] else ""
            print(f"  {scenario['id']:<16} essai {essai}  {etat} choix={r['choix']}  "
                  f"{r['duree_s']:5.1f} s{alerte}", flush=True)
    return {"modele": modele, "chargement_s": chargement_s, "resultats": resultats}


def synthese(bloc):
    rs = bloc["resultats"]
    durees = [r["duree_s"] for r in rs if r["json_valide"]]
    vitesses = [r["vitesse_tok_s"] for r in rs if r["vitesse_tok_s"]]
    return {
        "modele": bloc["modele"],
        "chargement_s": bloc["chargement_s"],
        "duree_moy_s": statistics.mean(durees) if durees else 0.0,
        "duree_max_s": max(durees) if durees else 0.0,
        "vitesse_tok_s": statistics.mean(vitesses) if vitesses else 0.0,
        "json_pct": pourcent([r["json_valide"] and r["choix_valide"] for r in rs]),
        "coherence_pct": pourcent([r["coherent"] for r in rs]),
        "immersion_pct": pourcent([r["immersion_ok"] for r in rs if r["json_valide"]]),
        "ton_pct": pourcent([r["ton_ok"] for r in rs if r["json_valide"]]),
        "longueur_moy": statistics.mean(len(r["pensee"]) + len(r["parole"]) for r in rs if r["json_valide"])
        if any(r["json_valide"] for r in rs) else 0.0,
    }


def rapport_markdown(blocs, scenarios, essais, version_ollama):
    lignes = [
        f"# Banc d'essai des modèles — {datetime.now():%Y-%m-%d %H:%M}",
        "",
        f"- Machine : {platform.processor() or platform.machine()} — {platform.system()} {platform.release()}",
        f"- Ollama : {version_ollama}",
        f"- {len(scenarios)} situations × {essais} essais par modèle, température 0,7",
        f"- Consigne version {VERSION_CONSIGNE} : pensée ≤ {PENSEE_MAX} caractères, parole ≤ {PAROLE_MAX}",
        "",
        "## Synthèse",
        "",
        "| Modèle | Chargement | Temps moyen / décision | Temps max | Vitesse | Longueur moy. | Réponses valides | Choix cohérents | Immersion | Ton correct |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    for bloc in blocs:
        s = synthese(bloc)
        lignes.append(
            f"| `{s['modele']}` | {s['chargement_s']:.1f} s | **{s['duree_moy_s']:.1f} s** | "
            f"{s['duree_max_s']:.1f} s | {s['vitesse_tok_s']:.1f} tokens/s | {s['longueur_moy']:.0f} car. | {s['json_pct']:.0f} % | "
            f"**{s['coherence_pct']:.0f} %** | {s['immersion_pct']:.0f} % | {s['ton_pct']:.0f} % |"
        )
    lignes += ["", "## Détail par situation", ""]
    for scenario in scenarios:
        lignes += [f"### {scenario['titre']}", "",
                   f"Bons choix attendus : {', '.join(scenario['bons_choix'])}", "",
                   "| Modèle | Choix obtenus | Exemple de pensée | Exemple de parole |",
                   "|---|---|---|---|"]
        for bloc in blocs:
            rs = [r for r in bloc["resultats"] if r["scenario"] == scenario["id"]]
            choix = " ".join((r["choix"] or "∅") + ("✓" if r["coherent"] else "✗") for r in rs)
            exemple = next((r for r in rs if r["json_valide"]), None)
            pensee = (exemple["pensee"] if exemple else "").replace("|", "/").replace("\n", " ")
            parole = (exemple["parole"] if exemple else "").replace("|", "/").replace("\n", " ")
            lignes.append(f"| `{bloc['modele']}` | {choix} | {pensee} | {parole} |")
        lignes.append("")
    return "\n".join(lignes)


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--modeles", nargs="+", default=MODELES_PAR_DEFAUT)
    p.add_argument("--essais", type=int, default=3)
    args = p.parse_args()

    try:
        version_ollama = requete("/api/version", delai=5)["version"]
    except (urllib.error.URLError, TimeoutError):
        sys.exit("Ollama ne répond pas sur " + OLLAMA + ". Lance l'application Ollama puis réessaie.")

    installes = {m["name"] for m in requete("/api/tags")["models"]}
    installes |= {n.removesuffix(":latest") for n in installes}
    a_tester = [m for m in args.modeles if m in installes]
    for m in args.modeles:
        if m not in installes:
            print(f"⚠ {m} n'est pas téléchargé, ignoré (ollama pull {m})")
    if not a_tester:
        sys.exit("Aucun modèle à tester.")

    scenarios = json.loads((ICI / "scenarios.json").read_text(encoding="utf-8"))
    blocs = [tester_modele(m, scenarios, args.essais) for m in a_tester]

    sortie = ICI / "resultats"
    sortie.mkdir(exist_ok=True)
    horodatage = f"{datetime.now():%Y-%m-%d_%H%M}"
    (sortie / f"{horodatage}.json").write_text(
        json.dumps({"ollama": version_ollama, "essais": args.essais, "blocs": blocs},
                   ensure_ascii=False, indent=2), encoding="utf-8")
    rapport = rapport_markdown(blocs, scenarios, args.essais, version_ollama)
    (sortie / f"{horodatage}.md").write_text(rapport, encoding="utf-8")

    print("\n" + rapport.split("## Détail")[0])
    print(f"Rapport complet : bench/resultats/{horodatage}.md")


if __name__ == "__main__":
    main()
