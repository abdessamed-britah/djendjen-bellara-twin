"""Addendum au pré-enregistrement : contrôle descriptif hors fenêtre et puissance du test.

Ce script **ne modifie rien** de `prereg-v1` : il importe `scripts/preenregistrement.py` tel
qu'il a été figé et en réutilise les fonctions (statistiques, fenêtres simulées, règle de
décision) et les bandes de `docs/preregistration_bandes.json`. Deux calculs :

1. **Contrôle descriptif** sur la série déjà collectée (24/09 → 04/12/2026), *hors fenêtre*.
   Les trois statistiques sont calculées par `statistiques_observees` sur les escales de
   minerai arrivées entre la première et la dernière collecte réussie, et comparées aux
   bandes figées (fenêtre de 182 j) ainsi qu'à des bandes **descriptives** de même durée
   que la série, calculées par le même `fenetres_simulees` (durée et délai d'observation
   remplacés en mémoire le temps de l'appel, le fichier n'est pas touché). Ce n'est pas le
   verdict : la règle ne s'applique qu'à la fenêtre pré-enregistrée.

2. **Puissance** : la probabilité que la règle figée (`juger`) déclare « réfuté » sur une
   fenêtre de 182 j quand la vérité est un autre modèle. Trois vérités :
   - le modèle pré-enregistré lui-même (taille du test, sur des tirages hors échantillon) ;
   - le même corridor en **approvisionnement exogène, arrivées de Poisson** ;
   - le modèle pré-enregistré avec un **poste partagé** : des navires d'autres cargaisons
     occupent le poste minerai. Le modèle ne sait pas le faire ; c'est une approximation
     hors modèle, par la récurrence de Lindley sur le flux fusionné (minerai simulé + autres
     navires de Poisson, séjours exponentiels de moyenne observée à QW/7), file FIFO à un
     poste, sans blocage ni rétroaction de l'attente sur les commandes. La part du poste
     prise par les autres cargaisons, ρ_autre, **n'est pas mesurée** : QW/7 accueille
     plusieurs navires à la fois, donc l'occupation du quai observée n'est pas celle d'un
     poste. Elle est balayée.

Usage : python scripts/controle_prereg.py [--tirages 100] [--processus 10]
        python scripts/controle_prereg.py --depuis-json
"""

import argparse
import dataclasses
import importlib.util
import json
import os
import random
import statistics
import sys
from concurrent.futures import ProcessPoolExecutor
from contextlib import contextmanager
from pathlib import Path

from corridor.sim.model import chronique
from corridor.sim.run import ECHAUFFEMENT_STATIONNAIRE_ANS

_CHEMIN_PR = Path(__file__).resolve().parent / "preenregistrement.py"


def _charger_pr():
    """Le module figé, enregistré sous son nom pour les processus fils."""
    if "preenregistrement" in sys.modules:
        return sys.modules["preenregistrement"]
    spec = importlib.util.spec_from_file_location("preenregistrement", _CHEMIN_PR)
    module = importlib.util.module_from_spec(spec)
    sys.modules["preenregistrement"] = module
    spec.loader.exec_module(module)
    return module


pr = _charger_pr()

DEFAULT_TIRAGES = 100
#: graine distincte de celle des bandes : la taille du test se mesure hors échantillon
DEFAULT_SEED = 20261213
#: c_a² d'un processus de Poisson, par définition (pas une hypothèse de domaine)
DISPERSION_POISSON = 1.0
#: part du poste prise par les autres cargaisons : non mesurée, balayée
RHO_AUTRE = (0.0, 0.1, 0.2, 0.3)
DEFAULT_JSON = Path("docs/preregistration_addendum.json")
CATEGORIE_MINERAI = "iron_ore"
POSTE_MINERAI = "QW/7"


# --- contrôle descriptif -------------------------------------------------------------------


