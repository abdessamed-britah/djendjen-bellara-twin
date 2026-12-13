"""Collecte de la situation portuaire de Djen Djen (exigences F01 et F02).

Chaque exécution :
1. télécharge le PDF de situation portuaire (avec plusieurs tentatives) ;
2. vérifie que c'est bien un PDF ;
3. calcule l'empreinte de son **contenu** (les tableaux, pas le fichier) ;
4. l'archive localement, horodaté en UTC ;
5. ajoute une ligne au manifeste CSV, y compris en cas d'échec.

**Pourquoi l'empreinte du contenu.** L'en-tête du PDF porte l'heure de génération du
document, qui change à chaque téléchargement : deux PDF décrivant la même situation
diffèrent donc toujours octet par octet, et une déduplication par empreinte de fichier
ne se déclenche jamais. `content_sha256` ignore cette heure ; le statut `unchanged`
signifie « même situation que la collecte précédente réussie ».

Le PDF est archivé même inchangé : son heure de génération, elle, est nouvelle, et c'est
elle qui atteste que les navires étaient encore listés à ce moment-là. L'archive durable
n'est pas ce dossier, mais les releases GitHub (voir `corridor.ingest.releases`).

Le manifeste est aussi une donnée : il révèle à quelle fréquence la situation
publiée change réellement.

**Certificat épinglé (étape 11, décision du porteur du projet, 2026-12-13).** Le
certificat TLS du port a expiré le 2026-12-04 et n'a pas été renouvelé. La vérification
normale (chaîne, date, nom d'hôte) est **toujours tentée d'abord**. Si, et seulement si,
elle échoue sur la vérification du certificat, la collecte réessaie en n'acceptant
**qu'un seul certificat**, identifié par l'empreinte SHA-256 de sa forme DER
(`CERTIFICAT_EPINGLE`), comparée avant l'envoi de la requête. Tout autre certificat est
refusé. Dès que le port sert un certificat valide, la vérification normale réussit et
l'épinglage ne sert plus. La colonne `tls` du manifeste dit lequel des deux chemins a
servi : `verifie`, ou `epingle:sha256=…;expire=…`. La vérification n'est jamais
désactivée en général.

Usage : python -m corridor.ingest.port_status [--root DOSSIER] [--url URL]
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import logging
import os
import sys
import time
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path

import requests
from requests.adapters import HTTPAdapter

SOURCE_URL = "https://status.djendjen-port.dz/status/"
# Remplace VOTRE_EMAIL : un user-agent identifiable est une marque de respect envers la source.
USER_AGENT = "djendjen-bellara-twin/0.1 (projet portfolio open-source; contact: VOTRE_EMAIL)"
DEFAULT_ROOT = Path("data/raw/port_status")
MANIFEST_NAME = "_manifest.csv"
MANIFEST_FIELDS = [
    "fetched_at_utc",
    "status",
    "sha256",          # empreinte du fichier : change à chaque collecte (en-tête horodaté)
    "content_sha256",  # empreinte de la situation décrite : seule base du statut
    "size_bytes",
    "path",
    "release_asset",   # « raw-AAAA-MM/fichier.pdf » une fois publié, vide avant
    "error",
    "tls",             # « verifie », ou « epingle:sha256=…;expire=… » ; vide avant 2026-12-13
]

#: Le seul certificat accepté quand la vérification normale échoue. Vérifié le 2026-12-13
#: dans les journaux de transparence (crt.sh, identifiant 22746046720) : émis pour
#: *.djendjen-port.dz et djendjen-port.dz par Sectigo Public Server Authentication CA DV
#: R36, autorité publique, journalisé le 2025-11-26 (Google Argon 2026h2, Sectigo
#: Elephant 2026h2), valide du 2025-11-26 au 2026-12-04, non révoqué.
CERTIFICAT_EPINGLE = {
    "sha256": "55a27c472ededa4160f79f48fb39b15b0911b22e4262f4e4fff3b8a05beb5ae8",
    "expire": "2026-12-04T23:59:59Z",
    "crtsh_id": "22746046720",
}
TLS_VERIFIE = "verifie"

#: Calcule l'empreinte du contenu d'un PDF ; None si le PDF est illisible.
Fingerprinter = Callable[[bytes, datetime], str | None]

log = logging.getLogger(__name__)


class FetchError(RuntimeError):
    """Le PDF n'a pas pu être récupéré après toutes les tentatives."""


class _AdaptateurEpingle(HTTPAdapter):
    """N'accepte qu'un certificat : urllib3 compare l'empreinte SHA-256 du certificat
    présenté (forme DER) à `empreinte` juste après la poignée de main, **avant** d'envoyer
    la requête, et lève `SSLError` à la moindre différence."""

    def __init__(self, empreinte: str):
        self._empreinte = empreinte
        super().__init__()

    def init_poolmanager(self, *args, **kwargs):
        kwargs["assert_fingerprint"] = self._empreinte
        super().init_poolmanager(*args, **kwargs)


