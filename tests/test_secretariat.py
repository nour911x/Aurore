from datetime import datetime

import pytest

from donnees.fiche_evenement import FicheEvenement
from donnees.stockage import Emplacement
from llm import google_agenda
from llm.secretariat import MAX_DEMANDES, Secretariat
from metier.agenda import Agenda


LUNDI_MATIN = datetime(2026, 12, 7, 8, 0)

MARDI_10H = datetime(2026, 12, 8, 10, 0)


@pytest.fixture
def agenda(tmp_path):
    return Agenda(Emplacement(tmp_path, "commun", "agenda"), "lea")


@pytest.fixture
def secretariat(tmp_path, agenda):
    fiche = FicheEvenement(Emplacement(tmp_path, "lea", "fiche"))
    fiche.donnees.update({"noms": "Léa et Tom", "email": "lea@exemple.fr", "budget": 20000})

    return Secretariat(agenda, fiche, avec_google=False)


def rdv_d_un_autre_client(agenda, titre="Visite du château", debut=MARDI_10H):
    agenda.pour_dossier("tom")
    agenda.ajouter_rdv(titre, debut.isoformat(), 60, "Château", "Tom")
    agenda.pour_dossier("lea")


def test_un_creneau_pris_par_un_autre_client_est_refuse_sans_dire_lequel(secretariat, agenda):
    rdv_d_un_autre_client(agenda)

    verification = secretariat.verifier(MARDI_10H, 60, LUNDI_MATIN)

    assert verification["libre"] is False
    assert "déjà pris" in verification["raison"]
    assert verification["propositions"][0] == datetime(2026, 12, 8, 11, 0)
    assert "château" not in str(verification).lower()


def test_un_creneau_libre_est_reserve_dans_l_agenda_d_aurore(secretariat, agenda):
    rdv = secretariat.reserver(MARDI_10H, "Point d'avancement", maintenant=LUNDI_MATIN)

    assert rdv["origine"] == "client"
    assert rdv["avec"] == "Léa et Tom"
    assert rdv["confirme"] is True
    assert rdv["meet"] == ""
    assert "agenda de votre organisateur" in rdv["message"]
    assert [enregistre["titre"] for enregistre in agenda.rdvs] == ["Point d'avancement"]


def test_un_creneau_pris_ne_peut_pas_etre_reserve(secretariat, agenda):
    rdv_d_un_autre_client(agenda)

    with pytest.raises(ValueError, match="déjà pris"):
        secretariat.reserver(MARDI_10H, "Point", maintenant=LUNDI_MATIN)


def test_sans_email_valide_rien_n_est_reserve(secretariat, agenda):
    secretariat.fiche_evenement.donnees["email"] = None

    with pytest.raises(ValueError, match="e-mail"):
        secretariat.reserver(MARDI_10H, "Point", maintenant=LUNDI_MATIN)

    assert agenda.rdvs == []


def test_le_client_ne_peut_pas_remplir_l_agenda(secretariat):
    for heure in range(MAX_DEMANDES):
        secretariat.reserver(MARDI_10H.replace(hour=10 + heure), "Point", maintenant=LUNDI_MATIN)

    with pytest.raises(ValueError, match=f"{MAX_DEMANDES} rendez-vous"):
        secretariat.reserver(MARDI_10H.replace(hour=16), "Point", maintenant=LUNDI_MATIN)


def test_avec_google_l_invitation_part_avec_un_lien_meet(tmp_path, agenda, monkeypatch):
    invitations = []
    monkeypatch.setenv("AURORE_EMAIL_ORGANISATEUR", "agence@exemple.fr")
    monkeypatch.setattr(google_agenda, "occupations", lambda debut, fin: [(datetime(2026, 12, 8, 15, 0), datetime(2026, 12, 8, 16, 0))])

    def inviter(titre, debut, duree_minutes, invites, description):
        invitations.append({"titre": titre, "invites": invites, "description": description})
        return {"id": "evt-1", "meet": "https://meet.google.com/abc-defg-hij"}

    monkeypatch.setattr(google_agenda, "inviter", inviter)
    fiche = FicheEvenement(Emplacement(tmp_path, "lea", "fiche"))
    fiche.donnees.update({"noms": "Léa et Tom", "email": "lea@exemple.fr", "budget": 20000})
    secretariat = Secretariat(agenda, fiche, avec_google=True)

    assert secretariat.verifier(datetime(2026, 12, 8, 15, 30), 30, LUNDI_MATIN)["libre"] is False

    rdv = secretariat.reserver(MARDI_10H, "Choix des prestataires", "tom@exemple.fr", 60, LUNDI_MATIN)
    invitation = invitations[0]

    assert invitation["titre"] == "Choix des prestataires · Léa et Tom"
    assert invitation["invites"] == ["tom@exemple.fr", "agence@exemple.fr"]
    assert "20000" not in invitation["description"]
    assert rdv["google_id"] == "evt-1"
    assert rdv["lieu"] == "Visio Google Meet"
    assert "lien de la visio" in rdv["message"]
