from datetime import date, datetime, time, timedelta

import streamlit as st

from metier.accueil import heure_lisible
from metier.creneaux import DUREES, email_valide
from textes import date_longue
from ui import design
from ui.commun import FORMAT_DATE
from ui.contexte import Vue
from ui.vues_partagees import VuesPartagees


OBJETS_RDV = ["Point d'avancement", "Choix des prestataires", "Visite de salle", "Budget et devis", "Autre question"]

CLE_DEMANDE = "demande_rdv"

CLE_RESERVE = "rdv_reserve"


def moment_lisible(moment):
    return f"{date_longue(moment)} à {heure_lisible(moment)}"


class VueRendezVous(Vue):
    def reserver(self, debut, demande):
        try:
            with st.spinner("AURORE réserve le créneau et prévient votre organisateur…"):
                rdv = self.ctx.outils.secretariat.reserver(debut, demande["objet"], demande["email"], demande["duree"])
        except Exception as erreur:
            st.session_state[CLE_DEMANDE] = {**demande, "erreur": f"La réservation n'a pas abouti : {erreur}."}
        else:
            st.session_state.pop(CLE_DEMANDE, None)
            st.session_state[CLE_RESERVE] = rdv["message"]


    def verifier(self, demande):
        with st.spinner("AURORE regarde l'agenda de votre organisateur…"):
            verification = self.ctx.outils.secretariat.verifier(demande["debut"], demande["duree"])

        if verification["libre"]:
            self.reserver(demande["debut"], demande)
        else:
            st.session_state[CLE_DEMANDE] = {**demande, **verification}


    def afficher_formulaire(self):
        email_fiche = self.ctx.fiche_evenement.donnees.get("email") or ""

        with st.form("form_demande_rdv"):
            objet = st.selectbox("Objet du rendez-vous", OBJETS_RDV)
            jour_col, heure_col, duree_col = st.columns(3)
            jour = jour_col.date_input("Date", value=date.today() + timedelta(days=1), min_value=date.today(), format=FORMAT_DATE)
            heure = heure_col.time_input("Heure", value=time(17, 0), step=timedelta(minutes=30))
            duree = duree_col.selectbox("Durée", DUREES, index=1, format_func=lambda minutes: f"{minutes} min")
            email = st.text_input("Votre e-mail, pour recevoir l'invitation", value=email_fiche)

            if not st.form_submit_button("Vérifier et réserver", icon=":material/event_available:", type="primary"):
                return

        if not email_valide(email):
            st.error("Indiquez une adresse e-mail valide : l'invitation y sera envoyée.", icon=":material/warning:")
            return

        st.session_state.pop(CLE_RESERVE, None)
        self.verifier({"objet": objet, "debut": datetime.combine(jour, heure), "duree": duree, "email": email.strip()})
        st.rerun()


    def afficher_reponse(self):
        if message := st.session_state.get(CLE_RESERVE):
            design.bandeau("rdv-reserve", "ok", "C'est réservé :", message, "event_available")

        demande = st.session_state.get(CLE_DEMANDE)

        if not demande:
            return

        if demande.get("erreur"):
            design.bandeau("rdv-erreur", "danger", "Pas de réservation :", demande["erreur"], "error")
            return

        detail = f"{moment_lisible(demande['debut'])} n'est pas possible : {demande['raison']}."

        if not demande["propositions"]:
            design.bandeau("rdv-indisponible", "attention", "Indisponible :", detail + " Aucun autre créneau libre n'a été trouvé.", "event_busy")
            return

        design.bandeau("rdv-indisponible", "attention", "Indisponible :", detail + " Voici les créneaux libres les plus proches.", "event_busy")

        with st.container(key="rdv-propositions", horizontal=True):
            for numero, moment in enumerate(demande["propositions"]):
                if st.button(moment_lisible(moment), key=f"proposition_rdv_{numero}", icon=":material/schedule:"):
                    self.reserver(moment, demande)
                    st.rerun()


    def afficher_rendez_vous(self):
        with st.container(key="partage-rendez-vous"):
            design.grand_titre(
                "Prendre rendez-vous", intro="Choisissez un moment : AURORE vérifie que votre organisateur est libre, puis vous envoie l'invitation."
            )
            self.afficher_formulaire()
            self.afficher_reponse()
            design.titre_section("Vos prochains rendez-vous")

            with design.carte("prochains-rdvs"):
                VuesPartagees(self.ctx).afficher_prochains_rdvs()
