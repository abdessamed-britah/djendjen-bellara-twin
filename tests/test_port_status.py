import csv
import hashlib
import re
from datetime import UTC, datetime
from pathlib import Path

import pytest
import requests

from corridor.ingest import port_status as ps

PDF_A = b"%PDF-1.4 contenu A"
PDF_B = b"%PDF-1.4 contenu B"
T1 = datetime(2026, 9, 28, 5, 0, tzinfo=UTC)
T2 = datetime(2026, 9, 28, 13, 0, tzinfo=UTC)
T3 = datetime(2026, 9, 28, 21, 0, tzinfo=UTC)
FIXTURE = Path(__file__).parent / "fixtures" / "port_status_20260924T155825Z.pdf"


def contenu_egal_octets(content, fetched_at):
    """Doublure d'empreinte : ici, deux PDF ont le même contenu s'ils ont les mêmes octets.

    Les vrais PDF diffèrent toujours par leur en-tête horodaté ; cette doublure permet de
    tester la logique de statut sans dépendre du parseur, avec des octets factices.
    """
    return hashlib.sha256(content).hexdigest()


def read_manifest(root):
    with (root / ps.MANIFEST_NAME).open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


class FakeResponse:
    def __init__(self, status_code, content):
        self.status_code = status_code
        self.content = content


class FakeSession:
    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = 0

    def get(self, url, headers, timeout):
        self.calls += 1
        r = self.responses.pop(0)
        if isinstance(r, Exception):
            raise r
        return r


def test_premier_instantane_archive(tmp_path):
    row = ps.save_snapshot(PDF_A, T1, tmp_path, fingerprint=contenu_egal_octets)
    assert row["status"] == "new"
    assert row["path"] == "2026/09/28/port_status_20260928T050000Z.pdf"
    assert (tmp_path / row["path"]).read_bytes() == PDF_A
    assert row["content_sha256"] == contenu_egal_octets(PDF_A, T1)
    assert read_manifest(tmp_path)[0]["release_asset"] == ""  # vide tant que non publié


def test_contenu_identique_statut_inchange_mais_pdf_archive(tmp_path):
    """Changement de contrat : même situation → `unchanged`, mais le PDF est gardé.

    Son heure de génération est nouvelle, et c'est elle qui atteste que les navires
    étaient encore listés : sans ce PDF, observations.csv ne serait plus recalculable.
    """
    ps.save_snapshot(PDF_A, T1, tmp_path, fingerprint=contenu_egal_octets)
    row = ps.save_snapshot(PDF_A, T2, tmp_path, fingerprint=contenu_egal_octets)
    assert row["status"] == "unchanged"
    assert len(list(tmp_path.rglob("*.pdf"))) == 2
    assert [r["status"] for r in read_manifest(tmp_path)] == ["new", "unchanged"]


def test_instantane_modifie_archive(tmp_path):
    ps.save_snapshot(PDF_A, T1, tmp_path, fingerprint=contenu_egal_octets)
    row = ps.save_snapshot(PDF_B, T2, tmp_path, fingerprint=contenu_egal_octets)
    assert row["status"] == "new"
    assert len(list(tmp_path.rglob("*.pdf"))) == 2


def test_ligne_erreur_ignoree_pour_la_deduplication(tmp_path):
    ps.save_snapshot(PDF_A, T1, tmp_path, fingerprint=contenu_egal_octets)
    ps.append_manifest(
        tmp_path / ps.MANIFEST_NAME,
        {"fetched_at_utc": "2026-09-28T13:00:00Z", "status": "error", "error": "timeout"},
    )
    row = ps.save_snapshot(PDF_A, T3, tmp_path, fingerprint=contenu_egal_octets)
    assert row["status"] == "unchanged"


def test_le_statut_depend_du_contenu_pas_du_fichier(tmp_path):
    """Deux fichiers différents octet par octet, même situation : inchangé."""
    def meme_situation(content, fetched_at):
        return "situation-identique"

    ps.save_snapshot(PDF_A, T1, tmp_path, fingerprint=meme_situation)
    row = ps.save_snapshot(PDF_B, T2, tmp_path, fingerprint=meme_situation)
    assert row["status"] == "unchanged"
    lignes = read_manifest(tmp_path)
    assert lignes[0]["sha256"] != lignes[1]["sha256"]  # les fichiers diffèrent bien


def test_empreinte_de_contenu_d_un_vrai_pdf():
    empreinte = ps.pdf_content_sha256(FIXTURE.read_bytes(), T1)
    assert empreinte is not None and len(empreinte) == 64
    # l'indépendance vis-à-vis des heures est testée dans test_parse_status.py


