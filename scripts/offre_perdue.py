"""Précision de portée 2 : si l'offre excédentaire est perdue, la capacité redevient-elle un levier ?

Règles écrites avant le calcul dans `docs/precision_offre_perdue.md` (commit séparé, antérieur
à ce script). Ce script applique R4 (bilan des deux barrières) et R5 (β contre la capacité de
stockage), et relit pour R1 à R3 les mesures de

    python scripts/convergence_horizon.py --parc-plein deroutement --lots-annees 400

**Plan.** Scénario `baseline`, approvisionnement exogène, arrivées de Poisson (la configuration
de `convergence_horizon.py`), les deux capacités multipliées par f ∈ `FACTEURS`, le stock
initial à la même fraction de la capacité, protocole stationnaire du projet (4 ans
d'échauffement, 16 ans mesurés), les 20 graines de `convergence_horizon.graines`, et les deux
sorts du navire (`attente`, `deroutement`). Toutes les configurations partagent les graines :
les différences entre capacités sont appariées.

Les mesures brutes sont écrites dans `data/sim/offre_perdue.json` ; `--depuis-json` refait le
rapport sans simuler.

Usage : python scripts/offre_perdue.py [--processus 8]
        python scripts/offre_perdue.py --depuis-json
"""

import argparse
import dataclasses
import importlib.util
import json
import math
import sys
from itertools import pairwise
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from corridor.labels import LANGUES, chemin_langue, libelle
from corridor.sim.config import SimConfig
from corridor.sim.run import (
    ECHAUFFEMENT_STATIONNAIRE_ANS,
    FENETRE_STATIONNAIRE_ANS,
    simuler_en_parallele,
)
from corridor.sim.stats import estimate, paired_difference, significant


def _charger(nom: str):
    """Charge un script voisin et l'enregistre sous son nom (processus fils, voir CLAUDE.md)."""
    if nom in sys.modules:
        return sys.modules[nom]
    spec = importlib.util.spec_from_file_location(nom, Path(__file__).with_name(f"{nom}.py"))
    module = importlib.util.module_from_spec(spec)
    sys.modules[nom] = module
    spec.loader.exec_module(module)
    return module


ch = _charger("convergence_horizon")

SCENARIO = "baseline"
FACTEURS = (0.5, 1.0, 2.0, 4.0)
MODES = ("attente", "deroutement")
REPS = 20
SEED = 20260924
DEFAULT_JSON = Path("data/sim/offre_perdue.json")
DEFAULT_FIGURE = Path("docs/offre_perdue.png")
COULEURS = {"attente": "tab:gray", "deroutement": "tab:red"}
CHAMPS = ("dri_production_t", "pellets_consumed_t", "pellets_diverted_t", "pellets_ordered_t",
          "vessels_diverted", "vessels_arrived", "dri_stop_hours", "initial_stock_t",
          "stockyard_final_t", "plant_stock_final_t", "pellets_in_transit_t",
          "pellets_afloat_t", "pellets_afloat_initial_t", "wait_mean_h")


def configuration(mode: str, facteur: float) -> SimConfig:
    """`baseline` exogène de Poisson, capacités × facteur, stock initial à la même fraction."""
    base = ch.configuration(SCENARIO, initial=True, parc_plein=mode)
    stockyard = base.capacite_stockyard_t * facteur
    usine = base.capacite_stock_usine_t * facteur
    return dataclasses.replace(
        base,
        capacite_stockyard_t=stockyard,
        capacite_stock_usine_t=usine,
        stock_initial_stockyard_t=stockyard * base.fraction_stock_initial,
        stock_initial_usine_t=usine * base.fraction_stock_initial,
    )


def annees() -> float:
    return float(ECHAUFFEMENT_STATIONNAIRE_ANS + FENETRE_STATIONNAIRE_ANS)