def table_minerai(escales, debut, fin) -> list[dict]:
    """Chaque escale de minerai de la série, avec son poste, son arrivée et son attente,
    et si elle entre dans les statistiques (arrivée dans [début, fin))."""
    lignes = []
    for e in escales:
        if e.cargo_category != CATEGORIE_MINERAI:
            continue
        arrivee = e.anchorage_time or e.berth_time
        attente = None
        inconnue = e.anchorage_time is None and "left_censored" in e.anomaly
        if e.berth_time is not None and not inconnue:
            attente = (0.0 if e.anchorage_time is None
                       else (e.berth_time - e.anchorage_time).total_seconds() / 3600)
        lignes.append({
            "navire": e.vessel, "poste": e.dock, "tonnage_t": e.tonnage_t,
            "arrivee": arrivee.isoformat() if arrivee else None,
            "mouillage": e.anchorage_time.isoformat() if e.anchorage_time else None,
            "accostage": e.berth_time.isoformat() if e.berth_time else None,
            "attente_h": attente, "anomalie": e.anomaly,
            "dans_la_serie": arrivee is not None and debut <= arrivee < fin})
    return sorted(lignes, key=lambda x: x["arrivee"] or "")


def position(valeur, bande: dict) -> str:
    if valeur is None:
        return "non calculable"
    if valeur < bande["borne_basse"]:
        return "sous la bande"
    if valeur > bande["borne_haute"]:
        return "au-dessus de la bande"
    return "dans la bande"


def comparer(observe: dict, variantes: dict) -> dict:
    return {nom: {s: position(observe[s], b[s]) for s in pr.STATISTIQUES}
            for nom, b in variantes.items()}


def controle_descriptif() -> dict:
    from corridor.transform.build_escales import build_escales
    from corridor.transform.observations_csv import read_observations

    instants = pr.instants_de_collecte()
    debut, fin = min(instants), max(instants)
    escales = build_escales(read_observations(pr.OBSERVATIONS))
    return {"debut": debut.isoformat(), "fin": fin.isoformat(),
            "duree_j": (fin - debut).total_seconds() / 86400,
            "qualite": pr.qualite_de_collecte(instants, debut, fin),
            "observe": pr.statistiques_observees(escales, debut, fin, fin),
            "escales": table_minerai(escales, debut, fin),
            "sejour_autres_qw7_h": sejour_moyen_autres(escales)}


def sejour_moyen_autres(escales) -> float:
    """Séjour à quai moyen (borne basse) des escales terminées d'autres cargaisons au poste
    minerai : la seule donnée qui calibre l'approximation du poste partagé."""
    duree = [e.berth_hours for e in escales
             if e.dock == POSTE_MINERAI and e.cargo_category != CATEGORIE_MINERAI
             and e.departure_max is not None and e.berth_hours is not None
             and not e.long_stay]
    return statistics.fmean(duree)


# --- poste partagé, hors modèle --------------------------------------------------------------


def lindley(arrivees: list[float], services: list[float]) -> list[float]:
    """Attentes d'une file FIFO à un serveur, arrivées triées."""
    attentes, w = [], 0.0
    for k, a in enumerate(arrivees):
        if k:
            w = max(0.0, w + services[k - 1] - (a - arrivees[k - 1]))
        attentes.append(w)
    return attentes


def attentes_poste_partage(arrivees_minerai, service_minerai_h, rho_autre, sejour_autre_h,
                           horizon_h, rng) -> list[float]:
    """Attente de chaque minéralier quand d'autres navires (Poisson, séjours exponentiels de
    moyenne `sejour_autre_h`, part du poste `rho_autre`) passent par le même poste."""
    flux = [(a, s, True) for a, s in zip(arrivees_minerai, service_minerai_h, strict=True)]
    if rho_autre > 0:
        taux = rho_autre / sejour_autre_h
        t = rng.expovariate(taux)
        while t < horizon_h:
            flux.append((t, rng.expovariate(1 / sejour_autre_h), False))
            t += rng.expovariate(taux)
    flux.sort(key=lambda x: x[0])
    attentes = lindley([f[0] for f in flux], [f[1] for f in flux])
    return [w for w, f in zip(attentes, flux, strict=True) if f[2]]


def services_minerai(config, n: int, rng) -> list[float]:
    """Durées de déchargement : taille / cadence, chacune avec sa dispersion du modèle."""
    sortie = []
    for _ in range(n):
        taille = config.taille_navire_moyenne_t * max(0.1, rng.gauss(1, config.cv_taille_navire))
        cadence = config.cadence_dechargement_t_par_h * max(0.1, rng.gauss(1, config.cv_cadence))
        sortie.append(taille / cadence)
    return sortie


