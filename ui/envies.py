import streamlit as st

from llm.envies import AtelierEnvies
from metier.envies import AIME, AIME_PAS, MAX_PHOTOS
from metier.images import ImagesMoodboard
from textes import pluriel
from ui import design
from ui.contexte import Vue
from ui.inspiration import credit_html, moodboard_html


COLONNES = 3

CLE_ENVOI = "envies_envoyees"


class VueEnvies(Vue):
    @property
    def atelier(self):
        return AtelierEnvies(self.ctx.envies, self.ctx.agent, self.ctx.fiche_evenement)


    def lancer(self, action, attente):
        try:
            with st.spinner(attente):
                action()
        except ValueError as erreur:
            st.error(f"{erreur}.", icon=":material/warning:")
            return False

        return True


    def afficher_depot(self):
        envies = self.ctx.envies

        with st.form("form_envies", clear_on_submit=True):
            fichiers = st.file_uploader(
                f"Vos photos d'inspiration ({MAX_PHOTOS} au plus) : captures Pinterest ou Instagram, photos d'événements que vous aimez",
                type=["jpg", "jpeg", "png", "webp"], accept_multiple_files=True
            )
            lien = st.text_input("Lien de votre tableau Pinterest (facultatif)", value=envies.donnees["lien_pinterest"])

            if not st.form_submit_button("Enregistrer", icon=":material/upload:"):
                return

        refusees = sum(not envies.ajouter_photo(fichier.getvalue()) for fichier in fichiers or [])

        try:
            envies.definir_lien(lien)
        except ValueError as erreur:
            st.error(f"{erreur}.", icon=":material/link_off:")

        if refusees:
            st.warning(f"{pluriel(refusees, 'photo non ajoutée', 'photos non ajoutées')} : illisible ou au-delà de {MAX_PHOTOS}.", icon=":material/warning:")


    def afficher_photos(self):
        envies = self.ctx.envies

        if not envies.photos:
            design.vide("Ajoutez quelques photos qui vous plaisent : AURORE en tire votre style.", "Aucune photo pour l'instant")
            return

        for colonne, fichier in zip(st.columns(MAX_PHOTOS), envies.photos, strict=False):
            chemin = envies.dossier_photos / fichier

            if chemin.is_file():
                colonne.image(chemin.read_bytes(), width="stretch")

            if colonne.button("Retirer", key=f"retirer_envie_{fichier}", icon=":material/delete:", type="tertiary"):
                envies.retirer_photo(fichier)
                st.rerun()

        analyser = st.button("Analyser notre style", icon=":material/auto_awesome:", type="primary")

        if analyser and self.lancer(self.atelier.analyser, "AURORE regarde vos photos et cherche des propositions…"):
            st.rerun()


    def afficher_proposition(self, image, colonne):
        envies = self.ctx.envies
        contenu = ImagesMoodboard(envies.dossier_propositions).lire(image)
        avis = envies.avis(image)

        with colonne:
            if contenu:
                st.image(contenu, width="stretch")

            design.afficher_html(design.titre_carte_html(image["element"]) + credit_html(image))

            with st.container(horizontal=True):
                for valeur, libelle, symbole in ((AIME, "J'aime", "favorite"), (AIME_PAS, "Je n'aime pas", "thumb_down")):
                    if st.button(
                        libelle, key=f"avis_{valeur}_{image['fichier']}", icon=f":material/{symbole}:",
                        type="primary" if avis == valeur else "secondary"
                    ):
                        envies.noter(image, valeur)
                        st.rerun()


    def afficher_propositions(self):
        envies = self.ctx.envies

        if envies.propositions:
            for rang in range(0, len(envies.propositions), COLONNES):
                for colonne, image in zip(st.columns(COLONNES), envies.propositions[rang:rang + COLONNES], strict=False):
                    self.afficher_proposition(image, colonne)
        else:
            design.vide("Aucune nouvelle photo trouvée : vérifiez la connexion internet, puis relancez.")

        if st.button("Autres propositions", icon=":material/refresh:"):
            self.lancer(self.atelier.proposer, "AURORE cherche d'autres photos…")
            st.rerun()


    def afficher_envoi(self):
        envies = self.ctx.envies
        aimees, ecartees = len(envies.notees(AIME)), len(envies.notees(AIME_PAS))
        design.afficher_html(
            f"<p>{pluriel(aimees, 'photo aimée', 'photos aimées')}, {pluriel(ecartees, 'photo écartée', 'photos écartées')}.</p>"
        )

        if message := st.session_state.get(CLE_ENVOI):
            design.bandeau("envies-envoyees", "ok", "C'est envoyé :", message, "mark_email_read")

        if st.button("Envoyer à notre organisateur", icon=":material/send:", type="primary"):
            with st.spinner("AURORE prévient votre organisateur…"):
                st.session_state[CLE_ENVOI] = self.atelier.envoyer()

            st.rerun()


    def afficher_envies(self):
        with st.container(key="partage-envies"):
            design.grand_titre(
                "Vos envies",
                intro=(
                    "Déposez vos inspirations : AURORE en tire votre style, puis vous propose de vraies photos, libres de droits "
                    "et jamais générées par IA. Dites ce que vous aimez, votre organisateur reçoit le tout."
                )
            )
            design.titre_section("Vos inspirations")

            with design.carte("envies-depot"):
                self.afficher_depot()
                self.afficher_photos()

            style = self.ctx.envies.style

            if not style:
                return

            design.titre_section("Votre style")

            with design.carte("envies-style"):
                design.afficher_html(moodboard_html(style))

            design.titre_section("Nos propositions")
            self.afficher_propositions()
            design.titre_section("Votre avis à votre organisateur")

            with design.carte("envies-envoi"):
                self.afficher_envoi()
