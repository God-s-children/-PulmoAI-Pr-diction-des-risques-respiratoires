"""Couche de services partagée entre l'application et, plus tard, l'API (PULMO-078).

Les fonctions publiques sont predict, get_data et explain, dans leurs modules.
Ce fichier ne les importe pas : les charger ici ouvrirait les modèles au simple import du paquet.
"""


class DonneesIndisponibles(Exception):
    """Historique, modèle ou base absents pour la demande."""


class ParametreInvalide(Exception):
    """Département, semaine, variable ou scénario refusé."""
