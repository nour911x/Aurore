import io
import re
import shutil
import uuid
from datetime import datetime
from pathlib import Path

from PIL import Image, ImageOps, UnidentifiedImageError

from donnees.stockage import Emplacement, charger_donnees, sauvegarder_donnees
from metier.inspiration import nettoyer_moodboard


MAX_PHOTOS = 6

COTE_PHOTO = 1024

AIME = "aime"

AIME_PAS = "aime_pas"

MOTIF_PINTEREST = r"https://([a-z]{2,3}\.)?(pinterest\.[a-z.]{2,6}|pin\.it)/\S*"


def vide() -> dict:
    return {"photos": [], "lien_pinterest": "", "style": {}, "propositions": [], "avis": {}, "envoi": None, "vu": True}


def lien_pinterest_valide(lien: str) -> bool:
    return bool(re.fullmatch(MOTIF_PINTEREST, lien.strip()))


def photo_reduite(contenu: bytes) -> bytes | None:
    try:
        with Image.open(io.BytesIO(contenu)) as originale:
            image = ImageOps.exif_transpose(originale).convert("RGB")
            image.thumbnail((COTE_PHOTO, COTE_PHOTO))
            sortie = io.BytesIO()
            image.save(sortie, format="JPEG", quality=85)
    except (UnidentifiedImageError, OSError, ValueError):
        return None

    return sortie.getvalue()


class EnviesClient:
    """Ce que le client dépose pour son moodboard : ses photos, son tableau Pinterest et ses avis sur nos propositions."""

    def __init__(self, emplacement: Emplacement, dossier: Path | str) -> None:
        self.emplacement = emplacement
        self.dossier = Path(dossier)
        self.donnees: dict = vide()
        self.charger()

    def charger(self) -> None:
        self.donnees = {**vide(), **charger_donnees(self.emplacement, {})}

    def sauvegarder(self) -> None:
        sauvegarder_donnees(self.emplacement, self.donnees)

    @property
    def dossier_photos(self) -> Path:
        return self.dossier / "photos"

    @property
    def dossier_propositions(self) -> Path:
        return self.dossier / "propositions"

    @property
    def dossier_aimees(self) -> Path:
        return self.dossier / "aimees"

    @property
    def photos(self) -> list[str]:
        return self.donnees["photos"]

    @property
    def style(self) -> dict:
        return self.donnees["style"]

    @property
    def propositions(self) -> list[dict]:
        return self.donnees["propositions"]

    @property
    def a_voir(self) -> bool:
        return bool(self.donnees["envoi"]) and not self.donnees["vu"]

    def ajouter_photo(self, contenu: bytes) -> bool:
        reduite = photo_reduite(contenu)

        if len(self.photos) >= MAX_PHOTOS or reduite is None:
            return False

        fichier = f"{uuid.uuid4().hex[:8]}.jpg"
        self.dossier_photos.mkdir(parents=True, exist_ok=True)
        (self.dossier_photos / fichier).write_bytes(reduite)
        self.photos.append(fichier)
        self.sauvegarder()

        return True

    def retirer_photo(self, fichier: str) -> None:
        if fichier in self.photos:
            self.photos.remove(fichier)
            (self.dossier_photos / fichier).unlink(missing_ok=True)
            self.sauvegarder()

    def lire_photos(self) -> list[bytes]:
        chemins = [self.dossier_photos / fichier for fichier in self.photos]

        return [chemin.read_bytes() for chemin in chemins if chemin.is_file()]

    def definir_lien(self, lien: str) -> None:
        lien = lien.strip()

        if lien and not lien_pinterest_valide(lien):
            raise ValueError("Ce lien n'est pas un lien Pinterest (il commence par https://www.pinterest… ou https://pin.it/…)")

        self.donnees["lien_pinterest"] = lien
        self.sauvegarder()

    def definir_style(self, style: dict) -> None:
        self.donnees["style"] = nettoyer_moodboard(style) if style else {}
        self.sauvegarder()

    @property
    def page(self) -> int:
        return self.donnees.get("page", 0)

    def definir_propositions(self, propositions: list[dict], page: int) -> None:
        self.donnees["propositions"] = propositions
        self.donnees["page"] = page
        self.sauvegarder()

    def avis(self, image: dict) -> str | None:
        note = self.donnees["avis"].get(image["url"])

        return note["avis"] if note else None

    def noter(self, image: dict, avis: str) -> None:
        if avis not in (AIME, AIME_PAS):
            raise ValueError(f"Avis inconnu : {avis}")

        if avis == AIME and image.get("fichier"):
            source = self.dossier_propositions / image["fichier"]

            if source.is_file():
                self.dossier_aimees.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(source, self.dossier_aimees / image["fichier"])

        self.donnees["avis"][image["url"]] = {**image, "avis": avis}
        self.sauvegarder()

    def notees(self, avis: str) -> list[dict]:
        return [image for image in self.donnees["avis"].values() if image["avis"] == avis]

    def lire_aimee(self, image: dict) -> bytes | None:
        chemin = self.dossier_aimees / image.get("fichier", "")

        return chemin.read_bytes() if image.get("fichier") and chemin.is_file() else None

    def deja_vues(self) -> set[str]:
        return set(self.donnees["avis"]) | {image["url"] for image in self.propositions}

    def envoyer(self, maintenant: datetime | None = None) -> None:
        self.donnees["envoi"] = (maintenant or datetime.now()).isoformat(timespec="minutes")
        self.donnees["vu"] = False
        self.sauvegarder()

    def marquer_vu(self) -> None:
        if not self.donnees["vu"]:
            self.donnees["vu"] = True
            self.sauvegarder()
