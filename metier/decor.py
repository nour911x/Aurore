import unicodedata
from typing import Any

from metier.salle import UNITES_PAR_METRE


# Lieux fictifs : pour la démo, sans partenariat réel avec un domaine
LIEUX: list[dict[str, Any]] = [
    {
        "id": "orangerie-des-tilleuls", "nom": "L'Orangerie des Tilleuls", "ville": "Bordeaux", "genre": "Orangerie",
        "capacite": 140, "largeur_m": 26, "profondeur_m": 16, "prix": 3800,
        "sol": "#D9C7A7", "murs": "#F6F1E7", "entree": {"mur": "devant", "position": 0.5},
        "description": "Verrière lumineuse ouverte sur un jardin à la française."
    },
    {
        "id": "grange-de-la-roche", "nom": "La Grange de la Roche", "ville": "Saint-Émilion", "genre": "Grange",
        "capacite": 180, "largeur_m": 30, "profondeur_m": 18, "prix": 3200,
        "sol": "#8A6A4A", "murs": "#C9AE8A", "entree": {"mur": "gauche", "position": 0.5},
        "description": "Charpente apparente et murs en pierre, au milieu des vignes."
    },
    {
        "id": "chateau-de-belair", "nom": "Château de Bel-Air", "ville": "Libourne", "genre": "Château",
        "capacite": 220, "largeur_m": 32, "profondeur_m": 20, "prix": 6900,
        "sol": "#B08A5E", "murs": "#EFE6D6", "entree": {"mur": "devant", "position": 0.5},
        "description": "Salle de réception à moulures, parquet en point de Hongrie."
    },
    {
        "id": "loft-des-chartrons", "nom": "Le Loft des Chartrons", "ville": "Bordeaux", "genre": "Loft",
        "capacite": 120, "largeur_m": 24, "profondeur_m": 14, "prix": 2900,
        "sol": "#7C7C78", "murs": "#E4E1DC", "entree": {"mur": "droite", "position": 0.3},
        "description": "Ancien chai industriel, béton ciré et grandes fenêtres d'atelier."
    },
    {
        "id": "domaine-du-lac", "nom": "Domaine du Lac", "ville": "Hourtin", "genre": "Domaine",
        "capacite": 90, "largeur_m": 20, "profondeur_m": 13, "prix": 2400,
        "sol": "#CBB28E", "murs": "#F3EEE3", "entree": {"mur": "fond", "position": 0.5},
        "description": "Salle en bois clair au bord de l'eau, pour un format intimiste."
    },
    {
        "id": "rooftop-quinconces", "nom": "Rooftop Quinconces", "ville": "Bordeaux", "genre": "Rooftop",
        "capacite": 70, "largeur_m": 18, "profondeur_m": 12, "prix": 2600,
        "sol": "#9A8F84", "murs": "#DCD6CE", "entree": {"mur": "devant", "position": 0.2},
        "description": "Terrasse couverte avec vue sur les toits de la ville."
    }
]

CHAISES = {
    "chiavari_doree": {"nom": "Chaise Chiavari dorée", "prix": 6.5, "recherche": "location chaise chiavari dorée mariage"},
    "croisee_bois": {"nom": "Chaise bistrot croisée en bois", "prix": 5, "recherche": "location chaise bois dossier croisé mariage"},
    "napoleon_blanche": {"nom": "Chaise Napoléon III blanche", "prix": 6, "recherche": "location chaise napoléon blanche mariage"},
    "ghost": {"nom": "Chaise transparente Ghost", "prix": 7, "recherche": "location chaise ghost transparente"}
}

CENTRES = {
    "bouquet_haut": {"nom": "Centre de table haut (vase et bouquet)", "prix": 45, "recherche": "centre de table haut vase mariage"},
    "champetre_bas": {"nom": "Centre de table champêtre bas", "prix": 25, "recherche": "centre de table champêtre fleurs séchées"},
    "bougies": {"nom": "Centre de table aux bougies", "prix": 18, "recherche": "centre de table bougies photophores mariage"}
}

