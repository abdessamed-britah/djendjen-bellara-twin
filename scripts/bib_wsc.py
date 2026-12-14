"""La bibliographie du papier WSC, dérivée de `paper/refs.bib` sans la recopier à la main.

Le kit WSC 2026 impose deux choses que la bibliographie IEEE ne respecte pas :

- « Bib files DO NOT support comments » : toutes les lignes de commentaire sont retirées.
  Les TODO qu'elles portaient restent dans `paper/refs.bib`, qui demeure la source, et le
  script les affiche à chaque exécution (`todo_de`) ;
- une entrée d'actes WSC s'écrit `booktitle = {AAAA Winter Simulation Conference (WSC)}`,
  sans autre attribut que le DOI : le titre des actes est réécrit et les éditeurs retirés.
  Aucun DOI n'est ajouté ici : ceux des actes WSC ne sont pas vérifiés (règle du projet :
  aucune référence remplie de mémoire).

S'y ajoute l'entrée du dépôt de code (le kit préfère les URL dans les références).

Usage : python scripts/bib_wsc.py [--source paper/refs.bib] [--sortie paper_wsc/refs.bib]
"""

import argparse
import re
import sys
from pathlib import Path

SOURCE = Path("paper/refs.bib")
SORTIE = Path("paper_wsc/refs.bib")

#: L'entrée du dépôt, ajoutée à la bibliographie WSC seulement.
ENTREE_DEPOT = """@misc{depot,
  author       = {Britah, Abdessamed},
  title        = {djendjen-bellara-twin: Code, Data and Scripts for This Paper},
  howpublished = {\\url{https://github.com/abdessamed-britah/djendjen-bellara-twin}},
  note         = {Tag v0.2-resultats},
  year         = {2026}
}
"""

_ACTES_WSC = re.compile(
    r"booktitle\s*=\s*\{Proceedings of the (\d{4}) Winter Simulation Conference\}")


def sans_commentaires(texte: str) -> str:
    """Retire les lignes de commentaire et les lignes vides en excès."""
    lignes = [ligne for ligne in texte.splitlines() if not ligne.lstrip().startswith("%")]
    return re.sub(r"\n{3,}", "\n\n", "\n".join(lignes)).strip() + "\n"


def todo_de(texte: str) -> list[str]:
    """Les commentaires TODO de la source, avec la clé de l'entrée qui les suit."""
    todo, en_attente = [], []
    for ligne in texte.splitlines():
        brut = ligne.strip()
        commentaire = brut.lstrip("% ").strip() if brut.startswith("%") else None
        if commentaire is not None and (commentaire.startswith("TODO") or en_attente):
            en_attente.append(commentaire)
        elif brut.startswith("@") and en_attente:
            cle = brut.split("{", 1)[1].rstrip(",")
            todo.append(f"{cle} : {' '.join(en_attente)}")
            en_attente = []
        elif not brut.startswith("%"):
            en_attente = []
    return todo


def au_format_wsc(texte: str) -> str:
    """Titre des actes WSC au format du kit, sans éditeurs, et l'entrée du dépôt."""
    entrees = re.split(r"\n(?=@)", sans_commentaires(texte))
    sortie = []
    for entree in entrees:
        if _ACTES_WSC.search(entree):
            entree = _ACTES_WSC.sub(r"booktitle = {\1 Winter Simulation Conference (WSC)}",
                                    entree)
            entree = re.sub(r"\n\s*editor\s*=\s*\{[^@]*?\},(?=\n)", "", entree)
        sortie.append(entree.strip())
    return "\n\n".join(sortie) + "\n\n" + ENTREE_DEPOT


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--source", type=Path, default=SOURCE)
    parser.add_argument("--sortie", type=Path, default=SORTIE)
    args = parser.parse_args(argv)
    texte = args.source.read_text(encoding="utf-8")
    args.sortie.write_text(au_format_wsc(texte), encoding="utf-8", newline="\n")
    print(f"bibliographie écrite : {args.sortie}")
    for ligne in todo_de(texte):
        print(f"TODO {ligne}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