# --- fenêtres et règle -----------------------------------------------------------------------


@contextmanager
def fenetre_de(duree_j: float, delai_j: float):
    """Durée et délai de fenêtre remplacés en mémoire le temps d'un appel au code figé."""
    avant = pr.DUREE_FENETRE_J, pr.DELAI_OBSERVATION_J
    pr.DUREE_FENETRE_J, pr.DELAI_OBSERVATION_J = duree_j, delai_j
    try:
        yield
    finally:
        pr.DUREE_FENETRE_J, pr.DELAI_OBSERVATION_J = avant


def config_verite(verite: str, mode: str, depassements: bool, tirage: dict):
    config = pr.configuration(mode, depassements, tirage)
    if verite == "exogene_poisson":
        config = dataclasses.replace(config, politique_approvisionnement="exogene",
                                     processus_arrivees_exogenes="renouvellement",
                                     dispersion_arrivees=DISPERSION_POISSON)
    return config


def _trajectoire(tache) -> dict:
    verite, mode, depassements, tirage, duree_courte_j, sejour_autre_h = tache
    config = config_verite(verite, mode, depassements, tirage)
    annees = ECHAUFFEMENT_STATIONNAIRE_ANS + pr.ANNEES_MESUREES
    c = chronique(config, seed=tirage["graine"], years=annees)
    sortie = {"182": pr.fenetres_simulees(c, config.heures_par_an)}
    if verite != "endogene":
        return sortie
    with fenetre_de(duree_courte_j, 0.0):
        sortie["courte"] = pr.fenetres_simulees(c, config.heures_par_an)
    rng = random.Random(tirage["graine"] ^ 0x5EED)
    services = services_minerai(config, len(c["arrivees_h"]), rng)
    horizon = annees * config.heures_par_an
    for rho in RHO_AUTRE:
        attentes = attentes_poste_partage(c["arrivees_h"], services, rho, sejour_autre_h,
                                          horizon, random.Random(tirage["graine"] + 1))
        partage = {"arrivees_h": c["arrivees_h"], "attentes_h": attentes,
                   "attentes_arrivee_h": c["arrivees_h"]}
        sortie[f"partage_{rho}"] = pr.fenetres_simulees(partage, config.heures_par_an)
    return sortie


def taux_de_refutation(fenetres: list[dict], figees: dict) -> dict:
    """Part des fenêtres déclarées « réfuté » par la règle figée, et par statistique."""
    n = len(fenetres)
    verdicts = [pr.juger(f, figees) for f in fenetres]
    par_stat = {s: sum(s in v["hors_bande_famille"] for v in verdicts) / n
                for s in pr.STATISTIQUES}
    return {"fenetres": n, "refute": sum(v["verdict"] == "réfuté" for v in verdicts) / n,
            "par_statistique": par_stat}


