"""Vérifie que le paquet src est importable et versionné."""
import re

import src


def test_version_semantique():
    assert re.fullmatch(r"\d+\.\d+\.\d+", src.__version__)