def mesurer(reps: int = REPS, seed: int = SEED, processus: int = 1,
            facteurs=FACTEURS, modes=MODES) -> dict:
    """Mesures brutes : un dictionnaire de champs par réplication, par mode et par facteur."""
    graines = ch.graines(reps, seed)
    taches, cles = [], []
    for mode in modes:
        for f in facteurs:
            config = configuration(mode, f)
            for i, g in enumerate(graines):
                taches.append((config, g, annees(), f"{mode}_{f}", i,
                               float(ECHAUFFEMENT_STATIONNAIRE_ANS)))
                cles.append((mode, f))
    resultats = simuler_en_parallele(taches, processus=processus)
    brut = {"scenario": SCENARIO, "reps": reps, "seed": seed, "facteurs": list(facteurs),
            "fenetre_ans": FENETRE_STATIONNAIRE_ANS,
            "echauffement_ans": ECHAUFFEMENT_STATIONNAIRE_ANS, "mesures": {}}
    for (mode, f), r in zip(cles, resultats, strict=True):
        brut["mesures"].setdefault(mode, {}).setdefault(str(f), []).append(
            {c: getattr(r, c) for c in CHAMPS})
    return brut


# --- analyse : fonctions pures sur les mesures brutes ------------------------------------


def demande_pellets_t(config: SimConfig, annees_mesurees: float) -> float:
    """Pellets qu'aurait consommés le four sans rupture sur la fenêtre."""
    return config.debit_pellets_t_par_h * config.heures_ouvrees_par_an * annees_mesurees


def betas(config: SimConfig, mesures: list[dict], annees_mesurees: float) -> list[float]:
    cible = ch.cible_t(config, annees_mesurees)
    return [m["dri_production_t"] / cible for m in mesures]


def verdict_levier(differences: list) -> str:
    """R5 : toutes positives et significatives → levier ; certaines → partiel ; aucune → non."""
    positives = [d.mean > 0 and significant(d) for d in differences]
    if positives and all(positives):
        return "levier"
    return "levier partiel" if any(positives) else "pas un levier"


def ecarts_de_bilan(config: SimConfig, mesures: list[dict], annees_mesurees: float) -> list[float]:
    """R4 : (dérouté − manque) / demande de pellets, une valeur par réplication."""
    demande = demande_pellets_t(config, annees_mesurees)
    return [(m["pellets_diverted_t"] - (demande - m["pellets_consumed_t"])) / demande
            for m in mesures]


def pente_log(facteurs, pertes) -> float | None:
    """Pente de log(1 − β) contre log f, moindres carrés ; None si une perte est nulle."""
    if len(facteurs) < 2 or any(p <= 0 for p in pertes):
        return None
    x = [math.log(f) for f in facteurs]
    y = [math.log(p) for p in pertes]
    mx, my = sum(x) / len(x), sum(y) / len(y)
    return (sum((a - mx) * (b - my) for a, b in zip(x, y, strict=True))
            / sum((a - mx) ** 2 for a in x))


def analyser(brut: dict) -> dict:
    t = brut["fenetre_ans"]
    facteurs = brut["facteurs"]
    sortie = {"modes": {}}
    for mode, par_f in brut["mesures"].items():
        lignes, b_par_f = [], {}
        for f in facteurs:
            config = configuration(mode, f)
            mesures = par_f[str(f)]
            b = betas(config, mesures, t)
            b_par_f[f] = b
            demande = demande_pellets_t(config, t)
            lignes.append({
                "facteur": f,
                "beta": estimate(b),
                "devie_part": estimate([m["pellets_diverted_t"] / demande for m in mesures]),
                "navires_devies_an": estimate([m["vessels_diverted"] / t for m in mesures]),
                "attente_h": estimate([m["wait_mean_h"] for m in mesures]),
            })
        differences = [
            {"de": a, "a": b, "difference": paired_difference(b_par_f[b], b_par_f[a])}
            for a, b in pairwise(facteurs)
        ]
        pertes = [1 - ligne["beta"].mean for ligne in lignes]
        sortie["modes"][mode] = {
            "lignes": lignes, "differences": differences,
            "verdict_r5": verdict_levier([d["difference"] for d in differences]),
            "pente_log": pente_log(facteurs, pertes),
        }
    if "deroutement" in brut["mesures"] and "1.0" in brut["mesures"]["deroutement"]:
        config = configuration("deroutement", 1.0)
        ecart = estimate(ecarts_de_bilan(config, brut["mesures"]["deroutement"]["1.0"], t))
        sortie["r4"] = {"ecart": ecart,
                        "verdict": "bilan conforme"
                        if ecart.mean - ecart.half_width <= 0 <= ecart.mean + ecart.half_width
                        else "bilan non conforme"}
    return sortie


