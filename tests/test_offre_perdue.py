"""Précision de portée 2 (offre perdue) : la logique des règles, sans simulation longue."""

import importlib.util
import math
import sys
from pathlib import Path

import pytest

from corridor.sim.stats import estimate

RACINE = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def op():
    sys.path.insert(0, str(RACINE / "scripts"))
    spec = importlib.util.spec_from_file_location("offre_perdue",
                                                  RACINE / "scripts" / "offre_perdue.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules["offre_perdue"] = module
    spec.loader.exec_module(module)
    return module


def test_la_configuration_garde_la_fraction_du_stock_initial(op):
    base = op.configuration("deroutement", 1.0)
    double = op.configuration("deroutement", 2.0)
    assert double.navires_si_parc_plein == "deroutement"
    assert double.capacite_stockyard_t == pytest.approx(2 * base.capacite_stockyard_t)
    assert double.capacite_stock_usine_t == pytest.approx(2 * base.capacite_stock_usine_t)
    assert double.stock_initial_stockyard_t / double.capacite_stockyard_t == pytest.approx(
        base.fraction_stock_initial)
    assert base.dispersion_arrivees == 1.0          # Poisson, comme convergence_horizon
    assert op.configuration("attente", 0.5).navires_si_parc_plein == "attente"


def test_verdict_levier(op):
    oui = estimate([0.010, 0.012, 0.011, 0.009])
    non = estimate([0.001, -0.002, 0.0005, -0.001])
    contre = estimate([-0.010, -0.012, -0.011, -0.009])
    assert op.verdict_levier([oui, oui, oui]) == "levier"
    assert op.verdict_levier([oui, non, oui]) == "levier partiel"
    assert op.verdict_levier([non, non, non]) == "pas un levier"
    assert op.verdict_levier([contre, non, non]) == "pas un levier"


def test_pente_log(op):
    assert op.pente_log([0.5, 1, 2, 4], [0.08, 0.04, 0.02, 0.01]) == pytest.approx(-1.0)
    assert op.pente_log([1, 2], [0.01, 0.0]) is None


def test_ecart_de_bilan_nul_quand_le_devie_egale_le_manque(op):
    config = op.configuration("deroutement", 1.0)
    demande = op.demande_pellets_t(config, 16.0)
    mesures = [{"pellets_diverted_t": 1000.0, "pellets_consumed_t": demande - 1000.0}]
    assert op.ecarts_de_bilan(config, mesures, 16.0) == [pytest.approx(0.0, abs=1e-12)]


def test_mesurer_puis_analyser_sur_un_petit_plan(op, monkeypatch):
    """Chaîne complète sur deux réplications courtes : clés, appariement, verdicts définis."""
    monkeypatch.setattr(op, "ECHAUFFEMENT_STATIONNAIRE_ANS", 0.5)
    monkeypatch.setattr(op, "FENETRE_STATIONNAIRE_ANS", 0.5)
    brut = op.mesurer(reps=2, seed=3, facteurs=(1.0, 2.0))
    assert set(brut["mesures"]) == {"attente", "deroutement"}
    assert len(brut["mesures"]["deroutement"]["2.0"]) == 2
    assert all(m["pellets_diverted_t"] == 0.0 for m in brut["mesures"]["attente"]["1.0"])
    analyse = op.analyser(brut)
    assert analyse["modes"]["deroutement"]["verdict_r5"] in (
        "levier", "levier partiel", "pas un levier")
    assert analyse["r4"]["verdict"] in ("bilan conforme", "bilan non conforme")
    assert all(math.isfinite(ligne["beta"].mean)
               for ligne in analyse["modes"]["attente"]["lignes"])


def _analyse_factice(op):
    lignes = [{"facteur": f, "beta": estimate([1 - 0.04 / f + e for e in (-0.001, 0.001)])}
              for f in (0.5, 1.0, 2.0, 4.0)]
    return {"modes": {"deroutement": {"lignes": lignes},
                      "attente": {"lignes": [{"facteur": f, "beta": estimate([0.97, 0.98])}
                                             for f in (0.5, 1.0, 2.0, 4.0)]}}}


def test_donnees_figure(op):
    donnees = op.donnees_figure(_analyse_factice(op))
    assert [p[0] for p in donnees["deroutement"]] == [0.5, 1.0, 2.0, 4.0]
    assert donnees["deroutement"][1][3] == pytest.approx(0.04)
    assert donnees["attente"][0][1] == pytest.approx(0.975)


@pytest.mark.slow
def test_la_figure_sort_en_deux_langues(op, tmp_path):
    chemins = op.write_figure(_analyse_factice(op), reps=2, path=tmp_path / "op.png")
    assert [c.name for c in chemins] == ["op.png", "op_en.png"]
    assert all(c.stat().st_size > 0 for c in chemins)
