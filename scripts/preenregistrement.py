"""Pré-enregistrement : ce que le modèle prédit pour les six prochains mois de collecte.

Deux commandes, écrites ensemble et figées avant toute donnée de la fenêtre :

- `predire` simule la distribution prédictive des trois statistiques et l'écrit dans
  `docs/preregistration_bandes.json` (versionné). Elle ne lit **aucune** observation ;
- `tester` calcule les trois statistiques observées sur la fenêtre et applique la règle de
  décision aux bandes figées. Elle refuse de tourner tant que la collecte ne couvre pas la
  fenêtre et son délai d'observation, et déclare le test « non concluant » si la collecte a
  été trop lacunaire.

Le protocole complet, et pourquoi, est dans `docs/preregistration.md`.

**Les trois statistiques**, sur les escales de minéraliers (`cargo_category == iron_ore`)
dont l'**arrivée au port** tombe dans la fenêtre — l'heure de mouillage publiée, ou l'heure
d'accostage pour un navire accosté sans passer par la rade :

- `N` : le nombre d'arrivées ;
- `W` : l'attente en rade moyenne, en heures, des navires arrivés dans la fenêtre et
  accostés avant la fin du délai d'observation (zéro pour un accostage direct) ;
- `CA2` : le carré du coefficient de variation des intervalles entre arrivées successives
  (variance d'échantillon sur n − 1, divisée par le carré de la moyenne), calculé seulement
  si `N` ≥ 4.

**Côté modèle**, les mêmes statistiques sur des fenêtres de même durée découpées dans des
trajectoires en régime stationnaire de `baseline_endogene` (le corridor actuel), pour les
quatre variantes (arrêts continus ou discrets × dépassements permis ou interdits), chaque
trajectoire avec ses propres paramètres tirés dans leurs fourchettes (capacités de stockage,
durée d'arrêt, cv_delai), comme pour le chiffre du site.

Usage : python scripts/preenregistrement.py predire [--tirages 200] [--processus 12]
        python scripts/preenregistrement.py tester
"""

import argparse
import csv
import dataclasses
import json
import math
import os
import random
import statistics
import sys
from concurrent.futures import ProcessPoolExecutor
from datetime import UTC, datetime, timedelta
from itertools import pairwise
from pathlib import Path

from corridor.sim.config import ASSUMPTIONS_PATH, SimConfig, load_scenario, load_yaml
from corridor.sim.model import chronique
from corridor.sim.run import ECHAUFFEMENT_STATIONNAIRE_ANS

SCENARIO = "baseline_endogene"
VARIANTES = (("continu", True), ("continu", False), ("discret", True), ("discret", False))
#: Paramètres tirés uniformément dans leur fourchette publiée : nom, chemin dans assumptions.
PARAMETRES = (
    ("stockyard_t", ("stockage_port", "capacite_stockyard_pellets")),
    ("usine_t", ("usine", "capacite_stock_pellets_usine")),
    ("duree_arret_j", ("usine", "duree_arret_non_planifie_j")),
    ("cv_delai", ("approvisionnement", "cv_delai")),
)
STATISTIQUES = ("N", "W", "CA2")
#: Arrivées nécessaires pour calculer CA2 (trois intervalles au moins).
N_MIN_CA2 = 4

# --- fenêtre et règle : figées dans le pré-enregistrement -------------------------------

#: La fenêtre s'ouvre au premier minuit UTC, pas avant DEBUT_AU_PLUS_TOT, qui suit une
#: journée d'au moins COLLECTES_MIN_REPRISE collectes réussies. Elle ne dépend donc que de
#: la disponibilité de la collecte (le site du port a un certificat expiré depuis le
#: 2026-12-04), jamais du contenu des données. Sans reprise avant DATE_LIMITE_REPRISE, le
#: pré-enregistrement est abandonné, et cet abandon se déclare.
DEBUT_AU_PLUS_TOT = datetime(2026, 12, 15, tzinfo=UTC)
DATE_LIMITE_REPRISE = datetime(2027, 3, 15, tzinfo=UTC)
COLLECTES_MIN_REPRISE = 2
DUREE_FENETRE_J = 182
#: Délai laissé après la fin de la fenêtre pour observer l'accostage des derniers arrivés.
DELAI_OBSERVATION_J = 30
#: Risque global de 5 %, réparti sur les trois statistiques (Bonferroni), bilatéral.
ALPHA_GLOBAL = 0.05
#: Qualité de collecte exigée : part des créneaux programmés (3 par jour) réellement
#: collectés, et plus long trou toléré entre deux collectes réussies.
COUVERTURE_MIN = 0.80
COLLECTES_PAR_JOUR = 3
TROU_MAX_H = 72.0

