import pytest

from donnees.stockage import Emplacement
from metier.documents import Documents


def test_documents_ajout_doublon_suppression(tmp_path):
    documents = Documents(Emplacement(tmp_path, "test", "documents_data"), tmp_path / "documents")
    documents.ajouter("abc", "../../contrat.PDF", b"contenu")

    assert (tmp_path / "documents" / "abc.pdf").read_bytes() == b"contenu"
    assert Documents(documents.emplacement, documents.dossier).documents == documents.documents

    with pytest.raises(ValueError):
        documents.ajouter("def", "../../contrat.PDF", b"")

    documents.supprimer("abc")
    assert documents.documents == []
    assert list((tmp_path / "documents").iterdir()) == []

    with pytest.raises(ValueError):
        documents.supprimer("abc")
