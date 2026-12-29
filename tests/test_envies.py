import smtplib
from datetime import datetime

import pytest
from PIL import Image

from donnees.stockage import Emplacement
from llm import courriel
from llm.envies import AgentNotification, AgentStyle, AtelierEnvies
from metier.envies import AIME, AIME_PAS, COTE_PHOTO, MAX_PHOTOS, EnviesClient, lien_pinterest_valide
from metier.inspiration import ELEMENTS_MOODBOARD
from tests.test_images import FausseBanque, image_png, resultat


STYLE = {
    "titre": "Bohème terracotta",
    "ambiance": "Chaleureux et naturel.",
    "couleurs": [{"nom": "Terracotta", "hex": "#C0623C"}],
    "mots_cles": ["bohème"],
    "recherches_images": {"Fleurs": ["boho bouquet"], "Décoration": ["boho arch"]}
}


class FausseFiche:
    donnees = {"noms": "Léa et Tom", "type_evenement": "Mariage"}


class FauxAgent:
    def __init__(self, style=None):
        self.style = STYLE if style is None else style
        self.images = []

    def lire_style(self, images, elements, type_evenement):
        self.images = images
        assert elements == ELEMENTS_MOODBOARD
        return self.style


@pytest.fixture
def envies(tmp_path):
    return EnviesClient(Emplacement(tmp_path, "dossier", "envies_data"), tmp_path / "envies")


def banque():
    return FausseBanque({
        "boho bouquet": [resultat(1), resultat(2, "Ben")],
        "boho arch": [resultat(3), resultat(4, "Ben")]
    })


@pytest.mark.parametrize(("lien", "valide"), [
    ("https://www.pinterest.fr/lea/mariage-boheme/", True),
    ("https://pin.it/3xYz", True),
    ("https://pinterest.com/pin/123/", True),
    ("http://www.pinterest.fr/lea/", False),
    ("https://www.pinterest.fr.pirate.com/", False),
    ("https://exemple.org/pinterest", False)
])
def test_seuls_les_liens_pinterest_sont_acceptes(lien, valide):
    assert lien_pinterest_valide(lien) is valide


def test_une_photo_illisible_est_refusee(envies):
    assert not envies.ajouter_photo(b"pas une image")
    assert envies.photos == []


def test_les_photos_sont_reduites_et_limitees(envies):
    for _ in range(MAX_PHOTOS):
        assert envies.ajouter_photo(image_png(2000))

    assert not envies.ajouter_photo(image_png())

    with Image.open(envies.dossier_photos / envies.photos[0]) as photo:
        assert max(photo.size) == COTE_PHOTO

    relues = EnviesClient(envies.emplacement, envies.dossier)
    envies.retirer_photo(relues.photos[0])

    assert len(relues.photos) == MAX_PHOTOS
    assert len(envies.lire_photos()) == MAX_PHOTOS - 1


def test_un_lien_qui_n_est_pas_pinterest_est_refuse(envies):
    envies.definir_lien("https://pin.it/abc")

    with pytest.raises(ValueError, match="Pinterest"):
        envies.definir_lien("https://exemple.org")

    assert envies.donnees["lien_pinterest"] == "https://pin.it/abc"


def test_l_analyse_lit_les_photos_puis_propose_une_vraie_photo_par_element(envies):
    for _ in range(MAX_PHOTOS):
        envies.ajouter_photo(image_png())

    agent = FauxAgent()
    propositions = AtelierEnvies(envies, agent, FausseFiche(), banque()).analyser()

    assert len(agent.images) == 4
    assert envies.style["titre"] == "Bohème terracotta"
    assert {image["element"] for image in propositions} == {"Fleurs", "Décoration"}
    assert all((envies.dossier_propositions / image["fichier"]).is_file() for image in propositions)


def test_sans_photo_ou_sans_style_lisible_l_analyse_s_arrete(envies):
    with pytest.raises(ValueError, match="photo"):
        AgentStyle(FauxAgent()).lire([], "Mariage")

    with pytest.raises(ValueError, match="style"):
        AgentStyle(FauxAgent({})).lire([image_png()], "Mariage")


def test_les_photos_deja_notees_ne_reviennent_pas(envies):
    envies.definir_style(STYLE)
    atelier = AtelierEnvies(envies, FauxAgent(), FausseFiche(), banque())
    premieres = atelier.proposer()

    for image in premieres:
        envies.noter(image, AIME_PAS)

    suivantes = atelier.proposer()

    assert suivantes and not {image["url"] for image in premieres} & {image["url"] for image in suivantes}
    assert envies.page == 2