DEFAULT_TIRAGES = 200
DEFAULT_SEED = 20260924
#: Années simulées après l'échauffement, découpées en fenêtres de même durée.
ANNEES_MESUREES = 8.0
DEFAULT_JSON = Path("docs/preregistration_bandes.json")
OBSERVATIONS = Path("data/clean/observations.csv")
MANIFESTE = Path("data/raw/port_status/_manifest.csv")


def debut_fenetre(instants: list[datetime]) -> datetime | None:
    """Le premier minuit UTC ≥ DEBUT_AU_PLUS_TOT précédé d'une journée de collecte
    suffisante ; None si aucun avant DATE_LIMITE_REPRISE."""
    jour = DEBUT_AU_PLUS_TOT
    while jour <= DATE_LIMITE_REPRISE:
        veille = jour - timedelta(days=1)
        if sum(veille <= t < jour for t in instants) >= COLLECTES_MIN_REPRISE:
            return jour
        jour += timedelta(days=1)
    return None


def fin_fenetre(debut: datetime) -> datetime:
    return debut + timedelta(days=DUREE_FENETRE_J)


def quantiles_de_la_regle() -> tuple[float, float]:
    """Bornes bilatérales d'une statistique au risque α / 3."""
    a = ALPHA_GLOBAL / len(STATISTIQUES)
    return a / 2, 1 - a / 2


# --- les statistiques, communes au modèle et aux données --------------------------------


def ca2(arrivees_h: list[float]) -> float | None:
    """Carré du coefficient de variation des intervalles ; None sous N_MIN_CA2 arrivées."""
    if len(arrivees_h) < N_MIN_CA2:
        return None
    t = sorted(arrivees_h)
    intervalles = [b - a for a, b in pairwise(t)]
    moyenne = statistics.fmean(intervalles)
    if moyenne <= 0:
        return None
    return statistics.variance(intervalles) / moyenne ** 2


def statistiques(arrivees_h: list[float], attentes_h: list[float]) -> dict:
    """Les trois statistiques d'une fenêtre ; W et CA2 valent None s'ils ne se calculent pas."""
    return {"N": len(arrivees_h),
            "W": statistics.fmean(attentes_h) if attentes_h else None,
            "CA2": ca2(arrivees_h)}


# --- côté modèle ---------------------------------------------------------------------------


def tirer(raw, n: int, seed: int) -> list[dict]:
    rng = random.Random(seed)
    tirages = []
    for _ in range(n):
        tirage = {nom: rng.uniform(*raw[a][b]["range"]) for nom, (a, b) in PARAMETRES}
        tirage["graine"] = rng.randrange(2**32)
        tirages.append(tirage)
    return tirages


def configuration(mode: str, depassements: bool, parametres: dict) -> SimConfig:
    """Le corridor actuel en approvisionnement endogène, avec les paramètres tirés."""
    base = SimConfig.from_scenario(load_scenario(SCENARIO))
    port, usine = parametres["stockyard_t"], parametres["usine_t"]
    arret_h = parametres["duree_arret_j"] * 24
    u = base.taux_utilisation_dri
    return dataclasses.replace(
        base, mode_arrets_dri=mode, depassements_autorises=depassements,
        capacite_stockyard_t=port, capacite_stock_usine_t=usine,
        stock_initial_stockyard_t=port * base.fraction_stock_initial,
        stock_initial_usine_t=usine * base.fraction_stock_initial,
        duree_arret_h=arret_h, duree_marche_moyenne_h=arret_h * u / (1 - u),
        cv_delai_approvisionnement=parametres["cv_delai"])


def fenetres_simulees(c: dict, heures_par_an: float) -> list[dict]:
    """Les statistiques de chaque fenêtre de la fenêtre mesurée d'une trajectoire.

    Une fenêtre n'est gardée que si son délai d'observation tient avant la fin de la
    simulation, comme sur les données.
    """
    debut = ECHAUFFEMENT_STATIONNAIRE_ANS * heures_par_an
    fin = (ECHAUFFEMENT_STATIONNAIRE_ANS + ANNEES_MESUREES) * heures_par_an
    largeur = DUREE_FENETRE_J * 24.0
    delai = DELAI_OBSERVATION_J * 24.0
    sortie = []
    t0 = debut
    while t0 + largeur + delai <= fin:
        arrivees = [a for a in c["arrivees_h"] if t0 <= a < t0 + largeur]
        attentes = [w for w, a in zip(c["attentes_h"], c["attentes_arrivee_h"], strict=True)
                    if t0 <= a < t0 + largeur and a + w <= t0 + largeur + delai]
        sortie.append(statistiques(arrivees, attentes))
        t0 += largeur
    return sortie


