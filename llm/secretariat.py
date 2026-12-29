import os
from datetime import datetime, timedelta

from llm import google_agenda
from metier.agenda import bornes
from metier.creneaux import HORIZON, chevauche, duree_valide, email_valide, propositions, raison_refus
from textes import noms_clients


MAX_DEMANDES = 3
TYPE_RDV_CLIENT = "Réunion"
LIEU_VISIO = "Visio Google Meet"
LIEU_A_PRECISER = "Lieu à préciser par l'organisateur"


def adresse_organisateur():
    return os.environ.get("AURORE_EMAIL_ORGANISATEUR", "").strip()


class AgentDisponibilites:
    """Sait quand l'organisateur est pris, dans AURORE (tous ses clients) et dans Google Agenda, sans jamais dire avec qui."""

    def __init__(self, agenda, avec_google):
        self.agenda = agenda
        self.avec_google = avec_google

    def occupations(self, maintenant):
        prises = [bornes(rdv) for rdv in self.agenda.tous]

        if self.avec_google:
            prises += google_agenda.occupations(maintenant, maintenant + HORIZON)

        return prises

    def verifier(self, debut, duree_minutes, maintenant):
        raison = raison_refus(debut, duree_minutes, maintenant)
        occupations = self.occupations(maintenant)
        pris = chevauche(debut, debut + timedelta(minutes=duree_minutes), occupations)
        libre = raison is None and not pris

        return {
            "libre": libre,
            "raison": "" if libre else raison or "l'organisateur est déjà pris à ce moment-là",
            "propositions": [] if libre else propositions(debut, duree_minutes, occupations, maintenant)
        }


class AgentReservation:
    """Pose le rendez-vous : dans Google Agenda avec un lien Meet quand Google est branché, et toujours dans l'agenda d'AURORE."""

    def __init__(self, agenda, avec_google):
        self.agenda = agenda
        self.avec_google = avec_google

    def reserver(self, debut, duree_minutes, objet, noms, invitation):
        reponse = {"id": "", "meet": ""}

        if self.avec_google:
            reponse = google_agenda.inviter(f"{objet} · {noms}", debut, duree_minutes, invitation["invites"], invitation["description"])

        conflit = self.agenda.ajouter_rdv(objet, debut.isoformat(), duree_minutes, LIEU_VISIO if reponse["meet"] else LIEU_A_PRECISER, noms, TYPE_RDV_CLIENT)

        if conflit:
            raise ValueError("ce créneau vient d'être pris, choisissez-en un autre")

        rdv = self.agenda.trouver(objet, debut.isoformat(), self.agenda.dossier_id)
        rdv.update({"origine": "client", "confirme": True, "google_id": reponse["id"], "meet": reponse["meet"]})
        self.agenda.sauvegarder()

        return rdv


class AgentNotification:
    """Décide qui est prévenu et avec quel texte. L'invitation est lue par le client : elle ne contient rien d'interne au dossier."""

    @staticmethod
    def invitation(objet, noms, email_client):
        return {
            "invites": [email_client, adresse_organisateur()],
            "description": f"Rendez-vous pris par {noms} depuis leur espace AURORE.\nObjet : {objet}."
        }

    @staticmethod
    def confirmation(rdv, email_client, avec_google):
        if rdv["meet"]:
            return f"Rendez-vous réservé. L'invitation et le lien de la visio partent sur {email_client} ; l'organisateur est prévenu."

        if avec_google:
            return f"Rendez-vous réservé. L'invitation part sur {email_client} ; l'organisateur est prévenu."

        return "Rendez-vous réservé dans l'agenda de votre organisateur."


class Secretariat:
    """Le client demande un créneau : les trois agents vérifient, réservent puis préviennent, chacun à son tour."""

    def __init__(self, agenda, fiche_evenement, avec_google):
        self.agenda = agenda
        self.fiche_evenement = fiche_evenement
        self.avec_google = avec_google
        self.disponibilites = AgentDisponibilites(agenda, avec_google)
        self.reservation = AgentReservation(agenda, avec_google)
        self.notification = AgentNotification()

    def demandes_a_venir(self, maintenant):
        return [rdv for rdv in self.agenda.rdvs if rdv.get("origine") == "client" and bornes(rdv)[0] >= maintenant]

    def verifier(self, debut, duree_minutes=60, maintenant=None):
        return self.disponibilites.verifier(debut, duree_valide(duree_minutes), maintenant or datetime.now())

    def reserver(self, debut, objet, email="", duree_minutes=60, maintenant=None):
        maintenant = maintenant or datetime.now()
        duree_minutes = duree_valide(duree_minutes)
        email = (email or self.fiche_evenement.donnees.get("email") or "").strip()
        objet = (objet or "").strip() or "Point avec l'organisateur"

        if not email_valide(email):
            raise ValueError("il faut une adresse e-mail valide pour envoyer l'invitation")

        if len(self.demandes_a_venir(maintenant)) >= MAX_DEMANDES:
            raise ValueError(f"vous avez déjà {MAX_DEMANDES} rendez-vous à venir : écrivez à votre organisateur pour en ajouter")

        verification = self.disponibilites.verifier(debut, duree_minutes, maintenant)

        if not verification["libre"]:
            raise ValueError(verification["raison"])

        noms = noms_clients(self.fiche_evenement.donnees)
        rdv = self.reservation.reserver(debut, duree_minutes, objet, noms, self.notification.invitation(objet, noms, email))

        return {**rdv, "message": self.notification.confirmation(rdv, email, self.avec_google)}