def test_pdf_illisible_archive_quand_meme(tmp_path):
    # empreinte par défaut : le parseur ne lit pas ces octets factices
    row = ps.save_snapshot(PDF_A, T1, tmp_path)
    assert row["status"] == "new"
    assert row["content_sha256"] == ""
    assert "illisible" in row["error"]
    assert (tmp_path / row["path"]).read_bytes() == PDF_A  # on ne jette jamais le brut


def test_un_pdf_illisible_ne_passe_jamais_pour_inchange(tmp_path):
    ps.save_snapshot(PDF_A, T1, tmp_path)
    assert ps.save_snapshot(PDF_A, T2, tmp_path)["status"] == "new"


# --- manifeste -------------------------------------------------------------


def test_manifeste_d_un_ancien_schema_refuse(tmp_path):
    ancien = tmp_path / ps.MANIFEST_NAME
    ancien.write_text("fetched_at_utc,status,sha256,size_bytes,path,error\n", encoding="utf-8")
    with pytest.raises(ps.ManifestSchemaError, match="Migrer"):
        ps.append_manifest(ancien, {"fetched_at_utc": "x", "status": "error"})


def test_write_manifest_reecrit_et_se_relit(tmp_path):
    ps.save_snapshot(PDF_A, T1, tmp_path, fingerprint=contenu_egal_octets)
    manifeste = tmp_path / ps.MANIFEST_NAME
    lignes = ps.read_manifest(manifeste)
    lignes[0]["release_asset"] = "raw-2026-09/port_status_20260928T050000Z.pdf"
    ps.write_manifest(manifeste, lignes)
    relu = ps.read_manifest(manifeste)
    assert relu[0]["release_asset"] == "raw-2026-09/port_status_20260928T050000Z.pdf"
    assert relu[0]["sha256"] == lignes[0]["sha256"]
    assert not manifeste.with_suffix(".csv.tmp").exists()  # rien de temporaire ne traîne


def test_le_manifeste_expose_les_nouvelles_colonnes():
    assert "content_sha256" in ps.MANIFEST_FIELDS
    assert "release_asset" in ps.MANIFEST_FIELDS


def test_fetch_reessaie_puis_reussit(monkeypatch):
    monkeypatch.setattr(ps.time, "sleep", lambda s: None)
    session = FakeSession([
        requests.ConnectionError("hors ligne"),
        FakeResponse(200, b"<html>maintenance</html>"),  # 200 mais pas un PDF
        FakeResponse(200, PDF_A),
    ])
    assert ps.fetch_pdf(session=session, retries=3) == PDF_A
    assert session.calls == 3


def test_fetch_echoue_apres_toutes_les_tentatives(monkeypatch):
    monkeypatch.setattr(ps.time, "sleep", lambda s: None)
    session = FakeSession([FakeResponse(503, b""), FakeResponse(503, b"")])
    with pytest.raises(ps.FetchError, match="HTTP 503"):
        ps.fetch_pdf(session=session, retries=2)


def test_main_consigne_l_echec(tmp_path, monkeypatch):
    def echec(*args, **kwargs):
        raise ps.FetchError("HTTP 503")

    monkeypatch.setattr(ps, "fetch_pdf_tls", echec)
    assert ps.main(["--root", str(tmp_path)]) == 1
    rows = read_manifest(tmp_path)
    assert rows[0]["status"] == "error"
    assert "503" in rows[0]["error"]


# --- certificat épinglé (étape 11) ---------------------------------------------------------


def _erreur_verification():
    return requests.exceptions.SSLError(
        "HTTPSConnectionPool(...): Max retries exceeded (Caused by SSLError("
        "SSLCertVerificationError(1, '[SSL: CERTIFICATE_VERIFY_FAILED] certificate "
        "verify failed: certificate has expired')))")


class FakeSessionEpinglee(FakeSession):
    def get(self, url, headers, timeout, verify):
        assert verify is False
        return super().get(url, headers, timeout)


def test_la_verification_normale_passe_d_abord_et_se_note(monkeypatch):
    epinglee = FakeSessionEpinglee([])
    contenu, tls = ps.fetch_pdf_tls(session=FakeSession([FakeResponse(200, PDF_A)]),
                                    epinglee=epinglee)
    assert (contenu, tls) == (PDF_A, ps.TLS_VERIFIE)
    assert epinglee.calls == 0  # retour automatique : l'épinglage n'est pas tenté