def donnees_figure(analyse: dict) -> dict:
    """{mode: [(f, β, demi-largeur de β, 1 − β)]}, dans l'ordre des facteurs."""
    return {mode: [(ligne["facteur"], ligne["beta"].mean, ligne["beta"].half_width,
                    1 - ligne["beta"].mean) for ligne in m["lignes"]]
            for mode, m in analyse["modes"].items()}


def write_figure(analyse: dict, reps: int, path=DEFAULT_FIGURE) -> list[Path]:
    """β contre f (gauche) et 1 − β contre f en log-log (droite), une figure par langue."""
    donnees = donnees_figure(analyse)
    chemins = []
    for langue in LANGUES:
        figure, (ax_b, ax_p) = plt.subplots(1, 2, figsize=(11, 4.6), constrained_layout=True)
        for mode, points in donnees.items():
            nom = libelle(f"parc_{mode}", langue)
            f = [p[0] for p in points]
            ax_b.errorbar(f, [p[1] for p in points], yerr=[p[2] for p in points], fmt="o-",
                          capsize=3, color=COULEURS[mode], label=nom)
            if all(p[3] > 0 for p in points):
                ax_p.plot(f, [p[3] for p in points], "o-", color=COULEURS[mode], label=nom)
        reference = donnees.get("deroutement")
        if reference and reference[0][3] > 0:
            f0, perte0 = reference[0][0], reference[0][3]
            fs = [p[0] for p in reference]
            ax_p.plot(fs, [perte0 * f0 / x for x in fs], ":", color="black",
                      label=libelle("pente_moins_un", langue))
        ax_b.set_ylabel(libelle("beta_service", langue))
        ax_p.set_ylabel(libelle("perte_1_moins_beta", langue))
        ax_p.set_yscale("log")
        for ax in (ax_b, ax_p):
            ax.set_xscale("log", base=2)
            ax.set_xlabel(libelle("facteur_capacite", langue))
            ax.grid(True, color="0.9")
            ax.legend(fontsize=8)
        figure.suptitle(f"{libelle('titre_offre_perdue', langue)}\n"
                        f"{libelle('sous_titre_offre_perdue', langue).format(reps=reps)}",
                        fontsize=10)
        chemin = chemin_langue(path, langue)
        chemin.parent.mkdir(parents=True, exist_ok=True)
        figure.savefig(chemin, dpi=150)
        plt.close(figure)
        chemins.append(chemin)
    return chemins


def regles_convergence(chemin: Path) -> dict | None:
    """R1 à R3, relues dans les mesures de convergence_horizon.py ; None si absentes."""
    if not chemin.exists():
        return None
    a = ch.analyser(json.loads(chemin.read_text(encoding="utf-8")))
    lots = a["lots"]["beta"] if a["lots"] else None
    return {
        "r1": "β converge" if a["convergence"]["converge"] else
              "pas de régime stationnaire démontré",
        "stable": a["convergence"]["stable_au_dela_du_seuil"],
        "accord": a["accord"],
        "lots": lots,
        "r2": ("pertes" if lots is not None and lots.mean + lots.half_width < 1
               else "pertes non démontrées"),
        "r3": ch.issue_de(a["ajustement_tardif"]),
        "ajustement_tardif": a["ajustement_tardif"],
        "lignes": a["lignes"],
        "differences": a["differences"],
    }