def _trajectoire(tache) -> list[dict]:
    mode, depassements, tirage = tache
    config = configuration(mode, depassements, tirage)
    c = chronique(config, seed=tirage["graine"],
                  years=ECHAUFFEMENT_STATIONNAIRE_ANS + ANNEES_MESUREES)
    return fenetres_simulees(c, config.heures_par_an)


def quantile(valeurs: list[float], q: float) -> float:
    """Quantile empirique par interpolation linéaire entre statistiques d'ordre."""
    v = sorted(valeurs)
    pos = q * (len(v) - 1)
    bas = math.floor(pos)
    haut = min(bas + 1, len(v) - 1)
    return v[bas] + (pos - bas) * (v[haut] - v[bas])


def bandes(fenetres: list[dict]) -> dict:
    """Pour chaque statistique : effectif, bornes de la règle et résumé lisible."""
    q_bas, q_haut = quantiles_de_la_regle()
    sortie = {}
    for s in STATISTIQUES:
        valeurs = [f[s] for f in fenetres if f[s] is not None]
        sortie[s] = {"fenetres": len(valeurs),
                     "borne_basse": quantile(valeurs, q_bas),
                     "borne_haute": quantile(valeurs, q_haut),
                     "q05": quantile(valeurs, 0.05), "mediane": quantile(valeurs, 0.5),
                     "q95": quantile(valeurs, 0.95)}
    return sortie