def test_le_certificat_epingle_ne_sert_qu_apres_un_echec_de_verification(monkeypatch):
    monkeypatch.setattr(ps.time, "sleep", lambda s: None)
    epinglee = FakeSessionEpinglee([FakeResponse(200, PDF_A)])
    contenu, tls = ps.fetch_pdf_tls(session=FakeSession([_erreur_verification()]),
                                    epinglee=epinglee)
    assert contenu == PDF_A
    assert tls == ps.note_epinglage()
    assert ps.CERTIFICAT_EPINGLE["sha256"] in tls and "expire=2026-12-04" in tls


def test_une_autre_erreur_reseau_ne_declenche_pas_l_epinglage(monkeypatch):
    monkeypatch.setattr(ps.time, "sleep", lambda s: None)
    epinglee = FakeSessionEpinglee([FakeResponse(200, PDF_A)])
    autre = requests.exceptions.SSLError("EOF occurred in violation of protocol")
    with pytest.raises(ps.FetchError):
        ps.fetch_pdf_tls(session=FakeSession([autre, requests.ConnectionError("x")]),
                         epinglee=epinglee, retries=2)
    assert epinglee.calls == 0


def test_la_colonne_tls_est_consignee(tmp_path):
    row = ps.save_snapshot(PDF_A, T1, tmp_path, fingerprint=contenu_egal_octets,
                           tls=ps.note_epinglage())
    assert read_manifest(tmp_path)[0]["tls"] == row["tls"] == ps.note_epinglage()


@pytest.fixture
def serveur_tls(tmp_path):
    """Un serveur HTTPS local à certificat auto-signé, hors ligne : (url, empreinte)."""
    import http.server
    import ssl
    import threading

    x509 = pytest.importorskip("cryptography.x509")
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import ec
    from cryptography.x509.oid import NameOID

    cle = ec.generate_private_key(ec.SECP256R1())
    nom = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "localhost")])
    maintenant = datetime.now(UTC)
    cert = (x509.CertificateBuilder().subject_name(nom).issuer_name(nom)
            .public_key(cle.public_key()).serial_number(1)
            .not_valid_before(maintenant.replace(year=maintenant.year - 2))
            .not_valid_after(maintenant.replace(year=maintenant.year - 1))  # expiré
            .sign(cle, hashes.SHA256()))
    (tmp_path / "c.pem").write_bytes(cert.public_bytes(serialization.Encoding.PEM))
    (tmp_path / "k.pem").write_bytes(cle.private_bytes(
        serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
        serialization.NoEncryption()))
    empreinte = hashlib.sha256(cert.public_bytes(serialization.Encoding.DER)).hexdigest()

    class Gestionnaire(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200)
            self.send_header("Content-Length", str(len(PDF_A)))
            self.end_headers()
            self.wfile.write(PDF_A)

        def log_message(self, *args):
            pass

    serveur = http.server.HTTPServer(("127.0.0.1", 0), Gestionnaire)
    contexte = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    contexte.load_cert_chain(tmp_path / "c.pem", tmp_path / "k.pem")
    serveur.socket = contexte.wrap_socket(serveur.socket, server_side=True)
    fil = threading.Thread(target=serveur.serve_forever, daemon=True)
    fil.start()
    yield f"https://127.0.0.1:{serveur.server_port}/", empreinte
    serveur.shutdown()
    serveur.server_close()


def test_un_certificat_expire_est_refuse_par_la_verification_normale(serveur_tls):
    url, _ = serveur_tls
    with pytest.raises(requests.exceptions.SSLError) as exc:
        requests.get(url, timeout=5)
    assert ps.erreur_de_verification(exc.value)


def test_seule_l_empreinte_epinglee_est_acceptee(serveur_tls):
    url, empreinte = serveur_tls
    r = ps.session_epinglee(empreinte).get(url, timeout=5, verify=False)
    assert r.content == PDF_A
    autre = hashlib.sha256(b"un autre certificat").hexdigest()
    with pytest.raises(requests.exceptions.SSLError, match="[Ff]ingerprint"):
        ps.session_epinglee(autre).get(url, timeout=5, verify=False)


def test_bout_en_bout_l_epinglage_sur_un_certificat_expire(serveur_tls, monkeypatch):
    monkeypatch.setattr(ps.time, "sleep", lambda s: None)
    url, empreinte = serveur_tls
    contenu, tls = ps.fetch_pdf_tls(url, retries=1, timeout_s=5,
                                    epinglee=ps.session_epinglee(empreinte))
    assert contenu == PDF_A and tls.startswith("epingle:")
    with pytest.raises(ps.FetchError, match="épinglé refusé"):
        ps.fetch_pdf_tls(url, retries=1, timeout_s=5,
                         epinglee=ps.session_epinglee(hashlib.sha256(b"x").hexdigest()))


# --- créneaux et rattrapages (étape 12) ----------------------------------------------------


