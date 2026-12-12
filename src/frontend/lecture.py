"""Lecture en langage clair d'un département et d'une semaine (touche immersive)."""

from __future__ import annotations

NOMS = {
    75: "Paris",
    77: "Seine-et-Marne",
    78: "Yvelines",
    91: "Essonne",
    92: "Hauts-de-Seine",
    93: "Seine-Saint-Denis",
    94: "Val-de-Marne",
    95: "Val-d'Oise",
}
PARCOURS = {
    "Le territoire": (
        "Huit départements, une seule région. Sur la carte, le vert est le souffle "
        "le plus calme et le rouge le plus chargé. Entrez dans un département pour "
        "lire son taux, pas seulement sa couleur."
    ),
    "La semaine": (
        "Une semaine, ce n'est pas un jour. Le chiffre rassemble sept jours de "
        "passages aux urgences pour asthme, pour 100 000 passages, sur tout le département."
    ),
    "La limite": (
        "Vous voyez un territoire, pas un patient. Ce taux ne dit pas ce que vous "
        "devez faire pour votre santé, et il ne remplace pas un avis médical."
    ),
}


def nom_departement(departement: int) -> str:
    return NOMS.get(int(departement), str(departement))


def niveau(taux: float, plafond: float) -> str:
    """Mot qui accompagne la couleur, pour ne pas lire la carte à la couleur seule."""
    if plafond <= 0:
        return "indéterminé"
    part = taux / plafond
    if part < 0.33:
        return "plutôt calme"
    if part < 0.66:
        return "intermédiaire"
    return "chargé"


def phrase_lieu(taux: str, bas: str, haut: str, mot: str) -> str:
    return (
        f"Le modèle estime {taux} passages pour 100 000. "
        f"L'intervalle à 90 % va de {bas} à {haut}. "
        f"Sur l'échelle de cette carte, ce niveau est {mot}."
    )


def phrase_sommet(nom_sommet: str, taux: str, ici: bool) -> str:
    if ici:
        return "C'est le département au taux prédit le plus élevé cette semaine."
    return f"Le taux le plus élevé est à {nom_sommet} ({taux} pour 100 000)."


def code_depuis_clic(etat) -> int | None:
    """Retrouve un département dans le clic renvoyé par la carte, s'il y en a un."""
    if not isinstance(etat, dict):
        return None
    candidats = [etat.get("last_object_clicked"), etat.get("last_object_clicked_tooltip")]
    for candidat in candidats:
        code = _code_dans(candidat)
        if code is not None:
            return code
    return None


def _code_dans(candidat) -> int | None:
    if isinstance(candidat, dict):
        props = candidat.get("properties") if isinstance(candidat.get("properties"), dict) else candidat
        brut = props.get("code")
        if brut is not None and str(brut).isdigit():
            code = int(brut)
            if code in NOMS:
                return code
        return _code_dans(str(candidat))
    texte = str(candidat or "")
    for code, nom in NOMS.items():
        if nom in texte or nom.replace("'", "\\u0027") in texte:
            return code
    return None