def calculer(tirages: int, seed: int, processus: int, controle: dict, figees: dict) -> dict:
    from corridor.sim.config import ASSUMPTIONS_PATH, load_yaml

    jeux = pr.tirer(load_yaml(ASSUMPTIONS_PATH), tirages, seed)
    courte, sejour = controle["duree_j"], controle["sejour_autres_qw7_h"]
    taches = [("endogene", m, d, t, courte, sejour) for m, d in pr.VARIANTES for t in jeux]
    taches += [("exogene_poisson", m, True, t, courte, sejour)
               for m in ("continu", "discret") for t in jeux]
    with ProcessPoolExecutor(max_workers=processus) as executeur:
        res = list(executeur.map(_trajectoire, taches,
                                 chunksize=max(1, len(taches) // (4 * processus))))
    groupes: dict[str, list[dict]] = {}
    for tache, r in zip(taches, res, strict=True):
        verite, mode, dep = tache[:3]
        nom = (f"{mode}/{'permis' if dep else 'interdits'}" if verite == "endogene"
               else f"exogene_poisson/{mode}")
        for cle, fenetres in r.items():
            groupes.setdefault(f"{cle}|{nom}", []).extend(fenetres)
    q_bas, q_haut = pr.quantiles_de_la_regle()
    bandes_courtes = {k.split("|")[1]: pr.bandes(v) for k, v in groupes.items()
                      if k.startswith("courte|")}
    puissance = {k: taux_de_refutation(v, figees)
                 for k, v in groupes.items() if not k.startswith("courte|")}
    medianes_w = {k: pr.quantile([f["W"] for f in v if f["W"] is not None], 0.5)
                  for k, v in groupes.items() if not k.startswith("courte|")}
    return {"tirages": tirages, "seed": seed, "rho_autre": list(RHO_AUTRE),
            "quantiles_de_la_regle": [q_bas, q_haut],
            "bandes_descriptives_duree_serie": bandes_courtes,
            "puissance": puissance, "mediane_W": medianes_w}


# --- affichage ---------------------------------------------------------------------------------


def afficher(resultat: dict) -> None:
    c = resultat["controle"]
    print(f"== Contrôle descriptif, hors fenêtre : {c['debut'][:16]} → {c['fin'][:16]} "
          f"({c['duree_j']:.1f} j) ==")
    q = c["qualite"]
    print(f"  collecte : {q['collectes']} sur {q['attendues']:.0f} ({q['couverture']:.0%}), "
          f"plus long trou {q['plus_long_trou_h']:.0f} h")
    for e in c["escales"]:
        attente = "inconnue" if e["attente_h"] is None else f"{e['attente_h']:.1f} h"
        print(f"  {e['navire']:18} {e['poste']:6} arrivée {(e['arrivee'] or '')[:16]:16} "
              f"attente {attente:>9}  {'compté' if e['dans_la_serie'] else 'avant la série'}"
              f"  {e['anomalie']}")
    print(f"  observé : {c['observe']}  ;  séjour moyen des autres cargaisons à "
          f"{POSTE_MINERAI} : {c['sejour_autres_qw7_h']:.0f} h")
    for titre, comp in (("bandes figées (182 j)", c["comparaison_figees"]),
                        ("bandes descriptives (durée de la série)",
                         c.get("comparaison_courtes", {}))):
        print(f"\n  face aux {titre} :")
        for nom, v in comp.items():
            print(f"    {nom:20} " + "  ".join(f"{s} {v[s]}" for s in pr.STATISTIQUES))
    if "calcul" not in resultat:
        return
    k = resultat["calcul"]
    print("\n  bandes descriptives de même durée :")
    for nom, b in k["bandes_descriptives_duree_serie"].items():
        print(f"    {nom:20} " + "  ".join(
            f"{s} [{b[s]['borne_basse']:.3g} ; {b[s]['borne_haute']:.3g}]"
            for s in pr.STATISTIQUES))
    print("\n== Puissance de la règle figée, fenêtres de 182 j ==")
    for nom, p in k["puissance"].items():
        stats = "  ".join(f"{s} {x:.1%}" for s, x in p["par_statistique"].items())
        print(f"  {nom:34} réfuté {p['refute']:6.1%}  ({stats})  "
              f"W médian {k['mediane_W'][nom]:.1f} h"
              f"  n = {p['fenetres']}")


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--tirages", type=int, default=DEFAULT_TIRAGES)
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    parser.add_argument("--processus", type=int, default=max(1, (os.cpu_count() or 2) - 2))
    parser.add_argument("--json", type=Path, default=DEFAULT_JSON)
    parser.add_argument("--depuis-json", action="store_true")
    parser.add_argument("--sans-simuler", action="store_true",
                        help="contrôle descriptif seul, face aux bandes figées")
    args = parser.parse_args(argv)
    if args.depuis_json:
        afficher(json.loads(args.json.read_text(encoding="utf-8")))
        return 0
    figees = json.loads(pr.DEFAULT_JSON.read_text(encoding="utf-8"))
    controle = controle_descriptif()
    controle["comparaison_figees"] = comparer(controle["observe"], figees["variantes"])
    resultat = {"controle": controle}
    if not args.sans_simuler:
        calcul = calculer(args.tirages, args.seed, args.processus, controle, figees)
        controle["comparaison_courtes"] = comparer(controle["observe"],
                                                   calcul["bandes_descriptives_duree_serie"])
        resultat["calcul"] = calcul
        args.json.write_text(json.dumps(resultat, indent=1, ensure_ascii=False),
                             encoding="utf-8")
        print(f"résultats écrits : {args.json}")
    afficher(resultat)
    return 0


if __name__ == "__main__":
    sys.exit(main())