@pytest.mark.parametrize(("instant", "ouverture"), [
    (datetime(2026, 12, 14, 5, 0, tzinfo=UTC), datetime(2026, 12, 14, 5, 0, tzinfo=UTC)),
    (datetime(2026, 12, 14, 12, 59, tzinfo=UTC), datetime(2026, 12, 14, 5, 0, tzinfo=UTC)),
    (datetime(2026, 12, 14, 13, 17, tzinfo=UTC), datetime(2026, 12, 14, 13, 0, tzinfo=UTC)),
    (datetime(2026, 12, 14, 23, 17, tzinfo=UTC), datetime(2026, 12, 14, 21, 0, tzinfo=UTC)),
    (datetime(2026, 12, 15, 1, 17, tzinfo=UTC), datetime(2026, 12, 14, 21, 0, tzinfo=UTC)),
    (datetime(2027, 1, 1, 4, 59, tzinfo=UTC), datetime(2026, 12, 31, 21, 0, tzinfo=UTC)),
])
def test_creneau_de(instant, ouverture):
    assert ps.creneau_de(instant) == ouverture


def _main_a(tmp_path, monkeypatch, instant, contenu=PDF_A):
    appels = []

    def telecharger(*args, **kwargs):
        appels.append(instant)
        if isinstance(contenu, Exception):
            raise contenu
        return contenu, ps.TLS_VERIFIE

    monkeypatch.setattr(ps, "maintenant", lambda: instant)
    monkeypatch.setattr(ps, "fetch_pdf_tls", telecharger)
    code = ps.main(["--root", str(tmp_path)])
    return code, appels


def test_un_rattrapage_dans_un_creneau_deja_collecte_ne_fait_rien(tmp_path, monkeypatch):
    code, appels = _main_a(tmp_path, monkeypatch, datetime(2026, 12, 14, 5, 40, tzinfo=UTC))
    assert code == 0 and len(appels) == 1
    code, appels = _main_a(tmp_path, monkeypatch, datetime(2026, 12, 14, 7, 30, tzinfo=UTC))
    assert code == 0 and appels == []           # le port n'est pas interrogé
    rows = read_manifest(tmp_path)
    assert len(rows) == 1                       # et aucune ligne n'est écrite
    assert rows[0]["creneau"] == "2026-12-14T05:00:00Z"


def test_un_rattrapage_apres_un_echec_collecte(tmp_path, monkeypatch):
    code, _ = _main_a(tmp_path, monkeypatch, datetime(2026, 12, 14, 13, 20, tzinfo=UTC),
                      contenu=ps.FetchError("HTTP 503"))
    assert code == 1
    code, appels = _main_a(tmp_path, monkeypatch, datetime(2026, 12, 14, 15, 20, tzinfo=UTC))
    assert code == 0 and len(appels) == 1
    rows = read_manifest(tmp_path)
    assert [r["status"] for r in rows] == ["error", "new"]
    assert {r["creneau"] for r in rows} == {"2026-12-14T13:00:00Z"}


def test_une_seule_collecte_reussie_par_creneau_sur_une_journee(tmp_path, monkeypatch):
    """Les neuf exécutions planifiées d'une journée ne donnent que trois collectes."""
    for h in (1, 5, 7, 9, 13, 15, 17, 21, 23):
        _main_a(tmp_path, monkeypatch, datetime(2026, 12, 15, h, 17, tzinfo=UTC))
    rows = read_manifest(tmp_path)
    assert [r["creneau"][11:13] for r in rows] == ["21", "05", "13", "21"]
    assert len({r["creneau"] for r in rows}) == len(rows)


def test_le_cron_du_workflow_suit_les_creneaux():
    texte = (Path(__file__).parents[1] / ".github/workflows/scrape.yml").read_text(
        encoding="utf-8")
    crons = re.findall(r'cron: "(\d+) ([\d,]+) \* \* \*"', texte)
    assert crons, "aucune ligne cron lue"
    principal = [int(h) for h in crons[0][1].split(",")]
    assert tuple(principal) == ps.CRENEAUX_UTC
    heures = [int(h) for _, hs in crons for h in hs.split(",")]
    assert len(heures) == len(set(heures))      # aucune exécution en double
    assert all(m != "0" for m, _ in crons)      # jamais à l'heure pile
    # chaque créneau reçoit le même nombre d'exécutions
    par_creneau = {}
    for h in heures:
        o = ps.creneau_de(datetime(2026, 12, 15, h, 17, tzinfo=UTC)).hour
        par_creneau[o] = par_creneau.get(o, 0) + 1
    assert set(par_creneau) == set(ps.CRENEAUX_UTC)
    assert len(set(par_creneau.values())) == 1
