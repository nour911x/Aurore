from groq import APIError

from metier.decor import OPTIONS_DECOR, decor_d_apres_les_mots, decor_valide
from metier.inspiration import couleur_valide
from metier.salle import COULEURS_PAR_DEFAUT


class AgentDecorateur:
    """Choisit l'habillage de la salle d'après le style du client : l'IA propose, le code ne garde que des options connues."""

    def __init__(self, agent):
        self.agent = agent

    @staticmethod
    def couleurs(reponse, style):
        palette = [couleur["hex"] for couleur in style.get("couleurs", [])]
        par_defaut = {"nappe": COULEURS_PAR_DEFAUT["nappe"], "accent": palette[0] if palette else COULEURS_PAR_DEFAUT["accent"]}

        return {
            cle: reponse[cle] if couleur_valide(reponse.get(cle)) == reponse.get(cle) else valeur
            for cle, valeur in par_defaut.items()
        }

    def habiller(self, style, lieu=None):
        description_lieu = {cle: lieu[cle] for cle in ("nom", "genre", "description")} if lieu else {}

        try:
            reponse = self.agent.choisir_decor(style, description_lieu, {cle: list(valeurs) for cle, valeurs in OPTIONS_DECOR.items()})
        except APIError:
            reponse = {}

        choisis = [cle for cle in OPTIONS_DECOR if reponse.get(cle) in OPTIONS_DECOR[cle]]
        decor = decor_valide(reponse) if choisis else decor_d_apres_les_mots(style)
        pourquoi = reponse.get("pourquoi") if isinstance(reponse.get("pourquoi"), str) else ""

        return {
            "decor": decor,
            "couleurs": self.couleurs(reponse, style),
            "pourquoi": pourquoi or f"Habillage choisi d'après le style « {style.get('titre', 'du moodboard')} »."
        }
