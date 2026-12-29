from datetime import datetime

import pytest

from metier.creneaux import arrondir, chevauche, duree_valide, email_valide, est_libre, propositions, raison_refus


LUNDI_MATIN = datetime(2026, 12, 7, 8, 0)


@pytest.mark.parametrize(("debut", "duree", "mot"), [
    (datetime(2026, 12, 7, 9, 0), 60, "trop proche"),
    (datetime(2027, 3, 1, 10, 0), 60, "60 jours"),
    (datetime(2026, 12, 13, 10, 0), 60, "dimanche"),
    (datetime(2026, 12, 8, 8, 30), 60, "entre 9 h et 19 h"),
    (datetime(2026, 12, 8, 18, 30), 60, "entre 9 h et 19 h")
])
def test_les_creneaux_impossibles_disent_pourquoi(debut, duree, mot):
    assert mot in raison_refus(debut, duree, LUNDI_MATIN)


def test_un_creneau_ouvert_n_a_pas_de_raison_de_refus():
    assert raison_refus(datetime(2026, 12, 8, 18, 0), 60, LUNDI_MATIN) is None


def test_deux_rendez_vous_qui_se_touchent_ne_se_chevauchent_pas():
    occupe = [(datetime(2026, 12, 8, 10, 0), datetime(2026, 12, 8, 11, 0))]

    assert not chevauche(datetime(2026, 12, 8, 11, 0), datetime(2026, 12, 8, 12, 0), occupe)
    assert chevauche(datetime(2026, 12, 8, 10, 30), datetime(2026, 12, 8, 11, 30), occupe)
    assert not est_libre(datetime(2026, 12, 8, 10, 30), 60, occupe, LUNDI_MATIN)


def test_les_propositions_evitent_les_occupations_et_restent_espacees():
    occupe = [(datetime(2026, 12, 8, 10, 0), datetime(2026, 12, 8, 12, 0))]

    assert propositions(datetime(2026, 12, 8, 10, 0), 60, occupe, LUNDI_MATIN) == [
        datetime(2026, 12, 8, 12, 0), datetime(2026, 12, 8, 13, 0), datetime(2026, 12, 8, 14, 0)
    ]


def test_les_propositions_sautent_le_soir_et_le_dimanche():
    assert propositions(datetime(2026, 12, 12, 18, 0), 60, [], LUNDI_MATIN) == [
        datetime(2026, 12, 12, 18, 0), datetime(2026, 12, 14, 9, 0), datetime(2026, 12, 14, 10, 0)
    ]


def test_les_propositions_commencent_apres_le_delai_minimum():
    assert propositions(datetime(2026, 12, 7, 8, 0), 30, [], LUNDI_MATIN)[0] == datetime(2026, 12, 7, 10, 0)


@pytest.mark.parametrize(("moment", "attendu"), [
    (datetime(2026, 12, 8, 10, 10), datetime(2026, 12, 8, 10, 30)),
    (datetime(2026, 12, 8, 10, 0), datetime(2026, 12, 8, 10, 0)),
    (datetime(2026, 12, 8, 10, 45), datetime(2026, 12, 8, 11, 0))
])
def test_arrondir_a_la_demi_heure_suivante(moment, attendu):
    assert arrondir(moment) == attendu


@pytest.mark.parametrize(("saisie", "attendu"), [(None, 60), (50, 60), (20, 30), (200, 90), (90, 90)])
def test_la_duree_est_ramenee_a_une_duree_proposee(saisie, attendu):
    assert duree_valide(saisie) == attendu


@pytest.mark.parametrize(("email", "attendu"), [("lea@exemple.fr", True), (" lea@exemple.fr ", True), ("lea@", False), ("", False), (None, False)])
def test_email_valide(email, attendu):
    assert email_valide(email) is attendu
