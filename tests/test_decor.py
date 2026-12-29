import httpx
import pytest
from groq import APIConnectionError

from donnees.stockage import Emplacement
from llm.decorateur import AgentDecorateur
from metier.achats_salle import ARTICLES, ListeAchats
from metier.decor import (
    CHAISES,
    DECOR_PAR_DEFAUT,
    LIEUX,
    LUMIERES,
    OPTIONS_DECOR,
    decor_d_apres_les_mots,
    decor_valide,
    dimensions,
    lieu,
    lieux_adaptes,
    quantite_lumieres,
)
from metier.jour_j import JourJ, creer_tables
from metier.salle import UNITES_PAR_METRE, disposer


BOHEME = {"titre": "Bohème champêtre", "mots_cles": ["terracotta", "fleurs séchées"], "couleurs": [{"nom": "Terracotta", "hex": "#C0623C"}]}


class FauxAgent:
    def __init__(self, reponse=None, panne=False):
        self.reponse = reponse or {}
        self.panne = panne
        self.demandes = []

    def choisir_decor(self, style, lieu, options):
        self.demandes.append((style, lieu, options))

        if self.panne:
            raise APIConnectionError(request=httpx.Request("POST", "https://api.groq.com"))

        return self.reponse


def disposition(salle_dimensions=None):
    salle = {
        "tables": creer_tables(6, 8, "Ronde", 0), "elements": ["Arche"], "placement": {}, "positions": {},
        "dimensions": salle_dimensions or {}, "entree": {}
    }

    return disposer(salle, {})


def test_chaque_lieu_du_catalogue_est_complet():
    assert len({candidat["id"] for candidat in LIEUX}) == len(LIEUX)
    assert all(candidat["largeur_m"] > candidat["profondeur_m"] > 0 and candidat["capacite"] > 0 for candidat in LIEUX)
    assert lieu("inconnu") is None


def test_les_lieux_proposes_recoivent_tous_les_invites_du_plus_juste_au_plus_vaste():
    adaptes = lieux_adaptes(150)
    capacites = [candidat["capacite"] for candidat in adaptes]

    assert capacites == sorted(capacites) and min(capacites) >= 150
    assert len(lieux_adaptes(0)) == len(LIEUX)
    assert lieux_adaptes(10_000) == []


def test_un_lieu_donne_ses_dimensions_a_la_salle():
    grange = lieu("grange-de-la-roche")
    salle = disposition(dimensions(grange))

    assert (salle["largeur"], salle["profondeur"]) == (30 * UNITES_PAR_METRE, 18 * UNITES_PAR_METRE)


def test_un_decor_inconnu_revient_aux_options_par_defaut():
    assert decor_valide({"chaise": "trone", "lumiere": "lustres"}) == {**DECOR_PAR_DEFAUT, "lumiere": "lustres"}
    assert decor_valide(None) == DECOR_PAR_DEFAUT


@pytest.mark.parametrize(("style", "chaise"), [
    (BOHEME, "croisee_bois"),
    ({"titre": "Glamour doré", "mots_cles": []}, "chiavari_doree"),
    ({"titre": "Épuré", "mots_cles": ["minimal", "béton"]}, "ghost"),
    ({"titre": "Sans indice", "mots_cles": []}, DECOR_PAR_DEFAUT["chaise"])
])
def test_sans_ia_les_mots_du_style_choisissent_un_habillage(style, chaise):
    assert decor_d_apres_les_mots(style)["chaise"] == chaise


def test_les_lumieres_se_comptent_sur_la_salle():
    assert quantite_lumieres("guinguette", 25, 15, 10) == 10
    assert quantite_lumieres("lustres", 20, 12, 10) == 6
    assert quantite_lumieres("bougies", 20, 12, 10) == 10


def test_la_liste_d_achats_suit_l_habillage():
    decor = {"chaise": "chiavari_doree", "centre": "bougies", "lumiere": "lustres", "arche": "bois"}
    fiches = ListeAchats(disposition(), decor).fiches()

    assert fiches["chaise"]["nom"] == CHAISES["chiavari_doree"]["nom"]
    assert fiches["chaise"]["total"] == 48 * CHAISES["chiavari_doree"]["prix"]
    assert fiches["lumiere"]["nom"] == LUMIERES["lustres"]["nom"]
    assert "bois" in fiches["Arche"]["lien"]
    assert "lumiere" not in ListeAchats(disposition()).fiches()
    assert ListeAchats(disposition()).fiches()["chaise"]["nom"] == ARTICLES["chaise"]["nom"]


def test_le_decorateur_garde_le_choix_de_l_ia_et_sa_palette():
    agent = FauxAgent({
        "chaise": "ghost", "centre": "bougies", "lumiere": "bougies", "arche": "metal", "nappe": "#F5F0E8", "accent": "#123456", "pourquoi": "Sobre."
    })
    resultat = AgentDecorateur(agent).habiller(BOHEME, lieu("loft-des-chartrons"))
    _, description_lieu, options = agent.demandes[0]

    assert resultat == {
        "decor": {"chaise": "ghost", "centre": "bougies", "lumiere": "bougies", "arche": "metal"},
        "couleurs": {"nappe": "#F5F0E8", "accent": "#123456"},
        "pourquoi": "Sobre."
    }
    assert description_lieu["genre"] == "Loft"
    assert set(options) == set(OPTIONS_DECOR)


@pytest.mark.parametrize("agent", [FauxAgent({"chaise": "trone", "accent": "rouge"}), FauxAgent(panne=True)])
def test_sans_reponse_utilisable_le_decorateur_lit_les_mots_du_style(agent):
    resultat = AgentDecorateur(agent).habiller(BOHEME)

    assert resultat["decor"]["chaise"] == "croisee_bois"
    assert resultat["couleurs"]["accent"] == "#C0623C"
    assert "Bohème champêtre" in resultat["pourquoi"]


def test_le_lieu_et_le_decor_sont_gardes_dans_le_dossier(tmp_path):
    emplacement = Emplacement(tmp_path, "dossier", "jour_j_data")
    jour_j = JourJ(emplacement)
    jour_j.salle["positions"] = {"Arche": [10, 10]}
    jour_j.choisir_lieu("domaine-du-lac", {"largeur": 800, "profondeur": 520}, {"mur": "fond", "position": 0.5})
    jour_j.definir_decor({"chaise": "ghost"}, {"nappe": "#FFFFFF", "accent": "#000000"})
    relu = JourJ(emplacement).salle

    assert relu["lieu"] == "domaine-du-lac" and relu["positions"] == {}
    assert relu["decor"] == {"chaise": "ghost"} and relu["couleurs"]["accent"] == "#000000"

    jour_j.revenir_a_la_salle_standard()
    assert JourJ(emplacement).salle["lieu"] == ""