def test_une_photo_aimee_est_gardee_meme_apres_d_autres_propositions(envies):
    envies.definir_style(STYLE)
    atelier = AtelierEnvies(envies, FauxAgent(), FausseFiche(), banque())
    aimee = atelier.proposer()[0]
    envies.noter(aimee, AIME)
    atelier.proposer()

    assert envies.avis(aimee) == AIME
    assert envies.lire_aimee(envies.notees(AIME)[0])

    with pytest.raises(ValueError):
        envies.noter(aimee, "bof")


def test_l_envoi_previent_l_organisateur_dans_aurore_sans_serveur_mail(envies, monkeypatch):
    monkeypatch.delenv("AURORE_SMTP_HOTE", raising=False)
    message = AgentNotification(envies, FausseFiche()).prevenir()

    assert "retrouve dans AURORE" in message
    assert envies.a_voir

    envies.marquer_vu()
    assert not EnviesClient(envies.emplacement, envies.dossier).a_voir


def test_l_e_mail_resume_les_envies_avec_les_photos_en_piece_jointe(envies, monkeypatch):
    for variable, valeur in {
        "AURORE_EMAIL_ORGANISATEUR": "agence@exemple.fr", "AURORE_SMTP_HOTE": "smtp.exemple.fr",
        "AURORE_SMTP_UTILISATEUR": "aurore@exemple.fr", "AURORE_SMTP_MOT_DE_PASSE": "secret"
    }.items():
        monkeypatch.setenv(variable, valeur)

    envois = []
    monkeypatch.setattr(courriel, "envoyer", lambda *arguments: envois.append(arguments))
    envies.ajouter_photo(image_png())
    envies.definir_lien("https://pin.it/abc")
    envies.definir_style(STYLE)
    atelier = AtelierEnvies(envies, FauxAgent(), FausseFiche(), banque())
    envies.noter(atelier.proposer()[0], AIME)

    message = atelier.envoyer()
    destinataire, sujet, texte, pieces = envois[0]

    assert "par e-mail" in message
    assert destinataire == "agence@exemple.fr"
    assert "Léa et Tom" in sujet
    assert "Bohème terracotta" in texte and "https://pin.it/abc" in texte and "Propositions aimées : 1" in texte
    assert [nom for nom, _ in pieces] == ["inspiration-1.jpg", "aimee-1.jpg"]


def test_si_l_e_mail_echoue_les_envies_restent_dans_aurore(envies, monkeypatch):
    for variable in ("AURORE_EMAIL_ORGANISATEUR", "AURORE_SMTP_HOTE", "AURORE_SMTP_UTILISATEUR", "AURORE_SMTP_MOT_DE_PASSE"):
        monkeypatch.setenv(variable, "x")

    def panne(*arguments):
        raise smtplib.SMTPAuthenticationError(535, b"refus")

    monkeypatch.setattr(courriel, "envoyer", panne)

    assert "pas parti" in AgentNotification(envies, FausseFiche()).prevenir()
    assert envies.a_voir


def test_le_courriel_passe_par_starttls(monkeypatch):
    serveur = {"AURORE_SMTP_HOTE": "smtp.exemple.fr", "AURORE_SMTP_UTILISATEUR": "aurore@exemple.fr", "AURORE_SMTP_MOT_DE_PASSE": "secret"}

    for variable, valeur in serveur.items():
        monkeypatch.setenv(variable, valeur)

    monkeypatch.delenv("AURORE_SMTP_PORT", raising=False)
    appels = []

    class FauxServeur:
        def __init__(self, hote, port, timeout):
            appels.append(("connexion", hote, port))

        def __enter__(self):
            return self

        def __exit__(self, *erreur):
            return False

        def starttls(self):
            appels.append(("starttls",))

        def login(self, utilisateur, mot_de_passe):
            appels.append(("login", utilisateur))

        def send_message(self, message):
            appels.append(("envoi", message["To"], len(list(message.iter_attachments()))))

    monkeypatch.setattr(smtplib, "SMTP", FauxServeur)
    courriel.envoyer("agence@exemple.fr", "Sujet", "Texte", [("photo.jpg", b"jpeg")])

    assert courriel.configure()
    assert appels == [("connexion", "smtp.exemple.fr", 587), ("starttls",), ("login", "aurore@exemple.fr"), ("envoi", "agence@exemple.fr", 1)]


def test_l_envoi_est_date(envies):
    envies.envoyer(datetime(2026, 12, 29, 15, 30))

    assert envies.donnees["envoi"] == "2026-12-29T15:30"