def _e(e, chiffres=4, pct=False) -> str:
    if pct:
        return f"{e.mean:.3%} ± {e.half_width:.3%}"
    return f"{e.mean:.{chiffres}f} ± {e.half_width:.{chiffres}f}"


def afficher(analyse: dict, convergence: dict | None) -> None:
    print("=" * 96 + "\nR1-R3 — convergence avec déroutement (convergence_horizon.py)\n" + "=" * 96)
    if convergence is None:
        print("  mesures absentes : lancer convergence_horizon.py --parc-plein deroutement")
    else:
        for ligne in convergence["lignes"]:
            print(f"  T = {ligne['annees']:>2} ans : β = {_e(ligne['beta'])}")
        for d in convergence["differences"]:
            e = d["difference"]
            print(f"  β({d['a']}) − β({d['de']}) = {e.mean:+.4f} ± {e.half_width:.4f}"
                  f"  {'SIGNIFICATIVE' if significant(e) else 'non significative'}")
        if convergence["lots"] is not None:
            acc = convergence["accord"]
            print(f"  β∞ par lots (400 ans) : {_e(convergence['lots'])} ; écart aux "
                  f"réplications à 50 ans {acc['ecart']:+.4f} ± {acc['demi_largeur']:.4f}")
        aj = convergence["ajustement_tardif"]
        print(f"  exposant hors transitoire : {aj['p']:.3f} [{aj['p_bas']:.3f} ; "
              f"{aj['p_haut']:.3f}]")
        print(f"  R1 : {convergence['r1']}\n  R2 : {convergence['r2']}\n"
              f"  R3 : {convergence['r3']}")

    print("\n" + "=" * 96 + "\nR5 — β contre la capacité de stockage (16 ans après 4)\n"
          + "=" * 96)
    for mode, m in analyse["modes"].items():
        print(f"  {mode}")
        for ligne in m["lignes"]:
            print(f"    f = {ligne['facteur']:<4} β = {_e(ligne['beta'])}   dérouté "
                  f"{_e(ligne['devie_part'], pct=True)} de la demande ; "
                  f"{ligne['navires_devies_an'].mean:.2f} navire/an ; attente "
                  f"{ligne['attente_h'].mean:.0f} h")
        for d in m["differences"]:
            e = d["difference"]
            print(f"    β({d['a']}) − β({d['de']}) = {e.mean:+.4f} ± {e.half_width:.4f}"
                  f"  {'SIGNIFICATIVE' if significant(e) else 'non significative'}")
        pente = m["pente_log"]
        print(f"    pente de log(1 − β) contre log f : "
              f"{'non calculable' if pente is None else f'{pente:.2f}'} (attendu −1, descriptif)")
        print(f"    verdict R5 : {m['verdict_r5']}")
    if "r4" in analyse:
        print("\n" + "=" * 96 + "\nR4 — bilan des deux barrières (déroutement, f = 1)\n"
              + "=" * 96)
        e = analyse["r4"]["ecart"]
        print(f"  (dérouté − manque) / demande = {e.mean:+.3%} ± {e.half_width:.3%}  → "
              f"{analyse['r4']['verdict']}")


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--reps", type=int, default=REPS)
    parser.add_argument("--seed", type=int, default=SEED)
    parser.add_argument("--processus", type=int, default=1)
    parser.add_argument("--json", type=Path, default=DEFAULT_JSON)
    parser.add_argument("--depuis-json", action="store_true")
    args = parser.parse_args(argv)
    if args.depuis_json:
        brut = json.loads(args.json.read_text(encoding="utf-8"))
    else:
        brut = mesurer(args.reps, args.seed, args.processus)
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(json.dumps(brut), encoding="utf-8")
        print(f"mesures écrites : {args.json}")
    convergence = regles_convergence(ch.chemin_json(SCENARIO, parc_plein="deroutement"))
    analyse = analyser(brut)
    afficher(analyse, convergence)
    for chemin in write_figure(analyse, brut["reps"]):
        print(f"figure écrite : {chemin}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
