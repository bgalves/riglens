import pytest

from riglens.core import i18n


@pytest.fixture(autouse=True)
def reset_language():
    yield
    i18n.configure("pt")


def test_portuguese_is_the_default():
    assert i18n.current() == "pt"
    assert i18n.tr("Geral") == "Geral"


def test_english_translates_known_keys():
    i18n.configure("en")
    assert i18n.tr("Geral") == "General"
    assert i18n.tr("Unidades") == "Units"
    assert i18n.tr("Arrancar com o Windows") == "Start with Windows"


def test_unknown_keys_fall_back_to_source():
    i18n.configure("en")
    assert i18n.tr("Texto que não existe") == "Texto que não existe"


def test_language_aliases():
    i18n.configure("EN")
    assert i18n.current() == "en"
    i18n.configure("pt-PT")
    assert i18n.current() == "pt"
