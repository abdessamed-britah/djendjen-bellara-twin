"""Tests de la version WSC du papier : bibliographie dérivée, résumé, format des figures.

Rien n'est compilé ici : la boucle courte vérifie les sources. Le rendu des figures au
format WSC est joué en `slow`, comme tout rendu.
"""

import importlib.util
import re
import sys
from pathlib import Path

import pytest

RACINE = Path(__file__).parent.parent
PAPIER_WSC = RACINE / "paper_wsc"


def _charger(nom: str):
    spec = importlib.util.spec_from_file_location(nom, RACINE / "scripts" / f"{nom}.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[nom] = module
    spec.loader.exec_module(module)
    return module


bib = _charger("bib_wsc")
fp = _charger("figures_papier")


# --- bibliographie ------------------------------------------------------------------------

SOURCE = """% en-tête
% TODO : pages
@inproceedings{a2003,
  author    = {A, B},
  title     = {T},
  booktitle = {Proceedings of the 2003 Winter Simulation Conference},
  editor    = {C, D and
               E, F},
  pages     = {1--2},
  year      = {2003}
}

% commentaire sans TODO
@book{b2008,
  author = {G, H},
  title  = {Book},
  year   = {2008}
}
"""


def test_la_bibliographie_wsc_n_a_aucun_commentaire():
    sortie = bib.au_format_wsc(SOURCE)
    assert not [ligne for ligne in sortie.splitlines() if ligne.lstrip().startswith("%")]


def test_les_actes_wsc_suivent_le_format_du_kit_sans_editeurs():
    sortie = bib.au_format_wsc(SOURCE)
    assert "booktitle = {2003 Winter Simulation Conference (WSC)}" in sortie
    assert "editor" not in sortie
    assert "pages     = {1--2}" in sortie


def test_l_entree_du_depot_est_ajoutee():
    assert "@misc{depot," in bib.au_format_wsc(SOURCE)


def test_les_todo_sont_rattaches_a_leur_entree():
    assert bib.todo_de(SOURCE) == ["a2003 : TODO : pages"]


def test_la_bibliographie_wsc_versionnee_est_a_jour():
    """`paper_wsc/refs.bib` doit être exactement la dérivation de `paper/refs.bib`."""
    source = (RACINE / "paper" / "refs.bib").read_text(encoding="utf-8")
    versionnee = (PAPIER_WSC / "refs.bib").read_text(encoding="utf-8")
    assert versionnee == bib.au_format_wsc(source), "relancer python scripts/bib_wsc.py"


# --- résumé -------------------------------------------------------------------------------


def _resume() -> str:
    texte = (PAPIER_WSC / "main.tex").read_text(encoding="utf-8")
    debut = texte.index(r"\section*{ABSTRACT}") + len(r"\section*{ABSTRACT}")
    return texte[debut:texte.index(r"\section{INTRODUCTION}")].split("% ===")[0].strip()


def test_le_resume_respecte_les_regles_du_kit():
    resume = _resume()
    assert len(resume.split()) <= 150
    assert "\n\n" not in resume  # un seul paragraphe
    assert "$" not in resume and r"\cite" not in resume and r"\shortcite" not in resume


def test_pas_de_mots_cles_ni_de_notes_ni_d_abreviation_fig():
    texte = (PAPIER_WSC / "main.tex").read_text(encoding="utf-8")
    corps = re.sub(r"(?m)(?<!\\)%.*$", "", texte)
    assert "keywords" not in corps.lower()
    assert not re.search(r"\\footnote\b", corps)
    assert "Fig.~" not in corps and "Fig. " not in corps


# --- figures ------------------------------------------------------------------------------


def test_le_style_wsc_a_partout_au_moins_neuf_points_en_arial():
    style = fp.FORMATS["wsc"]["style"]
    tailles = [v for k, v in style.items() if k.endswith("size")]
    assert tailles and min(tailles) >= fp.CORPS_MIN_WSC >= 9
    assert style["font.sans-serif"][0] == "Arial"


def test_les_figures_wsc_ne_depassent_pas_la_zone_de_texte():
    for cle in ("these", "factorielle", "validation"):
        largeur, _ = fp.FORMATS["wsc"][cle]
        assert largeur <= 6.5


def test_les_largeurs_d_inclusion_sont_celles_du_trace():
    """Une figure incluse plus étroite que tracée serait réduite, et ses 9 points avec."""
    texte = (PAPIER_WSC / "main.tex").read_text(encoding="utf-8")
    inclusions = {nom: float(largeur) for largeur, nom in re.findall(
        r"\\includegraphics\[width=([\d.]+)in\]\{\\figdir/(\w+)\.pdf\}", texte)}
    attendu = {"thesis": "these", "factorial": "factorielle", "validation": "validation"}
    assert set(inclusions) == set(attendu)
    for fichier, cle in attendu.items():
        assert inclusions[fichier] == pytest.approx(fp.FORMATS["wsc"][cle][0])


@pytest.mark.slow
def test_la_figure_wsc_incorpore_une_police_truetype(tmp_path):
    from corridor.sim.stats import Estimate
    noms = [n for n, _, _ in fp.fe.EFFETS] + ["interaction"]
    par_variante = {v: {(n, cle): Estimate(mean=0.001, std=0.001, n=200)
                        for n in noms for cle, _, _ in fp.fe.INDICATEURS}
                    for v in fp.fe.VARIANTES}
    contenu = fp.figure_factorielle(par_variante, tmp_path / "f.pdf", "wsc").read_bytes()
    assert contenu[:5] == b"%PDF-" and b"/Type3" not in contenu
