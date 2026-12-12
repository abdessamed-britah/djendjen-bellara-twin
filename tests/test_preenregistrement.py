"""Tests de scripts/preenregistrement.py : statistiques, fenêtre et règle, sans simuler."""

import importlib.util
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path
from types import SimpleNamespace

import pytest

_SPEC = importlib.util.spec_from_file_location(
    "preenregistrement", Path(__file__).parent.parent / "scripts" / "preenregistrement.py"
)
pr = importlib.util.module_from_spec(_SPEC)
sys.modules.setdefault("preenregistrement", pr)
_SPEC.loader.exec_module(pr)


# --- statistiques -------------------------------------------------------------------------


def test_ca2_de_intervalles_reguliers_est_nul_et_exige_quatre_arrivees():
    assert pr.ca2([0.0, 10.0, 20.0, 30.0]) == pytest.approx(0.0)
    assert pr.ca2([0.0, 10.0, 20.0]) is None


def test_ca2_est_la_variance_d_echantillon_sur_le_carre_de_la_moyenne():
    # intervalles 1, 3, 5 : moyenne 3, variance (n − 1) 4
    assert pr.ca2([0.0, 1.0, 4.0, 9.0]) == pytest.approx(4 / 9)


def test_statistiques_d_une_fenetre_vide():
    assert pr.statistiques([], []) == {"N": 0, "W": None, "CA2": None}


def test_les_fenetres_simulees_ignorent_l_echauffement_et_gardent_le_delai():
    an = 8760.0
    debut = pr.ECHAUFFEMENT_STATIONNAIRE_ANS * an
    c = {"arrivees_h": [10.0, debut + 1, debut + 2, debut + 100],
         "attentes_h": [5.0, 0.0, 30.0, 4.0],
         "attentes_arrivee_h": [10.0, debut + 1, debut + 2, debut + 100]}
    fenetres = pr.fenetres_simulees(c, an)
    assert fenetres[0] == {"N": 3, "W": pytest.approx(34 / 3), "CA2": None}
    largeur = pr.DUREE_FENETRE_J * 24
    delai = pr.DELAI_OBSERVATION_J * 24
    attendu = int((pr.ANNEES_MESUREES * an - delai) // largeur)
    assert len(fenetres) == attendu


def test_une_attente_qui_finit_apres_le_delai_n_est_pas_comptee():
    an = 8760.0
    debut = pr.ECHAUFFEMENT_STATIONNAIRE_ANS * an
    largeur = pr.DUREE_FENETRE_J * 24
    trop_tard = largeur + pr.DELAI_OBSERVATION_J * 24 + 1
    c = {"arrivees_h": [debut + 1], "attentes_h": [trop_tard],
         "attentes_arrivee_h": [debut + 1]}
    assert pr.fenetres_simulees(c, an)[0] == {"N": 1, "W": None, "CA2": None}


# --- côté données ---------------------------------------------------------------------------


def _escale(cargo, mouillage, accostage):
    return SimpleNamespace(cargo_category=cargo, anchorage_time=mouillage, berth_time=accostage)


def test_statistiques_observees_sur_les_seuls_mineraliers_arrives_dans_la_fenetre():
    t0 = datetime(2027, 1, 1, tzinfo=UTC)
    fin = t0 + timedelta(days=182)
    limite = fin + timedelta(days=30)
    h = timedelta(hours=1)
    escales = [
        _escale("iron_ore", t0 + 10 * h, t0 + 30 * h),       # attente 20 h
        _escale("iron_ore", None, t0 + 50 * h),              # accostage direct : 0 h
        _escale("grain", t0 + 5 * h, t0 + 9 * h),            # autre cargaison
        _escale("iron_ore", t0 - 5 * h, t0 + 2 * h),         # arrivé avant la fenêtre
        _escale("iron_ore", fin - h, limite + h),            # accosté trop tard : N seulement
    ]
    s = pr.statistiques_observees(escales, t0, fin, limite)
    assert s["N"] == 3
    assert s["W"] == pytest.approx(10.0)
    assert s["CA2"] is None


def test_la_fenetre_s_ouvre_apres_une_journee_de_collecte_suffisante():
    jour = pr.DEBUT_AU_PLUS_TOT
    sains = [jour - timedelta(hours=20), jour - timedelta(hours=4)]
    assert pr.debut_fenetre(sains) == jour
    # collecte en panne jusqu'au 10 janvier, deux collectes ce jour-là
    reprise = datetime(2027, 1, 10, 8, tzinfo=UTC)
    instants = [jour - timedelta(hours=3), reprise, reprise + timedelta(hours=8)]
    assert pr.debut_fenetre(instants) == datetime(2027, 1, 11, tzinfo=UTC)


def test_sans_reprise_avant_la_date_limite_il_n_y_a_pas_de_fenetre():
    assert pr.debut_fenetre([pr.DEBUT_AU_PLUS_TOT - timedelta(hours=1)]) is None


def test_qualite_de_collecte():
    debut = datetime(2027, 1, 1, tzinfo=UTC)
    fin = debut + timedelta(days=10)
    toutes = [debut + timedelta(hours=8 * k + 1) for k in range(30)]
    assert pr.qualite_de_collecte(toutes, debut, fin)["suffisante"]
    trouee = [t for t in toutes if not debut + timedelta(days=3) < t < debut + timedelta(days=7)]
    q = pr.qualite_de_collecte(trouee, debut, fin)
    assert not q["suffisante"] and q["plus_long_trou_h"] > pr.TROU_MAX_H


# --- règle de décision --------------------------------------------------------------------


def _figees(bas, haut):
    bande = {s: {"borne_basse": bas[s], "borne_haute": haut[s]} for s in pr.STATISTIQUES}
    return {"variantes": {"a": bande, "b": {s: {"borne_basse": bas[s] - 1,
                                                 "borne_haute": haut[s] + 1}
                                             for s in pr.STATISTIQUES}}}


def test_la_famille_n_est_refutee_que_si_toutes_les_variantes_le_sont():
    figees = _figees({"N": 5, "W": 0, "CA2": 0}, {"N": 15, "W": 50, "CA2": 2})
    # N = 4.5 : hors de la bande de a, dans celle de b
    d = pr.juger({"N": 4.5, "W": 10, "CA2": 1}, figees)
    assert d["verdict"] == "non réfuté"
    assert d["variantes"]["a"]["refutee"] and not d["variantes"]["b"]["refutee"]
    d = pr.juger({"N": 30, "W": 10, "CA2": 1}, figees)
    assert d["verdict"] == "réfuté" and d["hors_bande_famille"] == ["N"]


def test_une_statistique_non_calculable_n_est_pas_testee():
    figees = _figees({"N": 5, "W": 0, "CA2": 0}, {"N": 15, "W": 50, "CA2": 2})
    d = pr.juger({"N": 10, "W": None, "CA2": None}, figees)
    assert d["testees"] == ["N"] and d["verdict"] == "non réfuté"


def test_les_bornes_de_la_regle_repartissent_le_risque_sur_les_trois_statistiques():
    bas, haut = pr.quantiles_de_la_regle()
    assert bas == pytest.approx(0.05 / 6) and haut == pytest.approx(1 - 0.05 / 6)


def test_quantile_interpole():
    assert pr.quantile([0.0, 10.0], 0.5) == pytest.approx(5.0)
    assert pr.quantile([3.0, 1.0, 2.0], 0.0) == 1.0
