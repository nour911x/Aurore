import smtplib

from config.evenements import libelle_evenement
from llm import courriel
from llm.agent import preparer_image
from llm.secretariat import adresse_organisateur
from metier.envies import AIME, AIME_PAS
from metier.images import ImagesMoodboard
from metier.inspiration import ELEMENTS_MOODBOARD
from textes import noms_clients


MAX_PHOTOS_ANALYSE = 4

CANDIDATES_PAR_ELEMENT = 2


class AgentStyle:
    """Lit les photos du client avec le modèle de vision et en tire un style, des couleurs et des recherches d'images."""

    def __init__(self, agent):
        self.agent = agent

    def lire(self, photos, type_evenement):
        if not photos:
            raise ValueError("Ajoutez au moins une photo d'inspiration")

        images = [preparer_image(photo) for photo in photos[:MAX_PHOTOS_ANALYSE]]
        style = self.agent.lire_style(images, ELEMENTS_MOODBOARD, type_evenement)

        if not style.get("titre"):
            raise ValueError("AURORE n'a pas réussi à lire votre style : réessayez dans un instant")

        return style


class AgentPropositions:
    """Cherche de vraies photos libres de droits (Openverse), une par élément, sans reproposer ce que le client a déjà vu."""

    def __init__(self, envies, banque=None):
        self.envies = envies
        self.banque = banque

    def proposer(self):
        page = self.envies.page + 1
        stock = ImagesMoodboard(self.envies.dossier_propositions, self.banque)
        trouvees = stock.composer(self.envies.style, page, CANDIDATES_PAR_ELEMENT)
        deja_vues = self.envies.deja_vues()
        propositions = []

        for element, images in trouvees.items():
            nouvelles = [image for image in images if image["url"] not in deja_vues]
            propositions += [{**image, "element": element} for image in nouvelles[:1]]

        self.envies.definir_propositions(propositions, page)

        return propositions


class AgentNotification:
    """Résume les envies du client pour l'organisateur et les lui envoie par e-mail quand un serveur SMTP est configuré."""

    def __init__(self, envies, fiche_evenement):
        self.envies = envies
        self.fiche_evenement = fiche_evenement

    def recapitulatif(self):
        noms = noms_clients(self.fiche_evenement.donnees)
        style = self.envies.style
        aimees = self.envies.notees(AIME)
        lignes = [f"{noms} ont déposé leurs envies pour le moodboard dans leur espace AURORE.", ""]

        if style:
            lignes += [f"Style repéré : {style['titre']}", style["ambiance"]]
            lignes.append("Couleurs : " + ", ".join(couleur["nom"] for couleur in style["couleurs"]))

        if self.envies.donnees["lien_pinterest"]:
            lignes.append(f"Tableau Pinterest : {self.envies.donnees['lien_pinterest']}")

        lignes += ["", f"Photos déposées : {len(self.envies.photos)}", f"Propositions aimées : {len(aimees)}"]
        lignes += [f"- {image['element']} : « {image['titre']} » par {image['auteur']}, {image['licence']} {image['source']}".rstrip() for image in aimees]
        lignes += [f"Propositions écartées : {len(self.envies.notees(AIME_PAS))}", "", "Tout est dans AURORE, onglet Inspiration › Moodboard."]

        return "\n".join(lignes)

    def pieces_jointes(self):
        photos = [(f"inspiration-{rang}.jpg", contenu) for rang, contenu in enumerate(self.envies.lire_photos(), start=1)]
        aimees = [(f"aimee-{rang}.jpg", contenu) for rang, image in enumerate(self.envies.notees(AIME), start=1) if (contenu := self.envies.lire_aimee(image))]

        return photos + aimees

    def prevenir(self):
        self.envies.envoyer()
        destinataire = adresse_organisateur()

        if not (destinataire and courriel.configure()):
            return "Vos envies sont transmises : votre organisateur les retrouve dans AURORE."

        sujet = f"Nouvelles envies de {noms_clients(self.fiche_evenement.donnees)} pour leur moodboard"

        try:
            courriel.envoyer(destinataire, sujet, self.recapitulatif(), self.pieces_jointes())
        except (smtplib.SMTPException, OSError):
            return "Vos envies sont transmises dans AURORE, mais l'e-mail n'est pas parti : votre organisateur les verra en se connectant."

        return "Vos envies sont transmises : votre organisateur vient de les recevoir par e-mail."


class AtelierEnvies:
    """Les trois agents du moodboard client : style, propositions, notification."""

    def __init__(self, envies, agent, fiche_evenement, banque=None):
        self.envies = envies
        self.fiche_evenement = fiche_evenement
        self.style = AgentStyle(agent)
        self.propositions = AgentPropositions(envies, banque)
        self.notification = AgentNotification(envies, fiche_evenement)

    def analyser(self):
        style = self.style.lire(self.envies.lire_photos(), libelle_evenement(self.fiche_evenement.donnees))
        self.envies.definir_style(style)
        self.envies.definir_propositions([], 0)

        return self.propositions.proposer()

    def proposer(self):
        return self.propositions.proposer()

    def envoyer(self):
        return self.notification.prevenir()