LUMIERES = {
    "guinguette": {"nom": "Guirlande guinguette (10 m)", "prix": 35, "recherche": "location guirlande guinguette 10 m"},
    "lustres": {"nom": "Lustre à pampilles", "prix": 90, "recherche": "location lustre cristal événement"},
    "bougies": {"nom": "Lot de photophores", "prix": 12, "recherche": "location photophores bougies mariage"}
}

ARCHES = {
    "fleurie": {"nom": "Arche de cérémonie fleurie", "prix": 180, "recherche": "location arche fleurie mariage"},
    "bois": {"nom": "Arche en bois et voilage", "prix": 140, "recherche": "location arche bois voilage mariage"},
    "metal": {"nom": "Arche ronde en métal doré", "prix": 160, "recherche": "location arche ronde métal doré"}
}

OPTIONS_DECOR = {"chaise": CHAISES, "centre": CENTRES, "lumiere": LUMIERES, "arche": ARCHES}

DECOR_PAR_DEFAUT = {"chaise": "napoleon_blanche", "centre": "champetre_bas", "lumiere": "guinguette", "arche": "fleurie"}

# Sans réponse de l'IA : un habillage cohérent tiré des mots du style
STYLES_TYPES = [
    (("boheme", "champetre", "rustique", "nature", "terracotta", "boho", "bois", "vigne"),
     {"chaise": "croisee_bois", "centre": "champetre_bas", "lumiere": "guinguette", "arche": "bois"}),
    (("glamour", "chic", "dore", "or", "royal", "baroque", "luxe", "elegant", "classique"),
     {"chaise": "chiavari_doree", "centre": "bouquet_haut", "lumiere": "lustres", "arche": "metal"}),
    (("minimal", "moderne", "epure", "industriel", "graphique", "contemporain", "urbain"),
     {"chaise": "ghost", "centre": "bougies", "lumiere": "bougies", "arche": "metal"}),
    (("romantique", "pastel", "poudre", "fleuri", "printemps", "jardin"),
     {"chaise": "napoleon_blanche", "centre": "bouquet_haut", "lumiere": "guinguette", "arche": "fleurie"})
]

METRES_PAR_GUIRLANDE = 10

METRES_CARRES_PAR_LUSTRE = 40

PHOTOPHORES_PAR_TABLE = 1


def lieu(identifiant: str) -> dict | None:
    return next((candidat for candidat in LIEUX if candidat["id"] == identifiant), None)


def lieux_adaptes(invites: int) -> list[dict]:
    """Les lieux assez grands, du plus juste au plus vaste ; tous si personne n'est encore prévu."""
    return sorted((candidat for candidat in LIEUX if candidat["capacite"] >= invites), key=lambda candidat: candidat["capacite"])


def dimensions(choisi: dict) -> dict[str, float]:
    return {"largeur": choisi["largeur_m"] * UNITES_PAR_METRE, "profondeur": choisi["profondeur_m"] * UNITES_PAR_METRE}


def sans_accents(texte: str) -> str:
    return unicodedata.normalize("NFKD", texte).encode("ascii", "ignore").decode().lower()


def decor_valide(decor: Any) -> dict[str, str]:
    decor = decor if isinstance(decor, dict) else {}

    return {
        cle: decor[cle] if decor.get(cle) in options else DECOR_PAR_DEFAUT[cle]
        for cle, options in OPTIONS_DECOR.items()
    }


def decor_d_apres_les_mots(moodboard: dict) -> dict[str, str]:
    mots = set(sans_accents(" ".join([moodboard.get("titre", ""), *moodboard.get("mots_cles", [])])).replace("-", " ").split())
    scores = [len(mots & set(indices)) for indices, _ in STYLES_TYPES]
    meilleur = max(range(len(STYLES_TYPES)), key=scores.__getitem__)

    return dict(STYLES_TYPES[meilleur][1]) if scores[meilleur] else dict(DECOR_PAR_DEFAUT)


def quantite_lumieres(lumiere: str, largeur_m: float, profondeur_m: float, tables: int) -> int:
    if lumiere == "guinguette":
        return max(1, round(4 * largeur_m / METRES_PAR_GUIRLANDE))

    if lumiere == "lustres":
        return max(1, round(largeur_m * profondeur_m / METRES_CARRES_PAR_LUSTRE))

    return tables * PHOTOPHORES_PAR_TABLE
