"""Pondération des mailles d'une grille régulière par leur part de surface dans chaque département.

Utilisée pour CAMS (0,1°) et ERA5 (0,25°). La part de surface d'une maille comprise dans un
département est estimée sur 10 × 10 points répartis dans la maille, puis multipliée par le
cosinus de la latitude (surface d'une maille en degrés). Repli journalisé sur la moyenne simple
des mailles dont le centre est dans le département, ou sur la maille la plus proche, si la
pondération échoue.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
import pandas as pd
from matplotlib.path import Path as Trace

from src.utils.journal import Journal

SOUS_POINTS = 10  # 10 × 10 points par maille pour estimer la part de surface


class ErreurAgregation(Exception):
    """Entrée absente ou inexploitable."""


def lire_contours(chemin: Path, departements: list[str]) -> dict[str, list[np.ndarray]]:
    """Anneaux extérieurs des polygones de chaque département, en (lon, lat)."""
    return lire_contours_dict(json.loads(chemin.read_text(encoding="utf-8")), departements)


def lire_contours_dict(donnees: dict, departements: list[str]) -> dict[str, list[np.ndarray]]:
    """Comme lire_contours, à partir du GeoJSON déjà chargé."""
    contours: dict[str, list[np.ndarray]] = {}
    for entite in donnees.get("features", []):
        code = str(entite.get("properties", {}).get("code", "")).zfill(2)
        if code not in departements:
            continue
        geometrie = entite["geometry"]
        polygones = (
            [geometrie["coordinates"]]
            if geometrie["type"] == "Polygon"
            else geometrie["coordinates"]
        )
        contours[code] = [np.asarray(polygone[0], dtype=float) for polygone in polygones]
    return contours


def pas_de_grille(valeurs: np.ndarray) -> float:
    uniques = np.unique(np.round(valeurs, 6))
    ecarts = np.diff(uniques)
    return float(np.min(ecarts)) if len(ecarts) else 0.1


def calculer_poids(
    mailles: pd.DataFrame, contours: dict[str, list[np.ndarray]], journal: Journal
) -> pd.DataFrame:
    """Poids (departement, lat, lon, poids, methode) par part de surface de chaque maille."""
    dlat, dlon = pas_de_grille(mailles["lat"].to_numpy()), pas_de_grille(mailles["lon"].to_numpy())
    decalages = (np.arange(SOUS_POINTS) + 0.5) / SOUS_POINTS - 0.5
    lignes = []
    for departement, anneaux in sorted(contours.items()):
        traces = [Trace(anneau) for anneau in anneaux]
        methode = "surface"
        poids_dep = []
        try:
            for lat, lon in mailles[["lat", "lon"]].itertuples(index=False):
                points = np.array(
                    [(lon + dx * dlon, lat + dy * dlat) for dy in decalages for dx in decalages]
                )
                dedans = np.zeros(len(points), dtype=bool)
                for trace in traces:
                    dedans |= trace.contains_points(points)
                part = dedans.mean()
                if part > 0:
                    # surface de la maille proportionnelle à cos(latitude)
                    poids_dep.append((lat, lon, part * math.cos(math.radians(lat))))
            if not poids_dep:
                raise ErreurAgregation("aucune maille n'intersecte le département")
        except (ErreurAgregation, ValueError, FloatingPointError) as exc:  # repli : moyenne simple
            methode = "moyenne_simple"
            centres = mailles[["lon", "lat"]].to_numpy()
            dedans = np.zeros(len(centres), dtype=bool)
            for trace in traces:
                dedans |= trace.contains_points(centres)
            if not dedans.any():
                centroide = np.concatenate(anneaux).mean(axis=0)
                dedans[np.argmin(((centres - centroide) ** 2).sum(axis=1))] = True
            poids_dep = [(lat, lon, 1.0) for lon, lat in centres[dedans]]
            journal(
                "WARNING",
                "pondération par surface impossible : repli sur la moyenne simple",
                departement=departement,
                erreur=str(exc),
                mailles=len(poids_dep),
            )
        total = sum(p for _, _, p in poids_dep)
        lignes += [(departement, lat, lon, p / total, methode) for lat, lon, p in poids_dep]
        journal(
            "INFO",
            "poids spatiaux calculés",
            departement=departement,
            methode=methode,
            mailles=len(poids_dep),
        )
    return pd.DataFrame(lignes, columns=["departement", "lat", "lon", "poids", "methode"])
