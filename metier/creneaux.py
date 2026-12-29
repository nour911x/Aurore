import re
from datetime import datetime, timedelta


HEURE_OUVERTURE = 9
HEURE_FERMETURE = 19
JOURS_OUVRES = {0, 1, 2, 3, 4, 5}
DELAI_MINIMUM = timedelta(hours=2)
HORIZON = timedelta(days=60)
PAS = timedelta(minutes=30)
DUREES = (30, 60, 90)
NOMBRE_PROPOSITIONS = 3

MOTIF_EMAIL = re.compile(r"[^@\s]+@[^@\s]+\.[^@\s]+")

Occupation = tuple[datetime, datetime]


def email_valide(email: str | None) -> bool:
    return bool(email and MOTIF_EMAIL.fullmatch(email.strip()))


def duree_valide(duree_minutes: int | None) -> int:
    return min(DUREES, key=lambda duree: abs(duree - int(duree_minutes or 60)))


def raison_refus(debut: datetime, duree_minutes: int, maintenant: datetime) -> str | None:
    fin = debut + timedelta(minutes=duree_minutes)
    fermeture = debut.replace(hour=HEURE_FERMETURE, minute=0, second=0, microsecond=0)

    if debut < maintenant + DELAI_MINIMUM:
        return "ce créneau est trop proche : il faut le réserver au moins 2 heures à l'avance"

    if debut > maintenant + HORIZON:
        return "les rendez-vous se prennent au plus 60 jours à l'avance"

    if debut.weekday() not in JOURS_OUVRES:
        return "l'organisateur ne reçoit pas le dimanche"

    if debut.hour < HEURE_OUVERTURE or fin > fermeture:
        return f"les rendez-vous ont lieu entre {HEURE_OUVERTURE} h et {HEURE_FERMETURE} h"

    return None


def chevauche(debut: datetime, fin: datetime, occupations: list[Occupation]) -> bool:
    return any(debut < autre_fin and autre_debut < fin for autre_debut, autre_fin in occupations)


def est_libre(debut: datetime, duree_minutes: int, occupations: list[Occupation], maintenant: datetime) -> bool:
    fin = debut + timedelta(minutes=duree_minutes)

    return raison_refus(debut, duree_minutes, maintenant) is None and not chevauche(debut, fin, occupations)


def arrondir(moment: datetime) -> datetime:
    debut_heure = moment.replace(minute=0, second=0, microsecond=0)
    pas_entames = -(-(moment - debut_heure) // PAS)

    return debut_heure + pas_entames * PAS


def propositions(
    apres: datetime, duree_minutes: int, occupations: list[Occupation], maintenant: datetime, nombre: int = NOMBRE_PROPOSITIONS
) -> list[datetime]:
    """Les premiers créneaux libres à partir de `apres`, espacés d'au moins une durée de rendez-vous."""
    moment = arrondir(max(apres, maintenant + DELAI_MINIMUM))
    trouves: list[datetime] = []

    while len(trouves) < nombre and moment <= maintenant + HORIZON:
        if est_libre(moment, duree_minutes, occupations, maintenant):
            trouves.append(moment)
            moment = arrondir(moment + timedelta(minutes=duree_minutes))
        else:
            moment += PAS

    return trouves