def session_epinglee(empreinte: str = CERTIFICAT_EPINGLE["sha256"]) -> requests.Session:
    """Une session HTTPS qui n'accepte que le certificat d'empreinte `empreinte`.

    À appeler avec `verify=False` : la chaîne et la date ne sont pas vérifiées, l'identité
    l'est par l'empreinte exacte, plus stricte qu'une chaîne (un seul certificat passe).
    urllib3 tient d'ailleurs la connexion pour vérifiée et n'émet pas d'avertissement.
    """
    session = requests.Session()
    session.mount("https://", _AdaptateurEpingle(empreinte))
    return session


def note_epinglage(certificat: dict = CERTIFICAT_EPINGLE) -> str:
    return f"epingle:sha256={certificat['sha256']};expire={certificat['expire']}"


def erreur_de_verification(exc: BaseException) -> bool:
    """L'échec vient-il de la vérification du certificat (et non du réseau) ?"""
    return isinstance(exc, requests.exceptions.SSLError) and (
        "CERTIFICATE_VERIFY_FAILED" in str(exc)
        or "SSLCertVerificationError" in str(exc))


def _get_pdf(session, url: str, timeout_s: float, **kwargs) -> tuple[bytes | None, str]:
    resp = session.get(url, headers={"User-Agent": USER_AGENT}, timeout=timeout_s, **kwargs)
    if resp.status_code == 200 and resp.content.startswith(b"%PDF"):
        return resp.content, ""
    return None, (f"HTTP {resp.status_code}, {len(resp.content)} octets, "
                  f"début={resp.content[:20]!r}")


def fetch_pdf_tls(
    url: str = SOURCE_URL,
    retries: int = 3,
    backoff_s: float = 10.0,
    timeout_s: float = 60.0,
    session: requests.Session | None = None,
    epinglee: requests.Session | None = None,
) -> tuple[bytes, str]:
    """Télécharge le PDF et dit par quel chemin TLS : (contenu, `tls` du manifeste).

    Chaque tentative essaie d'abord la vérification normale ; le certificat épinglé
    n'est tenté que si elle échoue **sur la vérification du certificat**.
    """
    session = session or requests.Session()
    last_error = "échec inconnu"
    for attempt in range(1, retries + 1):
        try:
            contenu, last_error = _get_pdf(session, url, timeout_s)
            if contenu is not None:
                return contenu, TLS_VERIFIE
        except requests.RequestException as exc:
            last_error = f"{type(exc).__name__}: {exc}"
            if erreur_de_verification(exc):
                try:
                    contenu, erreur = _get_pdf(epinglee or session_epinglee(), url,
                                               timeout_s, verify=False)
                    if contenu is not None:
                        log.warning("Certificat invalide ; accepté par son empreinte "
                                    "épinglée (%s)", note_epinglage())
                        return contenu, note_epinglage()
                    last_error += f" ; épinglé : {erreur}"
                except requests.RequestException as exc2:
                    last_error += f" ; épinglé refusé : {type(exc2).__name__}: {exc2}"
        log.warning("Tentative %d/%d échouée : %s", attempt, retries, last_error)
        if attempt < retries:
            time.sleep(backoff_s * attempt)
    raise FetchError(last_error)


def fetch_pdf(url: str = SOURCE_URL, retries: int = 3, backoff_s: float = 10.0,
              timeout_s: float = 60.0, session: requests.Session | None = None) -> bytes:
    """Télécharge le PDF ; réessaie en cas d'erreur réseau ou de réponse non-PDF."""
    return fetch_pdf_tls(url, retries, backoff_s, timeout_s, session)[0]


class ManifestSchemaError(RuntimeError):
    """L'en-tête du manifeste ne correspond pas aux colonnes attendues."""


def read_manifest(manifest: Path) -> list[dict[str, str]]:
    """Lit toutes les lignes du manifeste ; liste vide s'il n'existe pas."""
    if not manifest.exists():
        return []
    with manifest.open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        _check_header(manifest, reader.fieldnames)
        return list(reader)


def write_manifest(manifest: Path, rows: list[dict[str, str]]) -> None:
    """Réécrit le manifeste en entier, de façon atomique (fichier temporaire puis rename).

    Sert à renseigner `release_asset` après publication. Un arrêt en pleine écriture
    laisse l'ancien manifeste intact plutôt qu'un fichier tronqué.
    """
    manifest.parent.mkdir(parents=True, exist_ok=True)
    tmp = manifest.with_suffix(".csv.tmp")
    with tmp.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=MANIFEST_FIELDS, lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow({k: row.get(k) or "" for k in MANIFEST_FIELDS})
    os.replace(tmp, manifest)


