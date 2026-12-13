"""Tests de scripts/controle_prereg.py : file de Lindley, poste partagé, table, sans simuler."""

import importlib.util
import random
import sys
from datetime import UTC, datetime
from pathlib import Path
from types import SimpleNamespace

import pytest

_DOSSIER = Path(__file__).parent.parent / "scripts"
_SPEC = importlib.util.spec_from_file_location("controle_prereg", _DOSSIER / "controle_prereg.py")
cp = importlib.util.module_from_spec(_SPEC)
sys.modules.setdefault("controle_prereg", cp)
_SPEC.loader.exec_module(cp)


def test_lindley_sur_un_cas_a_la_main():
    # service 10 h : le deuxième arrive à 4 h et attend 6 h, le troisième à 30 h n'attend pas
    assert cp.lindley([0.0, 4.0, 30.0], [10.0, 10.0, 10.0]) == pytest.approx([0.0, 6.0, 0.0])


def test_poste_partage_sans_autre_trafic_est_la_file_du_minerai_seul():
    arrivees, services = [0.0, 50.0, 60.0, 400.0], [100.0, 100.0, 100.0, 100.0]
    attentes = cp.attentes_poste_partage(arrivees, services, 0.0, 400.0, 1000.0,
                                         random.Random(1))
    assert attentes == pytest.approx(cp.lindley(arrivees, services))


def test_un_autre_trafic_ne_peut_qu_allonger_les_attentes():
    rng = random.Random(3)
    arrivees = sorted(rng.uniform(0, 50_000) for _ in range(100))
    services = [140.0] * 100
    seul = cp.attentes_poste_partage(arrivees, services, 0.0, 400.0, 50_000.0,
                                     random.Random(7))
    partage = cp.attentes_poste_partage(arrivees, services, 0.3, 400.0, 50_000.0,
                                        random.Random(7))
    assert len(partage) == len(seul)
    assert all(b >= a - 1e-9 for a, b in zip(seul, partage, strict=True))
    assert sum(partage) > sum(seul)


def _escale(nom, categorie, mouillage, accostage, anomalie=""):
    return SimpleNamespace(vessel=nom, dock="QW/7", tonnage_t=140_000.0,
                           cargo_category=categorie, anchorage_time=mouillage,
                           berth_time=accostage, anomaly=anomalie)


def test_table_minerai_garde_le_poste_l_attente_et_l_appartenance_a_la_serie():
    d = datetime(2026, 9, 24, tzinfo=UTC)
    f = datetime(2026, 12, 4, tzinfo=UTC)
    escales = [
        _escale("A", "iron_ore", datetime(2026, 10, 1, tzinfo=UTC),
                datetime(2026, 10, 2, tzinfo=UTC)),
        _escale("B", "iron_ore", None, datetime(2026, 9, 18, tzinfo=UTC), "left_censored"),
        _escale("C", "grain", None, datetime(2026, 10, 5, tzinfo=UTC)),
        _escale("D", "iron_ore", None, datetime(2026, 11, 1, tzinfo=UTC)),
    ]
    table = {x["navire"]: x for x in cp.table_minerai(escales, d, f)}
    assert set(table) == {"A", "B", "D"}
    assert table["A"]["attente_h"] == pytest.approx(24.0)
    assert table["A"]["poste"] == "QW/7" and table["A"]["dans_la_serie"]
    assert table["B"]["attente_h"] is None and not table["B"]["dans_la_serie"]
    assert table["D"]["attente_h"] == 0.0  # accostage direct, comme dans la règle figée


def test_position_face_a_une_bande():
    bande = {"borne_basse": 1.0, "borne_haute": 2.0}
    assert cp.position(0.5, bande) == "sous la bande"
    assert cp.position(1.5, bande) == "dans la bande"
    assert cp.position(2.5, bande) == "au-dessus de la bande"
    assert cp.position(None, bande) == "non calculable"


def test_la_fenetre_remplacee_est_restauree_meme_en_cas_d_erreur():
    avant = cp.pr.DUREE_FENETRE_J, cp.pr.DELAI_OBSERVATION_J
    with pytest.raises(RuntimeError), cp.fenetre_de(71.0, 0.0):
        assert cp.pr.DUREE_FENETRE_J == 71.0
        raise RuntimeError
    assert (cp.pr.DUREE_FENETRE_J, cp.pr.DELAI_OBSERVATION_J) == avant


def test_le_taux_de_refutation_applique_la_regle_figee():
    bande = {"borne_basse": 0.0, "borne_haute": 10.0}
    figees = {"variantes": {v: {s: bande for s in cp.pr.STATISTIQUES}
                            for v in ("a", "b")}}
    fenetres = [{"N": 5, "W": 3.0, "CA2": 0.5}, {"N": 5, "W": 30.0, "CA2": 0.5},
                {"N": 5, "W": None, "CA2": None}, {"N": 50, "W": 3.0, "CA2": 0.5}]
    t = cp.taux_de_refutation(fenetres, figees)
    assert t["refute"] == pytest.approx(0.5)
    assert t["par_statistique"]["W"] == pytest.approx(0.25)
    assert t["par_statistique"]["N"] == pytest.approx(0.25)
