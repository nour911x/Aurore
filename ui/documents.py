from html import escape

import streamlit as st

from metier.devis import date_lisible
from ui import design
from ui.contexte import Vue


TYPES_DOCUMENT = ["pdf", "txt", "md"]


def document_html(document):
    return (
        f'<div class="document">{design.symbole_html("description")}<div>'
        f'<p class="document-nom">{escape(document["nom"])}</p>'
        f'<p class="document-detail">ajouté le {escape(date_lisible(document["date"]))}</p></div></div>'
    )


class VueDocuments(Vue):
    def afficher_import_document(self):
        with st.form("form_document", clear_on_submit=True):
            fichier = st.file_uploader("Ajouter un contrat, un devis ou des conditions (PDF, TXT ou MD)", type=TYPES_DOCUMENT)

            if not st.form_submit_button("Ajouter au dossier", icon=":material/upload_file:", type="primary") or not fichier:
                return

            try:
                self.ctx.documents.ajouter(self.ctx.documents.nouvel_id(), fichier.name, fichier.getvalue())
            except ValueError as erreur:
                st.error(str(erreur), icon=":material/error:")
            else:
                st.success(f"« {fichier.name} » est ajouté au dossier.", icon=":material/check_circle:")


    def afficher_liste_documents(self):
        if not self.ctx.documents.documents:
            design.vide("Ajoutez un contrat ou un devis pour le garder avec le dossier.", "Aucun document pour l'instant")
            return

        with design.carte("documents"):
            for document in self.ctx.documents.documents:
                with design.ligne(f"document-{document['id']}"):
                    design.afficher_html(document_html(document))

                    if st.button("Supprimer", icon=":material/delete:", type="tertiary", key=f"suppr_document_{document['id']}"):
                        self.ctx.documents.supprimer(document["id"])
                        st.rerun()


    def afficher_documents(self):
        design.afficher_html(
            '<p class="docs-intro ciel-masque">Les contrats, devis et conditions de ce dossier, rangés au même endroit.</p>'
        )
        self.afficher_import_document()
        design.titre_section("Documents du dossier")
        self.afficher_liste_documents()
