import os
import smtplib
from email.message import EmailMessage


PORT_PAR_DEFAUT = 587

DELAI_ENVOI = 20

VARIABLES = ("AURORE_SMTP_HOTE", "AURORE_SMTP_UTILISATEUR", "AURORE_SMTP_MOT_DE_PASSE")


def configure():
    return all(os.environ.get(variable) for variable in VARIABLES)


def message(destinataire, sujet, texte, images=()):
    courriel = EmailMessage()
    courriel["From"] = os.environ.get("AURORE_SMTP_UTILISATEUR", "")
    courriel["To"] = destinataire
    courriel["Subject"] = sujet
    courriel.set_content(texte)

    for nom, contenu in images:
        courriel.add_attachment(contenu, maintype="image", subtype="jpeg", filename=nom)

    return courriel


def envoyer(destinataire, sujet, texte, images=()):
    """Envoie par le serveur SMTP du fichier .env, en STARTTLS ; le mot de passe n'est jamais écrit dans le code."""
    hote, utilisateur, mot_de_passe = (os.environ[variable] for variable in VARIABLES)
    port = int(os.environ.get("AURORE_SMTP_PORT") or PORT_PAR_DEFAUT)

    with smtplib.SMTP(hote, port, timeout=DELAI_ENVOI) as serveur:
        serveur.starttls()
        serveur.login(utilisateur, mot_de_passe)
        serveur.send_message(message(destinataire, sujet, texte, images))