def predire(tirages: int, seed: int, processus: int) -> dict:
    raw = load_yaml(ASSUMPTIONS_PATH)
    jeux = tirer(raw, tirages, seed)
    taches = [(m, d, t) for m, d in VARIANTES for t in jeux]
    with ProcessPoolExecutor(max_workers=processus) as executeur:
        resultats = list(executeur.map(_trajectoire, taches,
                                       chunksize=max(1, len(taches) // (4 * processus))))
    par_variante = {}
    for k, (mode, dep) in enumerate(VARIANTES):
        fenetres = [f for r in resultats[k * tirages:(k + 1) * tirages] for f in r]
        par_variante[f"{mode}/{'permis' if dep else 'interdits'}"] = bandes(fenetres)
    return {"scenario": SCENARIO, "tirages": tirages, "seed": seed,
            "annees_mesurees": ANNEES_MESUREES,
            "debut_au_plus_tot": DEBUT_AU_PLUS_TOT.isoformat(),
            "date_limite_reprise": DATE_LIMITE_REPRISE.isoformat(),
            "duree_fenetre_j": DUREE_FENETRE_J, "delai_observation_j": DELAI_OBSERVATION_J,
            "quantiles_de_la_regle": list(quantiles_de_la_regle()),
            "variantes": par_variante}


# --- règle de décision --------------------------------------------------------------------


def juger(observe: dict, figees: dict) -> dict:
    """Verdict par variante et pour la famille, selon la règle pré-enregistrée.

    Une statistique non calculable (None) n'est pas testée. La famille est **réfutée** si au
    moins une statistique testée sort de la bande de **chacune** des quatre variantes ;
    sinon **non réfutée**. Une variante est réfutée si une statistique testée sort de sa
    bande à elle.
    """
    variantes = figees["variantes"]
    par_variante = {}
    for nom, b in variantes.items():
        hors = [s for s in STATISTIQUES if observe[s] is not None
                and not b[s]["borne_basse"] <= observe[s] <= b[s]["borne_haute"]]
        par_variante[nom] = {"hors_bande": hors, "refutee": bool(hors)}
    testees = [s for s in STATISTIQUES if observe[s] is not None]
    hors_famille = [s for s in testees
                    if all(s in v["hors_bande"] for v in par_variante.values())]
    return {"testees": testees, "hors_bande_famille": hors_famille,
            "verdict": "réfuté" if hors_famille else "non réfuté",
            "variantes": par_variante}


# --- côté données (à n'exécuter qu'après la fenêtre) ---------------------------------------


def qualite_de_collecte(instants: list[datetime], debut: datetime, fin: datetime) -> dict:
    dedans = sorted(t for t in instants if debut <= t < fin)
    attendu = COLLECTES_PAR_JOUR * (fin - debut).total_seconds() / 86400
    bornes = [debut, *dedans, fin]
    trou = max((b - a).total_seconds() / 3600 for a, b in pairwise(bornes))
    return {"collectes": len(dedans), "attendues": attendu,
            "couverture": len(dedans) / attendu, "plus_long_trou_h": trou,
            "suffisante": len(dedans) >= COUVERTURE_MIN * attendu and trou <= TROU_MAX_H}


def statistiques_observees(escales, debut: datetime, fin: datetime,
                           limite_observation: datetime) -> dict:
    """Les trois statistiques sur les escales minerai arrivées dans [début, fin)."""
    arrivees, attentes = [], []
    for e in escales:
        if e.cargo_category != "iron_ore":
            continue
        arrivee = e.anchorage_time or e.berth_time
        if arrivee is None or not debut <= arrivee < fin:
            continue
        arrivees.append((arrivee - debut).total_seconds() / 3600)
        if e.berth_time is not None and e.berth_time <= limite_observation:
            attentes.append(0.0 if e.anchorage_time is None else
                            (e.berth_time - e.anchorage_time).total_seconds() / 3600)
    return statistiques(arrivees, attentes)


def instants_de_collecte(chemin=MANIFESTE) -> list[datetime]:
    with open(chemin, encoding="utf-8") as f:
        return [datetime.fromisoformat(r["fetched_at_utc"])
                for r in csv.DictReader(f) if r["status"] != "error"]


def tester(chemin_bandes: Path) -> int:
    from corridor.transform.build_escales import build_escales
    from corridor.transform.observations_csv import read_observations

    figees = json.loads(chemin_bandes.read_text(encoding="utf-8"))
    instants = instants_de_collecte()
    debut = debut_fenetre(instants)
    if debut is None:
        if instants and max(instants) >= DATE_LIMITE_REPRISE:
            print("**abandonné** : la collecte n'a pas repris avant le "
                  f"{DATE_LIMITE_REPRISE:%Y-%m-%d}, selon la règle pré-enregistrée.")
            return 0
        print("la fenêtre n'est pas encore ouverte : la collecte n'a pas repris.")
        return 2
    fin = fin_fenetre(debut)
    limite = fin + timedelta(days=DELAI_OBSERVATION_J)
    print(f"fenêtre : {debut:%Y-%m-%d} → {fin:%Y-%m-%d}, observation jusqu'au "
          f"{limite:%Y-%m-%d}")
    if max(instants) < limite:
        print(f"collecte incomplète : il faut des données jusqu'au {limite:%Y-%m-%d} ; "
              "le test ne se lance pas avant.")
        return 2
    qualite = qualite_de_collecte(instants, debut, limite)
    print(f"collecte : {qualite['collectes']} sur {qualite['attendues']:.0f} attendues "
          f"({qualite['couverture']:.0%}), plus long trou {qualite['plus_long_trou_h']:.0f} h")
    if not qualite["suffisante"]:
        print("**non concluant** : collecte trop lacunaire selon la règle pré-enregistrée.")
        return 0
    observe = statistiques_observees(build_escales(read_observations(OBSERVATIONS)),
                                     debut, fin, limite)
    print(f"observé : {observe}")
    decision = juger(observe, figees)
    for nom, v in decision["variantes"].items():
        print(f"  {nom:20} {'réfutée' if v['refutee'] else 'non réfutée'} "
              f"{v['hors_bande'] or ''}")
    print(f"\n**{decision['verdict']}** (statistiques testées : {decision['testees']})")
    return 0


def print_bandes(figees: dict) -> None:
    q_bas, q_haut = figees["quantiles_de_la_regle"]
    print(f"bandes de la règle : quantiles {q_bas:.4f} et {q_haut:.4f}")
    for nom, b in figees["variantes"].items():
        print(f"\n  {nom}")
        for s in STATISTIQUES:
            x = b[s]
            print(f"    {s:4} fenêtres {x['fenetres']:5}  bande [{x['borne_basse']:.3f} ; "
                  f"{x['borne_haute']:.3f}]  médiane {x['mediane']:.3f}  "
                  f"90 % [{x['q05']:.3f} ; {x['q95']:.3f}]")


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("commande", choices=("predire", "tester", "afficher"))
    parser.add_argument("--tirages", type=int, default=DEFAULT_TIRAGES)
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    parser.add_argument("--processus", type=int, default=max(1, (os.cpu_count() or 2) - 2))
    parser.add_argument("--json", type=Path, default=DEFAULT_JSON)
    args = parser.parse_args(argv)
    if args.commande == "predire":
        figees = predire(args.tirages, args.seed, args.processus)
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(json.dumps(figees, indent=1), encoding="utf-8")
        print(f"bandes écrites : {args.json}")
        print_bandes(figees)
        return 0
    if args.commande == "afficher":
        print_bandes(json.loads(args.json.read_text(encoding="utf-8")))
        return 0
    return tester(args.json)


if __name__ == "__main__":
    sys.exit(main())