def _check_header(manifest: Path, fieldnames: list[str] | None) -> None:
    """Refuse d'écrire dans un manifeste d'un autre schéma : les colonnes se décaleraient."""
    if fieldnames is not None and list(fieldnames) != MANIFEST_FIELDS:
        raise ManifestSchemaError(
            f"{manifest} : colonnes {fieldnames}, attendu {MANIFEST_FIELDS}. "
            "Migrer le manifeste avant d'y ajouter une ligne."
        )


def last_content_sha256(manifest: Path) -> str | None:
    """Empreinte de contenu de la dernière collecte réussie (erreurs ignorées)."""
    ok_rows = [
        r for r in read_manifest(manifest)
        if r["status"] in ("new", "unchanged") and r.get("content_sha256")
    ]
    return ok_rows[-1]["content_sha256"] if ok_rows else None


def append_manifest(manifest: Path, row: dict) -> None:
    is_new_file = not manifest.exists()
    if not is_new_file:
        with manifest.open(newline="", encoding="utf-8") as f:
            _check_header(manifest, csv.DictReader(f).fieldnames)
    manifest.parent.mkdir(parents=True, exist_ok=True)
    with manifest.open("a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=MANIFEST_FIELDS, lineterminator="\n")
        if is_new_file:
            writer.writeheader()
        writer.writerow({k: row.get(k, "") for k in MANIFEST_FIELDS})


def pdf_content_sha256(content: bytes, fetched_at: datetime) -> str | None:
    """Empreinte de la situation décrite par un PDF ; None s'il ne se lit pas.

    Import local : la collecte ne dépend du parseur que pour cette empreinte, et un PDF
    que le parseur ne comprend plus doit quand même être archivé.
    """
    from corridor.transform.parse_status import content_fingerprint, parse_pdf_bytes

    try:
        return content_fingerprint(parse_pdf_bytes(content, fetched_at))
    except Exception as exc:  # noqa: BLE001 - tout échec de lecture a la même conséquence
        log.warning("Contenu illisible, empreinte impossible : %s", exc)
        return None


def snapshot_path(fetched_at: datetime) -> Path:
    """Chemin relatif d'archivage d'une collecte, sous la racine locale."""
    return Path(fetched_at.strftime("%Y/%m/%d")) / f"port_status_{fetched_at:%Y%m%dT%H%M%SZ}.pdf"


def save_snapshot(
    content: bytes,
    fetched_at: datetime,
    root: Path,
    fingerprint: Fingerprinter = pdf_content_sha256,
    tls: str = TLS_VERIFIE,
) -> dict:
    """Archive le PDF et consigne la collecte ; le statut dépend du contenu, pas du fichier.

    - `new` : la situation diffère de la dernière collecte réussie ;
    - `unchanged` : même `content_sha256`, donc même situation publiée.

    Un PDF illisible est archivé quand même, en `new`, avec la raison dans `error` : on
    ne jette jamais une donnée brute parce que le parseur ne la comprend pas encore.
    """
    manifest = root / MANIFEST_NAME
    content_sha = fingerprint(content, fetched_at)
    rel = snapshot_path(fetched_at)
    (root / rel).parent.mkdir(parents=True, exist_ok=True)
    (root / rel).write_bytes(content)
    unchanged = content_sha is not None and content_sha == last_content_sha256(manifest)
    row = {
        "fetched_at_utc": fetched_at.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "status": "unchanged" if unchanged else "new",
        "sha256": hashlib.sha256(content).hexdigest(),
        "content_sha256": content_sha or "",
        "size_bytes": len(content),
        "path": rel.as_posix(),
        "error": "" if content_sha else "contenu illisible : empreinte impossible",
        "tls": tls,
    }
    append_manifest(manifest, row)
    return row


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Collecte la situation portuaire de Djen Djen.")
    parser.add_argument("--root", type=Path, default=DEFAULT_ROOT, help="dossier d'archivage")
    parser.add_argument("--url", default=SOURCE_URL, help="URL du PDF de situation")
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

    fetched_at = datetime.now(UTC).replace(microsecond=0)
    try:
        content, tls = fetch_pdf_tls(args.url)
    except FetchError as exc:
        append_manifest(
            args.root / MANIFEST_NAME,
            {
                "fetched_at_utc": fetched_at.strftime("%Y-%m-%dT%H:%M:%SZ"),
                "status": "error",
                "error": str(exc)[:300],
            },
        )
        log.error("Collecte échouée : %s", exc)
        return 1  # fait échouer le workflow → GitHub t'envoie un e-mail d'alerte

    row = save_snapshot(content, fetched_at, args.root, tls=tls)
    log.info("Statut=%s (contenu %s) taille=%s octets fichier=%s tls=%s", row["status"],
             row["content_sha256"][:12] or "illisible", row["size_bytes"], row["path"], tls)
    return 0


if __name__ == "__main__":
    sys.exit(main())
