"""Arrivées exogènes planifiées avec gigue (étape 10) : le nombre d'arrivées reste collé au
calendrier, contrairement à un processus de renouvellement."""

import dataclasses
import math

import pytest

from corridor.sim.config import ASSUMPTIONS_PATH, SimConfig, load_scenario, load_yaml
from corridor.sim.model import simulate


def _config(processus: str, gigue_j: float | None = None, dispersion: float = 1.0):
    config = SimConfig.from_scenario(load_scenario("baseline"))
    config = dataclasses.replace(config, processus_arrivees_exogenes=processus,
                                 dispersion_arrivees=dispersion)
    if gigue_j is not None:
        config = dataclasses.replace(config, gigue_arrivees_h=gigue_j * 24)
    return config


def test_le_defaut_est_le_renouvellement_historique():
    raw = load_yaml(ASSUMPTIONS_PATH)
    assert raw["simulation"]["processus_arrivees_exogenes"]["value"] == "renouvellement"
    assert SimConfig.from_scenario(load_scenario("baseline")).processus_arrivees_exogenes \
        == "renouvellement"


@pytest.mark.parametrize("graine", [1, 2])
def test_les_arrivees_planifiees_suivent_le_calendrier(graine):
    config = _config("planifie")
    annees = 2.0
    r = simulate(config, seed=graine, years=annees)
    creneaux = annees * config.heures_par_an / config.intervalle_moyen_arrivees_h
    # gigue bornée : au plus un navire d'écart avec le calendrier, à tout horizon
    assert abs(r.vessels_arrived - creneaux) <= 1 + 1e-9


def test_la_dispersion_est_sans_effet_en_planifie():
    a = simulate(_config("planifie", dispersion=0.0), seed=3, years=1.0)
    b = simulate(_config("planifie", dispersion=1.5), seed=3, years=1.0)
    assert a.dri_production_t == b.dri_production_t
    assert a.vessels_arrived == b.vessels_arrived


def test_sans_gigue_le_planifie_est_regulier():
    config = _config("planifie", gigue_j=0.0)
    r = simulate(config, seed=9, years=2.0)
    creneaux = 2.0 * config.heures_par_an / config.intervalle_moyen_arrivees_h
    assert r.vessels_arrived == math.floor(creneaux + 1e-9)


@pytest.mark.slow
def test_le_renouvellement_s_ecarte_du_calendrier_et_pas_le_planifie():
    """Sur 20 graines, l'écart au calendrier est grand en Poisson et ≤ 1 en planifié."""
    annees = 6.0
    ecarts = {}
    for processus in ("renouvellement", "planifie"):
        config = _config(processus)
        creneaux = annees * config.heures_par_an / config.intervalle_moyen_arrivees_h
        ecarts[processus] = max(abs(simulate(config, seed=g, years=annees).vessels_arrived
                                    - creneaux) for g in range(20))
    assert ecarts["planifie"] <= 1 + 1e-9
    assert ecarts["renouvellement"] > 3
